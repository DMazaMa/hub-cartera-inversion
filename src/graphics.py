import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

negro = "#16233b"
gris = "#8a94a3"
verde = "#1d7a4c"
rojo = "#b3261e"
fondo = "#ffffff"
rejilla = "#e7ebf0"

colores_grupos = [
    negro,
    "#2c5c9a",
    verde,
    rojo,
    gris,
    "#8a6d1f",
    "#5b4a8a",
    "#2f7f86",
]

colores_pie = [
    "#16233b",
    "#24395d",
    "#2c5c9a",
    "#4a74a3",
    "#6b90b7",
    "#8eacca",
    "#b2c7dc",
    "#2f7f86",
    "#6ab4b9",
    "#8a6d1f",
    "#c7a85d",
    "#5b4a8a",
    "#9485bd",
    "#1d7a4c",
    "#6fb08b",
    "#8a94a3",
    "#b9c0ca",
    "#3d4a5c",
    "#d3dfec",
    "#e3e7ed",
]


def estilo(fig: go.Figure) -> go.Figure:
    fig.update_layout(
        font=dict(family="Inter Tight, Arial", color=negro, size=13),
        title_font_size=16,
        title_x=0.01,
        paper_bgcolor=fondo,
        plot_bgcolor=fondo,
    )
    fig.update_xaxes(gridcolor=rejilla, zeroline=False, linecolor="#b9c0ca")
    fig.update_yaxes(gridcolor=rejilla, zeroline=False)
    return fig


def grafico_evolucion(evolucion: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=evolucion["fecha"],
            y=evolucion["valor"],
            mode="lines",
            line=dict(color=negro, width=2),
            fill="tozeroy",
            fillcolor="rgba(11, 11, 12, 0.06)",
            name="Valor de la cartera",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=evolucion["fecha"],
            y=evolucion["aportado"],
            mode="lines",
            line=dict(color=gris, dash="dash"),
            name="Capital aportado",
        )
    )
    fig.update_layout(
        title="Valor de la cartera frente al capital aportado",
        yaxis_title="Euros",
        legend=dict(orientation="h", y=-0.15),
        margin=dict(l=40, r=20, t=60, b=40),
    )
    return estilo(fig)


def grafico_plusvalias(posiciones: pd.DataFrame) -> go.Figure:
    df = posiciones.sort_values("plusvalia_pct")
    colores = []
    for valor in df["plusvalia_pct"]:
        if valor >= 0:
            colores.append(verde)
        else:
            colores.append(rojo)

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=df["plusvalia_pct"],
            y=df["nombre"],
            orientation="h",
            marker_color=colores,
            text=df["plusvalia_pct"].round(1).astype(str) + " %",
            textposition="outside",
        )
    )
    minimo = min(df["plusvalia_pct"].min(), 0)
    maximo = max(df["plusvalia_pct"].max(), 0)
    margen = (maximo - minimo) * 0.15
    fig.update_xaxes(range=[minimo - margen, maximo + margen])
    fig.update_layout(
        title="Rentabilidad de cada posición",
        xaxis_title="Plusvalía (%)",
        margin=dict(l=40, r=40, t=60, b=40),
    )
    return estilo(fig)


def grafico_pesos(posiciones: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Pie(
            labels=posiciones["nombre"],
            values=posiciones["valor"],
            textinfo="label+percent",
            textposition="inside",
            hole=0.5,
            sort=False,
            showlegend=False,
            marker=dict(colors=colores_pie),
        )
    )
    fig.update_layout(
        title="Peso de cada posición", margin=dict(l=20, r=20, t=60, b=20)
    )
    return estilo(fig)


def grafico_composicion(posiciones: pd.DataFrame, columnas: list) -> go.Figure:
    titulos = {"clase": "Clase de activo", "sector": "Sector", "region": "Región"}
    nombres_columnas = []
    for col in columnas:
        nombres_columnas.append(titulos[col])

    especificaciones = []
    for col in columnas:
        especificaciones.append([{"type": "domain"}])
    fig = make_subplots(
        rows=len(columnas),
        cols=1,
        specs=especificaciones,
        subplot_titles=nombres_columnas,
    )
    for col in columnas:
        reparto = posiciones.groupby(col, as_index=False)["valor"].sum()
        fig.add_trace(
            go.Pie(
                labels=reparto[col],
                values=reparto["valor"],
                textinfo="label+percent",
                insidetextorientation="radial",
                textposition="inside",
                sort=False,
                showlegend=False,
                hole=0.5,
                name=titulos[col],
                marker=dict(colors=colores_pie),
            ),
            row=columnas.index(col) + 1,
            col=1,
        )
    fig.update_traces(textfont_size=12)
    fig.update_layout(height=300 * len(columnas), margin=dict(l=20, r=20, t=40, b=20))
    return estilo(fig)


def grafico_comparacion(
    rentabilidades: pd.DataFrame, indice: pd.DataFrame, nombre: str
) -> go.Figure:
    inicio = rentabilidades["fecha"].min()
    serie = indice[indice["fecha"] >= inicio]
    base = serie["precio"].iloc[0]

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=rentabilidades["fecha"],
            y=rentabilidades["rentabilidad"],
            mode="lines",
            line=dict(color=negro, width=2),
            name="Mi cartera",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=serie["fecha"],
            y=(serie["precio"] / base - 1) * 100,
            mode="lines",
            line=dict(color=gris),
            name=nombre,
        )
    )
    fig.update_layout(
        title="Rentabilidad acumulada frente a " + nombre,
        yaxis_title="Rentabilidad (%)",
        legend=dict(orientation="h", y=-0.15),
        margin=dict(l=40, r=20, t=60, b=40),
    )
    return estilo(fig)


def grafico_mensual(mensual: pd.DataFrame) -> go.Figure:
    colores = []
    for valor in mensual["rentabilidad"]:
        if valor >= 0:
            colores.append(verde)
        else:
            colores.append(rojo)

    fig = go.Figure()
    fig.add_trace(
        go.Bar(x=mensual["mes"], y=mensual["rentabilidad"], marker_color=colores)
    )
    fig.update_layout(
        title="Rentabilidad mensual",
        yaxis_title="Rentabilidad (%)",
        bargap=0.1,
        margin=dict(l=40, r=20, t=60, b=40),
    )
    return estilo(fig)


def grafico_drawdown(rentabilidades: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=rentabilidades["fecha"],
            y=rentabilidades["drawdown"],
            mode="lines",
            line=dict(color=rojo),
            fill="tozeroy",
            fillcolor="rgba(180, 35, 24, 0.12)",
            name="Drawdown",
        )
    )
    fig.update_layout(
        title="Caída desde máximos (drawdown)",
        yaxis_title="Caída (%)",
        margin=dict(l=40, r=20, t=60, b=40),
    )
    return estilo(fig)


def grafico_historico(
    serie: pd.DataFrame, ops: pd.DataFrame, precio_medio: float, nombre: str
) -> go.Figure:
    compras = ops[ops["tipo"] == "compra"]
    ventas = ops[ops["tipo"] == "venta"]

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=serie["fecha"],
            y=serie["precio"],
            mode="lines",
            line=dict(color=negro, width=2),
            name="Precio",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[serie["fecha"].iloc[0], serie["fecha"].iloc[-1]],
            y=[precio_medio, precio_medio],
            mode="lines",
            line=dict(color=gris, dash="dash"),
            name="Precio medio",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=compras["fecha"],
            y=compras["precio"],
            mode="markers",
            marker=dict(color=verde, size=10, symbol="triangle-up"),
            name="Compras",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=ventas["fecha"],
            y=ventas["precio"],
            mode="markers",
            marker=dict(color=rojo, size=9, symbol="triangle-down"),
            name="Ventas",
        )
    )
    fig.update_layout(
        title="Histórico de precios de " + nombre,
        yaxis_title="Precio (€)",
        legend=dict(orientation="h", y=-0.15),
        margin=dict(l=40, r=20, t=60, b=40),
    )
    return estilo(fig)


def grafico_volatilidad(prediccion: pd.DataFrame, nombre: str) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=prediccion["fecha"],
            y=prediccion["superior"],
            mode="lines",
            line=dict(width=0),
            hoverinfo="skip",
            showlegend=False,
        )
    )
    fig.add_trace(
        go.Scatter(
            x=prediccion["fecha"],
            y=prediccion["inferior"],
            mode="lines",
            line=dict(width=0),
            fill="tonexty",
            fillcolor="rgba(154, 154, 148, 0.25)",
            name="Rango 80 %",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=prediccion["fecha"],
            y=prediccion["vol_futura"],
            mode="lines",
            line=dict(color=negro, width=1.5),
            name="Volatilidad real de las 21 sesiones siguientes",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=prediccion["fecha"],
            y=prediccion["prediccion"],
            mode="lines",
            line=dict(color=gris, width=1.5),
            name="Predicción",
        )
    )
    fig.update_layout(
        title="Volatilidad prevista y real de " + nombre,
        yaxis_title="Volatilidad anual (%)",
        legend=dict(orientation="h", y=-0.15),
        margin=dict(l=40, r=20, t=60, b=40),
    )
    return estilo(fig)


def grafico_riesgo(riesgo: pd.DataFrame) -> go.Figure:
    df = riesgo.sort_values("riesgo")
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=df["peso_diario"],
            y=df["nombre"],
            orientation="h",
            marker_color=gris,
            name="Peso (%)",
        )
    )
    fig.add_trace(
        go.Bar(
            x=df["riesgo"],
            y=df["nombre"],
            orientation="h",
            marker_color=negro,
            name="Riesgo aportado (%)",
        )
    )
    fig.update_layout(
        title="Peso y riesgo aportado por activo",
        barmode="group",
        xaxis_title="%",
        height=150 + 34 * len(df),
        legend=dict(orientation="h", y=-0.15),
        margin=dict(l=40, r=20, t=60, b=40),
    )
    return estilo(fig)


def grafico_riesgo_cartera(riesgo: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=riesgo["fecha"],
            y=riesgo["real"],
            mode="lines+markers",
            line=dict(color=negro, width=1.5),
            marker=dict(size=4),
            name="Real",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=riesgo["fecha"],
            y=riesgo["prevista"],
            mode="lines+markers",
            line=dict(color=gris, width=1.5),
            marker=dict(size=4),
            name="Prevista",
        )
    )
    fig.update_layout(
        title="Volatilidad de la cartera en las 21 sesiones siguientes",
        yaxis_title="Volatilidad anual (%)",
        legend=dict(orientation="h", y=-0.15),
        margin=dict(l=40, r=20, t=60, b=40),
    )
    return estilo(fig)


def grafico_grupos(grupos: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    nombres_grupos = sorted(grupos["grupo"].unique())
    for i in range(len(nombres_grupos)):
        df = grupos[grupos["grupo"] == nombres_grupos[i]]
        fig.add_trace(
            go.Scatter(
                x=df["volatilidad"],
                y=df["rentabilidad"],
                mode="markers+text",
                text=df["nombre"],
                textposition="top center",
                marker=dict(color=colores_grupos[i], size=14),
                name=nombres_grupos[i],
            )
        )
    fig.update_layout(
        title="Rentabilidad y riesgo de cada grupo",
        xaxis_title="Volatilidad anual (%)",
        yaxis_title="Rentabilidad anual media (%)",
        legend=dict(orientation="h", y=-0.2),
        margin=dict(l=40, r=20, t=60, b=40),
    )
    return estilo(fig)


def grafico_correlaciones(
    correlaciones: pd.DataFrame, grupos: pd.DataFrame
) -> go.Figure:
    df = grupos.sort_values("grupo")
    orden = df["ticker"].tolist()
    nombres = df["nombre"].tolist()
    matriz = correlaciones.loc[orden, orden]
    fig = go.Figure()
    fig.add_trace(
        go.Heatmap(
            z=matriz.values,
            x=nombres,
            y=nombres,
            zmin=0,
            zmax=1,
            colorscale=[[0, "#f5f7fa"], [1, negro]],
            text=matriz.round(2).values,
            texttemplate="%{text}",
        )
    )
    fig.update_layout(
        title="Correlación de las rentabilidades semanales",
        height=200 + 26 * len(orden),
        margin=dict(l=40, r=20, t=60, b=40),
    )
    return estilo(fig)


def grafico_silhouette(silhouette: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=silhouette["k"],
            y=silhouette["silhouette"],
            mode="lines+markers",
            line=dict(color=negro),
            marker=dict(symbol="x", size=10),
        )
    )
    fig.update_layout(
        title="Silhouette según el número de grupos",
        xaxis_title="k",
        xaxis=dict(dtick=1),
        yaxis_title="Silhouette",
        margin=dict(l=40, r=20, t=60, b=40),
    )
    return estilo(fig)


def grafico_operaciones(operaciones: pd.DataFrame) -> go.Figure:
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        row_heights=[0.6, 0.4],
        vertical_spacing=0.08,
        subplot_titles=["Importe por mes (€)", "Capital neto aportado acumulado (€)"],
    )
    titulo = "Flujos mensuales y capital neto aportado"
    if len(operaciones) == 0:
        fig.update_layout(title=titulo)
        return estilo(fig)

    df = operaciones.copy()
    df["mes"] = df["fecha"].dt.to_period("M").dt.to_timestamp()
    mensual = df.pivot_table(
        index="mes", columns="tipo", values="importe", aggfunc="sum", fill_value=0
    )
    for tipo in ["compra", "venta", "dividendo"]:
        if tipo not in mensual.columns:
            mensual[tipo] = 0
    mensual = mensual.reset_index()
    neto = (mensual["compra"] - mensual["venta"]).cumsum()

    fig.add_trace(
        go.Bar(
            x=mensual["mes"], y=mensual["compra"], marker_color=verde, name="Compras"
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Bar(x=mensual["mes"], y=-mensual["venta"], marker_color=rojo, name="Ventas"),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Bar(
            x=mensual["mes"],
            y=mensual["dividendo"],
            marker_color=gris,
            name="Dividendos",
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=mensual["mes"],
            y=neto,
            mode="lines",
            line=dict(color=negro, width=2, shape="hv"),
            name="Capital neto aportado",
        ),
        row=2,
        col=1,
    )
    fig.update_layout(
        title=titulo,
        barmode="relative",
        height=550,
        separators=",.",
        legend=dict(orientation="h", y=-0.1),
        margin=dict(l=40, r=20, t=80, b=40),
    )
    fig.update_annotations(font_size=12, x=0, xanchor="left")
    fig.update_yaxes(tickformat=",.0f")
    return estilo(fig)


def grafico_deuda(perfiles: pd.DataFrame) -> go.Figure:
    colores = {
        "Caja neta": verde,
        "Poca deuda": "#4a4a46",
        "Deuda moderada": gris,
        "Mucha deuda": rojo,
    }
    df = perfiles.sort_values("deuda_neta_ebitda")
    fig = go.Figure()
    for nivel in colores.keys():
        datos = df[df["nivel_deuda"] == nivel]
        fig.add_trace(
            go.Bar(
                x=datos["deuda_neta_ebitda"],
                y=datos["nombre"],
                orientation="h",
                marker_color=colores[nivel],
                name=nivel,
            )
        )
    fig.update_layout(
        title="Deuda neta / EBITDA",
        height=150 + 28 * len(df),
        legend=dict(orientation="h", y=-0.2),
        margin=dict(l=20, r=20, t=40, b=20),
    )
    return estilo(fig)


def grafico_multiplo(
    multiplos: pd.DataFrame,
    serie: pd.DataFrame,
    columna: str,
    multiplo: str,
    nombre: str,
) -> go.Figure:
    precio = serie[serie["fecha"] >= multiplos["fecha"].min()]
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Scatter(
            x=multiplos["fecha"],
            y=multiplos[columna],
            mode="lines",
            line=dict(color=negro, width=2),
            name=multiplo,
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=precio["fecha"],
            y=precio["precio"],
            mode="lines",
            line=dict(color=gris),
            name="Precio (€)",
        ),
        secondary_y=True,
    )
    fig.update_layout(
        title=multiplo + " y precio de " + nombre,
        legend=dict(orientation="h", y=-0.15),
        margin=dict(l=40, r=40, t=60, b=40),
    )
    fig.update_layout(separators=",.")
    fig.update_yaxes(title_text=multiplo + " (x)", secondary_y=False)
    fig.update_yaxes(
        title_text="Precio (€)", showgrid=False, tickformat=",.0f", secondary_y=True
    )
    fig.update_yaxes(title_font_color=negro)
    return estilo(fig)
