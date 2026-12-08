import base64
import threading
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from dash import Dash, Input, Output, State, ctx, dcc, html, no_update

from src.etl import DATA_DIR, actualizar_datos, indices, leer_activos
from src.etl import acumular_operaciones, calcular_datos
from src.etl import fichero_operaciones, guardar_precio_manual, leer_tabla
from src.etl import recuperar_datos_privados, rentabilidad_desde
from src.etl import rentabilidad_mensual
from src.etl import validar_operaciones
from src.graphics import grafico_comparacion, grafico_composicion
from src.graphics import grafico_drawdown, grafico_evolucion, grafico_mensual
from src.graphics import grafico_historico, grafico_pesos, grafico_plusvalias
from src.graphics import grafico_correlaciones, grafico_grupos
from src.graphics import grafico_deuda, grafico_silhouette, grafico_volatilidad
from src.graphics import grafico_multiplo, grafico_operaciones
from src.graphics import grafico_riesgo, grafico_riesgo_cartera
from src.model import agrupar_activos, entrenar_modelos, riesgo_cartera
from src.model import validar_riesgo_cartera
from src.chat import responder


def actualizar_todo() -> None:
    try:
        recuperar_datos_privados()
    except Exception as error:
        print("No se han podido recuperar los datos guardados:", error)
    actualizar_datos(fichero_operaciones())
    try:
        entrenar_modelos()
        agrupar_activos()
        validar_riesgo_cartera()
    except Exception as error:
        print("No se han podido entrenar los modelos:", error)


threading.Thread(target=actualizar_todo).start()

tipos_noticia = {
    "financing": "Financiación",
    "ma": "Fusiones y adquisiciones",
    "partnership": "Acuerdos",
    "analyst": "Analistas",
    "esg": "Sostenibilidad",
    "regulatory": "Regulación",
    "expansion": "Expansión",
    "product_launch": "Lanzamiento",
    "market_commentary": "Mercado",
    "technology": "Tecnología",
    "legal": "Legal",
    "earnings": "Resultados",
    "dividend": "Dividendos",
    "restructuring": "Reestructuración",
    "buyback": "Recompra de acciones",
    "management": "Directivos",
    "guidance": "Previsiones",
    "other": "Otros",
}

secciones = [
    "Inicio",
    "Cartera",
    "Rentabilidad",
    "Operaciones",
    "Ficha de activo",
]
columnas_cartera = [
    "Títulos",
    "Precio medio (€)",
    "Precio cierre (€)",
    "Invertido (€)",
    "Valor (€)",
    "Plusvalía (€)",
    "Plusvalía (%)",
    "Día (%)",
    "12 meses (%)",
    "YTD (%)",
    "Dividendos (€)",
    "Peso (%)",
]
columnas_defecto = [
    "Valor (€)",
    "Plusvalía (€)",
    "Plusvalía (%)",
    "Día (%)",
    "12 meses (%)",
    "YTD (%)",
    "Peso (%)",
]
ids_secciones = [
    "inicio",
    "cartera",
    "rentabilidad",
    "operaciones",
    "ficha",
]


def leer_csv(fichero: str) -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / fichero)


def nombres_activos() -> dict:
    activos = leer_activos()
    nombres = {}
    for i in range(len(activos)):
        nombres[activos.loc[i, "isin"]] = activos.loc[i, "nombre"]
    return nombres


def formato(numero: float, simbolo: str = " €") -> str:
    texto = f"{numero:,.2f}"
    texto = texto.replace(",", "X").replace(".", ",").replace("X", ".")
    return texto + simbolo


def clase_signo(numero: float) -> str:
    if numero >= 0:
        return "positivo"
    return "negativo"


def titular(titulo: str, fecha: str) -> html.Div:
    return html.Div(
        children=[
            html.H2(children=[titulo]),
            html.P(
                children=["Datos a cierre del " + fecha + " · Importes en euros"],
                className="fecha-datos",
            ),
        ],
        className="titular",
    )


def grafica(figura, id: str) -> dcc.Graph:
    return dcc.Graph(
        figure=figura,
        id=id,
        className="grafica",
        config={"displayModeBar": False},
    )


def tarjeta(titulo: str, valor: str, clase: str = "") -> html.Div:
    return html.Div(
        children=[
            html.P(children=[titulo]),
            html.H3(children=[valor], className=clase),
        ],
        className="metrica",
    )


def tarjeta_porcentaje(titulo: str, valor: float) -> html.Div:
    return tarjeta(titulo, formato(valor, " %"), clase_signo(valor))


def porcentaje_coloreado(valor: float, simbolo: str = " %") -> html.Span:
    return html.Span(formato(valor, simbolo), className=clase_signo(valor))


def rentabilidades_cartera(evolucion: pd.DataFrame) -> list:
    ultima = pd.to_datetime(evolucion["fecha"].iloc[-1])
    return [
        tarjeta_porcentaje("Variación día", evolucion["rendimiento"].iloc[-1] * 100),
        tarjeta_porcentaje(
            "Variación 12 meses",
            rentabilidad_desde(evolucion, ultima - pd.Timedelta(days=365)),
        ),
        tarjeta_porcentaje(
            "Variación YTD " + str(ultima.year),
            rentabilidad_desde(evolucion, pd.Timestamp(ultima.year, 1, 1)),
        ),
    ]


def noticia(fila: pd.Series) -> html.Div:
    tipo = fila["tipo"]
    if tipo in tipos_noticia.keys():
        tipo = tipos_noticia[tipo]
    return html.Div(
        children=[
            html.P(
                children=[fila["fecha"] + " · " + fila["nombre"] + " · " + tipo],
                className="noticia-meta",
            ),
            html.A(children=[fila["titulo"]], href=fila["url"], target="_blank"),
            html.P(children=[fila["resumen"]], className="noticia-resumen"),
        ],
        className="noticia",
    )


def lista_noticias(df: pd.DataFrame, n: int) -> list:
    lista = []
    for i in range(min(n, len(df))):
        lista.append(noticia(df.iloc[i]))
    return lista


def tabla(cabeceras: list, filas: list) -> html.Div:
    cabecera = []
    for texto in cabeceras:
        cabecera.append(html.Th(children=[texto]))
    cuerpo = []
    for fila in filas:
        celdas = []
        for valor in fila:
            celdas.append(html.Td(children=[valor]))
        cuerpo.append(html.Tr(children=celdas))
    return html.Div(
        children=[
            html.Table(children=[html.Thead(html.Tr(cabecera)), html.Tbody(cuerpo)])
        ],
        className="tabla",
    )


def nombre_posicion(posicion: pd.Series) -> html.Span:
    if posicion["manual"]:
        return html.Span(
            children=[
                html.B(posicion["nombre"]),
                html.Span(children=[" · precio manual"], className="etiqueta-manual"),
            ]
        )
    return html.B(posicion["nombre"])


def crear_cinta(posiciones: pd.DataFrame) -> list:
    cinta = []
    for i in range(len(posiciones)):
        if posiciones.loc[i, "manual"]:
            continue
        variacion = posiciones.loc[i, "variacion_dia"]
        if variacion >= 0:
            flecha = "▲"
        else:
            flecha = "▼"
        cinta.append(
            html.Span(
                children=[
                    posiciones.loc[i, "nombre"] + " ",
                    html.B(
                        children=[flecha + " " + formato(variacion, " %")],
                        className=clase_signo(variacion),
                    ),
                ]
            )
        )
    return cinta


def seccion_inicio(
    posiciones: pd.DataFrame,
    evolucion: pd.DataFrame,
    noticias: pd.DataFrame,
    fecha: str,
) -> html.Div:
    valor_total = posiciones["valor"].sum()
    invertido_total = posiciones["invertido"].sum()
    plusvalia_total = valor_total - invertido_total
    dividendos_total = posiciones["dividendos"].sum()
    ultima = pd.to_datetime(evolucion["fecha"].iloc[-1])
    rentabilidad_anio = rentabilidad_desde(evolucion, pd.Timestamp(ultima.year, 1, 1))

    return html.Div(
        children=[
            titular("Inicio", fecha),
            html.Div(
                children=[
                    tarjeta("Valor de la cartera", formato(valor_total)),
                    tarjeta("Capital invertido", formato(invertido_total)),
                    tarjeta(
                        "Plusvalía latente",
                        formato(plusvalia_total),
                        clase_signo(plusvalia_total),
                    ),
                    tarjeta(
                        "Plusvalía sobre invertido",
                        formato(plusvalia_total / invertido_total * 100, " %"),
                        clase_signo(plusvalia_total),
                    ),
                    tarjeta_porcentaje(
                        "Rentabilidad YTD " + str(ultima.year), rentabilidad_anio
                    ),
                    tarjeta("Dividendos cobrados", formato(dividendos_total)),
                ],
                className="metricas",
            ),
            grafica(grafico_evolucion(evolucion), "figura_evolucion"),
            html.Div(
                children=[
                    html.H3(children=["Noticias"]),
                    html.Div(children=lista_noticias(noticias, 4)),
                ],
                className="bloque",
            ),
        ],
        id="seccion_inicio",
        className="seccion",
    )


def formato_millones(valor: float, moneda: str) -> str:
    if pd.isna(valor):
        return "-"
    texto = f"{valor / 1000000:,.0f}".replace(",", ".")
    return texto + " M " + moneda


def formato_multiplo(valor: float) -> str:
    if pd.isna(valor) or valor <= 0:
        return "n. s."
    return formato(valor, "x")


def tabla_cartera(posiciones: pd.DataFrame, columnas: list) -> html.Div:
    filas = []
    for i in range(len(posiciones)):
        if posiciones.loc[i, "manual"]:
            hoy = "-"
        else:
            hoy = porcentaje_coloreado(posiciones.loc[i, "variacion_dia"], "")
        valores = {
            "Títulos": formato(posiciones.loc[i, "titulos"], ""),
            "Precio medio (€)": formato(posiciones.loc[i, "precio_medio"], ""),
            "Precio cierre (€)": formato(posiciones.loc[i, "precio_actual"], ""),
            "Invertido (€)": formato(posiciones.loc[i, "invertido"], ""),
            "Valor (€)": formato(posiciones.loc[i, "valor"], ""),
            "Plusvalía (€)": porcentaje_coloreado(posiciones.loc[i, "plusvalia"], ""),
            "Plusvalía (%)": porcentaje_coloreado(
                posiciones.loc[i, "plusvalia_pct"], ""
            ),
            "Día (%)": hoy,
            "12 meses (%)": porcentaje_coloreado(
                posiciones.loc[i, "variacion_12m"], ""
            ),
            "YTD (%)": porcentaje_coloreado(posiciones.loc[i, "variacion_ytd"], ""),
            "Dividendos (€)": formato(posiciones.loc[i, "dividendos"], ""),
            "Peso (%)": formato(posiciones.loc[i, "peso"], ""),
        }
        fila = [nombre_posicion(posiciones.loc[i])]
        for columna in columnas_cartera:
            if columna in columnas:
                fila.append(valores[columna])
        filas.append(fila)

    plusvalia_total = posiciones["plusvalia"].sum()
    totales = {
        "Invertido (€)": html.B(formato(posiciones["invertido"].sum(), "")),
        "Valor (€)": html.B(formato(posiciones["valor"].sum(), "")),
        "Plusvalía (€)": html.B(porcentaje_coloreado(plusvalia_total, "")),
        "Plusvalía (%)": html.B(
            porcentaje_coloreado(
                plusvalia_total / posiciones["invertido"].sum() * 100, ""
            )
        ),
        "Dividendos (€)": html.B(formato(posiciones["dividendos"].sum(), "")),
        "Peso (%)": html.B(formato(100, "")),
    }
    fila = [html.B("Total")]
    cabeceras = ["Activo"]
    for columna in columnas_cartera:
        if columna in columnas:
            cabeceras.append(columna)
            if columna in totales.keys():
                fila.append(totales[columna])
            else:
                fila.append("")
    filas.append(fila)
    return tabla(cabeceras, filas)


def seccion_cartera(
    posiciones: pd.DataFrame,
    evolucion: pd.DataFrame,
    noticias: pd.DataFrame,
    grupos: pd.DataFrame,
    correlaciones: pd.DataFrame,
    silhouette: pd.DataFrame,
    perfiles: pd.DataFrame,
    riesgo: pd.DataFrame,
    vol_cartera: float,
    historico: pd.DataFrame,
    validacion: pd.DataFrame,
    fecha: str,
) -> html.Div:
    riesgo = riesgo.merge(grupos[["ticker", "grupo"]], on="ticker")
    lista_grupos = []
    for grupo in sorted(grupos["grupo"].unique()):
        df = grupos[grupos["grupo"] == grupo]
        tickers = df["ticker"].tolist()
        suma = 0
        pares = 0
        for i in range(len(tickers)):
            for j in range(i + 1, len(tickers)):
                suma = suma + correlaciones.loc[tickers[i], tickers[j]]
                pares = pares + 1
        texto = ""
        if pares > 0:
            texto = " · correlación media " + formato(suma / pares, "")
        df_riesgo = riesgo[riesgo["grupo"] == grupo]
        texto = (
            texto
            + " · "
            + formato(df_riesgo["peso_diario"].sum(), " %")
            + " del peso y "
            + formato(df_riesgo["riesgo"].sum(), " %")
            + " del riesgo"
        )
        lista_grupos.append(
            html.Li(children=[html.B(grupo + ": "), ", ".join(df["nombre"]) + texto])
        )

    suma_riesgos = (riesgo["peso_diario"] / 100 * riesgo["vol_prevista"]).sum()
    con_real = historico.dropna(subset=["real"])
    error = (con_real["real"] - con_real["prevista"]).abs().mean()
    error_ingenuo = (con_real["real"] - con_real["ingenua"]).abs().mean()
    tarjetas_riesgo = [
        tarjeta("Volatilidad prevista 21 sesiones", formato(vol_cartera, " %")),
        tarjeta("Sin diversificar", formato(suma_riesgos, " %")),
        tarjeta("Ratio de diversificación", formato(suma_riesgos / vol_cartera, "x")),
        tarjeta("Error medio desde 2019", formato(error, " p.p.")),
    ]

    noticias_cartera = []
    for i in range(len(posiciones)):
        df = noticias[noticias["isin"] == posiciones.loc[i, "isin"]]
        if len(df) > 0:
            noticias_cartera.append(
                html.P(children=[posiciones.loc[i, "nombre"]], className="empresa")
            )
            noticias_cartera = noticias_cartera + lista_noticias(df, 3)

    options_checklist = [
        {"value": "clase", "label": "Clase de activo"},
        {"value": "sector", "label": "Sector"},
        {"value": "region", "label": "Región"},
    ]

    principal = html.Div(
        children=[
            html.Div(children=rentabilidades_cartera(evolucion), className="metricas"),
            html.Details(
                children=[
                    html.Summary(children=["Columnas de la tabla"]),
                    dcc.Checklist(
                        options=columnas_cartera,
                        value=columnas_defecto,
                        id="checklist_columnas",
                        className="casillas",
                    ),
                ],
                className="selector-columnas",
            ),
            html.Div(
                children=[tabla_cartera(posiciones, columnas_defecto)],
                id="tabla_cartera",
            ),
            grafica(grafico_plusvalias(posiciones), "figura_plusvalias"),
            html.Div(
                children=[
                    html.H3(children=["Diversificación de la cartera"]),
                    html.P(
                        children=[
                            "Clustering jerárquico sobre 1 - correlación de las"
                            " rentabilidades semanales en euros (5 años), quitando"
                            " antes el movimiento común con el S&P 500. Número de"
                            " grupos elegido por silhouette ("
                            + formato(silhouette["silhouette"].max(), "")
                            + "). Validación desde "
                            + str(validacion["anio"].min())
                            + ": con los grupos de cada año, la correlación de los"
                            " 3 años siguientes es de "
                            + formato(validacion["correlacion_dentro"].mean(), "")
                            + " dentro de cada grupo y de "
                            + formato(validacion["correlacion_entre"].mean(), "")
                            + " entre grupos. Riesgo aportado con la volatilidad"
                            " prevista de cada activo. Excluidos los fondos sin"
                            " precio diario."
                        ],
                        className="nota",
                    ),
                    html.Ul(children=lista_grupos, className="grupos"),
                ],
                className="bloque",
            ),
            html.Div(children=tarjetas_riesgo, className="metricas"),
            grafica(grafico_riesgo(riesgo), "figura_riesgo"),
            html.P(
                children=[
                    "Volatilidad prevista de la cartera: volatilidad prevista de"
                    " cada activo y correlaciones de los 5 años anteriores, con los"
                    " pesos actuales. Error medio mes a mes desde 2019: "
                    + formato(error, " p.p.")
                    + " (sin modelo, repitiendo la del mes anterior: "
                    + formato(error_ingenuo, " p.p.")
                    + ")."
                ],
                className="nota",
            ),
            grafica(grafico_riesgo_cartera(historico), "figura_riesgo_cartera"),
            grafica(
                grafico_correlaciones(correlaciones, grupos), "figura_correlaciones"
            ),
            grafica(grafico_grupos(grupos), "figura_grupos"),
            grafica(grafico_silhouette(silhouette), "figura_silhouette"),
            html.Div(
                children=[html.H3(children=["Noticias por empresa"])]
                + noticias_cartera,
                className="bloque",
            ),
        ],
        className="seccion columna-ancha",
    )

    lateral = html.Div(
        children=[
            html.Div(
                children=[
                    html.H3(children=["Composición"]),
                    dcc.Graph(
                        figure=grafico_pesos(posiciones),
                        id="figura_pesos",
                        config={"displayModeBar": False},
                    ),
                    html.P(children=["Desglose por"], className="nota"),
                    dcc.Checklist(
                        options=options_checklist,
                        value=["clase", "sector", "region"],
                        id="checklist_composicion",
                        className="casillas",
                    ),
                    html.Button(
                        children=["Mostrar"],
                        id="boton_composicion_mostrar",
                        n_clicks=0,
                        className="boton",
                    ),
                    dcc.Graph(
                        id="pie_charts",
                        style={"display": "none"},
                        config={"displayModeBar": False},
                    ),
                ],
                className="panel bloque",
            ),
            html.Div(
                children=[
                    html.H3(children=["Estructura de capital"]),
                    html.P(
                        children=[
                            "Deuda neta / EBITDA. Valores negativos: caja neta."
                            " Fuente: Fiscal AI."
                        ],
                        className="nota",
                    ),
                    dcc.Graph(
                        figure=grafico_deuda(perfiles),
                        id="figura_deuda",
                        config={"displayModeBar": False},
                    ),
                ],
                className="panel bloque",
            ),
        ],
        className="lateral columna-estrecha",
    )

    return html.Div(
        children=[
            titular("Cartera", fecha),
            html.Div(children=[principal, lateral], className="con-lateral"),
        ],
        id="seccion_cartera",
        className="seccion",
    )


def seccion_rentabilidad(evolucion: pd.DataFrame, fecha: str) -> html.Div:
    rentabilidad_total = evolucion["rentabilidad"].iloc[-1]
    volatilidad = evolucion["rendimiento"].std() * (252**0.5) * 100
    maximo_drawdown = evolucion["drawdown"].min()
    anio_actual = evolucion["fecha"].iloc[-1][:4]
    rentabilidad_ytd = rentabilidad_desde(
        evolucion, pd.Timestamp(int(anio_actual), 1, 1)
    )

    options_dropdown_indice = []
    for nombre in indices.keys():
        options_dropdown_indice.append({"label": nombre, "value": nombre})

    return html.Div(
        children=[
            titular("Rentabilidad", fecha),
            html.Div(
                children=[
                    tarjeta_porcentaje("Rentabilidad total (TWR)", rentabilidad_total),
                    tarjeta_porcentaje(
                        "Rentabilidad YTD " + anio_actual + " (TWR)", rentabilidad_ytd
                    ),
                    tarjeta("Volatilidad anual", formato(volatilidad, " %")),
                    tarjeta("Máxima caída", formato(maximo_drawdown, " %"), "negativo"),
                ],
                className="metricas",
            ),
            html.Div(
                children=[
                    html.P(children=["Comparar con"]),
                    dcc.Dropdown(
                        options=options_dropdown_indice,
                        value=list(indices.keys())[0],
                        clearable=False,
                        id="dropdown_indice",
                        className="desplegable",
                    ),
                    html.P(children=["ETF en USD convertido a EUR. Sin dividendos."]),
                ],
                className="filtros",
            ),
            dcc.Graph(
                id="figura_comparacion",
                className="grafica",
                config={"displayModeBar": False},
            ),
            grafica(grafico_mensual(rentabilidad_mensual(evolucion)), "figura_mensual"),
            grafica(grafico_drawdown(evolucion), "figura_drawdown"),
        ],
        id="seccion_rentabilidad",
        className="seccion",
    )


def seccion_operaciones(
    operaciones: pd.DataFrame, nombres: dict, fecha: str
) -> html.Div:
    options_dropdown_activo = []
    for isin in nombres.keys():
        options_dropdown_activo.append({"label": nombres[isin], "value": isin})

    options_dropdown_tipo = []
    for tipo in ["compra", "venta", "dividendo"]:
        options_dropdown_tipo.append({"label": tipo.capitalize(), "value": tipo})

    return html.Div(
        children=[
            titular("Operaciones", fecha),
            html.Div(
                children=[
                    dcc.Dropdown(
                        options=options_dropdown_activo,
                        placeholder="Todos los activos",
                        id="dropdown_activo",
                        className="desplegable",
                    ),
                    dcc.Dropdown(
                        options=options_dropdown_tipo,
                        placeholder="Todos los tipos",
                        id="dropdown_tipo",
                        className="desplegable",
                    ),
                    dcc.DatePickerRange(
                        min_date_allowed=operaciones["fecha"].min(),
                        max_date_allowed=operaciones["fecha"].max(),
                        start_date_placeholder_text="Desde",
                        end_date_placeholder_text="Hasta",
                        display_format="DD/MM/YYYY",
                        id="fechas_operaciones",
                    ),
                ],
                className="filtros",
            ),
            html.P(id="resumen_operaciones", className="nota"),
            dcc.Graph(
                id="figura_operaciones",
                className="grafica",
                config={"displayModeBar": False},
            ),
            html.Div(id="tabla_operaciones"),
        ],
        id="seccion_operaciones",
        className="seccion",
    )


def seccion_ficha(posiciones: pd.DataFrame, fecha: str) -> html.Div:
    options_dropdown_ficha = []
    for i in range(len(posiciones)):
        options_dropdown_ficha.append(
            {"label": posiciones.loc[i, "nombre"], "value": posiciones.loc[i, "isin"]}
        )

    return html.Div(
        children=[
            titular("Ficha de activo", fecha),
            html.Div(
                children=[
                    dcc.Dropdown(
                        options=options_dropdown_ficha,
                        value=posiciones.loc[0, "isin"],
                        clearable=False,
                        id="dropdown_ficha",
                        className="desplegable",
                    ),
                    html.P(id="nombre_ficha"),
                ],
                className="filtros",
            ),
            html.Div(id="perfil_ficha", className="perfil"),
            html.Div(
                children=[
                    html.P(children=["Precio del fondo (€)"]),
                    dcc.Input(
                        id="input_precio",
                        type="number",
                        placeholder="Precio en €",
                        className="campo",
                    ),
                    html.Button(
                        children=["Guardar precio"],
                        id="boton_precio",
                        n_clicks=0,
                        className="boton",
                    ),
                    html.P(id="mensaje_precio", className="mensaje"),
                ],
                id="caja_precio",
                className="filtros",
                style={"display": "none"},
            ),
            html.Div(id="datos_ficha", className="metricas"),
            dcc.Graph(
                id="figura_historico",
                className="grafica",
                config={"displayModeBar": False},
            ),
            html.Div(
                children=[
                    html.H3(children=["Valoración"]),
                    html.P(
                        children=[
                            "Múltiplos y datos de los últimos 12 meses. Importes en"
                            " millones de la moneda de reporte. Fuente: Fiscal AI."
                        ],
                        className="nota",
                    ),
                    html.Div(id="datos_valoracion", className="metricas"),
                    html.Div(id="tabla_financieros"),
                    html.H3(children=["Últimos resultados"]),
                    html.Div(id="tabla_resultados"),
                    html.Div(
                        children=[
                            dcc.Graph(
                                id="figura_per",
                                className="grafica columna-ancha",
                                config={"displayModeBar": False},
                            ),
                            dcc.Graph(
                                id="figura_ev_ebitda",
                                className="grafica columna-ancha",
                                config={"displayModeBar": False},
                            ),
                        ],
                        className="dos-columnas",
                    ),
                ],
                id="caja_valoracion",
                className="bloque",
            ),
            html.Div(
                children=[
                    html.H3(children=["Modelo de volatilidad"]),
                    html.P(
                        children=[
                            "Regresión lineal sobre todos los activos a la vez."
                            " Variables: volatilidad del activo de 5 a 504 sesiones,"
                            " saltos, caídas, volatilidad del S&P 500 y del Euro"
                            " Stoxx, futuros del VIX y fechas de resultados."
                            " Objetivo: volatilidad de las 21 sesiones siguientes."
                            " Validación mes a mes desde 2019 entrenando solo con"
                            " datos anteriores. Precios en euros desde 2005."
                        ],
                        className="nota",
                    ),
                ],
                className="bloque",
            ),
            html.Div(id="datos_modelo", className="metricas"),
            dcc.Graph(
                id="figura_volatilidad",
                className="grafica",
                config={"displayModeBar": False},
            ),
            html.Div(
                children=[
                    html.H3(children=["Noticias"]),
                    html.Div(id="noticias_ficha"),
                ],
                className="bloque",
            ),
        ],
        id="seccion_ficha",
        className="seccion",
    )


def crear_layout() -> html.Div:
    posiciones = leer_csv("posiciones.csv")
    evolucion = leer_csv("evolucion.csv")
    noticias = leer_csv("noticias.csv")
    silhouette = leer_csv("silhouette.csv")
    correlaciones = pd.read_csv(DATA_DIR / "correlaciones.csv", index_col=0)
    grupos = leer_csv("grupos.csv")
    volatilidad = leer_csv("volatilidad.csv")
    riesgo, vol_cartera = riesgo_cartera(posiciones, volatilidad, correlaciones)
    historico = leer_csv("riesgo_cartera.csv")
    validacion = leer_csv("validacion_grupos.csv")
    perfiles = leer_csv("perfiles.csv")
    perfiles = perfiles.merge(posiciones[["isin", "nombre"]], on="isin")
    grupos = grupos.merge(posiciones[["ticker", "nombre"]], on="ticker")
    operaciones = leer_csv("operaciones_limpias.csv")
    operaciones["fecha"] = pd.to_datetime(operaciones["fecha"])
    fecha = pd.to_datetime(evolucion["fecha"].iloc[-1]).strftime("%d/%m/%Y")

    botones = []
    for i in range(len(secciones)):
        botones.append(
            html.Button(
                children=[secciones[i]],
                id="boton_" + ids_secciones[i],
                n_clicks=0,
                className="pestana",
            )
        )

    return html.Div(
        children=[
            dcc.Location(id="url", refresh=True),
            dcc.Location(id="url_restaurar", refresh=True),
            dcc.Store(id="cartera_guardada", storage_type="local"),
            dcc.Store(id="historial_chat", storage_type="session", data=[]),
            html.Div(
                children=[
                    html.Div(
                        children=[
                            html.H1(
                                children=["Hub de Cartera de Inversión"],
                                id="titulo",
                                className="marca",
                            ),
                            html.Div(children=botones, id="menu", className="menu"),
                            html.Div(
                                children=[
                                    dcc.Upload(
                                        children=[
                                            html.Button(
                                                children=["Subir cartera"],
                                                className="boton boton-barra",
                                            )
                                        ],
                                        id="subir_extracto",
                                    ),
                                    html.P(id="mensaje_subida", className="mensaje"),
                                ],
                                className="subida",
                            ),
                        ],
                        className="barra-dentro",
                    ),
                    html.Div(
                        children=[
                            html.Div(
                                children=crear_cinta(posiciones),
                                className="cinta-dentro",
                            )
                        ],
                        id="cinta",
                        className="cinta",
                    ),
                ],
                id="cabecera",
                className="barra",
            ),
            html.Div(
                children=[
                    seccion_inicio(posiciones, evolucion, noticias, fecha),
                    seccion_cartera(
                        posiciones,
                        evolucion,
                        noticias,
                        grupos,
                        correlaciones,
                        silhouette,
                        perfiles,
                        riesgo,
                        vol_cartera,
                        historico,
                        validacion,
                        fecha,
                    ),
                    seccion_rentabilidad(evolucion, fecha),
                    seccion_operaciones(operaciones, nombres_activos(), fecha),
                    seccion_ficha(posiciones, fecha),
                ],
                className="contenido",
            ),
            html.Div(
                children=[
                    html.P(
                        children=["Hub de Cartera de Inversión · Datos de Fiscal AI"]
                    ),
                    html.P(children=["Último cierre: " + fecha]),
                ],
                className="pie-pagina",
            ),
            html.Button(
                children=["Consulta cartera"],
                id="boton_consulta",
                n_clicks=0,
                className="boton-consulta",
            ),
            html.Div(
                children=[
                    html.Div(
                        children=[
                            html.H3(children=["Consulta cartera"]),
                            html.Button(
                                children=["Cerrar"],
                                id="cerrar_consulta",
                                n_clicks=0,
                                className="boton-texto",
                            ),
                        ],
                        className="consulta-cabecera",
                    ),
                    html.Div(id="mensajes_chat", className="mensajes"),
                    dcc.Loading(
                        children=[html.Div(id="estado_chat")],
                        type="dot",
                        color="#16233b",
                    ),
                    dcc.Textarea(
                        id="pregunta",
                        placeholder="Pregunta sobre tu cartera o sobre una empresa",
                        maxLength=600,
                        className="pregunta",
                    ),
                    html.Div(
                        children=[
                            html.P(
                                children=[
                                    "Responde con tu cartera y los datos de Fiscal AI."
                                    " Solo preguntas de finanzas."
                                ],
                                className="nota",
                            ),
                            html.Button(
                                children=["Enviar"],
                                id="boton_enviar",
                                n_clicks=0,
                                className="boton",
                            ),
                        ],
                        className="consulta-pie",
                    ),
                ],
                id="panel_consulta",
                className="consulta oculta",
            ),
        ]
    )


app = Dash(__name__, title="Hub de Cartera")
server = app.server
app.layout = crear_layout


@app.callback(
    Output("seccion_inicio", "className"),
    Output("seccion_cartera", "className"),
    Output("seccion_rentabilidad", "className"),
    Output("seccion_operaciones", "className"),
    Output("seccion_ficha", "className"),
    Output("boton_inicio", "className"),
    Output("boton_cartera", "className"),
    Output("boton_rentabilidad", "className"),
    Output("boton_operaciones", "className"),
    Output("boton_ficha", "className"),
    Input("boton_inicio", "n_clicks"),
    Input("boton_cartera", "n_clicks"),
    Input("boton_rentabilidad", "n_clicks"),
    Input("boton_operaciones", "n_clicks"),
    Input("boton_ficha", "n_clicks"),
)
def mostrar_seccion(n_inicio, n_cartera, n_rentabilidad, n_operaciones, n_ficha):
    pulsado = ctx.triggered_id
    if pulsado is None:
        pulsado = "boton_inicio"

    clases_secciones = []
    clases_botones = []
    for seccion in ids_secciones:
        if "boton_" + seccion == pulsado:
            clases_secciones.append("seccion")
            clases_botones.append("pestana activa")
        else:
            clases_secciones.append("seccion oculta")
            clases_botones.append("pestana")
    return tuple(clases_secciones + clases_botones)


@app.callback(
    Output("tabla_operaciones", "children"),
    Output("resumen_operaciones", "children"),
    Output("figura_operaciones", "figure"),
    Input("dropdown_activo", "value"),
    Input("dropdown_tipo", "value"),
    Input("fechas_operaciones", "start_date"),
    Input("fechas_operaciones", "end_date"),
)
def filtrar_operaciones(activo, tipo, inicio, fin):
    df = leer_csv("operaciones_limpias.csv")
    df["fecha"] = pd.to_datetime(df["fecha"])
    nombres = nombres_activos()
    if activo:
        df = df[df["isin"] == activo]
    if tipo:
        df = df[df["tipo"] == tipo]
    if inicio:
        df = df[df["fecha"] >= inicio]
    if fin:
        df = df[df["fecha"] <= fin]
    df = df.sort_values("fecha", ascending=False).reset_index(drop=True)
    nombre = []
    for isin in df["isin"]:
        nombre.append(nombres[isin])
    df["nombre"] = nombre

    filas = []
    for i in range(len(df)):
        filas.append(
            [
                df.loc[i, "fecha"].strftime("%d/%m/%Y"),
                df.loc[i, "tipo"].capitalize(),
                df.loc[i, "nombre"],
                formato(df.loc[i, "titulos"], ""),
                formato(df.loc[i, "precio"]),
                formato(df.loc[i, "comision"]),
                formato(df.loc[i, "importe"]),
            ]
        )
    cabeceras = ["Fecha", "Tipo", "Activo", "Títulos", "Precio", "Comisión", "Importe"]
    resumen = (
        str(len(df)) + " operaciones · Importe total " + formato(df["importe"].sum())
    )
    return tabla(cabeceras, filas), resumen, grafico_operaciones(df)


@app.callback(
    Output("tabla_cartera", "children"),
    Input("checklist_columnas", "value"),
)
def elegir_columnas(columnas):
    return tabla_cartera(leer_csv("posiciones.csv"), columnas)


@app.callback(
    Output("pie_charts", "figure"),
    Output("pie_charts", "style"),
    Input("boton_composicion_mostrar", "n_clicks"),
    State("checklist_composicion", "value"),
)
def checklist_callback(n_clicks, checklist_value):
    if (checklist_value is None) or (checklist_value == []):
        return (go.Figure(data=[], layout={}), {"display": "none"})
    else:
        fig = grafico_composicion(leer_csv("posiciones.csv"), checklist_value)
        return (fig, {"display": "block"})


@app.callback(
    Output("figura_comparacion", "figure"),
    Input("dropdown_indice", "value"),
)
def comparar_indice(nombre):
    precios_indices = leer_csv("indices.csv")
    indice = precios_indices[precios_indices["ticker"] == indices[nombre]]
    return grafico_comparacion(leer_csv("evolucion.csv"), indice, nombre)


@app.callback(
    Output("figura_historico", "figure"),
    Output("figura_historico", "style"),
    Output("datos_ficha", "children"),
    Output("nombre_ficha", "children"),
    Input("dropdown_ficha", "value"),
)
def actualizar_ficha(isin):
    posiciones = leer_csv("posiciones.csv")
    precios = leer_csv("precios.csv")
    precios["fecha"] = pd.to_datetime(precios["fecha"])
    operaciones = leer_csv("operaciones_limpias.csv")
    operaciones["fecha"] = pd.to_datetime(operaciones["fecha"])

    posicion = posiciones[posiciones["isin"] == isin].iloc[0]
    serie = precios[precios["ticker"] == posicion["ticker"]]
    ops = operaciones[operaciones["isin"] == isin]

    anio_actual = str(serie["fecha"].iloc[-1].year)
    if posicion["manual"]:
        tarjeta_hoy = tarjeta("Variación día", "Sin datos")
        tarjeta_volatilidad = tarjeta("Volatilidad anual", "Sin datos")
    else:
        tarjeta_hoy = tarjeta_porcentaje("Variación día", posicion["variacion_dia"])
        volatilidad_activo = serie["precio"].pct_change().std() * (252**0.5) * 100
        tarjeta_volatilidad = tarjeta(
            "Volatilidad anual", formato(volatilidad_activo, " %")
        )

    datos = [
        tarjeta("Precio cierre", formato(posicion["precio_actual"])),
        tarjeta_hoy,
        tarjeta_porcentaje("Variación 12 meses", posicion["variacion_12m"]),
        tarjeta_porcentaje("Variación YTD " + anio_actual, posicion["variacion_ytd"]),
        tarjeta("Títulos", formato(posicion["titulos"], "")),
        tarjeta("Precio medio", formato(posicion["precio_medio"])),
        tarjeta("Valor", formato(posicion["valor"])),
        tarjeta_porcentaje("Plusvalía", posicion["plusvalia_pct"]),
        tarjeta_volatilidad,
        tarjeta("Dividendos cobrados", formato(posicion["dividendos"])),
    ]
    nombre = (
        posicion["activo"]
        + " · "
        + posicion["clase"]
        + " · "
        + posicion["sector"]
        + " · "
        + posicion["region"]
        + " · ISIN "
        + isin
    )
    fig = grafico_historico(serie, ops, posicion["precio_medio"], posicion["nombre"])
    return (fig, {"display": "block"}, datos, nombre)


@app.callback(
    Output("figura_volatilidad", "figure"),
    Output("figura_volatilidad", "style"),
    Output("datos_modelo", "children"),
    Input("dropdown_ficha", "value"),
)
def actualizar_modelo(isin):
    posiciones = leer_csv("posiciones.csv")
    posicion = posiciones[posiciones["isin"] == isin].iloc[0]
    volatilidad = leer_csv("volatilidad.csv")
    volatilidad = volatilidad[volatilidad["ticker"] == posicion["ticker"]]
    metricas = leer_csv("metricas_modelos.csv")
    if posicion["manual"] or len(volatilidad) == 0:
        aviso = html.P(
            children=["Sin precio diario o con menos de 6 meses de cotización."],
            className="nota",
        )
        return (go.Figure(data=[], layout={}), {"display": "none"}, [aviso])
    else:
        resultado = metricas[metricas["ticker"] == posicion["ticker"]].iloc[0]
        todos = metricas[metricas["ticker"] == "Todos"].iloc[0]
        ultima = volatilidad.iloc[-1]
        rango = (
            formato(ultima["inferior"], "") + " - " + formato(ultima["superior"], " %")
        )

        datos = [
            tarjeta("Volatilidad 21 sesiones", formato(ultima["volatilidad"], " %")),
            tarjeta(
                "Prevista 21 sesiones",
                formato(ultima["prediccion"], " %"),
                clase_signo(ultima["volatilidad"] - ultima["prediccion"]),
            ),
            tarjeta("Rango 80 %", rango),
            tarjeta("Error medio (MAE)", formato(resultado["mae"], " p.p.")),
            tarjeta("Error sin modelo", formato(resultado["mae_ingenuo"], " p.p.")),
            tarjeta("Acierto subida o bajada", formato(resultado["acierto"], " %")),
            html.P(
                children=[
                    "Validación desde 2019 en este activo: R² de "
                    + formato(resultado["r2"], "")
                    + " y volatilidad real dentro del rango en el "
                    + formato(resultado["cobertura"], " %")
                    + " de los días. Con todos los activos: R² de "
                    + formato(todos["r2"], "")
                    + " ("
                    + formato(todos["r2_log"], "")
                    + " en logaritmos) y error medio de "
                    + formato(todos["mae"], " p.p.")
                    + " frente a "
                    + formato(todos["mae_ingenuo"], " p.p.")
                    + " sin modelo."
                ],
                className="nota",
            ),
        ]
        fig = grafico_volatilidad(volatilidad, posicion["nombre"])
        return (fig, {"display": "block"}, datos)


@app.callback(
    Output("datos_valoracion", "children"),
    Output("tabla_financieros", "children"),
    Output("tabla_resultados", "children"),
    Output("figura_per", "figure"),
    Output("figura_ev_ebitda", "figure"),
    Output("caja_valoracion", "style"),
    Input("dropdown_ficha", "value"),
)
def actualizar_valoracion(isin):
    financieros = leer_csv("financieros.csv")
    datos = financieros[financieros["isin"] == isin]
    if len(datos) == 0:
        vacia = go.Figure(data=[], layout={})
        return ([], [], [], vacia, vacia, {"display": "none"})

    datos = datos.iloc[0]
    moneda = datos["moneda"]
    posicion = leer_csv("posiciones.csv")
    posicion = posicion[posicion["isin"] == isin].iloc[0]
    ticker = posicion["ticker"]

    tarjetas = [
        tarjeta("P/E", formato_multiplo(datos["per"])),
        tarjeta("EV/EBITDA", formato_multiplo(datos["ev_ebitda"])),
        tarjeta("EV/EBIT", formato_multiplo(datos["ev_ebit"])),
        tarjeta("Capitalización", formato_millones(datos["capitalizacion"], moneda)),
        tarjeta("Valor empresa (EV)", formato_millones(datos["valor_empresa"], moneda)),
        tarjeta("Deuda neta", formato_millones(datos["deuda_neta"], moneda)),
    ]

    conceptos = [
        ["Ingresos", "ingresos"],
        ["Gastos operativos", "gastos_operativos"],
        ["EBITDA", "ebitda"],
        ["EBIT", "ebit"],
        ["Beneficio neto", "beneficio_neto"],
        ["Capex", "capex"],
        ["Flujo de caja libre", "flujo_caja_libre"],
    ]
    filas = []
    for concepto in conceptos:
        filas.append([concepto[0], formato_millones(datos[concepto[1]], moneda)])
    filas.append(["Margen EBITDA", formato(datos["margen_ebitda"] * 100, " %")])
    filas.append(["ROE", formato(datos["roe"] * 100, " %")])
    financieros_tabla = tabla(["Últimos 12 meses", "Valor"], filas)

    resultados = leer_csv("resultados.csv")
    resultados = resultados[resultados["ticker"] == ticker].head(4)
    resultados = resultados.reset_index(drop=True)
    filas = []
    for i in range(len(resultados)):
        fecha = resultados.loc[i, "fecha"]
        if pd.isna(fecha):
            fecha = "-"
        else:
            fecha = pd.to_datetime(fecha).strftime("%d/%m/%Y")
        filas.append(
            [
                resultados.loc[i, "trimestre"],
                fecha,
                formato_millones(resultados.loc[i, "ingresos"], moneda),
                formato_millones(resultados.loc[i, "ebit"], moneda),
                formato_millones(resultados.loc[i, "beneficio_neto"], moneda),
            ]
        )
    resultados_tabla = tabla(
        ["Trimestre", "Publicado", "Ingresos", "EBIT", "Beneficio neto"], filas
    )

    multiplos = leer_csv("multiplos.csv")
    multiplos["fecha"] = pd.to_datetime(multiplos["fecha"])
    multiplos = multiplos[multiplos["ticker"] == ticker]
    precios = leer_csv("precios.csv")
    precios["fecha"] = pd.to_datetime(precios["fecha"])
    serie = precios[precios["ticker"] == ticker]
    nombre = posicion["nombre"]
    figura_per = grafico_multiplo(multiplos, serie, "per", "P/E", nombre)
    figura_ev = grafico_multiplo(multiplos, serie, "ev_ebitda", "EV/EBITDA", nombre)
    return (
        tarjetas,
        financieros_tabla,
        resultados_tabla,
        figura_per,
        figura_ev,
        {"display": "flex"},
    )


@app.callback(
    Output("perfil_ficha", "children"),
    Output("noticias_ficha", "children"),
    Output("caja_precio", "style"),
    Input("dropdown_ficha", "value"),
)
def actualizar_noticias(isin):
    posiciones = leer_csv("posiciones.csv")
    perfiles = leer_csv("perfiles.csv")
    noticias = leer_csv("noticias.csv")
    perfil = perfiles[perfiles["isin"] == isin]
    if len(perfil) > 0:
        perfil = perfil.iloc[0]
        texto = (
            "CEO: "
            + str(perfil["ceo"])
            + " · Fundada en "
            + str(int(perfil["fundacion"]))
            + " · "
            + str(perfil["industria"])
            + " · Capitalización: "
            + formato(perfil["capitalizacion"] / 1000000, " M$")
            + " · Deuda neta / EBITDA: "
            + formato(perfil["deuda_neta_ebitda"], "")
            + " ("
            + perfil["nivel_deuda"]
            + ")"
        )
        datos = [
            html.P(children=[perfil["descripcion"]]),
            html.P(children=[texto], className="perfil-datos"),
        ]
        lista = lista_noticias(noticias[noticias["isin"] == isin], 5)
        if len(lista) == 0:
            lista = [
                html.P(
                    children=["Sin noticias en Fiscal AI."],
                    className="nota",
                )
            ]
        return (datos, lista, {"display": "none"})
    elif posiciones[posiciones["isin"] == isin].iloc[0]["manual"]:
        aviso = html.P(
            children=[
                "Fondo sin cobertura en Fiscal AI. Precio tomado de las operaciones"
                " y de los precios introducidos a mano."
            ],
            className="aviso",
        )
        return ([aviso], [], {"display": "flex"})
    else:
        aviso = html.P(
            children=["Perfil y noticias solo disponibles para acciones."],
            className="nota",
        )
        return ([], [aviso], {"display": "none"})


def datos_privados() -> dict:
    guardados = {"operaciones": [], "precios": []}
    for clave, fichero in [
        ["operaciones", "operaciones.csv"],
        ["precios", "precios_manuales.csv"],
    ]:
        if (DATA_DIR / "privado" / fichero).exists():
            df = pd.read_csv(DATA_DIR / "privado" / fichero).fillna("")
            guardados[clave] = df.to_dict("records")
    return guardados


@app.callback(
    Output("url", "href"),
    Output("mensaje_subida", "children"),
    Output("mensaje_precio", "children"),
    Output("cartera_guardada", "data"),
    Input("subir_extracto", "contents"),
    Input("boton_precio", "n_clicks"),
    State("subir_extracto", "filename"),
    State("dropdown_ficha", "value"),
    State("input_precio", "value"),
    prevent_initial_call=True,
)
def actualizar_cartera(contenido, n_precio, nombre_fichero, isin, precio):
    recarga = "/?actualizado=" + str(pd.Timestamp.now().value)

    if ctx.triggered_id == "subir_extracto":
        privado = DATA_DIR / "privado"
        privado.mkdir(exist_ok=True)
        temporal = privado / ("subida" + Path(nombre_fichero).suffix)
        temporal.write_bytes(base64.b64decode(contenido.split(",")[1]))
        try:
            operaciones = leer_tabla(temporal)
            validos, errores = validar_operaciones(operaciones)
        except Exception:
            return (
                no_update,
                "No se ha podido leer el fichero. Tiene que ser un Excel o CSV con"
                " las columnas Fecha, Tipo, ISIN, Activo, Titulos, Precio y Comision.",
                "",
                no_update,
            )
        temporal.unlink()
        if len(validos) == 0:
            return (
                no_update,
                "El fichero no tiene ninguna operación válida.",
                "",
                no_update,
            )
        try:
            acumular_operaciones(operaciones)
        except Exception:
            print("No se han podido subir las operaciones a GitHub")
        calcular_datos(fichero_operaciones())
        return (recarga, "", "", datos_privados())
    else:
        if (precio is None) or (precio <= 0):
            return (no_update, "", "Escribe un precio mayor que cero.", no_update)
        try:
            guardar_precio_manual(isin, precio)
        except Exception:
            print("No se ha podido subir el precio a GitHub")
        calcular_datos(fichero_operaciones())
        return (recarga, "", "", datos_privados())


@app.callback(
    Output("url_restaurar", "href"),
    Input("cartera_guardada", "data"),
)
def restaurar_cartera(guardada):
    if guardada is None or len(guardada["operaciones"]) == 0:
        return no_update
    if len(datos_privados()["operaciones"]) == len(guardada["operaciones"]):
        return no_update
    privado = DATA_DIR / "privado"
    privado.mkdir(exist_ok=True)
    pd.DataFrame(guardada["operaciones"]).to_csv(
        privado / "operaciones.csv", index=False
    )
    if len(guardada["precios"]) > 0:
        pd.DataFrame(guardada["precios"]).to_csv(
            privado / "precios_manuales.csv", index=False
        )
    calcular_datos(fichero_operaciones())
    return "/?restaurado=" + str(pd.Timestamp.now().value)


@app.callback(
    Output("panel_consulta", "className"),
    Input("boton_consulta", "n_clicks"),
    Input("cerrar_consulta", "n_clicks"),
    prevent_initial_call=True,
)
def abrir_consulta(n_abrir, n_cerrar):
    if ctx.triggered_id == "boton_consulta":
        return "consulta"
    return "consulta oculta"


@app.callback(
    Output("mensajes_chat", "children"),
    Input("historial_chat", "data"),
)
def mostrar_chat(historial):
    if historial is None or len(historial) == 0:
        return [
            html.P(
                children=[
                    "Por ejemplo: ¿qué peso tiene la tecnología en mi cartera?,"
                    " ¿cuál es el P/E de ASML? o ¿qué noticias hay de Santander?"
                ],
                className="nota",
            )
        ]
    burbujas = []
    for mensaje in historial:
        if mensaje["role"] == "user":
            burbujas.append(
                html.P(children=[mensaje["content"]], className="burbuja usuario")
            )
        else:
            burbujas.append(
                dcc.Markdown(children=mensaje["content"], className="burbuja asistente")
            )
    return burbujas


@app.callback(
    Output("historial_chat", "data"),
    Output("pregunta", "value"),
    Output("estado_chat", "children"),
    Input("boton_enviar", "n_clicks"),
    State("pregunta", "value"),
    State("historial_chat", "data"),
    prevent_initial_call=True,
)
def enviar_pregunta(n_enviar, pregunta, historial):
    if pregunta is None or pregunta.strip() == "":
        return (no_update, no_update, "")
    if historial is None:
        historial = []
    historial = historial + [{"role": "user", "content": pregunta.strip()}]
    try:
        respuesta = responder(historial)
    except Exception as error:
        print("Error en la consulta:", error)
        respuesta = (
            "No se ha podido hacer la consulta. Comprueba que la variable"
            " ANTHROPIC_API_KEY está configurada."
        )
    historial = historial + [{"role": "assistant", "content": respuesta}]
    return (historial, "", "")


if __name__ == "__main__":
    app.run(debug=True)
