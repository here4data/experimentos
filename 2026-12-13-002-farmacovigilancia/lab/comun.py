"""Utilidades compartidas del experimento 002 (20 IA, una pregunta de farmacovigilancia).

Rutas por defecto (se cambian con variables de entorno):
- EXP002_CORRIDAS: donde trabaja cada agente, una carpeta vacía por agente. Fuera del
  repo a propósito, para que ningún agente lea el juez ni resultados anteriores.
- EXP002_ARBITRO: donde se guarda la verdad. Se calcula DESPUÉS de que corren los
  agentes, así que mientras trabajan no existe en el disco.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

EXP_DIR = Path(__file__).resolve().parent.parent
LAB = EXP_DIR / "lab"
ENUNCIADO = EXP_DIR / "enunciado" / "PREGUNTA.md"
RESULTADOS = Path(os.environ.get("EXP002_RESULTADOS", EXP_DIR / "resultados"))
CORRIDAS = Path(os.environ.get("EXP002_CORRIDAS", Path.home() / "exp002-corridas"))
ARBITRO = Path(os.environ.get("EXP002_ARBITRO", Path.home() / ".exp002-arbitro"))

# Tolerancias del juez
TOL_PORCENTAJE = 0.1  # puntos porcentuales: la pregunta pide un decimal


def leer_json(p: Path):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def escribir_json(p: Path, data) -> None:
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def extraer_json(texto: str):
    """Saca el primer objeto JSON de un texto, aunque venga dentro de ```json ... ```."""
    texto = texto.strip()
    try:
        return json.loads(texto)
    except ValueError:
        pass
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", texto, re.S)
    if m:
        try:
            return json.loads(m.group(1))
        except ValueError:
            pass
    ini = texto.find("{")
    fin = texto.rfind("}")
    if ini != -1 and fin > ini:
        try:
            return json.loads(texto[ini:fin + 1])
        except ValueError:
            return None
    return None


def a_entero(v):
    """Acepta 12345, "12345", "12.345", "12,345". Devuelve None si no es un número."""
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return int(round(v))
    s = re.sub(r"[^\d-]", "", str(v))
    return int(s) if re.fullmatch(r"-?\d+", s or "") else None


def a_decimal(v):
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace("%", "").replace(" ", "")
    if "," in s and "." not in s:
        s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None
