# Hub de Cartera de Inversión

Trabajo final de la asignatura **Desarrollo de Aplicaciones para la Visualización de Datos (DAVD)**.

Aplicación en Python para el seguimiento centralizado de la cartera personal de inversión. Reúne en un único cuadro de mando las posiciones, las operaciones, la composición y las rentabilidades de la cartera, y una ficha por cada activo con su histórico, sus noticias y su riesgo estimado. Todos los datos de mercado salen de la API de Fiscal AI.

**App desplegada:** https://hub-cartera-inversion.onrender.com

La primera visita puede tardar unos segundos porque el plan gratuito de Render apaga la app cuando nadie la usa.

## Descripción

Invertir el capital personal es probablemente la decisión financiera más responsable que puede tomar alguien. Aun así, mucha gente no lo hace por la barrera de acceso. Le parece complicado, no sabe cómo seguir lo que tiene o la información está repartida en demasiados sitios.

Quien ya invierte tiene los movimientos en el bróker (por ejemplo, MyInvestor), los precios en Yahoo Finance, los resultados y hechos relevantes en la CNMV y en las webs de relación con inversores, y las noticias en otros medios. Las apps de los brókers enseñan el saldo y poco más.

Con este proyecto quiero construir un hub único donde cualquier persona pueda cargar sus inversiones y seguir su cartera en un solo sitio, con gráficas y tablas interactivas como las que hacemos en el curso. El usuario importa el extracto de operaciones que descarga de su bróker y la app calcula automáticamente posiciones, plusvalías y rentabilidades. Además añade las noticias de cada posición y un modelo de predicción del riesgo. La idea es que sea una herramienta útil y también un incentivo para que más gente se anime a invertir.

## Objetivos

- Centralizar en un único hub toda la información de la cartera personal.
- Importar las operaciones desde el extracto de MyInvestor y calcular posiciones, precio medio, plusvalías, dividendos y rentabilidad por posición y de la cartera completa.
- Analizar la composición de la cartera por sector, región y clase de activo.
- Mostrar la rentabilidad histórica frente a un índice de referencia y frente al capital aportado.
- Tener una ficha por activo con su histórico, sus datos principales y sus noticias.
- Estimar el riesgo de cada posición y agrupar las posiciones por perfil con modelos de scikit-learn.
- Desplegar la aplicación en Render para que sea accesible desde cualquier sitio, también desde el móvil.
- Reducir la barrera de acceso a la inversión con una herramienta clara y visual.

## Usuarios

- **Inversor particular** que ya invierte y quiere seguir su cartera sin hojas de cálculo.
- **Persona que todavía no invierte** y necesita una herramienta sencilla que le quite el miedo a empezar.

## Páginas de la aplicación

La página de inicio funciona como menú. Desde ella se entra a cada sección con botones.

| Página | Contenido |
| --- | --- |
| Inicio | Cinta con lo que sube o baja cada posición en el día, subida del extracto de operaciones, resumen de la cartera, botones a cada sección y últimas noticias |
| Cartera | Rentabilidad de hoy, de los últimos 12 meses y del año de la cartera y de cada posición, títulos, precio medio, precio actual, valor de mercado, plusvalía en € y %, peso (con selector de columnas y fila de total), grupos de activos que se mueven juntos y noticias. A la derecha, una barra lateral con la composición por posición, clase de activo, sector y región, y la estructura de capital de cada empresa |
| Rentabilidad | Rentabilidad total y del año, volatilidad, máxima caída, comparación con MSCI World, S&P 500 o MSCI España, rentabilidad mensual y drawdown |
| Operaciones | Gráfica de compras, ventas y dividendos por mes con el capital neto aportado acumulado, y registro de compras, ventas, dividendos y comisiones con filtros por fecha, activo y tipo |
| Ficha de activo | Perfil de la empresa con su deuda neta / EBITDA, rentabilidad de hoy, de 12 meses y del año, datos de la posición, histórico de precio con compras y ventas, múltiplos de valoración (P/E, EV/EBITDA, EV/EBIT) y datos de los últimos 12 meses (ingresos, gastos operativos, EBITDA, EBIT, beneficio neto, capex, flujo de caja libre), últimos resultados trimestrales, evolución del P/E y del EV/EBITDA frente al precio, volatilidad prevista del mes siguiente y noticias. En los fondos sin datos, aviso y casilla para meter el precio a mano |

## Capturas

| Inicio | Móvil |
| --- | --- |
| ![Inicio](capturas/inicio.png) | ![Móvil](capturas/movil.png) |

| Cartera | Rentabilidad |
| --- | --- |
| ![Cartera](capturas/cartera.png) | ![Rentabilidad](capturas/rentabilidad.png) |

| Operaciones | Ficha de activo |
| --- | --- |
| ![Operaciones](capturas/operaciones.png) | ![Ficha de activo](capturas/ficha.png) |

## Fuentes de datos

- **Operaciones del usuario.** MyInvestor no ofrece una API pública, así que la conexión se hace importando el extracto en Excel que se descarga desde su web, en la consulta de operaciones de cada tipo de producto (fondos, acciones y ETF).
- **Precios, datos de empresa y noticias.** API de Fiscal AI:
  - Acciones: precios diarios (`v3/company/stock-prices`), perfil de la empresa y noticias.
  - ETFs: precios diarios (`v1/fund/prices`). Solo tiene ETFs americanos, que cotizan en dólares.
  - Tipo de cambio: Fiscal AI no lo da, así que uso el ETF FXE, que sigue al euro. Cada participación equivale a unos 92 €, y su precio entre 92 da los dólares que vale un euro. Así paso a euros los ETFs y las acciones que Fiscal AI da en dólares (Amazon, Microsoft y STERIS).
  - Fondos de inversión: Fiscal AI no los cubre. Su precio sale de las propias operaciones y de los precios metidos a mano en `data/precios_manuales.csv` o desde la ficha del fondo en la app.
  - Si la API no responde, la app usa la última copia guardada en `data/`.

Al principio usaba Yahoo Finance para los precios, pero lo quité porque no es una forma muy lícita de extraer información: no tiene API oficial y se usa la dirección interna de su web.

## Datos de ejemplo

Para probar la app sin subir datos personales uso `data/operaciones_ejemplo.xlsx`, una cartera sintética con precios reales de cierre:

- **7 acciones:** ROVI, Iberdrola, Inditex, ASM International, Amazon, Microsoft y STERIS.
- **2 ETFs:** iShares MSCI World y iShares Core S&P 500, con compras periódicas.
- **1 fondo de gestión activa:** Arbarin SICAV, con su valor liquidativo mensual metido a mano.
- 92 operaciones entre 2024 y 2026, con compras, ventas, dividendos y comisiones. Los precios de las operaciones están en euros.

Los extractos reales van en `data/privado/`, que está en el `.gitignore`.

## Guardado de las operaciones

Cada extracto que se sube desde la app se suma a las operaciones que ya había, quitando las repetidas. Las operaciones y los precios metidos a mano se guardan en `data/privado/` y, además, en un repositorio privado de GitHub a través de su API. Así no se pierden cuando Render reinicia la app, que en el plan gratuito pasa cada vez que se duerme. Este repositorio es público, así que los datos personales nunca se guardan aquí.

Para activarlo hacen falta dos variables de entorno: `GITHUB_TOKEN` (un token con permiso de lectura y escritura sobre el contenido del repositorio privado) y `GITHUB_REPO_DATOS` (por ejemplo, `usuario/hub-cartera-datos`). Sin ellas, los datos se guardan solo en el disco del servidor.

## Pipeline de procesamiento

Sigo el esquema visto en clase: datos → limpieza → KPIs → modelo → visualización.

1. **Ingesta** (`src/etl.py`). Lectura del extracto con una función única de carga para CSV, JSON y Excel. Descarga de precios, perfiles y noticias desde la API de Fiscal AI con `requests`. Si el extracto trae un ISIN que no está en `data/activos.csv`, se añade solo como fondo con precio manual.
2. **Validación y limpieza** con pandas. Normalización de columnas, conversión de tipos con `to_numeric(errors="coerce")` y `to_datetime`, eliminación de duplicados, separación de filas válidas y erróneas. Los precios en dólares se pasan a euros con el tipo de cambio de FXE.
3. **Cálculo de KPIs.** Posiciones y precio medio, valor de mercado, plusvalías realizadas y latentes, dividendos y pesos. Uso `groupby` para la composición y series temporales para la rentabilidad acumulada (ponderada en el tiempo, descontando las aportaciones), la volatilidad y el drawdown.
4. **Exportación.** Los datos limpios y los resúmenes se guardan en CSV. La app los recalcula sola cada vez que arranca: descarga los datos, calcula la cartera y entrena los modelos.
5. **Visualización** (`src/graphics.py` y `app.py`). Gráficas Plotly y tablas en Dash con callbacks y componentes core (botones, dropdowns, date pickers y checklists) para moverse entre secciones y filtrar por activo, periodo o tipo de operación.

## Modelo de predicción

El modelo está en `src/model.py` y sigue el patrón del curso: cargar datos → DataFrame → X/y → split → fit → métricas en test → guardar con `joblib` → servir en Dash.

- **Regresión de riesgo.** Predigo la volatilidad del mes siguiente de cada posición a partir de rendimientos y volatilidades pasadas en ventanas móviles. Uso ElasticNet y lo evalúo con MSE, RMSE, MAE y R². El split respeta el orden temporal para evitar fuga de información. Se ve en la ficha de cada activo.
- **Diversificación.** Agrupo los activos que se mueven juntos con clustering jerárquico (`AgglomerativeClustering`) sobre la matriz de correlaciones de sus rentabilidades semanales de los últimos 5 años, usando 1 − correlación como distancia. El número de grupos lo elijo con el silhouette score. Uso rentabilidades semanales porque las bolsas de Madrid y Nueva York cierran a horas distintas y con datos diarios las correlaciones salen más bajas de lo que son. Se ve en la página de cartera. Al principio usaba K-Means sobre rentabilidad y volatilidad, pero dos activos con el mismo riesgo pueden moverse de forma muy distinta, y eso es lo que dice si una cartera está diversificada.

Resultados con la cartera de ejemplo:

- **ElasticNet.** En los 9 activos con precio diario el error medio (MAE) en test es menor que el de suponer que la volatilidad del mes siguiente será igual que la del último mes. Por ejemplo, en Amazon baja de 13,28 a 9,24 puntos. El R² en test es bajo porque el periodo de test (desde mediados de 2025) fue más tranquilo que el de entrenamiento.
- **Clustering jerárquico.** El silhouette elige 2 grupos (0,29): uno con los dos ETFs, Amazon, Microsoft, ASM International y STERIS (correlación media 0,48) y otro con ROVI, Iberdrola e Inditex (0,23). Los ETFs ya llevan dentro Amazon y Microsoft, así que esa parte de la cartera diversifica poco.
- Los fondos con precio manual no entran en los modelos porque no tienen precio diario.

Los modelos se reentrenan al arrancar la app (o con `python -m src.model`) y se guardan en `models/`.

El modelo da una estimación de riesgo y no una recomendación de inversión.

## Tecnologías

| Uso | Tecnología |
| --- | --- |
| Lenguaje | Python 3.12 |
| Entorno | venv y python-dotenv |
| Datos | pandas, NumPy, openpyxl y requests |
| Fuentes externas | API de Fiscal AI |
| Visualización | Plotly y Dash |
| Modelos | scikit-learn y joblib |
| Despliegue | Render con gunicorn |
| Versionado | Git y GitHub |

## Estructura del proyecto

```plaintext
hub-cartera-inversion/
│
├── src/
│   ├── __init__.py
│   ├── etl.py           # Carga, limpieza y cálculo de KPIs
│   ├── graphics.py      # Gráficas Plotly
│   └── model.py         # Entrenamiento e inferencia de modelos
│
├── assets/
│   └── style.css        # Estilo mínimo para el móvil
│
├── data/                # Datos de ejemplo y ficheros generados
├── models/              # Modelos entrenados (joblib)
├── app.py               # Aplicación Dash principal
├── requirements.txt     # Dependencias de Python
├── Procfile             # Comando de inicio en Render
├── render.yaml          # Configuración de Render
├── runtime.txt          # Versión de Python
├── .env.example         # Variables de entorno necesarias
├── .gitignore
└── README.md
```

## Instalación y ejecución en local

```bash
git clone https://github.com/DMazaMa/hub-cartera-inversion.git
cd hub-cartera-inversion

python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install --upgrade pip
pip install -r requirements.txt

cp .env.example .env        # y escribir la clave de Fiscal AI en .env

python app.py
```

La app queda disponible en http://127.0.0.1:8050/

La API de Fiscal AI necesita una clave. Va en el fichero `.env`, que está en el `.gitignore` y nunca se sube al repositorio. Sin clave la app funciona igual con los últimos datos guardados.

Al arrancar, la app descarga los datos y entrena los modelos. También se puede hacer a mano:

```bash
python -m src.etl
python -m src.model
```

Para cargar otra cartera, se sube el Excel de operaciones desde la página de inicio. Se guarda en `data/privado/`, que no se sube al repositorio, y en el repositorio privado de GitHub si está configurado.

## Despliegue

La aplicación se despliega en Render conectando el repositorio de GitHub. Render instala las dependencias con `pip install -r requirements.txt` y arranca la app con `gunicorn app:server`, usando el objeto `server` que expone Dash. La clave de Fiscal AI se añade como variable de entorno `FISCAL_API_KEY` del servicio en Render.

URL pública: https://hub-cartera-inversion.onrender.com

## Plan de trabajo

| Fase | Tareas | Estado |
| --- | --- | --- |
| 1. Preparación | Repositorio, estructura de carpetas, `.gitignore` y plantilla de despliegue en Render | Hecho |
| 2. Datos | Lectura del extracto, y precios, datos y noticias de Fiscal AI | Hecho |
| 3. KPIs | Posiciones, plusvalías, rentabilidades y composición | Hecho |
| 4. Dashboard | Inicio con menú y cinta de cotizaciones, Cartera con composición lateral, Rentabilidad y Operaciones | Hecho |
| 5. Ficha de activo | Histórico, datos de la empresa y noticias | Hecho |
| 6. Modelos | Volatilidad del mes siguiente y agrupación de los activos que se mueven juntos | Hecho |
| 7. Despliegue | Despliegue en Render, adaptación al móvil y pruebas | Hecho |
| 8. Ampliación | Subida del extracto y precio manual de los fondos desde la app (`dcc.Upload` y `dcc.Input`), guardado en GitHub y estructura de capital | Hecho |
| 9. Chat | Chat sobre la cartera con Claude y las funciones de Fiscal AI como herramientas | Pendiente |
| 10. Cierre | Documentación y presentación final | En curso |

## Aviso

Esta aplicación es una herramienta de seguimiento y análisis. No constituye asesoramiento financiero.

## Autor

Diego Luis de Mazarredo Martín, 5º GITT + BA
