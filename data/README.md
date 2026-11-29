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
| Ficheros limpios y resúmenes (`.csv`) | Generados por `src/etl.py` y `src/model.py` | Datos que pinta la app |
| `correlaciones.csv`, `grupos.csv` y `silhouette.csv` | `src/model.py` | Diversificación de la cartera |
| `noticias.csv` y `perfiles.csv` | Fiscal AI | Noticias, perfil y estructura de capital de cada empresa |
| `financieros.csv` | Fiscal AI | Múltiplos y datos de los últimos 12 meses de cada empresa |
| `multiplos.csv` | Fiscal AI | P/E y EV/EBITDA diarios de los últimos 5 años |
| `resultados.csv` | Fiscal AI | Ingresos, EBIT y beneficio neto de los 4 últimos trimestres |

Los extractos reales van en `data/privado/`, que está en el `.gitignore`, para no subir datos personales al repositorio.
