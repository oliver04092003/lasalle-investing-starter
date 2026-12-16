from datetime import date

import pytest

from calidad import revisar

HOY = date(2026, 12, 16)


def fila(dia, close=100.0, ticker="AAPL"):
    return {"ticker": ticker, "date": dia, "close": close}


def test_rechaza_fines_de_semana():
    limpias, informe = revisar([fila("2026-10-16"), fila("2026-10-17"), fila("2026-10-19")], HOY)
    assert len(limpias) == 2
    assert informe["rejected_weekend"] == 1


def test_detiene_duplicados_y_fechas_futuras():
    with pytest.raises(ValueError, match="duplicada"):
        revisar([fila("2026-10-16"), fila("2026-10-16")], HOY)
    with pytest.raises(ValueError, match="futura"):
        revisar([fila("2027-01-04")], HOY)


def test_avisa_de_saltos_de_precio():
    _, informe = revisar([fila("2026-10-15", 100.0), fila("2026-10-16", 200.0)], HOY)
    assert informe["price_jumps"] == [{"ticker": "AAPL", "date": "2026-10-16", "cambio": 1.0}]


def test_detiene_si_faltan_demasiadas_sesiones():
    dias = ["2026-10-12", "2026-10-13", "2026-10-14", "2026-10-15"]
    with pytest.raises(ValueError, match="V le faltan 3"):
        revisar([fila(d) for d in dias] + [fila(dias[0], ticker="V")], HOY)
