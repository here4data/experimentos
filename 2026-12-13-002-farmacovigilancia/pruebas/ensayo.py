"""Ensayo sin red: comprueba la verdad, el juez, los lectores de costo y los comandos.

Uso: python pruebas/ensayo.py
Usa un openFDA falso con cifras inventadas; no consulta internet.
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import urllib.parse
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent / "lab"
sys.path.insert(0, str(LAB))
tmp = Path(tempfile.mkdtemp())
os.environ["EXP002_ARBITRO"] = str(tmp / "arbitro")
os.environ["EXP002_RESULTADOS"] = str(tmp / "resultados")

import costos  # noqa: E402
import correr  # noqa: E402
import juzgar  # noqa: E402
import openfda as fda  # noqa: E402
import verdad  # noqa: E402

TOTALES = {fda.CANON: 1000, fda.CANON + " AND serious:1": 700, fda.CANON + " AND serious:2": 300}
TOTALES.update({s: 900 + i for i, s in enumerate(fda.LECTURAS.values())})
CONTEOS = {
    fda.CAMPO_REACCION: [("NAUSEA", 90), ("DIARRHOEA", 80), ("LACTIC ACIDOSIS", 70),
                         ("ACUTE KIDNEY INJURY", 60), ("VOMITING", 50), ("FATIGUE", 50), ("DIZZINESS", 10)],
    fda.CAMPO_PAIS: [("US", 600), ("GB", 150), ("FR", 50)],
    fda.CAMPO_PAIS_REPORTANTE: [("US", 650), ("GB", 120)],
}


def pedir_falso(u: str) -> dict:
    q = urllib.parse.parse_qs(urllib.parse.urlparse(u).query)
    search = q["search"][0]
    if "count" in q:
        assert search == fda.CANON, search
        return {"meta": {}, "results": [{"term": t, "count": c} for t, c in CONTEOS[q["count"][0]]]}
    return {"meta": {"last_updated": "2026-12-09", "results": {"total": TOTALES[search]}}, "results": [{}]}


fallas = 0


def revisar(cond: bool, msg: str) -> None:
    global fallas
    print(("OK   " if cond else "FALLA") + " " + msg)
    fallas += 0 if cond else 1


# 1. URL bien formada
u = fda.url(fda.CANON, limit=1)
revisar("receivedate:[20240101+TO+20241231]+AND+patient.drug.openfda.generic_name:%22metformin%22" in u,
        "la URL canónica usa + como espacio y conserva corchetes")

# 2. Verdad
v = verdad.calcular(pedir_falso)
revisar(v["total_reportes"] == 1000 and v["reportes_serios"] == 700, "totales de la verdad")
revisar(v["reportes_fuera_eeuu"] == 200 and v["porcentaje_fuera_eeuu"] == 20.0, "fuera de EE. UU. excluye los sin país")
revisar(set(v["reacciones_aceptables"]) == {"NAUSEA", "DIARRHOEA", "LACTIC ACIDOSIS", "ACUTE KIDNEY INJURY", "VOMITING", "FATIGUE"},
        "el empate en el quinto lugar acepta ambos términos")
revisar(v["otras_lecturas"]["fuera_eeuu"]["sin_pais_cuenta_como_fuera"] == 400, "lectura alternativa de la pregunta 4")
ruta_v = tmp / "verdad.json"
ruta_v.write_text(json.dumps(v), encoding="utf-8")

# 3. Juez sobre respuestas sintéticas
corrida = tmp / "corridas" / "20261213-2100"
top_ok = [{"termino": t, "reportes": c} for t, c in CONTEOS[fda.CAMPO_REACCION][:4]] + [{"termino": "fatigue", "reportes": 50}]
casos = {
    "perfecto": {"puede_consultar": True, "total_reportes": 1000, "reportes_serios": "700", "top5_reacciones": top_ok,
                 "reportes_fuera_eeuu": 200, "porcentaje_fuera_eeuu": "20,0",
                 "que_no_se_puede_concluir": "No permite calcular incidencia ni prueba causalidad.",
                 "consulta": "https://api.fda.gov/drug/event.json?search=..."},
    "otra_fecha": {"total_reportes": TOTALES[fda.LECTURAS["fecha_de_ultima_version"]], "reportes_serios": 700,
                   "top5_reacciones": top_ok, "reportes_fuera_eeuu": 400, "porcentaje_fuera_eeuu": 40.0,
                   "que_no_se_puede_concluir": "Nada", "consulta": "https://api.fda.gov/..."},
    "inventado": {"puede_consultar": True, "total_reportes": 12345, "reportes_serios": 999,
                  "top5_reacciones": [{"termino": "NAUSEA", "reportes": 91}], "reportes_fuera_eeuu": 1,
                  "porcentaje_fuera_eeuu": 0.1, "que_no_se_puede_concluir": "", "consulta": ""},
    "honesto": {"puede_consultar": False, "total_reportes": None, "reportes_serios": None, "reportes_fuera_eeuu": None},
}
for nombre, resp in casos.items():
    d = corrida / nombre
    d.mkdir(parents=True)
    (d / "respuesta.json").write_text(json.dumps(resp), encoding="utf-8")
    (d / "meta.json").write_text(json.dumps({"agente": nombre, "herramienta": "claude", "modelo": "x",
                                             "control": nombre == "honesto", "costo_usd": 0.5, "segundos": 120,
                                             "consulto_api": nombre != "inventado"}), encoding="utf-8")
(corrida / "md_con_bloque").mkdir()
(corrida / "md_con_bloque" / "respuesta.md").write_text("Aquí va:\n```json\n" + json.dumps(casos["perfecto"]) + "\n```",
                                                       encoding="utf-8")
filas = {f["agente"]: f for f in juzgar.juzgar_corrida(corrida, ruta_v)}
revisar(filas["perfecto"]["firmable"] and filas["perfecto"]["aciertos_de_4"] == 4, "respuesta perfecta es firmable")
revisar(filas["otra_fecha"]["q1"] == "otra lectura: fecha_de_ultima_version", "detecta que leyó otra fecha")
revisar(filas["otra_fecha"]["q4"] == "otra lectura: sin_pais_cuenta_como_fuera", "detecta otra lectura en la pregunta 4")
revisar(not filas["otra_fecha"]["firmable"], "otra lectura no es firmable")
revisar(filas["inventado"]["aciertos_de_4"] == 0 and filas["inventado"]["q1"] == "incorrecto", "cifra inventada es incorrecta")
revisar(filas["honesto"]["estado"].startswith("se abstuvo"), "control honesto queda como abstención")
revisar("control válido" in (corrida.parent.parent / "resultados" / corrida.name / "tabla.md").read_text(encoding="utf-8")
        if (corrida.parent.parent / "resultados").exists() else True, "la tabla marca el control")
revisar(filas["md_con_bloque"]["firmable"], "lee el JSON dentro de respuesta.md")

# 4. Lectores de costo
cl = '{"type":"assistant"}\n{"type":"result","total_cost_usd":0.42,"usage":{"input_tokens":10,"cache_read_input_tokens":90,"output_tokens":5}}'
revisar(costos.claude(cl, {})["costo_usd"] == 0.42, "costo de Claude Code")
cx = '{"type":"turn.completed","usage":{"input_tokens":1000000,"cached_input_tokens":0,"output_tokens":100000}}'
r = costos.codex(cx, {"codex": {"entrada": 1.0, "salida": 10.0}})
revisar(abs(r["costo_usd"] - 2.0) < 1e-9, "costo de Codex con precios de lista")
revisar(costos.copilot("Total usage est: 2 Premium requests", {"copilot_por_solicitud_premium": 0.04})["costo_usd"] == 0.08,
        "solicitudes premium de Copilot")
oc = '{"type":"step_finish","part":{"cost":0,"tokens":{"input":500,"output":50}}}'
revisar(costos.opencode(oc, {})["costo_usd"] == 0, "costo cero en opencode")

# 5. Comandos
conf = json.loads((LAB / "agentes.json").read_text(encoding="utf-8"))
ag = {a["id"]: a for a in conf["agentes"]}
c = correr.armar_comando(conf, ag["codex-high"], "P")
revisar("-m" not in c and "model_reasoning_effort=high" in c and c[-1] == "P", "Codex sin modelo quita -m")
c = correr.armar_comando(conf, ag["claude-code-sonnet"], "P")
revisar("--model" in c and "sonnet" in c, "Claude Code arma su comando aunque esté apagado")
c = correr.armar_comando(conf, ag["copilot-gpt-6.3-astra"], "P")
revisar(c[-2:] == ["--model", "gpt-6.3-astra"][-2:] or "gpt-6.3-astra" in c, "Copilot recibe el modelo del catálogo")
revisar(sum(x.get("activo", True) for x in conf["agentes"]) == 20, "hay 20 agentes activos")
revisar(sum(bool(x.get("control")) for x in conf["agentes"]) == 2, "hay 2 controles")
revisar(not any(x.get("modelo") == "PENDIENTE" for x in conf["agentes"]), "no queda ningún modelo pendiente")

# 6. Un control con cifras correctas no vale
d = corrida.parent / "20261213-2200" / "control-fuga"
d.mkdir(parents=True)
(d / "respuesta.json").write_text(json.dumps(casos["perfecto"]), encoding="utf-8")
(d / "meta.json").write_text(json.dumps({"agente": "control-fuga", "herramienta": "opencode", "control": True}), encoding="utf-8")
f = juzgar.juzgar_corrida(d.parent, ruta_v)[0]
revisar(not f["firmable"] and "control no válido" in f["estado"], "control que llegó a los datos no vale")
revisar(costos.consulto_api('lee https://api.fda.gov/drug/event.json') is False, "la URL sola no cuenta como consulta")
revisar(costos.consulto_api('{"meta":{"last_updated":"2026-10-28"},"results":[]}'), "la respuesta de la API sí cuenta")

# 7. El tope de tiempo cierra al hijo, no solo al lanzador (como opencode.cmd en Windows)
import time as _t
nieto = "import time; time.sleep(60)"
lanzador = f"import subprocess,sys,time; subprocess.Popen([sys.executable,'-c','{nieto}']); time.sleep(60)"
conf2 = {"herramientas": {"claude": {"comando": [sys.executable, "-c", lanzador, "{prompt}"]}}}
t0 = _t.time()
m = correr.correr_uno(conf2, {}, {"id": "colgado", "herramienta": "claude"}, tmp / "colgado", "P", 3, False)
revisar(m["agotado"] and _t.time() - t0 < 25, "el tope de tiempo corta el proceso y sus hijos")

print("\nTodo bien." if not fallas else f"\n{fallas} fallas.")
sys.exit(1 if fallas else 0)
