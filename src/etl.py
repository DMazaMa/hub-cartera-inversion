import base64
import os
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
load_dotenv(DATA_DIR.parent / ".env")

url_fiscal = "https://api.fiscal.ai/"
url_github = "https://api.github.com/repos/{}/contents/{}"
ficheros_privados = ["operaciones.csv", "precios_manuales.csv"]

clases_fiscal = ["Acción", "ETF"]
euros_fxe = 92
anios_modelo = 22
indices = {
    "MSCI World (URTH)": "URTH",
    "S&P 500 (SPY)": "SPY",
    "MSCI España (EWP)": "EWP",
}
series_mercado = {
    "sp500": "SPY",
    "europa": "FEZ",
    "vix_corto": "VIXY",
    "vix_medio": "VIXM",
}


def leer_tabla(path: Path) -> pd.DataFrame:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"No existe el fichero: {path}")
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(path)
    if suffix == ".json":
        return pd.read_json(path)
    if suffix in {".xlsx", ".xls"}:
        return pd.read_excel(path, engine="openpyxl")
    raise ValueError(f"Formato no soportado: {suffix}")


def normalize_columns(frame: pd.DataFrame) -> pd.DataFrame:
    out = frame.copy()
    out.columns = [
        str(c).strip().lower().replace(" ", "_").replace(".", "_") for c in out.columns
    ]
    return out.reset_index(drop=True)


def validar_operaciones(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    work = normalize_columns(frame)
    work["fecha"] = pd.to_datetime(work["fecha"], errors="coerce")
    for col in ["titulos", "precio", "comision"]:
        work[col] = pd.to_numeric(work[col], errors="coerce")
    work["comision"] = work["comision"].fillna(0)
    work["tipo"] = work["tipo"].astype("string").str.lower()
    work = work.drop_duplicates()
    ok = (
        work["fecha"].notna()
        & work["isin"].notna()
        & work["tipo"].isin(["compra", "venta", "dividendo"])
        & work["titulos"].notna()
        & (work["titulos"] > 0)
        & work["precio"].notna()
        & (work["precio"] > 0)
        & (work["comision"] >= 0)
    )
    validos = work.loc[ok].copy()
    errores = work.loc[~ok].copy()
    validos["importe"] = validos["titulos"] * validos["precio"]
    validos = validos.sort_values("fecha").reset_index(drop=True)
    return validos, errores


def leer_activos(validos: pd.DataFrame = None) -> pd.DataFrame:
    activos = normalize_columns(leer_tabla(DATA_DIR / "activos.csv"))
    if validos is not None:
        nuevos = validos[~validos["isin"].isin(activos["isin"])]
        nuevos = nuevos.drop_duplicates(subset=["isin"]).reset_index(drop=True)
        for i in range(len(nuevos)):
            activos.loc[len(activos)] = [
                nuevos.loc[i, "isin"],
                None,
                None,
                nuevos.loc[i, "activo"],
                nuevos.loc[i, "activo"],
                "Fondo",
                "Sin clasificar",
                "Sin clasificar",
            ]
        if len(nuevos) > 0:
            activos.to_csv(DATA_DIR / "activos.csv", index=False)
    activos["ticker"] = activos["ticker"].fillna(activos["isin"])
    return activos


def descargar_precios(
    ticker: str, clase: str = "ETF", mercado: str = "BME", anios: int = 5
) -> pd.DataFrame:
    inicio = (pd.Timestamp.today() - pd.DateOffset(years=anios)).strftime("%Y-%m-%d")
    if clase == "Acción":
        url = url_fiscal + "v3/company/stock-prices?ticker={}&exchange={}".format(
            ticker, mercado
        )
    else:
        url = url_fiscal + "v1/fund/prices?ticker={}".format(ticker)
    response = requests.get(
        url + "&startDate={}&apiKey={}".format(inicio, os.getenv("FISCAL_API_KEY"))
    )
    if response.status_code != 200:
        raise ValueError(f"No se han podido descargar los precios de {ticker}")
    datos = response.json()

    precios = pd.DataFrame(datos["prices"])
    precios["fecha"] = pd.to_datetime(precios["date"])
    precios["ticker"] = ticker
    precios["precio"] = precios["closePrice"]
    precios["divisa"] = datos["tradingCurrency"]
    precios = precios[["fecha", "ticker", "precio", "divisa"]]
    precios = precios.drop_duplicates(subset=["fecha"]).sort_values("fecha")
    return precios.reset_index(drop=True)


def descargar_cambio() -> pd.DataFrame:
    cambio = descargar_precios("FXE", anios=anios_modelo)
    cambio["cambio"] = cambio["precio"] / euros_fxe
    return cambio[["fecha", "cambio"]]


def pasar_a_euros(precios: pd.DataFrame, cambio: pd.DataFrame) -> pd.DataFrame:
    if precios["divisa"].iloc[0] == "EUR":
        return precios
    df = precios.merge(cambio, on="fecha", how="left")
    df["cambio"] = df["cambio"].ffill().bfill()
    df["precio"] = df["precio"] / df["cambio"]
    df["divisa"] = "EUR"
    return df[["fecha", "ticker", "precio", "divisa"]]


def descargar_precios_cartera(
    activos: pd.DataFrame, cambio: pd.DataFrame
) -> pd.DataFrame:
    tablas = []
    for i in range(len(activos)):
        if activos.loc[i, "clase"] in clases_fiscal:
            precios = descargar_precios(
                activos.loc[i, "ticker"],
                activos.loc[i, "clase"],
                activos.loc[i, "mercado"],
            )
            tablas.append(pasar_a_euros(precios, cambio))
    precios = pd.concat(tablas, ignore_index=True)
    precios.to_csv(DATA_DIR / "precios_fiscal.csv", index=False)
    return precios


def descargar_precios_modelo(
    activos: pd.DataFrame, cambio: pd.DataFrame
) -> pd.DataFrame:
    tablas = []
    for i in range(len(activos)):
        if activos.loc[i, "clase"] in clases_fiscal:
            precios = descargar_precios(
                activos.loc[i, "ticker"],
                activos.loc[i, "clase"],
                activos.loc[i, "mercado"],
                anios_modelo,
            )
            tablas.append(pasar_a_euros(precios, cambio))
    precios = pd.concat(tablas, ignore_index=True)
    precios.to_csv(DATA_DIR / "precios_modelo.csv", index=False)
    return precios


def descargar_mercado() -> pd.DataFrame:
    tablas = []
    for nombre in series_mercado.keys():
        precios = descargar_precios(series_mercado[nombre], anios=anios_modelo)
        precios["ticker"] = nombre
        tablas.append(precios)
    precios = pd.concat(tablas, ignore_index=True)
    precios.to_csv(DATA_DIR / "mercado.csv", index=False)
    return precios


def descargar_indices(cambio: pd.DataFrame) -> pd.DataFrame:
    tablas = []
    for nombre in indices.keys():
        tablas.append(pasar_a_euros(descargar_precios(indices[nombre]), cambio))
    precios = pd.concat(tablas, ignore_index=True)
    precios.to_csv(DATA_DIR / "indices.csv", index=False)
    return precios


def precios_manuales(validos: pd.DataFrame, activos: pd.DataFrame) -> pd.DataFrame:
    manuales = pd.read_csv(DATA_DIR / "precios_manuales.csv")
    privados = DATA_DIR / "privado" / "precios_manuales.csv"
    if privados.exists():
        manuales = pd.concat([manuales, pd.read_csv(privados)], ignore_index=True)
    manuales["fecha"] = pd.to_datetime(manuales["fecha"])
    tablas = []
    for i in range(len(activos)):
        if activos.loc[i, "clase"] not in clases_fiscal:
            isin = activos.loc[i, "isin"]
            ops = validos[(validos["isin"] == isin) & (validos["tipo"] != "dividendo")]
            serie = pd.concat(
                [
                    ops[["fecha", "precio"]],
                    manuales[manuales["isin"] == isin][["fecha", "precio"]],
                ]
            )
            serie = serie.drop_duplicates(subset=["fecha"], keep="last")
            serie["ticker"] = activos.loc[i, "ticker"]
            serie["divisa"] = "EUR"
            tablas.append(serie.sort_values("fecha"))
    if len(tablas) == 0:
        return pd.DataFrame(columns=["fecha", "ticker", "precio", "divisa"])
    precios = pd.concat(tablas, ignore_index=True)
    return precios[["fecha", "ticker", "precio", "divisa"]]


def descargar_noticias(ticker: str, exchange: str = "BME") -> pd.DataFrame:
    response = requests.get(
        url_fiscal
        + "v1/company/news?ticker={}&exchange={}&apiKey={}".format(
            ticker, exchange, os.getenv("FISCAL_API_KEY")
        )
    )
    if response.status_code != 200:
        raise ValueError(f"No se han podido descargar las noticias de {ticker}")

    noticias = pd.DataFrame(response.json())
    if len(noticias) == 0:
        return pd.DataFrame(columns=["fecha", "titulo", "resumen", "tipo", "url"])
    noticias = noticias[["date", "title", "summary", "eventType", "sourceUrl"]]
    noticias.columns = ["fecha", "titulo", "resumen", "tipo", "url"]
    return noticias


def descargar_perfil(ticker: str, exchange: str = "BME") -> dict:
    response = requests.get(
        url_fiscal
        + "v3/company/profile?ticker={}&exchange={}&apiKey={}".format(
            ticker, exchange, os.getenv("FISCAL_API_KEY")
        )
    )
    if response.status_code != 200:
        raise ValueError(f"No se ha podido descargar el perfil de {ticker}")

    datos = response.json()
    return {
        "descripcion": datos["descriptionShort"],
        "ceo": datos["chiefExecutiveOfficer"],
        "fundacion": datos["foundingYear"],
        "industria": datos["industry"],
        "capitalizacion": datos["marketCapUsd"],
    }


def descargar_ratios(ticker: str, exchange: str = "BME") -> dict:
    response = requests.get(
        url_fiscal
        + "v1/company/ratios?ticker={}&exchange={}&apiKey={}".format(
            ticker, exchange, os.getenv("FISCAL_API_KEY")
        )
    )
    if response.status_code != 200:
        raise ValueError(f"No se han podido descargar los ratios de {ticker}")

    valores = response.json()["data"][0]["metricValues"]
    return {
        "deuda_patrimonio": valores.get("ratio_debt_to_equity"),
        "deuda_neta_ebitda": valores.get("ratio_net_debt_to_ebitda"),
    }


def pedir_estado(ticker: str, exchange: str, estado: str, periodo: str) -> list:
    response = requests.get(
        url_fiscal
        + "v1/company/financials/"
        + estado
        + "/standardized?ticker={}&exchange={}&periodType={}&apiKey={}".format(
            ticker, exchange, periodo, os.getenv("FISCAL_API_KEY")
        )
    )
    if response.status_code != 200:
        raise ValueError(f"No se ha podido descargar el estado {estado} de {ticker}")
    return response.json()["data"]


def descargar_estado(ticker: str, exchange: str, estado: str) -> dict:
    valores = pedir_estado(ticker, exchange, estado, "ltm")[0]["metricsValues"]
    datos = {}
    for clave in valores.keys():
        datos[clave] = valores[clave]["value"]
    datos["moneda"] = list(valores.values())[0]["currency"]
    return datos


def descargar_financieros(ticker: str, exchange: str = "BME") -> dict:
    response = requests.get(
        url_fiscal
        + "v1/company/ratios?ticker={}&exchange={}&periodType=ltm&apiKey={}".format(
            ticker, exchange, os.getenv("FISCAL_API_KEY")
        )
    )
    if response.status_code != 200:
        raise ValueError(f"No se han podido descargar los ratios de {ticker}")

    ratios = response.json()["data"][0]["metricValues"]
    cuenta = descargar_estado(ticker, exchange, "income-statement")
    caja = descargar_estado(ticker, exchange, "cash-flow-statement")

    ebit = cuenta.get("income_statement_operating_profit")
    bruto = cuenta.get("income_statement_gross_profit")
    gastos_operativos = None
    if (ebit is not None) and (bruto is not None):
        gastos_operativos = bruto - ebit
    capex = caja.get("cash_flow_statement_purchases_of_property_plant_and_equipment")
    if capex is not None:
        capex = -capex

    return {
        "moneda": cuenta["moneda"],
        "per": ratios.get("ratio_price_to_earnings"),
        "ev_ebitda": ratios.get("ratio_ev_to_ebitda"),
        "ev_ebit": ratios.get("ratio_ev_to_ebit"),
        "capitalizacion": ratios.get("calculated_market_cap"),
        "valor_empresa": ratios.get("calculated_tev"),
        "deuda_neta": ratios.get("calculated_net_debt"),
        "ingresos": cuenta.get("income_statement_total_revenues"),
        "gastos_operativos": gastos_operativos,
        "ebitda": ratios.get("calculated_ebitda"),
        "ebit": ebit,
        "beneficio_neto": cuenta.get(
            "income_statement_net_income_attributable_to_common_shareholders"
        ),
        "capex": capex,
        "flujo_caja_libre": ratios.get("calculated_fcf"),
        "margen_ebitda": ratios.get("ratio_ebitda_margin"),
        "roe": ratios.get("ratio_return_on_equity"),
    }


def descargar_ratio_diario(ticker: str, exchange: str, ratio: str) -> pd.DataFrame:
    response = requests.get(
        url_fiscal
        + "v1/company/ratios/daily/{}?ticker={}&exchange={}&apiKey={}".format(
            ratio, ticker, exchange, os.getenv("FISCAL_API_KEY")
        )
    )
    if response.status_code != 200:
        raise ValueError(f"No se ha podido descargar {ratio} de {ticker}")

    df = pd.DataFrame(response.json())
    df["fecha"] = pd.to_datetime(df["date"])
    return df[["fecha", "ratio"]]


def descargar_multiplos(ticker: str, exchange: str = "BME") -> pd.DataFrame:
    per = descargar_ratio_diario(ticker, exchange, "ratio_price_to_earnings")
    ev_ebitda = descargar_ratio_diario(ticker, exchange, "ratio_ev_to_ebitda")
    per = per.rename(columns={"ratio": "per"})
    ev_ebitda = ev_ebitda.rename(columns={"ratio": "ev_ebitda"})
    df = per.merge(ev_ebitda, on="fecha", how="outer")
    df = df[df["fecha"] >= df["fecha"].max() - pd.DateOffset(years=5)]
    df["ticker"] = ticker
    return df.sort_values("fecha").reset_index(drop=True)


def descargar_resultados(ticker: str, exchange: str = "BME") -> pd.DataFrame:
    trimestres = pedir_estado(ticker, exchange, "income-statement", "quarterly")
    filas = []
    for periodo in trimestres:
        valores = periodo["metricsValues"]
        fila = {
            "trimestre": "T"
            + str(periodo["fiscalQuarter"])
            + " "
            + str(periodo["fiscalYear"]),
            "fecha": periodo["earningsDate"],
            "ingresos": None,
            "ebit": None,
            "beneficio_neto": None,
        }
        if "income_statement_total_revenues" in valores:
            fila["ingresos"] = valores["income_statement_total_revenues"]["value"]
        if "income_statement_operating_profit" in valores:
            fila["ebit"] = valores["income_statement_operating_profit"]["value"]
        if "income_statement_net_income_attributable_to_common_shareholders" in valores:
            fila["beneficio_neto"] = valores[
                "income_statement_net_income_attributable_to_common_shareholders"
            ]["value"]
        filas.append(fila)
    df = pd.DataFrame(filas)
    df["ticker"] = ticker
    return df


def nivel_deuda(deuda_neta_ebitda: float) -> str:
    if deuda_neta_ebitda <= 0:
        return "Caja neta"
    elif deuda_neta_ebitda <= 1.5:
        return "Poca deuda"
    elif deuda_neta_ebitda <= 3:
        return "Deuda moderada"
    else:
        return "Mucha deuda"


def descargar_datos_fiscal(activos: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    empresas = activos[activos["clase"] == "Acción"].reset_index(drop=True)
    tablas = []
    perfiles = []
    financieros = []
    multiplos = []
    resultados = []
    for i in range(len(empresas)):
        noticias = descargar_noticias(
            empresas.loc[i, "ticker"], empresas.loc[i, "mercado"]
        )
        noticias["isin"] = empresas.loc[i, "isin"]
        noticias["nombre"] = empresas.loc[i, "nombre"]
        tablas.append(noticias)

        perfil = descargar_perfil(empresas.loc[i, "ticker"], empresas.loc[i, "mercado"])
        ratios = descargar_ratios(empresas.loc[i, "ticker"], empresas.loc[i, "mercado"])
        perfil["deuda_patrimonio"] = ratios["deuda_patrimonio"]
        perfil["deuda_neta_ebitda"] = ratios["deuda_neta_ebitda"]
        perfil["nivel_deuda"] = nivel_deuda(ratios["deuda_neta_ebitda"])
        perfil["isin"] = empresas.loc[i, "isin"]
        perfiles.append(perfil)

        datos = descargar_financieros(
            empresas.loc[i, "ticker"], empresas.loc[i, "mercado"]
        )
        datos["isin"] = empresas.loc[i, "isin"]
        financieros.append(datos)
        multiplos.append(
            descargar_multiplos(empresas.loc[i, "ticker"], empresas.loc[i, "mercado"])
        )
        resultados.append(
            descargar_resultados(empresas.loc[i, "ticker"], empresas.loc[i, "mercado"])
        )

    noticias = pd.concat(tablas, ignore_index=True)
    noticias = noticias.sort_values("fecha", ascending=False).reset_index(drop=True)
    perfiles = pd.DataFrame(perfiles)
    noticias.to_csv(DATA_DIR / "noticias.csv", index=False)
    perfiles.to_csv(DATA_DIR / "perfiles.csv", index=False)
    pd.DataFrame(financieros).to_csv(DATA_DIR / "financieros.csv", index=False)
    multiplos = pd.concat(multiplos, ignore_index=True)
    multiplos.to_csv(DATA_DIR / "multiplos.csv", index=False)
    resultados = pd.concat(resultados, ignore_index=True)
    resultados.to_csv(DATA_DIR / "resultados.csv", index=False)
    return noticias, perfiles


def variacion_desde(serie: pd.DataFrame, fecha: pd.Timestamp) -> float:
    anteriores = serie[serie["fecha"] <= fecha]
    if len(anteriores) == 0:
        base = serie["precio"].iloc[0]
    else:
        base = anteriores["precio"].iloc[-1]
    return (serie["precio"].iloc[-1] / base - 1) * 100


def calcular_posiciones(
    validos: pd.DataFrame, activos: pd.DataFrame, precios: pd.DataFrame
) -> pd.DataFrame:
    filas = []
    for i in range(len(activos)):
        isin = activos.loc[i, "isin"]
        ticker = activos.loc[i, "ticker"]
        ops = validos[validos["isin"] == isin]
        compras = ops[ops["tipo"] == "compra"]
        ventas = ops[ops["tipo"] == "venta"]
        dividendos = ops[ops["tipo"] == "dividendo"]

        titulos_comprados = compras["titulos"].sum()
        if titulos_comprados == 0:
            continue
        coste = compras["importe"].sum() + compras["comision"].sum()
        precio_medio = coste / titulos_comprados
        titulos = titulos_comprados - ventas["titulos"].sum()
        realizada = (
            ventas["importe"].sum()
            - ventas["comision"].sum()
            - ventas["titulos"].sum() * precio_medio
        )

        serie = precios[precios["ticker"] == ticker]
        if len(serie) == 0:
            continue
        precio_actual = serie["precio"].iloc[-1]
        manual = activos.loc[i, "clase"] not in clases_fiscal
        if manual:
            variacion_dia = 0
        else:
            variacion_dia = (precio_actual / serie["precio"].iloc[-2] - 1) * 100
        ultima = serie["fecha"].iloc[-1]
        variacion_12m = variacion_desde(serie, ultima - pd.Timedelta(days=365))
        variacion_ytd = variacion_desde(
            serie, pd.Timestamp(ultima.year, 1, 1) - pd.Timedelta(days=1)
        )

        filas.append(
            {
                "isin": isin,
                "ticker": ticker,
                "nombre": activos.loc[i, "nombre"],
                "activo": activos.loc[i, "activo"],
                "clase": activos.loc[i, "clase"],
                "sector": activos.loc[i, "sector"],
                "region": activos.loc[i, "region"],
                "titulos": titulos,
                "precio_medio": precio_medio,
                "precio_actual": precio_actual,
                "variacion_dia": variacion_dia,
                "variacion_12m": variacion_12m,
                "variacion_ytd": variacion_ytd,
                "manual": manual,
                "invertido": titulos * precio_medio,
                "valor": titulos * precio_actual,
                "plusvalia_realizada": realizada,
                "dividendos": dividendos["importe"].sum(),
            }
        )

    posiciones = pd.DataFrame(filas)
    posiciones = posiciones[posiciones["titulos"] > 0].reset_index(drop=True)
    posiciones["plusvalia"] = posiciones["valor"] - posiciones["invertido"]
    posiciones["plusvalia_pct"] = (
        posiciones["plusvalia"] / posiciones["invertido"] * 100
    )
    posiciones["peso"] = posiciones["valor"] / posiciones["valor"].sum() * 100
    return posiciones.sort_values("valor", ascending=False).reset_index(drop=True)


def calcular_evolucion(
    validos: pd.DataFrame, activos: pd.DataFrame, precios: pd.DataFrame
) -> pd.DataFrame:
    tabla = precios.pivot(index="fecha", columns="ticker", values="precio").ffill()
    tabla = tabla[tabla.index >= validos["fecha"].min()]

    valor = []
    aportado = []
    for fecha in tabla.index:
        hasta = validos[validos["fecha"] <= fecha]
        total = 0
        for i in range(len(activos)):
            ops = hasta[hasta["isin"] == activos.loc[i, "isin"]]
            titulos = (
                ops[ops["tipo"] == "compra"]["titulos"].sum()
                - ops[ops["tipo"] == "venta"]["titulos"].sum()
            )
            if titulos > 0:
                total = total + titulos * tabla.loc[fecha, activos.loc[i, "ticker"]]
        compras = hasta[hasta["tipo"] == "compra"]
        ventas = hasta[hasta["tipo"] == "venta"]
        valor.append(total)
        aportado.append(
            compras["importe"].sum()
            + compras["comision"].sum()
            - ventas["importe"].sum()
            + ventas["comision"].sum()
        )

    evolucion = pd.DataFrame()
    evolucion["fecha"] = tabla.index
    evolucion["valor"] = valor
    evolucion["aportado"] = aportado
    return evolucion


def calcular_rentabilidades(evolucion: pd.DataFrame) -> pd.DataFrame:
    df = evolucion.copy()
    rendimientos = [0.0]
    for i in range(1, len(df)):
        flujo = df.loc[i, "aportado"] - df.loc[i - 1, "aportado"]
        anterior = df.loc[i - 1, "valor"]
        if anterior > 0:
            rendimientos.append((df.loc[i, "valor"] - flujo) / anterior - 1)
        else:
            rendimientos.append(0.0)

    acumulado = 1
    maximo = 1
    rentabilidad = []
    drawdown = []
    for r in rendimientos:
        acumulado = acumulado * (1 + r)
        if acumulado > maximo:
            maximo = acumulado
        rentabilidad.append((acumulado - 1) * 100)
        drawdown.append((acumulado / maximo - 1) * 100)

    df["rendimiento"] = rendimientos
    df["rentabilidad"] = rentabilidad
    df["drawdown"] = drawdown
    return df


def rentabilidad_desde(rentabilidades: pd.DataFrame, fecha: pd.Timestamp) -> float:
    df = rentabilidades[pd.to_datetime(rentabilidades["fecha"]) > fecha]
    acumulado = 1
    for r in df["rendimiento"]:
        acumulado = acumulado * (1 + r)
    return (acumulado - 1) * 100


def rentabilidad_mensual(rentabilidades: pd.DataFrame) -> pd.DataFrame:
    df = rentabilidades.copy()
    df["mes"] = pd.to_datetime(df["fecha"]).dt.strftime("%Y-%m")
    filas = []
    for mes in df["mes"].unique():
        datos = df[df["mes"] == mes]
        acumulado = 1
        for r in datos["rendimiento"]:
            acumulado = acumulado * (1 + r)
        filas.append({"mes": mes, "rentabilidad": (acumulado - 1) * 100})
    return pd.DataFrame(filas)


def hay_github() -> bool:
    return (os.getenv("GITHUB_TOKEN") is not None) and (
        os.getenv("GITHUB_REPO_DATOS") is not None
    )


def cabeceras_github() -> dict:
    return {"Authorization": "Bearer " + str(os.getenv("GITHUB_TOKEN"))}


def bajar_de_github(nombre: str) -> None:
    if not hay_github():
        return
    response = requests.get(
        url_github.format(os.getenv("GITHUB_REPO_DATOS"), nombre),
        headers=cabeceras_github(),
    )
    if response.status_code == 200:
        (DATA_DIR / "privado").mkdir(exist_ok=True)
        contenido = base64.b64decode(response.json()["content"])
        (DATA_DIR / "privado" / nombre).write_bytes(contenido)


def subir_a_github(nombre: str) -> None:
    if not hay_github():
        return
    url = url_github.format(os.getenv("GITHUB_REPO_DATOS"), nombre)
    contenido = (DATA_DIR / "privado" / nombre).read_bytes()
    datos = {
        "message": "Actualizar " + nombre,
        "content": base64.b64encode(contenido).decode(),
    }
    response = requests.get(url, headers=cabeceras_github())
    if response.status_code == 200:
        datos["sha"] = response.json()["sha"]
    response = requests.put(url, headers=cabeceras_github(), json=datos)
    if response.status_code not in [200, 201]:
        raise ValueError(f"No se ha podido guardar {nombre} en GitHub")


def borrar_de_github(nombre: str) -> None:
    if not hay_github():
        return
    url = url_github.format(os.getenv("GITHUB_REPO_DATOS"), nombre)
    response = requests.get(url, headers=cabeceras_github())
    if response.status_code == 200:
        datos = {"message": "Borrar " + nombre, "sha": response.json()["sha"]}
        requests.delete(url, headers=cabeceras_github(), json=datos)


def recuperar_datos_privados() -> None:
    for nombre in ficheros_privados:
        bajar_de_github(nombre)


def acumular_operaciones(nuevas: pd.DataFrame) -> int:
    validos, errores = validar_operaciones(nuevas)
    fichero = DATA_DIR / "privado" / "operaciones.csv"
    if fichero.exists():
        anteriores, errores = validar_operaciones(pd.read_csv(fichero))
        validos = pd.concat([anteriores, validos], ignore_index=True)
    validos = validos.drop_duplicates(
        subset=["fecha", "tipo", "isin", "titulos", "precio"]
    )
    validos = validos.sort_values("fecha").reset_index(drop=True)
    (DATA_DIR / "privado").mkdir(exist_ok=True)
    validos.to_csv(fichero, index=False)
    subir_a_github("operaciones.csv")
    return len(validos)


def guardar_precio_manual(isin: str, precio: float) -> None:
    fichero = DATA_DIR / "privado" / "precios_manuales.csv"
    if fichero.exists():
        manuales = pd.read_csv(fichero)
    else:
        manuales = pd.DataFrame(columns=["fecha", "isin", "precio"])
    manuales.loc[len(manuales)] = [
        pd.Timestamp.today().strftime("%Y-%m-%d"),
        isin,
        precio,
    ]
    (DATA_DIR / "privado").mkdir(exist_ok=True)
    manuales.to_csv(fichero, index=False)
    subir_a_github("precios_manuales.csv")


def borrar_datos_privados() -> None:
    for nombre in ficheros_privados:
        fichero = DATA_DIR / "privado" / nombre
        if fichero.exists():
            fichero.unlink()
        borrar_de_github(nombre)


def fichero_operaciones() -> str:
    if (DATA_DIR / "privado" / "operaciones.csv").exists():
        return "privado/operaciones.csv"
    return "operaciones_ejemplo.xlsx"


def descargar_datos(activos: pd.DataFrame) -> None:
    cambio = descargar_cambio()
    descargar_precios_cartera(activos, cambio)
    descargar_precios_modelo(activos, cambio)
    descargar_mercado()
    descargar_indices(cambio)
    descargar_datos_fiscal(activos)


def calcular_datos(fichero: str = "operaciones_ejemplo.xlsx") -> None:
    operaciones = leer_tabla(DATA_DIR / fichero)
    validos, errores = validar_operaciones(operaciones)
    activos = leer_activos(validos)
    precios = pd.read_csv(DATA_DIR / "precios_fiscal.csv", parse_dates=["fecha"])
    precios = pd.concat(
        [precios, precios_manuales(validos, activos)], ignore_index=True
    )
    posiciones = calcular_posiciones(validos, activos, precios)
    evolucion = calcular_evolucion(validos, activos, precios)
    rentabilidades = calcular_rentabilidades(evolucion)

    precios.to_csv(DATA_DIR / "precios.csv", index=False)
    validos.to_csv(DATA_DIR / "operaciones_limpias.csv", index=False)
    posiciones.to_csv(DATA_DIR / "posiciones.csv", index=False)
    rentabilidades.to_csv(DATA_DIR / "evolucion.csv", index=False)
    print("operaciones válidas:", len(validos), "| errores:", len(errores))
    print("posiciones:", len(posiciones), "| días de evolución:", len(evolucion))


def actualizar_datos(fichero: str = "operaciones_ejemplo.xlsx") -> None:
    validos, errores = validar_operaciones(leer_tabla(DATA_DIR / fichero))
    try:
        descargar_datos(leer_activos(validos))
    except Exception as error:
        print("No se han podido descargar los datos de Fiscal AI:", error)
    calcular_datos(fichero)


if __name__ == "__main__":
    actualizar_datos()
