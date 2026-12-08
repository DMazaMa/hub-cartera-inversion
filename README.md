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
| Cartera | Rentabilidad de hoy, de los últimos 12 meses y del año de la cartera y de cada posición, títulos, precio medio, precio actual, valor de mercado, plusvalía en € y %, peso (con selector de columnas y fila de total), grupos de activos que se mueven juntos, volatilidad prevista de la cartera, riesgo que aporta cada activo y noticias. A la derecha, una barra lateral con la composición por posición, clase de activo, sector y región, y la estructura de capital de cada empresa |
| Rentabilidad | Rentabilidad total y del año, volatilidad, máxima caída, comparación con MSCI World, S&P 500 o MSCI España, rentabilidad mensual y drawdown |
| Operaciones | Gráfica de compras, ventas y dividendos por mes con el capital neto aportado acumulado, y registro de compras, ventas, dividendos y comisiones con filtros por fecha, activo y tipo |
| Ficha de activo | Perfil de la empresa con su deuda neta / EBITDA, rentabilidad de hoy, de 12 meses y del año, datos de la posición, histórico de precio con compras y ventas, múltiplos de valoración (P/E, EV/EBITDA, EV/EBIT) y datos de los últimos 12 meses (ingresos, gastos operativos, EBITDA, EBIT, beneficio neto, capex, flujo de caja libre), últimos resultados trimestrales, evolución del P/E y del EV/EBITDA frente al precio, volatilidad prevista de las 21 sesiones siguientes con su rango y su error en la validación, y noticias. En los fondos sin datos, aviso y casilla para meter el precio a mano |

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

- **17 acciones:** ROVI, Iberdrola, Inditex, Santander, ASM International, ASML, Pfisterer, SAP, LVMH, Novo Nordisk, Amazon, Microsoft, NVIDIA, Alphabet, JPMorgan, Coca-Cola y STERIS.
- **2 ETFs:** iShares MSCI World y iShares Core S&P 500, con compras periódicas.
- **1 fondo de gestión activa:** Arbarin SICAV, con su valor liquidativo mensual metido a mano.
- 131 operaciones entre 2024 y 2026, con compras, ventas, dividendos y comisiones. Los precios de las operaciones están en euros.

Los extractos reales van en `data/privado/`, que está en el `.gitignore`.

## Guardado de las operaciones

La cartera se sube en cualquier momento con el botón **Subir cartera** de la barra superior (Excel o CSV con las columnas Fecha, Tipo, ISIN, Activo, Titulos, Precio y Comision). Cada extracto se suma a las operaciones que ya había, quitando las repetidas, y se guarda en tres sitios:

- En el servidor, en `data/privado/`, que no se sube al repositorio.
- En el navegador, con un `dcc.Store` de tipo `local`. Si Render reinicia la app (en el plan gratuito pasa cada vez que se duerme), al volver a abrirla el navegador manda la cartera guardada, la app la recalcula y recarga la página. Así la cartera sigue ahí en las siguientes sesiones sin configurar nada.
- En un repositorio privado de GitHub a través de su API, si está configurado. Sirve para tener la misma cartera en varios dispositivos. Este repositorio es público, así que los datos personales nunca se guardan aquí.

Para el repositorio de GitHub hacen falta dos variables de entorno: `GITHUB_TOKEN` (un token con permiso de lectura y escritura sobre el contenido del repositorio privado) y `GITHUB_REPO_DATOS` (por ejemplo, `usuario/hub-cartera-datos`). Sin ellas, la cartera se guarda en el servidor y en el navegador.

## Pipeline de procesamiento

Sigo el esquema visto en clase: datos → limpieza → KPIs → modelo → visualización.

1. **Ingesta** (`src/etl.py`). Lectura del extracto con una función única de carga para CSV, JSON y Excel. Descarga de precios, perfiles y noticias desde la API de Fiscal AI con `requests`. Si el extracto trae un ISIN que no está en `data/activos.csv`, se añade solo como fondo con precio manual.
2. **Validación y limpieza** con pandas. Normalización de columnas, conversión de tipos con `to_numeric(errors="coerce")` y `to_datetime`, eliminación de duplicados, separación de filas válidas y erróneas. Los precios en dólares se pasan a euros con el tipo de cambio de FXE.
3. **Cálculo de KPIs.** Posiciones y precio medio, valor de mercado, plusvalías realizadas y latentes, dividendos y pesos. Uso `groupby` para la composición y series temporales para la rentabilidad acumulada (ponderada en el tiempo, descontando las aportaciones), la volatilidad y el drawdown.
4. **Exportación.** Los datos limpios y los resúmenes se guardan en CSV. Al arrancar, la app enseña los últimos CSV guardados y en segundo plano (`threading`) descarga los datos, recalcula la cartera y reentrena los modelos. Así arranca al momento aunque el servidor gratuito de Render sea lento.
5. **Visualización** (`src/graphics.py` y `app.py`). Gráficas Plotly y tablas en Dash con callbacks y componentes core (botones, dropdowns, date pickers y checklists) para moverse entre secciones y filtrar por activo, periodo o tipo de operación.

## Modelo de predicción

El modelo está en `src/model.py` y sigue el patrón del curso: cargar datos → DataFrame → X/y → fit → métricas en test → guardar con `joblib` → servir en Dash.

### Volatilidad de las 21 sesiones siguientes

- **Datos.** Precios diarios en euros desde 2005 de cada acción y ETF (`data/precios_modelo.csv`), series de mercado de Fiscal AI (`data/mercado.csv`): S&P 500 (SPY), Euro Stoxx 50 (FEZ) y los ETFs de futuros del VIX a 1 y 5 meses (VIXY y VIXM), y las fechas de publicación de resultados de cada empresa (`data/resultados.csv`).
- **Variables** (en logaritmos):
  - Del activo: volatilidad de 5, 21, 63, 126, 252 y 504 sesiones, volatilidad exponencial, volatilidad sin saltos (producto de rendimientos consecutivos), volatilidad de las caídas, rentabilidad de 21 y 63 sesiones y su volatilidad media histórica y de 3 años.
  - Del mercado: volatilidad del S&P 500 y del Euro Stoxx, variación de los futuros del VIX y diferencia entre el de 1 mes y el de 5 meses (forma de la curva).
  - Resultados: si se esperan resultados en las 21 sesiones siguientes (por el ciclo de publicación de cada empresa) y si los hubo en el último mes.
  - Una columna por activo (`get_dummies`) para recoger el nivel de riesgo propio de cada uno.
- **Modelo.** Una única regresión lineal (`LinearRegression`) para todos los activos a la vez. Así aprende de más de 40.000 días en lugar de 1.000 por activo. El objetivo es el logaritmo de la volatilidad de las 21 sesiones siguientes.
- **Validación.** Mes a mes desde enero de 2019: cada mes se entrena con los datos anteriores (dejando 45 días de margen para que el objetivo no se solape con el mes evaluado) y se predice ese mes. Es lo mismo que hace la app al arrancar, sin mirar el futuro. El rango del 80 % sale de los percentiles 10 y 90 de los errores en entrenamiento.

Probé también ElasticNet, Ridge, RandomForest y GradientBoosting con las mismas variables. Los lineales dan el mismo resultado y los de árboles salen peores, así que me quedo con la regresión lineal.

### Diversificación

- **Grupos.** Clustering jerárquico (`AgglomerativeClustering`, enlace medio) sobre 1 − correlación de las rentabilidades semanales en euros de los últimos 5 años. Antes quito a cada activo el movimiento común con el S&P 500 (su beta por el rendimiento del índice): si no, todo se mueve con el mercado y el clustering solo separa los defensivos del resto. El número de grupos lo elijo con el silhouette score. Uso rentabilidades semanales porque las bolsas de Madrid y Nueva York cierran a horas distintas. Cada grupo toma el nombre del sector que más se repite en él.
- **Validación.** Cada año desde 2013 agrupo con los 5 años anteriores y miro la correlación de los 3 años siguientes dentro de cada grupo y entre grupos, y si los grupos coinciden con los del año anterior (adjusted Rand index).
- **Riesgo de la cartera.** Combino la volatilidad prevista de cada activo con la matriz de correlaciones y los pesos actuales para sacar la volatilidad prevista de la cartera y el riesgo que aporta cada activo y cada grupo. El ratio de diversificación es la suma de las volatilidades por su peso entre la volatilidad de la cartera.

Probé también K-Means sobre rentabilidad y volatilidad, PCA de los rendimientos y el clustering sobre las correlaciones sin quitar el mercado. Con PCA el silhouette sube a 0,6, pero los grupos se sostienen peor en los años siguientes, así que lo descarté.

### Resultados con la cartera de ejemplo

Validación de 2019 a 2026 en los 19 activos con precio diario:

| | Modelo | Sin modelo (se repite la del mes anterior) |
| --- | --- | --- |
| Error medio (MAE) | 7,32 p.p. | 9,84 p.p. |
| R² con todos los activos | 0,41 | 0,08 |
| R² con todos los activos, en logaritmos | 0,53 | – |
| R² medio por activo (sin Pfisterer) | 0,16 | −0,33 |
| Acierto de si sube o baja | 72 % | – |
| Volatilidad real dentro del rango del 80 % | 79 % | – |

- El error baja en los 19 activos. Por ejemplo, en Inditex pasa de 8,10 a 5,71 puntos (R² 0,25) y en JPMorgan de 8,75 a 6,92 (R² 0,27). ROVI es el más difícil (R² −0,07): su volatilidad depende sobre todo de noticias propias. Pfisterer solo tiene un año de validación porque salió a bolsa en mayo de 2025.
- **Techo del R².** La volatilidad de 21 sesiones se mide con solo 21 rendimientos y tiene mucho ruido. Si divido cada mes en sesiones pares e impares y comparo las dos mitades, la fiabilidad media de la medida es 0,68: es el R² que tendría un modelo que conociera exactamente la volatilidad de ese mes. El modelo llega a 0,41, y lo que falta son sobre todo sustos que nadie puede prever (marzo de 2020, abril de 2025). Probé también RandomForest, HistGradientBoosting, una media de lineal y árboles y el horizonte de 63 sesiones, y ninguno mejora a la regresión lineal.
- **Clustering.** El silhouette elige 6 grupos (0,17): semiconductores (ASML, ASM International y NVIDIA), grandes tecnológicas (Amazon, Microsoft, Alphabet y SAP), consumo y bancos (Inditex, LVMH, Santander y JPMorgan), índices y defensivos (los dos ETFs, STERIS y Coca-Cola), salud y eléctricas (ROVI, Novo Nordisk e Iberdrola) y Pfisterer. El silhouette es bajo porque las correlaciones entre acciones son moderadas, pero los grupos se cumplen: en los 3 años siguientes la correlación media dentro de cada grupo es 0,50 y entre grupos 0,31, y de un año a otro coinciden con un índice de Rand de 0,79.
- **Riesgo de la cartera.** Los semiconductores son el 16 % del peso con precio diario y el 36 % del riesgo: ASML pesa un 8 % y aporta un 17 %. La volatilidad prevista de la cartera a 21 sesiones es del 15,6 %, con un ratio de diversificación de 1,61, y desde 2019 se equivoca de media 4,77 puntos, frente a 6,05 sin modelo.
- Los fondos con precio manual no entran en los modelos porque no tienen precio diario.

Los modelos se reentrenan en segundo plano al arrancar la app (o con `python -m src.model`) y el de volatilidad se guarda en `models/volatilidad.joblib`.

El modelo da una estimación de riesgo y no una recomendación de inversión.

## Consulta cartera

El botón **Consulta cartera**, abajo a la derecha, abre un chat para preguntar por la cartera o por cualquier empresa. Está en `src/chat.py`:

- Usa el SDK oficial de Anthropic con el modelo `claude-opus-5-5`. Si el modelo rechaza una pregunta, la API la reintenta sola con otro modelo (parámetro `fallbacks`).
- Tiene cinco herramientas de solo lectura que llaman a las funciones de `src/etl.py`: la cartera (posiciones, volatilidad prevista y grupo de cada activo), el perfil de una empresa, sus datos financieros, sus noticias y sus precios. Sirven también para empresas que no están en la cartera.
- El bucle es sencillo: se manda la pregunta, y mientras Claude pida herramientas se ejecutan y se le devuelven los resultados, con un máximo de 5 rondas.
- Las instrucciones le limitan a preguntas de finanzas, mercados, empresas o la cartera. A cualquier otra cosa responde que solo puede contestar preguntas sobre finanzas o sobre la cartera. Tampoco dice qué comprar o vender.
- La conversación se guarda en la sesión del navegador y se mandan como mucho los 9 últimos mensajes.

Necesita la variable de entorno `ANTHROPIC_API_KEY`, en el `.env` en local y en las variables de entorno de Render. Sin ella el chat avisa de que no puede responder y el resto de la app funciona igual.

## Tecnologías

| Uso | Tecnología |
| --- | --- |
| Lenguaje | Python 3.12 |
| Entorno | venv y python-dotenv |
| Datos | pandas, NumPy, openpyxl y requests |
| Fuentes externas | API de Fiscal AI |
| Visualización | Plotly y Dash |
| Modelos | scikit-learn y joblib |
| Consulta cartera | SDK de Anthropic (`anthropic`) |
| Despliegue | Render con gunicorn |
| Versionado | Git y GitHub |

## Estructura del proyecto

```plaintext
hub-cartera-inversion/
│
├── src/
│   ├── __init__.py
│   ├── chat.py          # Consulta cartera con Claude y herramientas
│   ├── etl.py           # Carga, limpieza y cálculo de KPIs
│   ├── graphics.py      # Gráficas Plotly
│   └── model.py         # Entrenamiento e inferencia de modelos
│
├── assets/
│   └── style.css        # Estilo de la app y del móvil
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

Al arrancar, la app descarga los datos y entrena los modelos en segundo plano. También se puede hacer a mano:

```bash
python -m src.etl
python -m src.model
```

Para cargar otra cartera, se sube el Excel de operaciones con el botón Subir cartera de la barra superior. Se guarda en `data/privado/`, que no se sube al repositorio, y en el repositorio privado de GitHub si está configurado.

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
| 9. Chat | Chat sobre la cartera con Claude y las funciones de Fiscal AI como herramientas | Hecho |
| 10. Cierre | Documentación y presentación final | En curso |

## Aviso

Esta aplicación es una herramienta de seguimiento y análisis. No constituye asesoramiento financiero.

## Autor

Diego Luis de Mazarredo Martín, 5º GITT + BA
