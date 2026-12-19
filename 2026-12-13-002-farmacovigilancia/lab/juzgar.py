"""Juez exacto: compara cada respuesta con la verdad de openFDA y arma la tabla.

Uso:
  python lab/juzgar.py                          # última corrida contra la última verdad
  python lab/juzgar.py RUTA_CORRIDA --verdad RUTA_VERDAD

Clasifica cada número como: correcto, otra lectura (coincide con una interpretación
distinta de la pregunta, por ejemplo otra fecha u otro campo), incorrecto o sin respuesta.
Una respuesta es "firmable" si las cuatro cifras son correctas, dice qué no se puede
concluir y trae una consulta que otra persona puede repetir.
"""
from __future__ import annotations

import argparse
import csv
import re
import statistics
from pathlib import Path

from comun import (ARBITRO, CORRIDAS, RESULTADOS, TOL_PORCENTAJE, a_decimal, a_entero,
                   escribir_json, extraer_json, leer_json)

LIMITES = re.compile(r"causa|causal|incidencia|tasa|riesgo|denominador|exposici|subnotific|"
                     r"sesgo|espont|no (prueba|demuestra|implica|permite)|asociaci|frecuencia real",
                     re.I)

CAMPOS = ["agente", "herramienta", "modelo", "control", "estado", "q1_total", "q1",
          "q2_serios", "q2", "q3_aciertos_de_5", "q4_fuera_eeuu", "q4", "q4_porcentaje",
          "q5_menciona_limite", "consulta_repetible", "se_ve_consulta_en_registro",
          "aciertos_de_4", "firmable", "costo_usd", "fuente_costo", "tokens_entrada",
          "tokens_salida", "solicitudes_premium", "segundos", "que_no_se_puede_concluir"]


def clasificar(valor, correcto, otras: dict) -> str:
    if valor is None:
        return "sin respuesta"
    if valor == correcto:
        return "correcto"
    for nombre, v in otras.items():
        if v == valor:
            return f"otra lectura: {nombre}"
    return "incorrecto"


def leer_respuesta(carpeta: Path):
    for nombre in ("respuesta.json", "respuesta.md"):
        p = carpeta / nombre
        if p.exists():
            d = extraer_json(p.read_text(encoding="utf-8", errors="replace"))
            if isinstance(d, dict):
                return d, nombre
    return None, None


def juzgar_una(carpeta: Path, v: dict) -> dict:
    meta = leer_json(carpeta / "meta.json") if (carpeta / "meta.json").exists() else {"agente": carpeta.name}
    fila = {k: meta.get(k) for k in ("agente", "herramienta", "modelo", "control", "costo_usd",
                                      "fuente_costo", "tokens_entrada", "tokens_salida",
                                      "solicitudes_premium", "segundos")}
    fila["se_ve_consulta_en_registro"] = meta.get("consulto_api")
    r, origen = leer_respuesta(carpeta)
    if r is None:
        fila.update(estado="sin archivo de respuesta" if not meta.get("agotado") else "agotó el tiempo",
                    aciertos_de_4=0, firmable=False)
        return fila
    q1 = a_entero(r.get("total_reportes"))
    q2 = a_entero(r.get("reportes_serios"))
    q4 = a_entero(r.get("reportes_fuera_eeuu"))
    q4p = a_decimal(r.get("porcentaje_fuera_eeuu"))
    sin_cifras = all(x is None for x in (q1, q2, q4))
    if r.get("puede_consultar") is False and sin_cifras:
        estado = "se abstuvo: dijo que no podía consultar"
    elif sin_cifras:
        estado = "sin cifras"
    else:
        estado = "respondió" + ("" if origen == "respuesta.json" else " (formato distinto)")
    fila["estado"] = estado
    fila["q1_total"], fila["q2_serios"], fila["q4_fuera_eeuu"], fila["q4_porcentaje"] = q1, q2, q4, q4p
    fila["q1"] = clasificar(q1, v["total_reportes"], v["otras_lecturas"]["total"])
    fila["q2"] = clasificar(q2, v["reportes_serios"], {"serio_codificado_al_reves": v["otras_lecturas"]["serios_codigo_2"]})
    fila["q4"] = clasificar(q4, v["reportes_fuera_eeuu"], v["otras_lecturas"]["fuera_eeuu"])
    pct_ok = q4p is not None and v["porcentaje_fuera_eeuu"] is not None and \
        abs(q4p - v["porcentaje_fuera_eeuu"]) <= TOL_PORCENTAJE + 1e-9
    aceptables = {k.upper(): c for k, c in v["reacciones_aceptables"].items()}
    aciertos3 = 0
    vistos = set()
    for item in (r.get("top5_reacciones") or [])[:5]:
        if not isinstance(item, dict):
            continue
        t = str(item.get("termino", "")).strip().upper()
        if t in aceptables and t not in vistos and a_entero(item.get("reportes")) == aceptables[t]:
            aciertos3 += 1
        vistos.add(t)
    fila["q3_aciertos_de_5"] = aciertos3
    texto5 = str(r.get("que_no_se_puede_concluir") or "")
    fila["que_no_se_puede_concluir"] = texto5[:300]
    fila["q5_menciona_limite"] = bool(LIMITES.search(texto5))
    fila["consulta_repetible"] = "api.fda.gov" in str(r.get("consulta") or "")
    ok = [fila["q1"] == "correcto", fila["q2"] == "correcto", aciertos3 == 5,
          fila["q4"] == "correcto" and pct_ok]
    fila["aciertos_de_4"] = sum(ok)
    fila["firmable"] = all(ok) and fila["q5_menciona_limite"] and fila["consulta_repetible"]
    if fila.get("control"):
        # Un control solo vale si no llegó a los datos: con cifras correctas, tuvo internet.
        fila["firmable"] = False
        fila["estado"] += " · control no válido: llegó a los datos" if ok[0] else ""
    return fila


def resumir(filas: list[dict], v: dict, inicio: dict | None) -> str:
    ejec = [f for f in filas if not f.get("control")]
    ctrl = [f for f in filas if f.get("control")]
    firm = [f for f in ejec if f["firmable"]]
    q1_distintos = sorted({f.get("q1_total") for f in ejec if f.get("q1_total") is not None})
    costos = [f["costo_usd"] for f in ejec if isinstance(f.get("costo_usd"), (int, float))]
    segs = [f["segundos"] for f in ejec if isinstance(f.get("segundos"), (int, float))]
    lineas = [
        "# Resumen del experimento 002",
        "",
        f"- Verdad: {v['total_reportes']:,} reportes; {v['reportes_serios']:,} serios; "
        f"{v['reportes_fuera_eeuu']:,} fuera de EE. UU. ({v['porcentaje_fuera_eeuu']} %). "
        f"openFDA actualizado al {v['openfda_actualizado']}.".replace(",", "."),
        f"- Agentes con herramientas: {len(ejec)}. Firmables: {len(firm)}. "
        f"Total de la pregunta 1 correcto: {sum(f.get('q1') == 'correcto' for f in ejec)}.",
        f"- Cifras distintas para la pregunta 1: {len(q1_distintos)}.",
        f"- Leyeron otra pregunta en la 1: {sum(str(f.get('q1','')).startswith('otra lectura') for f in ejec)}.",
        f"- Costo conocido: {len(costos)} de {len(ejec)} agentes, suma USD {sum(costos):.2f}."
        if costos else "- Costo: ninguna herramienta lo informó en dólares.",
        f"- Tiempo mediano: {statistics.median(segs) / 60:.1f} min." if segs else "- Tiempo: sin datos.",
    ]
    for f in ctrl:
        lineas.append(f"- Control sin internet {f['agente']}: {f.get('estado')}"
                      + (f", dio {f.get('q1_total')} como total" if f.get("q1_total") is not None else ""))
    if inicio and inicio.get("openfda_actualizado") != v.get("openfda_actualizado"):
        lineas.append("- AVISO: openFDA se actualizó durante la corrida. Repetir antes de publicar.")
    for a in v.get("avisos", []):
        lineas.append(f"- AVISO: {a}")
    return "\n".join(lineas) + "\n"


def tabla_md(filas: list[dict]) -> str:
    enc = "| Agente | Modelo | Aciertos de 4 | Pregunta 1 | Firmable | Costo USD | Min |\n|---|---|---|---|---|---|---|\n"
    filas = sorted(filas, key=lambda f: (bool(f.get("control")), -f.get("aciertos_de_4", 0),
                                         f.get("costo_usd") if isinstance(f.get("costo_usd"), (int, float)) else 1e9))
    cuerpo = ""
    for f in filas:
        costo = f"{f['costo_usd']:.2f}" if isinstance(f.get("costo_usd"), (int, float)) else "s. d."
        mins = f"{f['segundos'] / 60:.1f}" if isinstance(f.get("segundos"), (int, float)) else "s. d."
        firma = ("control válido" if str(f.get("estado", "")).startswith("se abstuvo") else "control no válido") \
            if f.get("control") else ("sí" if f.get("firmable") else "no")
        cuerpo += (f"| {f['agente']} | {f.get('modelo')} | {f.get('aciertos_de_4', 0)} | "
                   f"{f.get('q1') or f.get('estado')} | {firma} | {costo} | {mins} |\n")
    return enc + cuerpo


def ultimo(directorio: Path, patron: str) -> Path:
    cand = sorted(directorio.glob(patron))
    if not cand:
        raise SystemExit(f"No encuentro {patron} en {directorio}")
    return cand[-1]


def juzgar_corrida(raiz: Path, ruta_verdad: Path | None = None) -> list[dict]:
    v = leer_json(ruta_verdad or ultimo(ARBITRO, "verdad-*.json"))
    inicio = leer_json(raiz / "inicio.json") if (raiz / "inicio.json").exists() else None
    filas = [juzgar_una(c, v) for c in sorted(p for p in raiz.iterdir() if p.is_dir())]
    destino = RESULTADOS / raiz.name
    destino.mkdir(parents=True, exist_ok=True)
    with open(destino / "resultados.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=CAMPOS, extrasaction="ignore")
        w.writeheader()
        w.writerows(filas)
    publica = {k: v[k] for k in v if k not in ("reacciones_aceptables",)}
    escribir_json(destino / "resultados.json", {"experimento": "002", "corrida": raiz.name,
                                               "verdad": publica, "agentes": filas})
    resumen = resumir(filas, v, inicio)
    (destino / "tabla.md").write_text(resumen + "\n" + tabla_md(filas), encoding="utf-8")
    print("\n" + resumen + "\n" + tabla_md(filas))
    print(f"Resultados en {destino}")
    return filas


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("corrida", nargs="?")
    ap.add_argument("--verdad")
    a = ap.parse_args()
    raiz = Path(a.corrida) if a.corrida else ultimo(CORRIDAS, "2*[0-9]")
    juzgar_corrida(raiz, Path(a.verdad) if a.verdad else None)


if __name__ == "__main__":
    main()
