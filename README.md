# Proyecto 1 · Market Data Lake

**Oliver Palma Jumbo** · LaSalle Investing · RA1

El proyecto descarga precios de bolsa, los limpia con PySpark y publica en una API las 3 mejores acciones para cada plazo: una semana (1W), un mes (1M) y tres meses (3M).

Parte del [repositorio base del profesor](https://github.com/ericbellet/lasalle-investing-starter). Su guía original está en [docs/GUIA_BASE.md](docs/GUIA_BASE.md).

**API pública:** https://lasalle-investing-oliver.onrender.com/api/predictions

Está en el plan gratuito de Render. Si lleva un rato sin visitas, tarda un aporximado de un minuto en responder.

## Cómo ejecutarlo

Hace falta tener Git, [uv](https://docs.astral.sh/uv/) y Docker Desktop abierto.

```bash
git clone https://github.com/oliver04092003/lasalle-investing-starter.git
cd lasalle-investing-starter
uv sync --locked --python 3.11
docker compose run --rm etl
uv run python publish.py
uv run uvicorn app:app
```

La respuesta está en http://127.0.0.1:8000/api/predictions

No hace falta descargar nada: los precios ya están en el repositorio. Para traer precios nuevos, antes del ETL:

```bash
uv run python download.py --start 2026-04-01 --end 2026-12-15
```

## Recorrido de los datos

1. `download.py` guarda la respuesta de Yahoo Finance sin tocarla en `lake/raw`.
2. `etl_spark.py` la lee, pasa los controles de calidad y guarda las tablas en `lake/clean` y `lake/curated`.
3. `publish.py` ordena las acciones y guarda las 9 selecciones en `artifacts/predictions.json`.
4. `app.py` muestra ese fichero. No calcula nada, así que dos consultas seguidas dan lo mismo.

## Acciones elegidas

Las 10 cotizan en Estados Unidos, en dólares. Así comparten los mismos días de bolsa.

| Código | Empresa o fondo | Sector |
|---|---|---|
| APLD | Applied Digital | Centros de datos |
| AAOI | Applied Optoelectronics | Componentes ópticos |
| NVTS | Navitas Semiconductor | Semiconductores |
| NVDA | Nvidia | Semiconductores |
| ASML | ASML | Maquinaria para chips |
| PLTR | Palantir | Software |
| BABA | Alibaba | Comercio electrónico |
| LNG | Cheniere Energy | Gas natural |
| LMT | Lockheed Martin | Defensa |
| UCO | ProShares Ultra Bloomberg Crude Oil | ETF de petróleo con apalancamiento 2x |

Tres que quería poner y no han podido entrar:

- **OCI:** dejó de cotizar en Ámsterdam a finales de noviembre de 2026.
- **Anthropic (ANT):** salió a bolsa el 19 de noviembre de 2026 y hacen falta al menos 61 días de precios.
- **WisdomTree WTI 3x (3OIL):** su código empieza por un número y la API solo acepta los que empiezan por letra. Uso UCO en su lugar.

## Data Lake

Los datos se guardan en local, dentro del proyecto.

| Zona | Ruta | Qué hay |
|---|---|---|
| Raw | `lake/raw/yahoo/<descarga>/` | Un JSON original por acción y `manifest.json` |
| Clean | `lake/clean/prices/` | Precios limpios en Parquet, separados por año y mes |
| Clean | `lake/clean/prices.csv` | Los mismos precios en CSV |
| Curated | `lake/curated/features/` | Cálculos por acción en Parquet, separados por fecha de corte |
| Curated | `lake/curated/features.csv` | Los mismos cálculos en CSV, que lee el publicador |

Hay dos descargas: la inicial del profesor (hasta el 22 de octubre) y la mía (hasta el 15 de diciembre). El ETL usa siempre la última.

El manifiesto guarda de dónde viene cada fichero, cuándo se descargó y su huella SHA-256. Si alguien cambia un original, la huella no coincide y el ETL se para.

Separo los precios por año y mes porque así, para leer un mes, Spark no tiene que abrir todo el histórico.

Los Parquet no se suben a GitHub. Si se borran, se recuperan desde raw con `docker compose run --rm etl`.

## Diccionario de datos

**De raw a clean**

| Campo en el JSON | Columna | Cambio |
|---|---|---|
| nombre en el manifiesto | `ticker` | Ninguno |
| `timestamp` | `date` | De segundos a fecha |
| `indicators.quote.close` | `close` | A número decimal. Si está vacío, se descarta la fila |

**En curated**

| Columna | Qué es |
|---|---|
| `snapshot_date` | Último día con precio |
| `observations` | Días de precios que hay |
| `return_5`, `return_20`, `return_60` | Cuánto ha subido o bajado en 5, 20 y 60 días de bolsa |
| `volatility_20` | Cuánto se ha movido el precio en los últimos 20 días |

## Controles de calidad

Están en `calidad.py`, además de los que ya traía el proyecto.

| Control | Qué hace |
|---|---|
| Original modificado | Detiene el proceso |
| Precio cero o negativo | Detiene el proceso |
| Día duplicado | Detiene el proceso |
| Fecha futura | Detiene el proceso |
| Falta más del 10 % de los días | Detiene el proceso |
| Precio vacío | Descarta la fila y la cuenta |
| Sábado o domingo | Descarta la fila y la cuenta |
| Faltan algunos días | Avisa en el informe |
| Cambio de más del 25 % en un día | Avisa en el informe |

**Resultado** (`reports/quality.json`): 1.790 precios leídos, 0 descartados y 1.790 al volver a leer el Parquet. Son 10 acciones con 179 días cada una.

**Saltos de precio.** Salieron dos avisos. Los revisé con las noticias de esos días y los dos son reales, así que se quedan:

- Nvidia, +31,5 % el 23 de noviembre: volvió su director general, Jensen Huang, después de una caída del 14 % el día anterior de bolsa.
- Palantir, +29,5 % el 4 de agosto: presentó unos resultados mejores de lo esperado.

**Fallos provocados.** `uv run python probar_calidad.py` estropea una copia de los datos de cuatro formas y comprueba que se detectan. Nunca toca los originales ni lo publicado. El resultado queda en `reports/fallos_calidad.json`.

**Reproceso.** Ejecuté el ETL dos veces con los datos iniciales y las dos dieron 1.420 precios, sin duplicados.

## Selección

Uso la regla común del profesor, sin cambios. A lo que ha subido la acción le resta una parte de lo que se ha movido:

`puntuación = rentabilidad - 0,25 × volatilidad`

Para 1W usa 5 días, para 1M usa 20 y para 3M usa 60.

Con datos hasta el 15 de diciembre de 2026:

| Puesto | 1W | 1M | 3M |
|---|---|---|---|
| 1 | PLTR | PLTR | LNG |
| 2 | ASML | LMT | LMT |
| 3 | BABA | LNG | PLTR |

**Ejemplo con Palantir.** El cierre del 15 de diciembre en `PLTR.json` es 177,96 dólares. En 20 días ha subido un 10,95 % y su volatilidad es 3,92 %. La puntuación es 0,1095 - 0,25 × 0,0392 = 0,0997, la más alta de las 10. Por eso sale primera en 1M.

Todas las puntuaciones están en `reports/selection.json`.

## Fuentes

Uso Yahoo Finance y la he comparado con Alpha Vantage y SEC EDGAR en [FUENTES.md](FUENTES.md).

## Límites

- Yahoo Finance no es una API oficial y puede dejar de funcionar.
- Los precios no se actualizan solos.
- En la última semana han bajado las 10 acciones. La regla elige las que menos han caído, que no es lo mismo que elegir las que van a subir.
- Hay muchas empresas de tecnología, así que suelen subir y bajar a la vez.
- UCO multiplica por dos el movimiento diario del petróleo, por eso su precio cambia más.

## Evidencias

Las capturas están en [docs/evidencias](docs/evidencias): fork, API, ETL, fuentes, fallos de calidad y datos actualizados.

## Uso de IA

He usado Claude como ayuda para preparar los controles de calidad, la comparación de fuentes y este README. He ejecutado y comprobado todos los pasos en mi ordenador.
