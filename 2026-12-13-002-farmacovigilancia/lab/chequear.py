"""Primer paso: comprueba que openFDA responde y que la pregunta tiene datos.

Uso:  python lab/chequear.py

No escribe nada en el disco. Imprime la fecha de actualización de openFDA, el total de la
definición canónica (para confirmar que no es cero) y cuánto tarda una consulta.
"""
from __future__ import annotations

import sys
import time

import openfda as fda


def main() -> int:
    t = time.time()
    try:
        n, meta = fda.total(fda.CANON)
    except Exception as e:  # noqa: BLE001
        print("openFDA NO respondió:", e)
        print("Prueba abrir en el navegador:", fda.url(fda.CANON, limit=1))
        return 1
    print(f"openFDA responde en {time.time() - t:.1f} s")
    print(f"Datos actualizados al: {meta.get('last_updated')}")
    print(f"Reportes en el universo canónico: {n:,}".replace(",", "."))
    if n == 0:
        print("El universo está vacío: la consulta está mal formada. No corras los agentes.")
        return 1
    print("Listo para correr los agentes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
