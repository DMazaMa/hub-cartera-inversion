# Hub de Cartera de Inversión

Trabajo final de la asignatura **Desarrollo de Aplicaciones para la Visualización de Datos (DAVD)**.

Aplicación en Python para el seguimiento centralizado de la cartera personal de inversión. Reúne en un único cuadro de mando las posiciones, las operaciones, la composición y las rentabilidades de la cartera, y una ficha por cada activo con su histórico, sus noticias y su riesgo estimado.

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
| Inicio | Cinta con lo que sube o baja cada posición en el día, resumen de la cartera, botones a cada sección y últimas noticias |
| Cartera | Títulos, precio medio, precio actual, valor de mercado, plusvalía en € y %, peso de cada posición y noticias de la cartera |
| Composición | Peso de cada posición, reparto por clase de activo, sector y región, y grupos de riesgo con K-Means |
| Rentabilidad | Rentabilidad total y del año, volatilidad, máxima caída, comparación con MSCI World, S&P 500 o IBEX 35, rentabilidad mensual y drawdown |
| Operaciones | Registro de compras, ventas, dividendos y comisiones con filtros por fecha, activo y tipo |
| Ficha de activo | Perfil de la empresa, datos de la posición, histórico de precio con compras y ventas, volatilidad prevista del mes siguiente y noticias |

## Capturas

| Inicio | Móvil |
| --- | --- |
| ![Inicio](capturas/inicio.png) | ![Móvil](capturas/movil.png) |

| Cartera | Rentabilidad |
| --- | --- |
| ![Cartera](capturas/cartera.png) | ![Rentabilidad](capturas/rentabilidad.png) |

| Composición | Ficha de activo |
| --- | --- |
| ![Composición](capturas/composicion.png) | ![Ficha de activo](capturas/ficha.png) |

## Fuentes de datos

- **Operaciones del usuario.** MyInvestor no ofrece una API pública, así que la conexión se hace importando el extracto en Excel que se descarga desde su web, en la consulta de operaciones de cada tipo de producto (fondos, acciones y ETF).
- **Precios.** Yahoo Finance para el histórico de precios de acciones, ETF y fondos. Es gratuito y no necesita clave.
- **Datos de empresa y noticias.** API de Fiscal AI para el perfil de cada empresa y sus noticias. Solo cubre empresas cotizadas, así que los fondos no tienen noticias. Si la API no responde, la app usa la última copia guardada en `data/noticias.csv`.

## Datos de ejemplo

Para probar la app sin subir datos personales uso `data/operaciones_ejemplo.xlsx`, una cartera sintética con precios reales de cierre de Yahoo Finance:

- **5 acciones:** Santander, BBVA, Iberdrola, Inditex y Repsol.
- **2 fondos indexados:** Vanguard Global Stock Index y Vanguard U.S. 500 Stock Index, con aportaciones mensuales.
- **1 fondo de gestión activa:** Arbarin SICAV.
- 89 operaciones entre 2024 y 2026, con compras, ventas, dividendos y comisiones.

Los extractos reales van en `data/privado/`, que está en el `.gitignore`.

## Pipeline de procesamiento

Sigo el esquema visto en clase: datos → limpieza → KPIs → modelo → visualización.

1. **Ingesta** (`src/etl.py`). Lectura del extracto de MyInvestor con una función única de carga para CSV, JSON y Excel. Descarga de precios desde Yahoo Finance y de datos de empresa y noticias desde la API de Fiscal AI con `requests`.
2. **Validación y limpieza** con pandas. Normalización de columnas, conversión de tipos con `to_numeric(errors="coerce")` y `to_datetime`, eliminación de duplicados, separación de filas válidas y erróneas. Todos los activos de la cartera cotizan en euros.
3. **Cálculo de KPIs.** Posiciones y precio medio, valor de mercado, plusvalías realizadas y latentes, dividendos y pesos. Uso `groupby` para la composición y series temporales para la rentabilidad acumulada (ponderada en el tiempo, descontando las aportaciones), la volatilidad y el drawdown.
4. **Exportación.** Los datos limpios y los resúmenes se guardan en CSV y se regeneran con `python -m src.etl`.
5. **Visualización** (`src/graphics.py` y `app.py`). Gráficas Plotly y tablas en Dash con callbacks y componentes core (botones, dropdowns, date pickers y checklists) para moverse entre secciones y filtrar por activo, periodo o tipo de operación.

## Modelo de predicción

El modelo está en `src/model.py` y sigue el patrón del curso: cargar datos → DataFrame → X/y → split → fit → métricas en test → guardar con `joblib` → servir en Dash.

- **Regresión de riesgo.** Predigo la volatilidad del mes siguiente de cada posición a partir de rendimientos y volatilidades pasadas en ventanas móviles. Uso ElasticNet y lo evalúo con MSE, RMSE, MAE y R². El split respeta el orden temporal para evitar fuga de información. Se ve en la ficha de cada activo.
- **Clustering de posiciones.** Agrupo los activos según su perfil de rentabilidad y riesgo con K-Means, eligiendo el número de grupos con el método del codo y el silhouette score. Así se ve si la diversificación es real o solo aparente. Se ve en la página de composición.

Resultados con la cartera de ejemplo:

- **ElasticNet.** En los 8 activos el error medio (MAE) en test es menor que el de suponer que la volatilidad del mes siguiente será igual que la del último mes. Por ejemplo, en BBVA baja de 7,55 a 5,64 puntos. El R² en test es bajo porque el periodo de test (desde mediados de 2025) fue mucho más tranquilo que el de entrenamiento.
- **K-Means.** Con el método del codo elijo 3 grupos (silhouette = 0,47): riesgo bajo (los tres fondos), riesgo medio (Iberdrola e Inditex) y riesgo alto (Santander, BBVA y Repsol).

Los modelos se reentrenan con `python -m src.model` y se guardan en `models/`.

El modelo da una estimación de riesgo y no una recomendación de inversión.

## Tecnologías

| Uso | Tecnología |
| --- | --- |
| Lenguaje | Python 3.12 |
| Entorno | venv y python-dotenv |
| Datos | pandas, NumPy, openpyxl y requests |
| Fuentes externas | Yahoo Finance y API de Fiscal AI |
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

La API de Fiscal AI necesita una clave. Va en el fichero `.env`, que está en el `.gitignore` y nunca se sube al repositorio. Sin clave la app funciona igual con las noticias guardadas.

Para regenerar los datos y los modelos:

```bash
python -m src.etl
python -m src.model
```

## Despliegue

La aplicación se despliega en Render conectando el repositorio de GitHub. Render instala las dependencias con `pip install -r requirements.txt` y arranca la app con `gunicorn app:server`, usando el objeto `server` que expone Dash. La clave de Fiscal AI se añade como variable de entorno `FISCAL_API_KEY` del servicio en Render.

URL pública: https://hub-cartera-inversion.onrender.com

## Plan de trabajo

| Fase | Tareas | Estado |
| --- | --- | --- |
| 1. Preparación | Repositorio, estructura de carpetas, `.gitignore` y plantilla de despliegue en Render | Hecho |
| 2. Datos | Lectura del extracto, precios de Yahoo Finance y datos y noticias de Fiscal AI | Hecho |
| 3. KPIs | Posiciones, plusvalías, rentabilidades y composición | Hecho |
| 4. Dashboard | Inicio con menú y cinta de cotizaciones, Cartera, Composición, Rentabilidad y Operaciones | Hecho |
| 5. Ficha de activo | Histórico, datos de la empresa y noticias | Hecho |
| 6. Modelos | Volatilidad del mes siguiente y agrupación de posiciones con K-Means | Hecho |
| 7. Despliegue | Despliegue en Render, adaptación al móvil y pruebas | Hecho |
| 8. Ampliación | Chat de IA sobre la cartera | Descartado por tiempo |
| 9. Cierre | Documentación y presentación final | En curso |

## Aviso

Esta aplicación es una herramienta de seguimiento y análisis. No constituye asesoramiento financiero.

## Autor

Diego Luis de Mazarredo Martín, 5º GITT + BA
