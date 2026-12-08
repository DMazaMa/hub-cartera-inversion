# Datos

Ficheros de datos que usa la aplicación.

| Fichero | Origen | Uso |
| --- | --- | --- |
| `privado/operaciones.csv` | Operaciones subidas desde la app, acumuladas; copia en un repositorio privado de GitHub | Compras, ventas y dividendos de la cartera |
| `privado/precios_manuales.csv` | Precios metidos desde la ficha de un fondo; copia en GitHub | Precios de los fondos que no están en Fiscal AI |
| `operaciones_ejemplo.xlsx` | Cartera sintética con precios reales de cierre: 7 acciones, 2 ETFs y la SICAV Arbarin | Probar la app sin datos personales |
| `activos.csv` | Hecho a mano; los ISIN nuevos del extracto se añaden solos | Ticker y mercado de Fiscal AI, clase, sector y región de cada ISIN |
| `precios_manuales.csv` | Hecho a mano o desde la ficha del fondo en la app | Precios de los fondos que no están en Fiscal AI |
| `precios_fiscal.csv` e `indices.csv` | Fiscal AI, pasados a euros | Precios diarios de acciones, ETFs e índices |
| `precios_modelo.csv` | Fiscal AI, pasados a euros | Precios diarios desde 2005 para entrenar los modelos |
| `mercado.csv` | Fiscal AI | S&P 500 (SPY), Euro Stoxx 50 (FEZ) y futuros del VIX a 1 y 5 meses (VIXY y VIXM) desde 2005 |
| Ficheros limpios y resúmenes (`.csv`) | Generados por `src/etl.py` y `src/model.py` | Datos que pinta la app |
| `correlaciones.csv`, `grupos.csv` y `silhouette.csv` | `src/model.py` | Diversificación de la cartera |
| `validacion_grupos.csv` | `src/model.py` | Silhouette, correlación de los 3 años siguientes dentro y entre grupos y estabilidad de los grupos cada año desde 2013 |
| `volatilidad.csv` y `metricas_modelos.csv` | `src/model.py` | Volatilidad prevista y real desde 2019 con su rango, y errores del modelo por activo |
| `riesgo_cartera.csv` | `src/model.py` | Volatilidad prevista y real de la cartera a final de cada mes desde 2019 |
| `noticias.csv` y `perfiles.csv` | Fiscal AI | Noticias, perfil y estructura de capital de cada empresa |
| `financieros.csv` | Fiscal AI | Múltiplos y datos de los últimos 12 meses de cada empresa |
| `multiplos.csv` | Fiscal AI | P/E y EV/EBITDA diarios de los últimos 5 años |
| `resultados.csv` | Fiscal AI | Fecha de publicación, ingresos, EBIT y beneficio neto de cada trimestre desde 2015 |

Los extractos reales van en `data/privado/`, que está en el `.gitignore`, para no subir datos personales al repositorio.
