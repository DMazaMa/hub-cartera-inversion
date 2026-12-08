import json

import anthropic
import pandas as pd

from src.etl import DATA_DIR, descargar_financieros, descargar_noticias
from src.etl import descargar_perfil, descargar_precios, descargar_ratios
from src.etl import leer_activos

modelo = "claude-opus-5-5"
max_rondas = 5
max_mensajes = 9
respuesta_fuera = "Solo puedo responder preguntas sobre finanzas o sobre tu cartera."

instrucciones = (
    "Eres la consulta de una app de seguimiento de carteras de inversión. Solo"
    " respondes preguntas sobre finanzas, mercados, empresas, inversión o la cartera"
    " del usuario. Si la pregunta no trata de eso, responde exactamente: '"
    + respuesta_fuera
    + "' Antes de dar cifras, consulta la cartera o los datos de Fiscal AI con las"
    " herramientas. Responde en español, en pocas líneas, con cifras concretas y la"
    " fecha de los datos. Explica los datos; no digas al usuario qué comprar o"
    " vender."
)

esquema_ticker = {
    "type": "object",
    "properties": {
        "ticker": {
            "type": "string",
            "description": "Ticker de la empresa, por ejemplo ITX, MSFT o ASML.",
        },
        "mercado": {
            "type": "string",
            "description": "Mercado en Fiscal AI: BME, NASDAQ, NYSE, XETR, XPAR o AMS."
            " Si el activo está en la cartera se puede dejar vacío.",
        },
    },
    "required": ["ticker"],
    "additionalProperties": False,
}

herramientas = [
    {
        "name": "ver_cartera",
        "description": "Posiciones de la cartera del usuario: títulos, precio medio,"
        " valor, peso, plusvalía, rentabilidad de 12 meses y del año, dividendos,"
        " volatilidad prevista de las 21 sesiones siguientes y grupo de"
        " diversificación de cada activo.",
        "input_schema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
    {
        "name": "perfil_empresa",
        "description": "Perfil de una empresa en Fiscal AI: descripción, CEO, año de"
        " fundación, industria, capitalización, deuda / patrimonio y deuda neta /"
        " EBITDA.",
        "input_schema": esquema_ticker,
    },
    {
        "name": "datos_financieros",
        "description": "Múltiplos (P/E, EV/EBITDA, EV/EBIT) y datos de los últimos 12"
        " meses de una empresa: ingresos, gastos operativos, EBITDA, EBIT, beneficio"
        " neto, capex, deuda neta, flujo de caja libre, margen EBITDA y ROE.",
        "input_schema": esquema_ticker,
    },
    {
        "name": "noticias",
        "description": "Cinco últimas noticias de una empresa en Fiscal AI.",
        "input_schema": esquema_ticker,
    },
    {
        "name": "precios",
        "description": "Último precio de cierre de una acción o ETF en su moneda y su"
        " variación a 1 mes, 3 meses y 1 año.",
        "input_schema": esquema_ticker,
    },
]


def ver_cartera() -> str:
    posiciones = pd.read_csv(DATA_DIR / "posiciones.csv")
    columnas = ["nombre", "ticker", "clase", "sector", "region", "titulos"]
    columnas = columnas + ["precio_medio", "precio_actual", "invertido", "valor"]
    columnas = columnas + ["plusvalia", "plusvalia_pct", "peso", "variacion_12m"]
    columnas = columnas + ["variacion_ytd", "dividendos"]
    df = posiciones[columnas].round(2)
    volatilidad = pd.read_csv(DATA_DIR / "volatilidad.csv").groupby("ticker").last()
    df["volatilidad_prevista"] = df["ticker"].map(volatilidad["prediccion"])
    grupos = pd.read_csv(DATA_DIR / "grupos.csv")
    df["grupo"] = df["ticker"].map(dict(zip(grupos["ticker"], grupos["grupo"])))
    fecha = pd.read_csv(DATA_DIR / "evolucion.csv")["fecha"].iloc[-1]
    return (
        "Datos a cierre del "
        + str(fecha)
        + ". Importes en euros y variaciones en %.\n"
        + df.to_csv(index=False)
    )


def buscar_mercado(ticker: str, mercado: str) -> tuple[str, str]:
    activos = leer_activos()
    fila = activos[activos["ticker"] == ticker]
    if len(fila) > 0 and (mercado is None or mercado == ""):
        return fila["mercado"].iloc[0], fila["clase"].iloc[0]
    return mercado, "Acción"


def ver_precios(ticker: str, clase: str, mercado: str) -> dict:
    precios = descargar_precios(ticker, clase, mercado, 1)
    serie = precios["precio"]
    return {
        "fecha": str(precios["fecha"].iloc[-1].date()),
        "precio": round(serie.iloc[-1], 2),
        "divisa": precios["divisa"].iloc[-1],
        "variacion_1_mes": round((serie.iloc[-1] / serie.iloc[-22] - 1) * 100, 2),
        "variacion_3_meses": round((serie.iloc[-1] / serie.iloc[-64] - 1) * 100, 2),
        "variacion_1_anio": round((serie.iloc[-1] / serie.iloc[0] - 1) * 100, 2),
    }


def ejecutar_herramienta(nombre: str, entrada: dict) -> str:
    if nombre == "ver_cartera":
        return ver_cartera()
    ticker = entrada["ticker"].upper()
    mercado, clase = buscar_mercado(ticker, entrada.get("mercado"))
    if nombre == "perfil_empresa":
        datos = descargar_perfil(ticker, mercado)
        datos.update(descargar_ratios(ticker, mercado))
    elif nombre == "datos_financieros":
        datos = descargar_financieros(ticker, mercado)
    elif nombre == "noticias":
        noticias = descargar_noticias(ticker, mercado).head(5)
        datos = noticias[["fecha", "titulo", "resumen"]].to_dict("records")
    else:
        datos = ver_precios(ticker, clase, mercado)
    return json.dumps(datos, ensure_ascii=False, default=str)


def responder(historial: list) -> str:
    cliente = anthropic.Anthropic()
    mensajes = historial[-max_mensajes:]
    for ronda in range(max_rondas):
        respuesta = cliente.beta.messages.create(
            model=modelo,
            max_tokens=16000,
            system=instrucciones,
            tools=herramientas,
            messages=mensajes,
            output_config={"effort": "medium"},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
        if respuesta.stop_reason == "refusal":
            return respuesta_fuera
        if respuesta.stop_reason != "tool_use":
            textos = []
            for bloque in respuesta.content:
                if bloque.type == "text":
                    textos.append(bloque.text)
            return "\n\n".join(textos)

        mensajes = mensajes + [{"role": "assistant", "content": respuesta.content}]
        resultados = []
        for bloque in respuesta.content:
            if bloque.type == "tool_use":
                try:
                    contenido = ejecutar_herramienta(bloque.name, bloque.input)
                    error = False
                except Exception as e:
                    contenido = "No se han podido obtener los datos: " + str(e)
                    error = True
                resultados.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": bloque.id,
                        "content": contenido,
                        "is_error": error,
                    }
                )
        mensajes = mensajes + [{"role": "user", "content": resultados}]
    return (
        "La consulta necesita demasiados pasos. Prueba con una pregunta más concreta."
    )
