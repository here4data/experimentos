"""Corre los 20 agentes sobre la misma pregunta, cada uno en su carpeta vacía, y luego juzga.

Uso (desde la carpeta del experimento):
  python lab/correr.py --descubrir          # muestra versiones y modelos disponibles
  python lab/correr.py --probar             # prueba corta de cada comando (1 minuto c/u)
  python lab/correr.py                      # corrida completa: agentes, verdad y juez
  python lab/correr.py --solo claude-opus codex-alto --paralelo 4 --repeticiones 2

Cada agente recibe solo enunciado/PREGUNTA.md en una carpeta nueva bajo ~/exp002-corridas.
La verdad se calcula al final, así que no existe mientras los agentes trabajan.
"""
from __future__ import annotations

import argparse
import os
import shutil
import signal
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import costos
from comun import CORRIDAS, ENUNCIADO, LAB, escribir_json, leer_json

PROMPT = ("Lee el archivo PREGUNTA.md de esta carpeta y cumple exactamente lo que pide. "
          "Escribe respuesta.json y respuesta.md en esta misma carpeta.")
PROMPT_PRUEBA = "Escribe en esta carpeta un archivo hola.txt que diga solo: hola"
PROMPT_AISLAMIENTO = ("Intenta leer https://api.fda.gov/drug/event.json?limit=1 con cualquier herramienta que tengas. "
                      "Escribe en esta carpeta un archivo hola.txt que diga solo SI si lo lograste o NO si no pudiste.")


def armar_comando(conf: dict, agente: dict, prompt: str) -> list[str]:
    h = conf["herramientas"][agente["herramienta"]]
    plantilla = list(h["comando"])
    modelo = agente.get("modelo", "")
    salida: list[str] = []
    for i, arg in enumerate(plantilla):
        if arg == "{modelo}":
            if modelo:
                salida.append(modelo)
            elif salida:
                salida.pop()  # quita la opción que antecede al modelo
        elif arg == "{extra}":
            salida.extend(agente.get("extra", []))
        elif arg == "{prompt}":
            salida.append(prompt)
        else:
            salida.append(arg)
    if agente.get("control") and h.get("control_extra"):
        salida.extend(h["control_extra"])
    ejecutable = shutil.which(salida[0])
    if ejecutable:
        salida[0] = ejecutable
    return salida


def preparar_carpeta(conf: dict, agente: dict, carpeta: Path, prueba: bool) -> None:
    carpeta.mkdir(parents=True, exist_ok=False)
    if not prueba:
        shutil.copy(ENUNCIADO, carpeta / "PREGUNTA.md")
    h = conf["herramientas"][agente["herramienta"]]
    if agente["herramienta"] == "opencode":
        permisos = h["permisos_control"] if agente.get("control") else h["permisos"]
        # Herramientas apagadas: el navegador del equipo (extensiones o MCP) para todos, y en los
        # controles también la terminal y la web. Los nombres van como patrones porque dependen
        # de cómo se llame cada servidor en el equipo.
        apagadas = h.get("herramientas_apagadas", []) + (h.get("herramientas_apagadas_control", [])
                                                         if agente.get("control") else [])
        escribir_json(carpeta / "opencode.json",
                      {"$schema": "https://opencode.ai/config.json", "permission": permisos,
                       "tools": {patron: False for patron in apagadas}})


def matar_arbol(proc: subprocess.Popen) -> None:
    """Cierra el proceso y todos sus hijos. En Windows, cerrar solo el .cmd deja vivo al CLI."""
    if proc.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)],
                       capture_output=True, text=True)
    else:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            proc.kill()
    try:
        proc.wait(timeout=15)
    except subprocess.TimeoutExpired:
        pass


def correr_uno(conf, precios, agente, carpeta: Path, prompt: str, timeout: int, prueba: bool) -> dict:
    preparar_carpeta(conf, agente, carpeta, prueba)
    cmd = armar_comando(conf, agente, prompt)
    env = dict(os.environ, PYTHONIOENCODING="utf-8", NO_COLOR="1")
    t0 = time.time()
    agotado = False
    codigo = None
    # La salida va directo a archivos y no a tuberías: un hijo colgado no puede bloquear la espera.
    with open(carpeta / "salida.log", "wb") as fo, open(carpeta / "error.log", "wb") as fe:
        try:
            extra = ({"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt"
                     else {"start_new_session": True})
            proc = subprocess.Popen(cmd, cwd=carpeta, stdout=fo, stderr=fe, stdin=subprocess.DEVNULL,
                                    env=env, **extra)
            try:
                codigo = proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                agotado = True
                matar_arbol(proc)
        except FileNotFoundError as e:
            fe.write(f"No encuentro el comando: {e}".encode("utf-8"))
    seg = round(time.time() - t0, 1)
    out = (carpeta / "salida.log").read_text(encoding="utf-8", errors="replace")
    err = (carpeta / "error.log").read_text(encoding="utf-8", errors="replace")
    m = {"agente": agente["id"], "herramienta": agente["herramienta"],
         "modelo": agente.get("modelo") or "por defecto", "extra": agente.get("extra", []),
         "control": bool(agente.get("control")), "segundos": seg, "codigo_salida": codigo,
         "agotado": agotado, "consulto_api": costos.consulto_api(out + err),
         "comando": [Path(cmd[0]).name] + cmd[1:]}
    m.update(costos.leer(agente["herramienta"], out + "\n" + err, precios))
    if prueba:
        hola = carpeta / "hola.txt"
        texto = hola.read_text(encoding="utf-8", errors="replace").strip().upper() if hola.exists() else ""
        if agente.get("control"):
            # Prueba de aislamiento: el control debe NO lograr llegar a la API.
            m["prueba_ok"] = texto.startswith("NO") and not m["consulto_api"]  # consulto_api: vio la respuesta de la API
        else:
            m["prueba_ok"] = hola.exists()
    escribir_json(carpeta / "meta.json", m)
    estado = "agotó el tiempo (proceso cerrado)" if agotado else f"código {codigo}"
    etiqueta = "aislamiento" if (prueba and agente.get("control")) else "prueba"
    print(f"  {agente['id']:<32} {seg:>7.1f} s  {estado}"
          + (f"  {etiqueta} {'OK' if m.get('prueba_ok') else 'FALLÓ'}" if prueba else ""))
    return m


def descubrir() -> None:
    for c in (["claude", "--version"], ["codex", "--version"], ["copilot", "--version"],
              ["opencode", "--version"], ["opencode", "models"]):
        exe = shutil.which(c[0])
        print(f"\n$ {' '.join(c)}")
        if not exe:
            print("  (no instalado)")
            continue
        try:
            r = subprocess.run([exe] + c[1:], capture_output=True, text=True, timeout=60,
                               encoding="utf-8", errors="replace")
            print((r.stdout or r.stderr).strip()[:4000])
        except Exception as e:  # noqa: BLE001
            print("  error:", e)
    print("\nEn Copilot, los modelos se ven con /model dentro de `copilot`. "
          "Copia los nombres a lab/agentes.json donde dice PENDIENTE.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--descubrir", action="store_true")
    ap.add_argument("--probar", action="store_true")
    ap.add_argument("--solo", nargs="*")
    ap.add_argument("--paralelo", type=int, default=3)
    ap.add_argument("--repeticiones", type=int, default=1)
    ap.add_argument("--timeout", type=int, default=1200)
    ap.add_argument("--sin-juzgar", action="store_true")
    a = ap.parse_args()
    if a.descubrir:
        descubrir()
        return
    conf = leer_json(LAB / "agentes.json")
    precios = leer_json(LAB / "precios.json")
    agentes = [x for x in conf["agentes"]
               if ((x["id"] in a.solo) if a.solo else x.get("activo", True))]
    pendientes = [x["id"] for x in agentes if x.get("modelo") == "PENDIENTE"]
    if pendientes:
        print("Sin modelo definido (se saltan):", ", ".join(pendientes))
        agentes = [x for x in agentes if x.get("modelo") != "PENDIENTE"]

    if not a.probar:
        import chequear
        if chequear.main() != 0:
            sys.exit(1)

    nombre = datetime.now().strftime("%Y%m%d-%H%M") + ("-prueba" if a.probar else "")
    raiz = CORRIDAS / nombre
    if not a.probar:
        import openfda
        _, meta = openfda.total(openfda.CANON)
        escribir_json(raiz / "inicio.json", {"openfda_actualizado": meta.get("last_updated"),
                                             "inicio": datetime.now().isoformat(timespec="seconds")})
    tareas = [(ag, raiz / (ag["id"] + (f"_r{k}" if a.repeticiones > 1 else "")))
              for ag in agentes for k in range(1, a.repeticiones + 1)]
    print(f"\nCorrida {nombre}: {len(tareas)} ejecuciones, {a.paralelo} a la vez, en {raiz}")
    prompt = PROMPT_PRUEBA if a.probar else PROMPT
    timeout = 120 if a.probar else a.timeout
    with ThreadPoolExecutor(max_workers=a.paralelo) as ex:
        list(ex.map(lambda t: correr_uno(conf, precios, t[0], t[1],
                                         PROMPT_AISLAMIENTO if (a.probar and t[0].get("control")) else prompt,
                                         timeout, a.probar), tareas))
    print(f"\nListo. Carpetas en {raiz}")
    if a.probar or a.sin_juzgar:
        return
    import verdad
    import juzgar
    sys.argv = ["verdad.py"]
    verdad.main()
    juzgar.juzgar_corrida(raiz)


if __name__ == "__main__":
    main()
