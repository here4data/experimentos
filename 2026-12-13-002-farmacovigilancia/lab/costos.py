"""Lee costo, tokens y uso de la API de la salida de cada herramienta.

Cada CLI informa distinto. Lo que no se pueda leer queda en None y la tabla lo dice.
"""
from __future__ import annotations

import json
import re


def _lineas_json(texto: str):
    for linea in texto.splitlines():
        linea = linea.strip()
        if linea.startswith("{"):
            try:
                yield json.loads(linea)
            except ValueError:
                continue


def _buscar(obj, clave):
    """Todos los valores de una clave, a cualquier profundidad."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == clave:
                yield v
            yield from _buscar(v, clave)
    elif isinstance(obj, list):
        for v in obj:
            yield from _buscar(v, clave)


def claude(salida: str, precios: dict) -> dict:
    r = {"costo_usd": None, "tokens_entrada": None, "tokens_salida": None, "fuente_costo": None}
    for ev in _lineas_json(salida):
        if ev.get("type") == "result":
            r["costo_usd"] = ev.get("total_cost_usd")
            u = ev.get("usage") or {}
            r["tokens_entrada"] = (u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0)
            r["tokens_salida"] = u.get("output_tokens")
            r["fuente_costo"] = "informado por la herramienta (precio de API)"
    return r


def codex(salida: str, precios: dict) -> dict:
    ent = cache = sal = 0
    vistos = False
    for ev in _lineas_json(salida):
        if ev.get("type") in ("turn.completed", "token_count") or "usage" in ev:
            u = ev.get("usage") or {}
            if u:
                vistos = True
                ent += u.get("input_tokens") or 0
                cache += u.get("cached_input_tokens") or 0
                sal += u.get("output_tokens") or 0
    r = {"costo_usd": None, "tokens_entrada": ent if vistos else None,
         "tokens_salida": sal if vistos else None, "fuente_costo": None}
    p = precios.get("codex") or {}
    if vistos and p.get("entrada") is not None and p.get("salida") is not None:
        pc = p.get("entrada_cache") if p.get("entrada_cache") is not None else p["entrada"]
        r["costo_usd"] = ((ent - cache) * p["entrada"] + cache * pc + sal * p["salida"]) / 1e6
        r["fuente_costo"] = "tokens x precio de lista (precios.json)"
    return r


def copilot(salida: str, precios: dict) -> dict:
    r = {"costo_usd": None, "tokens_entrada": None, "tokens_salida": None, "fuente_costo": None,
         "solicitudes_premium": None}
    m = re.search(r"([\d.,]+)\s*Premium requests?", salida, re.I)
    if m:
        n = float(m.group(1).replace(",", "."))
        r["solicitudes_premium"] = n
        p = precios.get("copilot_por_solicitud_premium")
        if p is not None:
            r["costo_usd"] = n * p
            r["fuente_costo"] = "solicitudes premium x precio (precios.json)"
    return r


def opencode(salida: str, precios: dict) -> dict:
    costo = 0.0
    ent = sal = 0
    vistos = False
    for ev in _lineas_json(salida):
        for c in _buscar(ev, "cost"):
            if isinstance(c, (int, float)):
                costo += c
                vistos = True
        for t in _buscar(ev, "tokens"):
            if isinstance(t, dict):
                ent += t.get("input") or 0
                sal += t.get("output") or 0
    return {"costo_usd": costo if vistos else None, "tokens_entrada": ent or None,
            "tokens_salida": sal or None,
            "fuente_costo": "informado por la herramienta" if vistos else None}


LECTORES = {"claude": claude, "codex": codex, "copilot": copilot, "opencode": opencode}


def leer(herramienta: str, salida: str, precios: dict) -> dict:
    return LECTORES[herramienta](salida, precios)


def consulto_api(texto: str) -> bool:
    """True si el registro muestra una respuesta real de openFDA, no solo la URL.

    La URL aparece en PREGUNTA.md, así que sola no prueba nada; "last_updated" y "results"
    solo vienen en lo que devuelve la API.
    """
    return "last_updated" in texto and '"results"' in texto.replace('\\"', '"')
