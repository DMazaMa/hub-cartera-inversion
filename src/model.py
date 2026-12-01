from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import AgglomerativeClustering
from sklearn.linear_model import LinearRegression
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from src.etl import DATA_DIR, clases_fiscal, leer_activos

MODELS_DIR = Path(__file__).resolve().parent.parent / "models"

ventana = 21
inicio_validacion = "2019-01-01"
plazos = [5, 21, 63, 126, 252, 504]
variables_activo = [
    "vol_5",
    "vol_21",
    "vol_63",
    "vol_126",
    "vol_252",
    "vol_504",
    "vol_ewma",
    "vol_sin_saltos",
    "vol_caidas",
    "rent_21",
    "rent_63",
    "nivel",
    "nivel_3a",
    "resultados_cerca",
    "resultados_pasados",
    "con_resultados",
    "es_accion",
]
variables_mercado = [
    "sp500_21",
    "sp500_63",
    "sp500_ewma",
    "europa_21",
    "europa_63",
    "vix_5",
    "vix_21",
    "vix_63",
    "vix_medio_21",
    "curva_21",
    "curva_63",
    "vix_vol",
    "vix_z",
    "con_vix",
]


def volatilidad(rendimiento: pd.Series, sesiones: int) -> pd.Series:
    vol = rendimiento.rolling(sesiones).std() * (252**0.5)
    return np.log(vol.clip(lower=2))


def volatilidad_ewma(rendimiento: pd.Series) -> pd.Series:
    varianza = (rendimiento**2).ewm(alpha=0.06).mean()
    return np.log((varianza**0.5 * (252**0.5)).clip(lower=2))


def variables_resultados(df: pd.DataFrame, fechas: list) -> pd.DataFrame:
    df["resultados_cerca"] = 0
    df["resultados_pasados"] = 0
    df["con_resultados"] = 0
    if len(fechas) < 3:
        return df

    ciclos = [91, 91]
    for i in range(2, len(fechas)):
        huecos = []
        for j in range(max(1, i - 7), i + 1):
            huecos.append((fechas[j] - fechas[j - 1]).days)
        ciclos.append(np.median(huecos))
    tabla = pd.DataFrame({"fecha_resultados": fechas, "ciclo": ciclos})

    df = pd.merge_asof(df, tabla, left_on="fecha", right_on="fecha_resultados")
    dias = (df["fecha"] - df["fecha_resultados"]).dt.days
    hasta = df["ciclo"] - dias
    df["con_resultados"] = dias.notna().astype(int)
    df["resultados_pasados"] = (dias <= 29).astype(int)
    df["resultados_cerca"] = ((hasta > -5) & (hasta <= 30)).astype(int)
    return df.drop(columns=["fecha_resultados", "ciclo"])


def crear_variables(serie: pd.DataFrame, fechas: list) -> pd.DataFrame:
    df = serie.copy().sort_values("fecha").reset_index(drop=True)
    df["rendimiento"] = df["precio"].pct_change() * 100
    for sesiones in plazos:
        df["vol_" + str(sesiones)] = volatilidad(df["rendimiento"], sesiones)
    df["vol_ewma"] = volatilidad_ewma(df["rendimiento"])

    saltos = df["rendimiento"].abs() * df["rendimiento"].abs().shift(1)
    vol_sin_saltos = (saltos.rolling(21).mean() * np.pi / 2 * 252) ** 0.5
    df["vol_sin_saltos"] = np.log(vol_sin_saltos.clip(lower=2))
    caidas = (df["rendimiento"].clip(upper=0) ** 2).rolling(21).mean()
    df["vol_caidas"] = np.log(((caidas * 252) ** 0.5).clip(lower=2))

    df["rent_21"] = df["precio"].pct_change(21) * 100
    df["rent_63"] = df["precio"].pct_change(63) * 100
    df["nivel"] = df["vol_21"].expanding(252).mean()
    df["nivel_3a"] = df["vol_21"].rolling(756, min_periods=252).mean()

    df["volatilidad"] = df["rendimiento"].rolling(21).std() * (252**0.5)
    df["vol_futura"] = df["volatilidad"].shift(-ventana)
    df["objetivo"] = np.log(df["vol_futura"].clip(lower=2))
    return variables_resultados(df, fechas)


def crear_variables_mercado(mercado: pd.DataFrame) -> pd.DataFrame:
    tabla = mercado.pivot_table(index="fecha", columns="ticker", values="precio")
    tabla = tabla.sort_index().ffill()
    df = pd.DataFrame(index=tabla.index)

    sp500 = tabla["sp500"].pct_change() * 100
    df["sp500_21"] = volatilidad(sp500, 21)
    df["sp500_63"] = volatilidad(sp500, 63)
    df["sp500_ewma"] = volatilidad_ewma(sp500)
    europa = tabla["europa"].pct_change() * 100
    df["europa_21"] = volatilidad(europa, 21)
    df["europa_63"] = volatilidad(europa, 63)

    vix = np.log(tabla["vix_corto"])
    vix_medio = np.log(tabla["vix_medio"])
    df["vix_5"] = vix.diff(5)
    df["vix_21"] = vix.diff(21)
    df["vix_63"] = vix.diff(63)
    df["vix_medio_21"] = vix_medio.diff(21)
    df["curva_21"] = vix.diff(21) - vix_medio.diff(21)
    df["curva_63"] = vix.diff(63) - vix_medio.diff(63)
    df["vix_vol"] = np.log(vix.diff().rolling(21).std() * (252**0.5))
    df["vix_z"] = (vix - vix.rolling(252).mean()) / vix.rolling(252).std()
    df["con_vix"] = df["vix_z"].notna().astype(int)
    return df.reset_index()


def tickers_diarios() -> list:
    activos = leer_activos()
    activos = activos[activos["clase"].isin(clases_fiscal)]
    return activos["ticker"].tolist()


def preparar_datos(
    precios: pd.DataFrame, mercado: pd.DataFrame, resultados: pd.DataFrame
) -> pd.DataFrame:
    activos = leer_activos()
    acciones = activos.loc[activos["clase"] == "Acción", "ticker"].tolist()
    tablas = []
    for ticker in precios["ticker"].unique():
        fechas = resultados.loc[resultados["ticker"] == ticker, "fecha"]
        fechas = sorted(pd.to_datetime(fechas).dropna().unique())
        df = crear_variables(precios[precios["ticker"] == ticker], fechas)
        df["ticker"] = ticker
        df["es_accion"] = int(ticker in acciones)
        tablas.append(df)
    datos = pd.concat(tablas, ignore_index=True)

    datos = datos.merge(crear_variables_mercado(mercado), on="fecha", how="left")
    datos = datos.sort_values(["ticker", "fecha"]).reset_index(drop=True)
    for columna in variables_mercado:
        datos[columna] = datos.groupby("ticker")[columna].ffill()
    for columna in variables_mercado[3:]:
        datos[columna] = datos[columna].fillna(0)

    dummies = pd.get_dummies(datos["ticker"], prefix="es", dtype=int)
    datos = pd.concat([datos, dummies], axis=1)
    datos["mes"] = datos["fecha"].dt.to_period("M")
    return datos


def regression_report(y_true, y_hat, label: str) -> dict:
    mse = float(mean_squared_error(y_true, y_hat))
    rmse = float(np.sqrt(mse))
    mae = float(mean_absolute_error(y_true, y_hat))
    r2 = float(r2_score(y_true, y_hat))
    print(f"[{label}] MSE={mse:.4f} | RMSE={rmse:.4f} | MAE={mae:.4f} | R²={r2:.4f}")
    return {"mse": mse, "rmse": rmse, "mae": mae, "r2": r2}


def predecir(
    reg: LinearRegression, errores: pd.Series, df: pd.DataFrame, columnas: list
) -> pd.DataFrame:
    prediccion = reg.predict(df[columnas])
    df["prediccion"] = np.exp(prediccion)
    df["inferior"] = np.exp(prediccion + errores.quantile(0.1))
    df["superior"] = np.exp(prediccion + errores.quantile(0.9))
    return df


def validar_modelo(datos: pd.DataFrame, columnas: list) -> pd.DataFrame:
    meses = datos.loc[datos["fecha"] >= inicio_validacion, "mes"].unique()
    tablas = []
    for mes in meses:
        corte = mes.to_timestamp() - pd.Timedelta(days=45)
        train = datos[(datos["fecha"] < corte) & datos["objetivo"].notna()]
        reg = LinearRegression()
        reg.fit(train[columnas], train["objetivo"])
        errores = train["objetivo"] - reg.predict(train[columnas])
        test = datos[datos["mes"] == mes].copy()
        tablas.append(predecir(reg, errores, test, columnas))
    return pd.concat(tablas, ignore_index=True)


def metricas_modelo(validacion: pd.DataFrame) -> pd.DataFrame:
    filas = []
    for ticker in validacion["ticker"].unique():
        df = validacion[validacion["ticker"] == ticker].dropna(subset=["vol_futura"])
        metricas = regression_report(df["vol_futura"], df["prediccion"], ticker)
        metricas["mae_ingenuo"] = float(
            mean_absolute_error(df["vol_futura"], df["volatilidad"])
        )
        metricas["r2_ingenuo"] = float(r2_score(df["vol_futura"], df["volatilidad"]))
        dentro = (df["vol_futura"] >= df["inferior"]) & (
            df["vol_futura"] <= df["superior"]
        )
        metricas["cobertura"] = dentro.mean() * 100
        sube = df["vol_futura"] > df["volatilidad"]
        sube_prevista = df["prediccion"] > df["volatilidad"]
        metricas["acierto"] = (sube == sube_prevista).mean() * 100
        metricas["ticker"] = ticker
        metricas["inicio_test"] = df["fecha"].min()
        filas.append(metricas)
    return pd.DataFrame(filas)


def entrenar_modelos() -> pd.DataFrame:
    precios = pd.read_csv(DATA_DIR / "precios_modelo.csv", parse_dates=["fecha"])
    precios = precios[precios["ticker"].isin(tickers_diarios())]
    mercado = pd.read_csv(DATA_DIR / "mercado.csv", parse_dates=["fecha"])
    resultados = pd.read_csv(DATA_DIR / "resultados.csv")

    datos = preparar_datos(precios, mercado, resultados)
    columnas = variables_activo + variables_mercado
    for ticker in datos["ticker"].unique():
        columnas.append("es_" + ticker)
    datos = datos.dropna(subset=columnas).reset_index(drop=True)

    validacion = validar_modelo(datos, columnas)
    con_objetivo = validacion.dropna(subset=["vol_futura"])
    regression_report(con_objetivo["vol_futura"], con_objetivo["prediccion"], "test")
    regression_report(
        con_objetivo["vol_futura"], con_objetivo["volatilidad"], "ingenuo"
    )

    train = datos[datos["objetivo"].notna()]
    reg = LinearRegression()
    reg.fit(train[columnas], train["objetivo"])
    errores = train["objetivo"] - reg.predict(train[columnas])
    joblib.dump(
        {"modelo": reg, "columnas": columnas, "errores": errores.quantile([0.1, 0.9])},
        MODELS_DIR / "volatilidad.joblib",
    )

    futuro = validacion["vol_futura"].isna()
    validacion.loc[futuro] = predecir(reg, errores, validacion[futuro].copy(), columnas)

    metricas = metricas_modelo(validacion)
    metricas.to_csv(DATA_DIR / "metricas_modelos.csv", index=False)
    columnas_guardar = ["fecha", "ticker", "volatilidad", "vol_futura"]
    columnas_guardar = columnas_guardar + ["prediccion", "inferior", "superior"]
    validacion = validacion[columnas_guardar].round(2)
    validacion.to_csv(DATA_DIR / "volatilidad.csv", index=False)
    return metricas


def variables_activos(precios: pd.DataFrame) -> pd.DataFrame:
    filas = []
    for ticker in precios["ticker"].unique():
        serie = precios[precios["ticker"] == ticker]
        rendimientos = serie["precio"].pct_change()
        filas.append(
            {
                "ticker": ticker,
                "rentabilidad": rendimientos.mean() * 252 * 100,
                "volatilidad": rendimientos.std() * (252**0.5) * 100,
            }
        )
    return pd.DataFrame(filas)


def rendimientos_semanales(
    precios: pd.DataFrame, inicio: pd.Timestamp, fin: pd.Timestamp
) -> pd.DataFrame:
    tabla = precios.pivot(index="fecha", columns="ticker", values="precio").ffill()
    tabla = tabla[(tabla.index > inicio) & (tabla.index <= fin)]
    semanal = tabla.resample("W-FRI").last()
    return semanal.pct_change().iloc[1:]


def correlaciones_activos(rendimientos: pd.DataFrame) -> pd.DataFrame:
    correlaciones = rendimientos.corr(min_periods=40).fillna(0)
    for ticker in correlaciones.columns:
        correlaciones.loc[ticker, ticker] = 1
    return correlaciones


def agrupar(correlaciones: pd.DataFrame) -> tuple[list, list]:
    distancias = 1 - correlaciones
    K = range(2, min(6, len(correlaciones)))
    silhouettes = []
    etiquetas = []
    for k in K:
        model = AgglomerativeClustering(
            n_clusters=k, metric="precomputed", linkage="average"
        )
        etiquetas.append(model.fit_predict(distancias))
        silhouettes.append(
            silhouette_score(distancias, etiquetas[-1], metric="precomputed")
        )
    mejor = silhouettes.index(max(silhouettes))
    return list(etiquetas[mejor]), silhouettes


def silhouette_fuera(etiquetas: list, correlaciones: pd.DataFrame) -> float:
    distancias = (1 - correlaciones).clip(lower=0)
    for ticker in distancias.columns:
        distancias.loc[ticker, ticker] = 0
    return silhouette_score(distancias, etiquetas, metric="precomputed")


def validar_grupos(precios: pd.DataFrame) -> pd.DataFrame:
    filas = []
    anteriores = None
    ultimo = precios["fecha"].max() - pd.DateOffset(years=3)
    for anio in range(2013, ultimo.year + 1):
        fin = pd.Timestamp(str(anio) + "-11-30")
        pasado = rendimientos_semanales(precios, fin - pd.DateOffset(years=5), fin)
        futuro = rendimientos_semanales(precios, fin, fin + pd.DateOffset(years=3))
        etiquetas, silhouettes = agrupar(correlaciones_activos(pasado))
        fila = {
            "anio": anio,
            "grupos": len(set(etiquetas)),
            "silhouette_dentro": max(silhouettes),
            "silhouette_fuera": silhouette_fuera(
                etiquetas, correlaciones_activos(futuro)
            ),
            "estabilidad": None,
        }
        if anteriores is not None:
            fila["estabilidad"] = adjusted_rand_score(anteriores, etiquetas)
        anteriores = etiquetas
        filas.append(fila)
    return pd.DataFrame(filas)


def nombrar_grupos(grupos: pd.DataFrame) -> pd.DataFrame:
    activos = leer_activos()
    region = dict(zip(activos["ticker"], activos["region"]))
    nombres = {}
    for grupo in sorted(grupos["grupo"].unique()):
        tickers = grupos.loc[grupos["grupo"] == grupo, "ticker"]
        regiones = []
        for ticker in tickers:
            regiones.append(region[ticker])
        nombres[grupo] = grupo + " · " + pd.Series(regiones).value_counts().index[0]
    grupos["grupo"] = grupos["grupo"].map(nombres)
    return grupos


def agrupar_activos(fichero: str = "precios_modelo.csv") -> pd.DataFrame:
    precios = pd.read_csv(DATA_DIR / fichero, parse_dates=["fecha"])
    precios = precios[precios["ticker"].isin(tickers_diarios())]
    fin = precios["fecha"].max()
    rendimientos = rendimientos_semanales(precios, fin - pd.DateOffset(years=5), fin)
    correlaciones = correlaciones_activos(rendimientos)
    etiquetas, silhouettes = agrupar(correlaciones)
    print("grupos:", len(set(etiquetas)), "| silhouette:", round(max(silhouettes), 4))

    grupo_ticker = {}
    for i in range(len(correlaciones.columns)):
        grupo_ticker[correlaciones.columns[i]] = "Grupo " + str(etiquetas[i] + 1)
    recientes = precios[precios["fecha"] > fin - pd.DateOffset(years=5)]
    df = variables_activos(recientes)
    grupo = []
    for ticker in df["ticker"]:
        grupo.append(grupo_ticker[ticker])
    df["grupo"] = grupo
    df = nombrar_grupos(df)

    silhouette = pd.DataFrame()
    silhouette["k"] = list(range(2, 2 + len(silhouettes)))
    silhouette["silhouette"] = silhouettes
    validacion = validar_grupos(precios)
    print(validacion.round(3))

    df.to_csv(DATA_DIR / "grupos.csv", index=False)
    correlaciones.to_csv(DATA_DIR / "correlaciones.csv")
    silhouette.to_csv(DATA_DIR / "silhouette.csv", index=False)
    validacion.to_csv(DATA_DIR / "validacion_grupos.csv", index=False)
    return df


def riesgo_cartera(
    posiciones: pd.DataFrame, volatilidad: pd.DataFrame, correlaciones: pd.DataFrame
) -> tuple[pd.DataFrame, float]:
    df = posiciones[posiciones["ticker"].isin(correlaciones.columns)].copy()
    df = df.reset_index(drop=True)
    ultima = volatilidad.dropna(subset=["prediccion"]).groupby("ticker").last()
    df["vol_prevista"] = df["ticker"].map(ultima["prediccion"])
    df["peso_diario"] = df["valor"] / df["valor"].sum() * 100

    tickers = df["ticker"].tolist()
    matriz = correlaciones.loc[tickers, tickers].values
    riesgos = df["peso_diario"].values / 100 * df["vol_prevista"].values
    covarianza = np.outer(riesgos, riesgos) * matriz
    varianza = covarianza.sum()
    df["riesgo"] = covarianza.sum(axis=1) / varianza * 100
    return df, varianza**0.5


def validar_riesgo_cartera(fichero: str = "precios_modelo.csv") -> pd.DataFrame:
    precios = pd.read_csv(DATA_DIR / fichero, parse_dates=["fecha"])
    volatilidad = pd.read_csv(DATA_DIR / "volatilidad.csv", parse_dates=["fecha"])
    posiciones = pd.read_csv(DATA_DIR / "posiciones.csv")
    posiciones = posiciones[posiciones["ticker"].isin(volatilidad["ticker"])]
    pesos = posiciones.set_index("ticker")["valor"]
    pesos = pesos / pesos.sum()
    tickers = pesos.index.tolist()

    tabla = precios.pivot(index="fecha", columns="ticker", values="precio")
    rendimientos = tabla[tickers].ffill().pct_change()
    cartera = (rendimientos * pesos.values).sum(axis=1)
    prevista = volatilidad.pivot(index="fecha", columns="ticker", values="prediccion")
    prevista = prevista[tickers].ffill()

    filas = []
    for fecha in pd.date_range(inicio_validacion, precios["fecha"].max(), freq="ME"):
        dia = prevista.index[prevista.index <= fecha][-1]
        futuro = cartera[cartera.index > dia].iloc[:ventana]
        pasado = cartera[cartera.index <= dia].iloc[-ventana:]
        semanales = rendimientos_semanales(precios, dia - pd.DateOffset(years=5), dia)
        correlaciones = correlaciones_activos(semanales).loc[tickers, tickers].values
        riesgos = pesos.values * prevista.loc[dia].values
        fila = {
            "fecha": dia,
            "prevista": (np.outer(riesgos, riesgos) * correlaciones).sum() ** 0.5,
            "ingenua": pasado.std() * (252**0.5) * 100,
            "real": None,
        }
        if len(futuro) == ventana:
            fila["real"] = futuro.std() * (252**0.5) * 100
        filas.append(fila)
    df = pd.DataFrame(filas)
    con_real = df.dropna(subset=["real"])
    regression_report(con_real["real"], con_real["prevista"], "cartera")
    regression_report(con_real["real"], con_real["ingenua"], "cartera ingenua")
    df.to_csv(DATA_DIR / "riesgo_cartera.csv", index=False)
    return df


if __name__ == "__main__":
    entrenar_modelos()
    agrupar_activos()
    validar_riesgo_cartera()
