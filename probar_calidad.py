"""Provoca fallos en una COPIA de los datos y comprueba que se detectan.

No toca los originales ni lo publicado. Uso: uv run python probar_calidad.py
"""
import hashlib
import json
import shutil
import tempfile
from pathlib import Path

from common import ROOT, save_json, utc_now
from prepare import prepare

ORIGINAL = sorted((ROOT / "lake/raw/yahoo").glob("*/manifest.json"))[-1].parent
PROTEGIDOS = [*sorted(ORIGINAL.glob("*.json")), ROOT / "artifacts/predictions.json", ROOT / "lake/curated/features.csv"]


def huellas():
    return [hashlib.sha256(ruta.read_bytes()).hexdigest() for ruta in PROTEGIDOS]


def precio_negativo(resultado):
    resultado["indicators"]["quote"][0]["close"][10] = -5


def dia_duplicado(resultado):
    resultado["timestamp"][11] = resultado["timestamp"][10]


def faltan_dias(resultado):
    resultado["timestamp"] = resultado["timestamp"][40:]
    resultado["indicators"]["quote"][0]["close"] = resultado["indicators"]["quote"][0]["close"][40:]


def probar(nombre, romper, actualizar_huella=True):
    with tempfile.TemporaryDirectory() as carpeta:
        copia, salida = Path(carpeta) / "raw", Path(carpeta) / "salida"
        shutil.copytree(ORIGINAL, copia)
        manifiesto = json.loads((copia / "manifest.json").read_text(encoding="utf-8"))
        entrada = manifiesto["files"][0]
        fichero = copia / entrada["file"]
        datos = json.loads(fichero.read_bytes())
        romper(datos["chart"]["result"][0])
        fichero.write_text(json.dumps(datos), encoding="utf-8")
        if actualizar_huella:
            entrada["sha256"] = hashlib.sha256(fichero.read_bytes()).hexdigest()
            (copia / "manifest.json").write_text(json.dumps(manifiesto), encoding="utf-8")
        try:
            prepare(copia / "manifest.json", salida)
            error = None
        except ValueError as fallo:
            error = str(fallo).replace(str(copia), "copia")
        resultado = {"prueba": nombre, "detectado": error is not None, "error": error,
                     "ha_escrito_datos": salida.exists()}
    print(f"[{'OK' if error and not resultado['ha_escrito_datos'] else 'MAL'}] {nombre}: {error}")
    return resultado


if __name__ == "__main__":
    antes = huellas()
    pruebas = [
        probar("Raw modificado a mano", precio_negativo, actualizar_huella=False),
        probar("Precio negativo", precio_negativo),
        probar("Día duplicado", dia_duplicado),
        probar("Faltan muchos días", faltan_dias),
    ]
    intactos = huellas() == antes
    print("Originales y publicación sin cambios:", "sí" if intactos else "NO")
    save_json(ROOT / "reports/fallos_calidad.json",
              {"generated_at": utc_now(), "originales_sin_cambios": intactos, "pruebas": pruebas})
    if not intactos or any(not p["detectado"] or p["ha_escrito_datos"] for p in pruebas):
        raise SystemExit("Alguna prueba de calidad ha fallado.")
