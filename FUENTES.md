# Comparación de fuentes de datos

Pruebas hechas el 16 de diciembre de 2026.

La fuente que uso ahora es Yahoo Finance, porque es la que trae el proyecto base. Además he probado otras dos: Alpha Vantage y SEC EDGAR.

| | Yahoo Finance (actual) | Alpha Vantage | SEC EDGAR |
|---|---|---|---|
| Tipo de dato | Precios diarios | Precios diarios | Cuentas oficiales de las empresas |
| Qué he probado | Las 10 empresas del proyecto | IBM | Beneficio neto de Apple |
| Histórico visto | 179 días por empresa | Últimos 100 días (versión "compact") | Desde el año fiscal 2007 |
| Frecuencia | Diaria | Diaria | Trimestral y anual |
| Clave | No | Sí, gratuita | No |
| Límite | No publicado, no es una API oficial | 25 consultas al día en el plan gratuito | 10 consultas por segundo |
| Formato | JSON | JSON o CSV | JSON |

## Alpha Vantage

Da apertura, máximo, mínimo, cierre y volumen de cada día. En la prueba, el último dato era del 15 de diciembre, así que está actualizado.

Lo malo es que por defecto solo devuelve 100 días y que el plan gratuito tiene pocas consultas. Con 10 empresas gasto 10 consultas cada vez que actualizo.

- Prueba: https://www.alphavantage.co/query?function=TIME_SERIES_DAILY&symbol=IBM&apikey=demo
- Documentación: https://www.alphavantage.co/documentation/
- Captura: `docs/evidencias/04-alphavantage.png`

## SEC EDGAR

Es la web oficial donde las empresas que cotizan en Estados Unidos publican sus cuentas. No da precios, así que no puede sustituir a Yahoo, pero sirve para completar los datos.

En la prueba he visto que el mismo periodo puede salir dos veces con valores distintos. El beneficio de Apple del año fiscal 2007 aparece como 3.496 millones (publicado en octubre de 2009) y como 3.495 millones (corregido en enero de 2010). Por eso hay que mirar siempre la fecha de publicación (`filed`) y no solo el periodo.

- Prueba: https://data.sec.gov/api/xbrl/companyconcept/CIK0000320193/us-gaap/NetIncomeLoss.json
- Documentación: https://www.sec.gov/edgar/sec-api-documentation
- Captura: `docs/evidencias/05-sec.png`

## Qué fuente elijo

Para los precios sigo con Yahoo Finance: ya está conectada al proyecto, no pide clave y tiene datos suficientes de las 10 empresas. El riesgo es que no es una API oficial y puede cambiar.

Si Yahoo fallara, usaría Alpha Vantage. Para ampliar el proyecto con datos de las empresas, usaría SEC EDGAR.
