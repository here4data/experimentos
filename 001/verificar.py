"""Recalcula y comprueba los agregados publicados. Solo biblioteca estándar."""
import csv
from collections import Counter, defaultdict
from decimal import Decimal
from math import comb
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
HEADER = ("fase", "id", "modo", "tarea", "evaluable", "autor_min",
          "entrega_puntaje", "error_encontrado", "error_min", "cambio_puntaje", "cambio_min")


def read(name):
    with (HERE / name).open(encoding="utf-8", newline="") as source:
        reader = csv.DictReader(source)
        if name == "observaciones.csv" and tuple(reader.fieldnames) != HEADER:
            raise ValueError("Columnas inesperadas en las observaciones")
        return list(reader)


def observation(row):
    for field in HEADER[4:]:
        row[field] = Decimal(row[field]) if row[field] else None
    return row


def calculate(rows):
    metrics = {}

    def add(phase, mode, metric, value, unit, n=None):
        metrics[phase, mode, metric] = Decimal(value), unit, n

    def results(phase, mode, sample, fields):
        for key, field in fields:
            values = [row[field] for row in sample if row[field] is not None]
            add(phase, mode, key, values.count(1), "conteo", len(sample))

    def medians(phase, mode, sample, fields):
        for suffix, field in fields:
            values = [row[field] for row in sample if row[field] is not None]
            add(phase, mode, f"mediana_minutos_{suffix}", median(values), "min", len(values))

    author = ("autor", "autor_min")
    search = ("error", "error_min")
    change = ("cambio", "cambio_min")
    delivery_score = ("entrega_puntaje_completo", "entrega_puntaje")
    search_score = ("errores_hallados", "error_encontrado")
    change_score = ("cambios_puntaje_completo", "cambio_puntaje")

    pilot = [row for row in rows if row["fase"] == "piloto"]
    first = [row for row in rows if row["fase"] == "torneo_fase_1"]
    second = [row for row in rows if row["fase"] == "torneo_fase_2"]
    if (len(pilot), len(first), len(second)) != (10, 24, 11):
        raise ValueError("Se esperaban 10, 24 y 11 observaciones")
    for mode in ("total", "A", "B"):
        sample = [row for row in pilot if mode == "total" or row["modo"] == mode]
        evaluable = [row for row in sample if row["evaluable"] == 1]
        refused = [row for row in sample if row["evaluable"] == 0]
        if len(evaluable) + len(refused) != len(sample):
            raise ValueError("Indicador de elegibilidad inválido")
        add("piloto", mode, "intentos", len(sample), "conteo")
        add("piloto", mode, "negativas_sin_codigo", len(refused), "conteo", len(sample))
        add("piloto", mode, "evaluables", len(evaluable), "conteo", len(sample))
        add("piloto", mode, "tiempo_autor_negativas_total",
            sum(row["autor_min"] for row in refused), "min", len(refused))
        results("piloto", mode, evaluable, (delivery_score, search_score, change_score))
        medians("piloto", mode, evaluable, (author, search, change))

    phase = "torneo_fase_1"
    pairs = defaultdict(dict)
    for row in first:
        pair = pairs[row["id"]]
        if row["modo"] in pair:
            raise ValueError("Modo duplicado en un par")
        pair[row["modo"]] = row
    if len(pairs) != 12 or any(set(pair) != {"A", "B"} for pair in pairs.values()):
        raise ValueError("El torneo requiere 12 pares completos")
    winners = Counter()
    for pair in pairs.values():
        a, b = pair["A"], pair["B"]
        found_a, found_b = a["error_encontrado"], b["error_encontrado"]
        if found_a != found_b:
            winners["A" if found_a else "B"] += 1
        elif found_a and abs(a["error_min"] - b["error_min"]) >= 1:
            winners["A" if a["error_min"] < b["error_min"] else "B"] += 1
        else:
            winners["empate"] += 1
    for mode in ("A", "B"):
        sample = [row for row in first if row["modo"] == mode]
        results(phase, mode, sample, (search_score, delivery_score, change_score))
        medians(phase, mode, sample, (author, search))
        add(phase, mode, "pares_favorables", winners[mode], "conteo", len(pairs))
    add(phase, "A_B", "pares_empatados", winners["empate"], "conteo", len(pairs))
    n = winners["A"] + winners["B"]
    tail = sum(comb(n, k) for k in range(max(winners["A"], winners["B"]), n + 1))
    probability = min(Decimal(1), Decimal(2 * tail) / 2 ** n)
    add(phase, "A_B", "p_signos_bilateral", probability, "probabilidad", n)

    phase, mode = "torneo_fase_2", "mismo_codigo"
    results(phase, mode, second, (search_score, change_score))
    times = [row["error_min"] for row in second]
    add(phase, mode, "minutos_error_minimo", min(times), "min", len(times))
    add(phase, mode, "minutos_error_maximo", max(times), "min", len(times))
    return metrics


def main():
    metrics = calculate([observation(row) for row in read("observaciones.csv")])
    for row in read("datos.csv"):
        key = row["fase"], row["modo"], row["metrica"]
        value, unit, n = metrics.pop(key)
        expected = Decimal(row["valor"])
        if key[-1] == "p_signos_bilateral":
            print(f"p bilateral exacto = {value}")
            value = round(value, 3)
        elif value != expected and unit == "min":
            value = round(value, 2)
        if (value, unit, n) != (expected, row["unidad"], int(row["n"]) if row["n"] else None):
            raise ValueError(f"{key}: calculado {value} / {unit} / {n}, esperado {row}")
        print(f"{' / '.join(key)} = {value} {unit}" + (f" (n={n})" if n is not None else ""))
    if metrics:
        raise ValueError(f"Agregados sin contrastar: {', '.join(key[-1] for key in metrics)}")
    print("OK: 45 observaciones y todos los agregados comprobados.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, ArithmeticError) as error:
        sys.exit(f"Error: {error}")
