import base64
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from dash import Dash, Input, Output, State, ctx, dcc, html, no_update

from src.etl import DATA_DIR, actualizar_datos, indices, leer_activos
from src.etl import acumular_operaciones, borrar_datos_privados, calcular_datos
from src.etl import fichero_operaciones, guardar_precio_manual, leer_tabla
from src.etl import recuperar_datos_privados, rentabilidad_desde
from src.etl import rentabilidad_mensual
from src.etl import validar_operaciones
from src.graphics import grafico_comparacion, grafico_composicion
from src.graphics import grafico_drawdown, grafico_evolucion, grafico_mensual
from src.graphics import grafico_historico, grafico_pesos, grafico_plusvalias
from src.graphics import grafico_correlaciones, grafico_grupos
from src.graphics import grafico_deuda, grafico_silhouette, grafico_volatilidad
from src.graphics import grafico_operaciones
from src.model import agrupar_activos, entrenar_modelos, predecir_volatilidad

try:
    recuperar_datos_privados()
except Exception as error:
    print("No se han podido recuperar los datos guardados:", error)
actualizar_datos(fichero_operaciones())
entrenar_modelos()
agrupar_activos()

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


def color_signo(numero: float) -> str:
    if numero >= 0:
        return "mediumseagreen"
    return "firebrick"


def tarjeta(titulo: str, valor: str, color: str = "black") -> html.Div:
    return html.Div(
        children=[
            html.P(
                children=[titulo],
                style={"margin": "0px", "color": "gray", "font-size": "14px"},
            ),
            html.H3(
                children=[valor],
                style={"margin": "5px 0px 0px 0px", "color": color},
            ),
        ],
        style={
            "display": "inline-block",
            "width": "140px",
            "padding": "12px",
            "margin": "6px",
            "backgroundColor": "white",
            "border-radius": "8px",
            "box-shadow": "0px 1px 4px lightgray",
        },
    )


def tarjeta_porcentaje(titulo: str, valor: float) -> html.Div:
    return tarjeta(titulo, formato(valor, " %"), color_signo(valor))


def porcentaje_coloreado(valor: float) -> html.Span:
    return html.Span(formato(valor, " %"), style={"color": color_signo(valor)})


def rentabilidades_cartera(evolucion: pd.DataFrame) -> list:
    ultima = pd.to_datetime(evolucion["fecha"].iloc[-1])
    return [
        tarjeta_porcentaje("Hoy", evolucion["rendimiento"].iloc[-1] * 100),
        tarjeta_porcentaje(
            "Últimos 12 meses",
            rentabilidad_desde(evolucion, ultima - pd.Timedelta(days=365)),
        ),
        tarjeta_porcentaje(
            "En " + str(ultima.year),
            rentabilidad_desde(evolucion, pd.Timestamp(ultima.year, 1, 1)),
        ),
    ]


estilo_celda = {
    "padding": "8px 12px",
    "border-bottom": "1px solid gainsboro",
    "text-align": "right",
    "white-space": "nowrap",
}
estilo_cabecera = {
    "padding": "8px 12px",
    "backgroundColor": "midnightblue",
    "color": "white",
    "text-align": "right",
    "white-space": "nowrap",
}
estilo_boton = {
    "height": "40px",
    "padding": "0px 20px",
    "margin-right": "10px",
    "border": "1px solid steelblue",
    "border-radius": "20px",
    "font-size": "15px",
    "cursor": "pointer",
}


def noticia(fila: pd.Series) -> html.Div:
    tipo = fila["tipo"]
    if tipo in tipos_noticia.keys():
        tipo = tipos_noticia[tipo]
    return html.Div(
        children=[
            html.P(
                children=[fila["fecha"] + " | " + fila["nombre"] + " | " + tipo],
                style={"margin": "0px", "color": "gray", "font-size": "13px"},
            ),
            html.A(
                children=[fila["titulo"]],
                href=fila["url"],
                target="_blank",
                style={
                    "color": "midnightblue",
                    "font-weight": "bold",
                    "text-decoration": "none",
                },
            ),
            html.P(
                children=[fila["resumen"]],
                style={"margin": "5px 0px 0px 0px", "font-size": "14px"},
            ),
        ],
        style={
            "backgroundColor": "white",
            "padding": "12px",
            "margin": "10px",
            "border-radius": "8px",
            "box-shadow": "0px 1px 4px lightgray",
        },
    )


def lista_noticias(df: pd.DataFrame, n: int) -> list:
    lista = []
    for i in range(min(n, len(df))):
        lista.append(noticia(df.iloc[i]))
    return lista


def tabla(cabeceras: list, filas: list) -> html.Div:
    primera_cabecera = estilo_cabecera.copy()
    primera_cabecera["text-align"] = "left"
    primera_celda = estilo_celda.copy()
    primera_celda["text-align"] = "left"

    cabecera = []
    for j in range(len(cabeceras)):
        if j == 0:
            cabecera.append(html.Th(children=[cabeceras[j]], style=primera_cabecera))
        else:
            cabecera.append(html.Th(children=[cabeceras[j]], style=estilo_cabecera))
    cuerpo = []
    for fila in filas:
        celdas = []
        for j in range(len(fila)):
            if j == 0:
                celdas.append(html.Td(children=[fila[j]], style=primera_celda))
            else:
                celdas.append(html.Td(children=[fila[j]], style=estilo_celda))
        cuerpo.append(html.Tr(children=celdas))
    return html.Div(
        children=[
            html.Table(
                children=[html.Thead(html.Tr(cabecera)), html.Tbody(cuerpo)],
                style={
                    "border-collapse": "collapse",
                    "width": "100%",
                    "backgroundColor": "white",
                    "font-size": "14px",
                },
            )
        ],
        style={"overflow-x": "auto", "margin": "10px"},
    )


def nombre_posicion(posicion: pd.Series) -> html.Span:
    if posicion["manual"]:
        return html.Span(
            children=[
                html.B(posicion["nombre"]),
                html.Span(
                    children=[" (precio manual)"],
                    style={"color": "gray", "font-size": "12px"},
                ),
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
                        style={"color": color_signo(variacion)},
                    ),
                ],
                style={"margin-right": "40px", "white-space": "nowrap"},
            )
        )
    return cinta


def seccion_inicio(
    posiciones: pd.DataFrame, evolucion: pd.DataFrame, noticias: pd.DataFrame
) -> html.Div:
    valor_total = posiciones["valor"].sum()
    invertido_total = posiciones["invertido"].sum()
    plusvalia_total = valor_total - invertido_total
    dividendos_total = posiciones["dividendos"].sum()
    return html.Div(
        children=[
            html.Div(
                children=[
                    dcc.Upload(
                        children=[
                            html.B("Actualizar mi cartera: "),
                            "arrastra aquí el Excel de operaciones o haz clic para"
                            " elegirlo (columnas Fecha, Tipo, ISIN, Activo, Titulos,"
                            " Precio y Comision). Las operaciones nuevas se suman a"
                            " las que ya tenías.",
                        ],
                        id="subir_extracto",
                        style={
                            "padding": "15px",
                            "border": "2px dashed steelblue",
                            "border-radius": "8px",
                            "backgroundColor": "white",
                            "cursor": "pointer",
                        },
                    ),
                    html.Button(
                        children=["Borrar mis operaciones y volver al ejemplo"],
                        id="boton_ejemplo",
                        n_clicks=0,
                        style={
                            "backgroundColor": "white",
                            "color": "steelblue",
                            "border": "1px solid steelblue",
                            "border-radius": "5px",
                            "height": "35px",
                            "margin-top": "10px",
                            "cursor": "pointer",
                        },
                    ),
                    html.P(
                        id="mensaje_subida",
                        style={"color": "firebrick", "margin": "5px 0px"},
                    ),
                ],
                style={"margin": "10px"},
            ),
            html.Div(
                children=[
                    tarjeta("Valor de la cartera", formato(valor_total)),
                    tarjeta("Capital invertido", formato(invertido_total)),
                    tarjeta(
                        "Plusvalía latente",
                        formato(plusvalia_total),
                        color_signo(plusvalia_total),
                    ),
                    tarjeta(
                        "Rentabilidad",
                        formato(plusvalia_total / invertido_total * 100, " %"),
                        color_signo(plusvalia_total),
                    ),
                    tarjeta("Dividendos cobrados", formato(dividendos_total)),
                ],
                id="fila_tarjetas",
            ),
            dcc.Graph(
                figure=grafico_evolucion(evolucion),
                id="figura_evolucion",
                style={"margin": "10px"},
            ),
            html.H3(
                children=["Últimas noticias de mi cartera"],
                style={"margin": "20px 10px 10px 10px"},
            ),
            html.Div(children=lista_noticias(noticias, 4), id="noticias_inicio"),
        ],
        id="seccion_inicio",
    )


def seccion_cartera(
    posiciones: pd.DataFrame,
    evolucion: pd.DataFrame,
    noticias: pd.DataFrame,
    grupos: pd.DataFrame,
    correlaciones: pd.DataFrame,
    silhouette: pd.DataFrame,
    perfiles: pd.DataFrame,
) -> html.Div:
    filas_cartera = []
    for i in range(len(posiciones)):
        plusvalia = posiciones.loc[i, "plusvalia"]
        if posiciones.loc[i, "manual"]:
            hoy = "-"
        else:
            hoy = porcentaje_coloreado(posiciones.loc[i, "variacion_dia"])
        filas_cartera.append(
            [
                nombre_posicion(posiciones.loc[i]),
                hoy,
                porcentaje_coloreado(posiciones.loc[i, "variacion_12m"]),
                porcentaje_coloreado(posiciones.loc[i, "variacion_ytd"]),
                formato(posiciones.loc[i, "titulos"], ""),
                formato(posiciones.loc[i, "precio_medio"]),
                formato(posiciones.loc[i, "precio_actual"]),
                formato(posiciones.loc[i, "valor"]),
                html.Span(formato(plusvalia), style={"color": color_signo(plusvalia)}),
                html.Span(
                    formato(posiciones.loc[i, "plusvalia_pct"], " %"),
                    style={"color": color_signo(plusvalia)},
                ),
                formato(posiciones.loc[i, "peso"], " %"),
            ]
        )
    cabeceras_cartera = [
        "Activo",
        "Hoy",
        "12 meses",
        "Este año",
        "Títulos",
        "Precio medio",
        "Precio actual",
        "Valor",
        "Plusvalía",
        "Plusvalía %",
        "Peso",
    ]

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
        if pares > 0:
            texto = " (correlación media " + formato(suma / pares, "") + ")"
        else:
            texto = ""
        lista_grupos.append(
            html.Li(children=[html.B(grupo + ": "), ", ".join(df["nombre"]) + texto])
        )

    noticias_cartera = []
    for i in range(len(posiciones)):
        df = noticias[noticias["isin"] == posiciones.loc[i, "isin"]]
        if len(df) > 0:
            noticias_cartera.append(
                html.H4(
                    children=[posiciones.loc[i, "nombre"]],
                    style={"margin": "15px 10px 0px 10px"},
                )
            )
            noticias_cartera = noticias_cartera + lista_noticias(df, 3)

    options_checklist = [
        {"value": "clase", "label": "Clase de activo"},
        {"value": "sector", "label": "Sector"},
        {"value": "region", "label": "Región"},
    ]

    principal = html.Div(
        children=[
            html.H2(
                children=["Posiciones de la cartera"],
                style={"margin": "10px"},
            ),
            html.Div(children=rentabilidades_cartera(evolucion)),
            tabla(cabeceras_cartera, filas_cartera),
            dcc.Graph(
                figure=grafico_plusvalias(posiciones),
                id="figura_plusvalias",
                style={"margin": "10px"},
            ),
            html.H3(
                children=["¿Está diversificada de verdad?"],
                style={"margin": "20px 10px 10px 10px"},
            ),
            html.P(
                children=[
                    "Agrupo las posiciones según lo que se mueven juntas: clustering"
                    " jerárquico sobre la correlación de sus rentabilidades semanales"
                    " de los últimos 5 años. Los activos de un mismo grupo suben y"
                    " bajan a la vez, así que entre ellos diversifican poco. El número"
                    " de grupos lo elijo con el silhouette (= "
                    + formato(silhouette["silhouette"].max(), "")
                    + "). Los fondos con precio manual no entran porque no tienen"
                    " precio diario."
                ],
                style={"margin": "10px", "color": "gray"},
            ),
            html.Ul(children=lista_grupos, style={"margin": "10px"}),
            dcc.Graph(
                figure=grafico_correlaciones(correlaciones, grupos),
                id="figura_correlaciones",
                style={"margin": "10px"},
            ),
            dcc.Graph(
                figure=grafico_grupos(grupos),
                id="figura_grupos",
                style={"margin": "10px"},
            ),
            dcc.Graph(
                figure=grafico_silhouette(silhouette),
                id="figura_silhouette",
                style={"margin": "10px"},
            ),
            html.H3(
                children=["Noticias de mis empresas"],
                style={"margin": "20px 10px 10px 10px"},
            ),
            html.Div(children=noticias_cartera, id="noticias_cartera"),
        ],
        style={"flex": "3 1 500px", "min-width": "0px"},
    )

    lateral = html.Div(
        children=[
            html.H3(
                children=["Composición"],
                style={"margin": "10px"},
            ),
            dcc.Graph(
                figure=grafico_pesos(posiciones),
                id="figura_pesos",
            ),
            html.P(
                children=["¿Cómo está repartida mi cartera?"],
                style={"margin": "10px", "font-weight": "bold"},
            ),
            html.Div(
                children=[
                    dcc.Checklist(
                        options=options_checklist,
                        value=["clase", "sector", "region"],
                        labelStyle={
                            "display": "inline-block",
                            "font-size": "15px",
                            "margin-right": "12px",
                        },
                        id="checklist_composicion",
                    ),
                    html.Button(
                        children=["Mostrar"],
                        id="boton_composicion_mostrar",
                        n_clicks=0,
                        style={
                            "backgroundColor": "steelblue",
                            "color": "white",
                            "height": "35px",
                            "width": "100px",
                            "margin": "10px 0px",
                            "border": "none",
                            "border-radius": "5px",
                            "cursor": "pointer",
                        },
                    ),
                ],
                style={"margin": "10px"},
            ),
            dcc.Graph(
                id="pie_charts",
                style={"display": "none"},
            ),
            html.H3(
                children=["Estructura de capital"],
                style={"margin": "20px 10px 10px 10px"},
            ),
            html.P(
                children=[
                    "Años de beneficio operativo (EBITDA) que necesita cada empresa"
                    " para pagar su deuda neta. Si es negativo, tiene más caja que"
                    " deuda. Datos de Fiscal AI."
                ],
                style={"margin": "10px", "color": "gray", "font-size": "14px"},
            ),
            dcc.Graph(
                figure=grafico_deuda(perfiles),
                id="figura_deuda",
            ),
        ],
        style={
            "flex": "1 1 300px",
            "min-width": "0px",
            "backgroundColor": "white",
            "border-radius": "8px",
            "box-shadow": "0px 1px 4px lightgray",
            "margin": "10px",
            "align-self": "flex-start",
        },
    )

    return html.Div(
        children=[principal, lateral],
        id="seccion_cartera",
    )


def seccion_rentabilidad(evolucion: pd.DataFrame) -> html.Div:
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
            html.H2(
                children=["Rentabilidad de la cartera"],
                style={"margin": "10px"},
            ),
            html.Div(
                children=[
                    tarjeta(
                        "Rentabilidad total",
                        formato(rentabilidad_total, " %"),
                        color_signo(rentabilidad_total),
                    ),
                    tarjeta(
                        "Rentabilidad " + anio_actual,
                        formato(rentabilidad_ytd, " %"),
                        color_signo(rentabilidad_ytd),
                    ),
                    tarjeta("Volatilidad anual", formato(volatilidad, " %")),
                    tarjeta(
                        "Máxima caída",
                        formato(maximo_drawdown, " %"),
                        "firebrick",
                    ),
                ],
            ),
            html.Div(
                children=[
                    html.P(
                        children=["Comparar con:"],
                        style={"display": "inline-block", "margin-right": "10px"},
                    ),
                    dcc.Dropdown(
                        options=options_dropdown_indice,
                        value=list(indices.keys())[0],
                        clearable=False,
                        id="dropdown_indice",
                        style={
                            "display": "inline-block",
                            "width": "220px",
                            "vertical-align": "middle",
                        },
                    ),
                ],
                style={"margin": "10px"},
            ),
            html.P(
                children=[
                    "Los índices se siguen con ETFs americanos de Fiscal AI pasados"
                    " a euros. No incluyen los dividendos que reparten."
                ],
                style={"margin": "10px", "color": "gray"},
            ),
            dcc.Graph(id="figura_comparacion", style={"margin": "10px"}),
            dcc.Graph(
                figure=grafico_mensual(rentabilidad_mensual(evolucion)),
                id="figura_mensual",
                style={"margin": "10px"},
            ),
            dcc.Graph(
                figure=grafico_drawdown(evolucion),
                id="figura_drawdown",
                style={"margin": "10px"},
            ),
        ],
        id="seccion_rentabilidad",
    )


def seccion_operaciones(operaciones: pd.DataFrame, nombres: dict) -> html.Div:
    options_dropdown_activo = []
    for isin in nombres.keys():
        options_dropdown_activo.append({"label": nombres[isin], "value": isin})

    options_dropdown_tipo = []
    for tipo in ["compra", "venta", "dividendo"]:
        options_dropdown_tipo.append({"label": tipo.capitalize(), "value": tipo})

    return html.Div(
        children=[
            html.H2(
                children=["Registro de operaciones"],
                style={"margin": "10px"},
            ),
            html.Div(
                children=[
                    dcc.Dropdown(
                        options=options_dropdown_activo,
                        placeholder="Todos los activos",
                        id="dropdown_activo",
                        style={
                            "display": "inline-block",
                            "width": "250px",
                            "margin": "5px 10px 5px 0px",
                            "vertical-align": "middle",
                        },
                    ),
                    dcc.Dropdown(
                        options=options_dropdown_tipo,
                        placeholder="Todos los tipos",
                        id="dropdown_tipo",
                        style={
                            "display": "inline-block",
                            "width": "200px",
                            "margin": "5px 10px 5px 0px",
                            "vertical-align": "middle",
                        },
                    ),
                    dcc.DatePickerRange(
                        min_date_allowed=operaciones["fecha"].min(),
                        max_date_allowed=operaciones["fecha"].max(),
                        start_date_placeholder_text="Desde",
                        end_date_placeholder_text="Hasta",
                        display_format="DD/MM/YYYY",
                        id="fechas_operaciones",
                        style={
                            "display": "inline-block",
                            "width": "320px",
                            "vertical-align": "middle",
                        },
                    ),
                ],
                style={"margin": "10px"},
            ),
            html.P(id="resumen_operaciones", style={"margin": "10px"}),
            dcc.Graph(id="figura_operaciones", style={"margin": "10px"}),
            html.Div(id="tabla_operaciones"),
        ],
        id="seccion_operaciones",
    )


def seccion_ficha(posiciones: pd.DataFrame) -> html.Div:
    options_dropdown_ficha = []
    for i in range(len(posiciones)):
        options_dropdown_ficha.append(
            {"label": posiciones.loc[i, "nombre"], "value": posiciones.loc[i, "isin"]}
        )

    return html.Div(
        children=[
            html.H2(
                children=["Ficha de activo"],
                style={"margin": "10px"},
            ),
            dcc.Dropdown(
                options=options_dropdown_ficha,
                value=posiciones.loc[0, "isin"],
                clearable=False,
                id="dropdown_ficha",
                style={"width": "250px", "margin": "10px"},
            ),
            html.P(id="nombre_ficha", style={"margin": "10px", "color": "gray"}),
            html.Div(id="perfil_ficha", style={"margin": "10px"}),
            html.Div(
                children=[
                    html.P(
                        children=["Precio de hoy del fondo:"],
                        style={"display": "inline-block", "margin-right": "10px"},
                    ),
                    dcc.Input(
                        id="input_precio",
                        type="number",
                        placeholder="Precio en €",
                        style={"height": "30px", "width": "120px"},
                    ),
                    html.Button(
                        children=["Guardar precio"],
                        id="boton_precio",
                        n_clicks=0,
                        style={
                            "backgroundColor": "steelblue",
                            "color": "white",
                            "height": "35px",
                            "margin-left": "10px",
                            "border": "none",
                            "border-radius": "5px",
                            "cursor": "pointer",
                        },
                    ),
                    html.P(id="mensaje_precio", style={"color": "firebrick"}),
                ],
                id="caja_precio",
                style={"display": "none"},
            ),
            html.Div(id="datos_ficha"),
            dcc.Graph(id="figura_historico", style={"margin": "10px"}),
            html.H3(
                children=["Modelo de volatilidad"],
                style={"margin": "20px 10px 10px 10px"},
            ),
            html.P(
                children=[
                    "ElasticNet entrenado con la volatilidad de los últimos 5, 21 y"
                    " 63 días para predecir la volatilidad del mes siguiente."
                    " Es una estimación de riesgo, no una recomendación."
                ],
                style={"margin": "10px", "color": "gray"},
            ),
            html.Div(id="datos_modelo"),
            dcc.Graph(id="figura_volatilidad", style={"margin": "10px"}),
            html.H3(
                children=["Noticias"],
                style={"margin": "20px 10px 10px 10px"},
            ),
            html.Div(id="noticias_ficha"),
        ],
        id="seccion_ficha",
    )


def crear_layout() -> html.Div:
    posiciones = leer_csv("posiciones.csv")
    evolucion = leer_csv("evolucion.csv")
    noticias = leer_csv("noticias.csv")
    silhouette = leer_csv("silhouette.csv")
    correlaciones = pd.read_csv(DATA_DIR / "correlaciones.csv", index_col=0)
    grupos = leer_csv("grupos.csv")
    perfiles = leer_csv("perfiles.csv")
    perfiles = perfiles.merge(posiciones[["isin", "nombre"]], on="isin")
    grupos = grupos.merge(posiciones[["ticker", "nombre"]], on="ticker")
    operaciones = leer_csv("operaciones_limpias.csv")
    operaciones["fecha"] = pd.to_datetime(operaciones["fecha"])

    botones = []
    for i in range(len(secciones)):
        botones.append(
            html.Button(
                children=[secciones[i]],
                id="boton_" + ids_secciones[i],
                n_clicks=0,
                style=estilo_boton,
            )
        )

    return html.Div(
        children=[
            dcc.Location(id="url", refresh=True),
            html.Div(
                children=[
                    html.H1(
                        children=["Hub de Cartera de Inversión"],
                        id="titulo",
                        style={"margin": "0px", "font-size": "28px"},
                    ),
                    html.P(
                        children=["Seguimiento de mi cartera de MyInvestor"],
                        style={
                            "margin": "5px 0px 0px 0px",
                            "color": "lightsteelblue",
                        },
                    ),
                ],
                id="cabecera",
                style={
                    "backgroundColor": "midnightblue",
                    "color": "white",
                    "padding": "20px",
                },
            ),
            html.Div(
                children=crear_cinta(posiciones),
                id="cinta",
                style={
                    "backgroundColor": "white",
                    "padding": "10px 20px",
                    "overflow-x": "auto",
                    "white-space": "nowrap",
                    "border-bottom": "1px solid lightgray",
                },
            ),
            html.Div(
                children=botones,
                id="menu",
                style={
                    "padding": "10px 20px",
                    "overflow-x": "auto",
                    "white-space": "nowrap",
                },
            ),
            seccion_inicio(posiciones, evolucion, noticias),
            seccion_cartera(
                posiciones,
                evolucion,
                noticias,
                grupos,
                correlaciones,
                silhouette,
                perfiles,
            ),
            seccion_rentabilidad(evolucion),
            seccion_operaciones(operaciones, nombres_activos()),
            seccion_ficha(posiciones),
        ],
        style={
            "font-family": "Arial",
            "backgroundColor": "whitesmoke",
            "min-height": "100vh",
        },
    )


app = Dash(__name__, title="Hub de Cartera")
server = app.server
app.layout = crear_layout


@app.callback(
    Output("seccion_inicio", "style"),
    Output("seccion_cartera", "style"),
    Output("seccion_rentabilidad", "style"),
    Output("seccion_operaciones", "style"),
    Output("seccion_ficha", "style"),
    Output("boton_inicio", "style"),
    Output("boton_cartera", "style"),
    Output("boton_rentabilidad", "style"),
    Output("boton_operaciones", "style"),
    Output("boton_ficha", "style"),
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

    estilos_secciones = []
    estilos_botones = []
    for seccion in ids_secciones:
        estilo = estilo_boton.copy()
        if "boton_" + seccion == pulsado and seccion == "cartera":
            estilos_secciones.append(
                {"display": "flex", "flex-wrap": "wrap", "padding": "0px 10px"}
            )
            estilo["backgroundColor"] = "steelblue"
            estilo["color"] = "white"
        elif "boton_" + seccion == pulsado:
            estilos_secciones.append({"display": "block", "padding": "0px 10px"})
            estilo["backgroundColor"] = "steelblue"
            estilo["color"] = "white"
        else:
            estilos_secciones.append({"display": "none"})
            estilo["backgroundColor"] = "white"
            estilo["color"] = "steelblue"
        estilos_botones.append(estilo)
    return tuple(estilos_secciones + estilos_botones)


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
        str(len(df)) + " operaciones | Importe total: " + formato(df["importe"].sum())
    )
    return tabla(cabeceras, filas), resumen, grafico_operaciones(df)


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
        tarjeta_hoy = tarjeta("Hoy", "Sin datos")
        tarjeta_volatilidad = tarjeta("Volatilidad anual", "Sin datos")
    else:
        tarjeta_hoy = tarjeta_porcentaje("Hoy", posicion["variacion_dia"])
        volatilidad_activo = serie["precio"].pct_change().std() * (252**0.5) * 100
        tarjeta_volatilidad = tarjeta(
            "Volatilidad anual", formato(volatilidad_activo, " %")
        )

    datos = [
        tarjeta("Precio actual", formato(posicion["precio_actual"])),
        tarjeta_hoy,
        tarjeta_porcentaje("Últimos 12 meses", posicion["variacion_12m"]),
        tarjeta_porcentaje("En " + anio_actual, posicion["variacion_ytd"]),
        tarjeta("Títulos", formato(posicion["titulos"], "")),
        tarjeta("Precio medio", formato(posicion["precio_medio"])),
        tarjeta("Valor", formato(posicion["valor"])),
        tarjeta(
            "Plusvalía",
            formato(posicion["plusvalia_pct"], " %"),
            color_signo(posicion["plusvalia_pct"]),
        ),
        tarjeta_volatilidad,
        tarjeta("Dividendos cobrados", formato(posicion["dividendos"])),
    ]
    nombre = (
        posicion["activo"]
        + " | "
        + posicion["clase"]
        + " | "
        + posicion["sector"]
        + " | "
        + posicion["region"]
        + " | ISIN "
        + isin
    )
    fig = grafico_historico(serie, ops, posicion["precio_medio"], posicion["nombre"])
    return (fig, {"display": "block", "margin": "10px"}, datos, nombre)


@app.callback(
    Output("figura_volatilidad", "figure"),
    Output("figura_volatilidad", "style"),
    Output("datos_modelo", "children"),
    Input("dropdown_ficha", "value"),
)
def actualizar_modelo(isin):
    posiciones = leer_csv("posiciones.csv")
    posicion = posiciones[posiciones["isin"] == isin].iloc[0]
    if posicion["manual"]:
        aviso = html.P(
            children=[
                "Este fondo no tiene precio diario, así que no tiene modelo de"
                " volatilidad."
            ],
            style={"margin": "10px", "color": "gray"},
        )
        return (go.Figure(data=[], layout={}), {"display": "none"}, [aviso])
    else:
        ticker = posicion["ticker"]
        precios = leer_csv("precios.csv")
        serie = precios[precios["ticker"] == ticker]
        metricas = leer_csv("metricas_modelos.csv")
        resultado = metricas[metricas["ticker"] == ticker].iloc[0]

        prediccion = predecir_volatilidad(serie, ticker)
        prevista = prediccion["prediccion"].iloc[-1]
        actual = prediccion["vol_21"].iloc[-1]
        test = prediccion[prediccion["fecha"] >= resultado["inicio_test"]]

        datos = [
            tarjeta("Volatilidad último mes", formato(actual, " %")),
            tarjeta(
                "Prevista próximo mes",
                formato(prevista, " %"),
                color_signo(actual - prevista),
            ),
            tarjeta("Error medio (MAE)", formato(resultado["mae"], " p.p.")),
            tarjeta("Error sin modelo", formato(resultado["mae_ingenuo"], " p.p.")),
            tarjeta("R² en test", formato(resultado["r2"], "")),
        ]
        fig = grafico_volatilidad(test, posicion["nombre"])
        return (fig, {"display": "block", "margin": "10px"}, datos)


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
            + " | Fundada en "
            + str(int(perfil["fundacion"]))
            + " | "
            + str(perfil["industria"])
            + " | Capitalización: "
            + formato(perfil["capitalizacion"] / 1000000, " M$")
            + " | Deuda neta / EBITDA: "
            + formato(perfil["deuda_neta_ebitda"], "")
            + " ("
            + perfil["nivel_deuda"]
            + ")"
        )
        datos = [
            html.P(children=[perfil["descripcion"]], style={"margin": "0px"}),
            html.P(children=[texto], style={"color": "gray", "font-size": "14px"}),
        ]
        lista = lista_noticias(noticias[noticias["isin"] == isin], 5)
        if len(lista) == 0:
            lista = [
                html.P(
                    children=["Fiscal AI no tiene noticias recientes de esta empresa."],
                    style={"margin": "10px", "color": "gray"},
                )
            ]
        return (datos, lista, {"display": "none"})
    elif posiciones[posiciones["isin"] == isin].iloc[0]["manual"]:
        aviso = html.P(
            children=[
                "No podemos sacar información de este fondo con Fiscal AI. Su precio"
                " sale de tus operaciones y de los precios metidos a mano."
            ],
            style={
                "margin": "0px",
                "padding": "12px",
                "backgroundColor": "lightyellow",
                "border": "1px solid gold",
                "border-radius": "8px",
            },
        )
        return ([aviso], [], {"display": "block", "margin": "10px"})
    else:
        aviso = html.P(
            children=["Fiscal AI solo tiene perfil y noticias de empresas."],
            style={"margin": "10px", "color": "gray"},
        )
        return ([], [aviso], {"display": "none"})


@app.callback(
    Output("url", "href"),
    Output("mensaje_subida", "children"),
    Output("mensaje_precio", "children"),
    Input("subir_extracto", "contents"),
    Input("boton_ejemplo", "n_clicks"),
    Input("boton_precio", "n_clicks"),
    State("subir_extracto", "filename"),
    State("dropdown_ficha", "value"),
    State("input_precio", "value"),
    prevent_initial_call=True,
)
def actualizar_cartera(contenido, n_ejemplo, n_precio, nombre_fichero, isin, precio):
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
            )
        temporal.unlink()
        if len(validos) == 0:
            return (no_update, "El fichero no tiene ninguna operación válida.", "")
        try:
            acumular_operaciones(operaciones)
        except Exception:
            return (
                no_update,
                "Las operaciones se han guardado en el servidor, pero no en GitHub.",
                "",
            )
        calcular_datos(fichero_operaciones())
        return (recarga, "", "")
    elif ctx.triggered_id == "boton_ejemplo":
        borrar_datos_privados()
        calcular_datos(fichero_operaciones())
        return (recarga, "", "")
    else:
        if (precio is None) or (precio <= 0):
            return (no_update, "", "Escribe un precio mayor que cero.")
        try:
            guardar_precio_manual(isin, precio)
        except Exception:
            return (no_update, "", "El precio no se ha podido guardar en GitHub.")
        calcular_datos(fichero_operaciones())
        return (recarga, "", "")


if __name__ == "__main__":
    app.run(debug=True)
