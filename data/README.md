# Datos

Ficheros de datos que usa la aplicación.

| Fichero | Origen | Uso |
| --- | --- | --- |
| Extracto de operaciones (`.xls` / `.xlsx`) | MyInvestor, Consulta de operaciones | Compras, ventas y dividendos de la cartera |
| `operaciones_ejemplo.xlsx` | Cartera sintética con precios reales de cierre: 5 acciones, 2 fondos indexados y la SICAV Arbarin | Probar la app sin datos personales |
| `activos.csv` | Hecho a mano | Ticker de Yahoo, ticker de Fiscal AI, clase, sector y región de cada ISIN |
| Ficheros limpios y resúmenes (`.csv`) | Generados por `src/etl.py` y `src/model.py` | Datos que pinta la app |
| `noticias.csv` y `perfiles.csv` | Fiscal AI | Copia de las noticias por si la API no responde |

Los extractos reales van en `data/privado/`, que está en el `.gitignore`, para no subir datos personales al repositorio.
