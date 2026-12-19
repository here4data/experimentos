# Experimento 002 · 20 IA, una pregunta de farmacovigilancia

**Pregunta:** si 20 agentes de IA reciben la misma pregunta de un comité, con la fuente pública a un clic y una sola respuesta correcta, ¿cuántos aciertan, cuántos contestan otra pregunta sin avisar, cuánto cuesta cada uno y cuál firmarías?

Datos: reportes públicos de eventos adversos de la FDA (FAERS) en la API openFDA. Juez: una consulta exacta a la misma API. Sin conclusiones clínicas, solo concordancia con el dato. Hipótesis y reglas fijadas antes de correr: [PRERREGISTRO.md](PRERREGISTRO.md).

## Diseño en una tabla

| Paso | Script | Qué hace |
|---|---|---|
| Chequeo | `lab/chequear.py` | Confirma que openFDA responde y que el universo no está vacío. No escribe nada |
| Agentes | `lab/correr.py` | Cada agente trabaja solo en una carpeta vacía con `enunciado/PREGUNTA.md`; guarda su salida, tiempo y costo |
| Verdad | `lab/verdad.py` | Consultas exactas a openFDA, después de los agentes, más las lecturas alternativas |
| Juez | `lab/juzgar.py` | Clasifica cada cifra (correcta, otra lectura, incorrecta), marca las firmables y arma la tabla |

## Cómo correrlo (Windows, macOS o Linux)

Requisitos: Python 3.10 o superior, sin paquetes extra, y las herramientas que vayas a comparar ya instaladas y con sesión iniciada: `claude`, `codex`, `copilot`, `opencode`. Todo se corre desde esta carpeta.

```
python pruebas/ensayo.py
python lab/chequear.py
```
El ensayo no usa internet. El chequeo es la puerta: si openFDA no responde o el total sale en cero, no sigas.

Los 20 agentes ya traen modelo en `lab/agentes.json`: 3 de Codex, 7 por Copilot CLI (incluida la familia Claude), 8 gratis de opencode y 2 controles sin internet. Claude Code queda apagado (`"activo": false`); enciéndelo si quieres compararlo como herramienta. `python lab/correr.py --descubrir` solo hace falta si algún modelo falla en la prueba. Si quieres costo en dólares para Codex y Copilot, llena `lab/precios.json` con el precio de lista y su fecha.

```
python lab/correr.py --probar
python lab/correr.py --paralelo 3
```
La prueba manda a cada agente escribir `hola.txt` y te dice cuál comando falla antes de gastar. La corrida completa toma alrededor de una hora con 3 en paralelo. Al final calcula la verdad y deja `resultados/<corrida>/tabla.md`.

Opciones útiles: `--solo claude-opus codex-alto`, `--repeticiones 2` (mide si la misma IA cambia de cifra), `--timeout 1200`.

## Antes de correr, ojo
- Los agentes corren con permisos amplios (ejecutar comandos y usar internet) dentro de su carpeta en `~/exp002-corridas`. Corre en una cuenta sin secretos a la vista y cierra lo que no quieras que lean.
- Claude Code informa el costo en precio de API aunque uses una suscripción; las corridas consumen tu plan.
- Los agentes de opencode corren con las herramientas de navegador apagadas, pero un "sin internet" de configuración no es aislamiento real: `--probar` comprueba que los controles no lleguen a la API. Para un control a prueba de todo, córrelo en Windows Sandbox o en una máquina sin red.
- openFDA sin clave permite 1.000 consultas al día por IP. Una corrida usa pocas decenas para la verdad, más las que hagan los agentes.

## Estado
Corrida única: 13 dic 2026, `resultados/20261213-2104/tabla.md`. 12 de 18 firmables según la regla prerregistrada; los 2 controles no fueron válidos (llegaron a internet por el navegador del equipo). Lee las notas de la tabla y las Desviaciones del PRERREGISTRO antes de citar cifras.

Página con los resultados: https://here4data.github.io/experimentos/002/
