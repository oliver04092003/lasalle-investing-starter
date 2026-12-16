"""Controles de calidad propios. Los usan etl_spark.py y prepare.py antes de guardar nada.

Cada control tiene una acción:
- detener: no se escribe ni se publica nada.
- rechazar: se quita la fila y se cuenta.
- avisar: la fila se queda, pero aparece en el informe.
"""
from collections import defaultdict
from datetime import date

SALTO_MAXIMO = 0.25      # un cambio de más del 25 % en un día se marca para revisarlo
AUSENCIAS_MAXIMAS = 0.10  # si a una empresa le falta más del 10 % de los días, se detiene


def revisar(filas, hoy=None):
    """Devuelve las filas válidas y un resumen de lo encontrado."""
    hoy = hoy or date.today()
    limpias, vistas, fin_de_semana = [], set(), 0
    precios = defaultdict(dict)

    for fila in filas:
        dia = date.fromisoformat(fila["date"])
        clave = (fila["ticker"], fila["date"])
        if dia > hoy:
            raise ValueError(f"Fecha futura: {clave}")
        if clave in vistas:
            raise ValueError(f"Fila duplicada: {clave}")
        vistas.add(clave)
        if dia.weekday() >= 5:  # sábado o domingo: la bolsa está cerrada
            fin_de_semana += 1
            continue
        limpias.append(fila)
        precios[fila["ticker"]][fila["date"]] = fila["close"]

    # Un día cuenta como sesión si al menos una empresa tiene precio.
    calendario = {dia for serie in precios.values() for dia in serie}
    ausencias, saltos = {}, []
    for ticker, serie in sorted(precios.items()):
        faltan = sorted(calendario - set(serie))
        if len(faltan) > AUSENCIAS_MAXIMAS * len(calendario):
            raise ValueError(f"A {ticker} le faltan {len(faltan)} de {len(calendario)} sesiones.")
        if faltan:
            ausencias[ticker] = faltan
        dias = sorted(serie)
        for antes, despues in zip(dias, dias[1:]):
            cambio = serie[despues] / serie[antes] - 1
            if abs(cambio) > SALTO_MAXIMO:
                saltos.append({"ticker": ticker, "date": despues, "cambio": round(cambio, 4)})

    return limpias, {"rejected_weekend": fin_de_semana, "missing_sessions": ausencias, "price_jumps": saltos}
