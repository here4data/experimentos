"""Consultas exactas a openFDA (FAERS, eventos adversos de medicamentos).

Solo biblioteca estándar. Sin clave funciona hasta 240 consultas por minuto y 1.000 al
día por IP; con OPENFDA_API_KEY sube el límite. OPENFDA_BASE permite apuntar a otra copia.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = os.environ.get("OPENFDA_BASE", "https://api.fda.gov/drug/event.json")

# La definición canónica del universo, tal como la fija el prerregistro.
FECHA = "receivedate:[20240101 TO 20241231]"
METFORMINA = 'patient.drug.openfda.generic_name:"metformin"'
CANON = f"{FECHA} AND {METFORMINA}"
CAMPO_REACCION = "patient.reaction.reactionmeddrapt.exact"
CAMPO_PAIS = "occurcountry.exact"
CAMPO_PAIS_REPORTANTE = "primarysource.reportercountry.exact"
VALORES_EEUU = {"US", "USA", "UNITED STATES", "UNITED STATES OF AMERICA"}

# Otras lecturas razonables de la misma pregunta. El juez las calcula para poder decir
# "esta IA respondió otra pregunta" en lugar de solo "se equivocó".
LECTURAS = {
    "fecha_de_ultima_version": f"receiptdate:[20240101 TO 20241231] AND {METFORMINA}",
    "solo_metformina_sola": f'{FECHA} AND patient.drug.openfda.generic_name.exact:"METFORMIN HYDROCHLORIDE"',
    "nombre_libre_del_producto": f'{FECHA} AND patient.drug.medicinalproduct:"metformin"',
    "principio_activo_declarado": f'{FECHA} AND patient.drug.activesubstance.activesubstancename:"metformin"',
    "solo_como_sospechoso_aprox": f"{CANON} AND patient.drug.drugcharacterization:1",
}


def url(search: str, count: str | None = None, limit: int | None = None) -> str:
    partes = ["search=" + urllib.parse.quote(search, safe=':[]().*_').replace("%20", "+")]
    if count:
        partes.append("count=" + count)
    if limit:
        partes.append(f"limit={limit}")
    clave = os.environ.get("OPENFDA_API_KEY")
    if clave:
        partes.append("api_key=" + urllib.parse.quote(clave))
    return BASE + "?" + "&".join(partes)


def pedir(u: str, intentos: int = 5) -> dict:
    """GET con reintentos. Un 404 de openFDA significa 'sin resultados', no error."""
    espera = 2.0
    for i in range(intentos):
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "engineering-lab-exp002"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return {"meta": {"results": {"total": 0}}, "results": []}
            if e.code in (429, 500, 502, 503, 504) and i < intentos - 1:
                time.sleep(espera)
                espera *= 2
                continue
            raise
        except urllib.error.URLError:
            if i < intentos - 1:
                time.sleep(espera)
                espera *= 2
                continue
            raise
    raise RuntimeError("openFDA no respondió")


def total(search: str, pedir_fn=pedir) -> tuple[int, dict]:
    d = pedir_fn(url(search, limit=1))
    return int(d["meta"]["results"]["total"]), d.get("meta", {})


def conteo(search: str, campo: str, pedir_fn=pedir) -> list[tuple[str, int]]:
    d = pedir_fn(url(search, count=campo, limit=999))
    return [(r["term"], int(r["count"])) for r in d.get("results", [])]
