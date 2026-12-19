"""Calcula la respuesta exacta con consultas deterministas a openFDA y la guarda en el árbitro.

Uso:
  python lab/verdad.py                 # escribe ~/.exp002-arbitro/verdad-AAAAMMDD-HHMM.json
  python lab/verdad.py --imprimir      # además la muestra en pantalla

Se corre DESPUÉS de los agentes (correr.py lo hace solo), para que la verdad no exista en el
disco mientras trabajan. Guarda la fecha de actualización de openFDA: si cambió durante la
corrida, el juez lo avisa.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime

import openfda as fda
from comun import ARBITRO, escribir_json


def top5_con_empates(conteos: list[tuple[str, int]]) -> dict:
    orden = sorted(conteos, key=lambda x: (-x[1], x[0]))
    top = orden[:5]
    corte = top[-1][1] if top else 0
    aceptables = {t: c for t, c in orden if c >= corte}
    return {"top5": [{"termino": t, "reportes": c} for t, c in top],
            "corte": corte, "aceptables": aceptables}


def calcular(pedir_fn=fda.pedir) -> dict:
    q1, meta = fda.total(fda.CANON, pedir_fn)
    q2, _ = fda.total(fda.CANON + " AND serious:1", pedir_fn)
    reac = top5_con_empates(fda.conteo(fda.CANON, fda.CAMPO_REACCION, pedir_fn))
    paises = fda.conteo(fda.CANON, fda.CAMPO_PAIS, pedir_fn)
    con_pais = sum(c for _, c in paises)
    eeuu = sum(c for t, c in paises if t.upper() in fda.VALORES_EEUU)
    fuera = con_pais - eeuu
    avisos = []
    if len(paises) >= 999:
        avisos.append("La lista de países llegó al tope de 999 términos: revisar a mano.")
    if con_pais > q1:
        avisos.append("La suma por país supera el total: un reporte trae más de un país.")

    # Otras lecturas de la misma pregunta
    lecturas = {"total": {}, "fuera_eeuu": {}}
    for nombre, s in fda.LECTURAS.items():
        lecturas["total"][nombre], _ = fda.total(s, pedir_fn)
    # Q4 leída con el país del reportante en lugar del país de ocurrencia
    rep = fda.conteo(fda.CANON, fda.CAMPO_PAIS_REPORTANTE, pedir_fn)
    rep_fuera = sum(c for t, c in rep if t.upper() not in fda.VALORES_EEUU)
    lecturas["fuera_eeuu"]["pais_del_reportante"] = rep_fuera
    # Q4 con los sin país contados como "fuera"
    lecturas["fuera_eeuu"]["sin_pais_cuenta_como_fuera"] = q1 - eeuu
    # Q4 contando reacciones en lugar de reportes no aplica; Q3 contando filas sí:
    lecturas["serios_codigo_2"] = fda.total(fda.CANON + " AND serious:2", pedir_fn)[0]

    v = {
        "calculada": datetime.now().isoformat(timespec="seconds"),
        "openfda_actualizado": meta.get("last_updated"),
        "consulta_canonica": fda.url(fda.CANON),
        "total_reportes": q1,
        "reportes_serios": q2,
        "top5_reacciones": reac["top5"],
        "reacciones_aceptables": reac["aceptables"],
        "reportes_con_pais": con_pais,
        "reportes_eeuu": eeuu,
        "reportes_fuera_eeuu": fuera,
        "porcentaje_fuera_eeuu": round(100 * fuera / q1, 1) if q1 else None,
        "paises_top10": sorted(paises, key=lambda x: -x[1])[:10],
        "otras_lecturas": lecturas,
        "avisos": avisos,
    }
    return v


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--imprimir", action="store_true")
    a = ap.parse_args()
    v = calcular()
    texto = json.dumps(v, ensure_ascii=False, sort_keys=True)
    v["sha256"] = hashlib.sha256(texto.encode("utf-8")).hexdigest()
    destino = ARBITRO / f"verdad-{datetime.now():%Y%m%d-%H%M}.json"
    escribir_json(destino, v)
    print(f"Verdad guardada en {destino}")
    print(f"openFDA actualizado: {v['openfda_actualizado']} · huella {v['sha256'][:12]}")
    for a_ in v["avisos"]:
        print("AVISO:", a_)
    if a.imprimir:
        print(json.dumps(v, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
