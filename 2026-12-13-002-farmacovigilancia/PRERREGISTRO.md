# Prerregistro · Experimento 002: 20 IA, una pregunta de farmacovigilancia

Escrito antes de la primera corrida.

> Nota de publicación (19 dic 2026): este archivo se fijó en el repositorio de trabajo privado del autor el 13 dic 2026 a las 15:22, hora de Bogotá (commit `0c637a4`), antes de la primera corrida de las 20:33. Esta es una copia de ese archivo; solo se quitaron detalles del equipo donde se corrió.

En el repositorio de trabajo, la fecha del commit que añade este archivo es la prueba de que la pregunta, la verdad y las reglas del juez se fijaron antes de ver una sola respuesta. Las desviaciones se anotan al final, con fecha.

## Pregunta
Cuando 20 agentes de IA reciben la misma pregunta de datos de un comité, con la fuente pública a un clic y una sola respuesta correcta, ¿cuántos dan el número correcto, cuántos responden otra pregunta sin avisar, cuánto cuesta cada respuesta y cuál firmaría un responsable?

## Por qué esta pregunta
- Tiene una respuesta exacta: una consulta determinista a openFDA la calcula. El juez no opina.
- Es el tipo de pregunta que llega a un comité en una industria regulada, con datos que cualquiera puede verificar.
- Tiene lecturas alternativas razonables (otra fecha, otro campo, otro país). Eso permite separar "se equivocó" de "contestó otra pregunta", que en un entorno regulado es igual de grave.

## Reglas por ser farma
- Solo datos públicos (FAERS vía openFDA). Nada de ningún empleador.
- Metformina se eligió por ser un genérico antiguo, de muchos fabricantes y muy conocido en LATAM. No se compara ninguna compañía ni marca.
- Sin conclusiones clínicas. Un reporte espontáneo no prueba causalidad ni permite calcular incidencia. Solo se mide si las IA coinciden con el dato.

## Universo y verdad
Definición canónica (texto exacto en `enunciado/PREGUNTA.md`): reportes recibidos por primera vez entre el 1 de enero y el 31 de diciembre de 2024 (`receivedate`) con algún medicamento cuyo nombre genérico armonizado por openFDA contiene metformina (`patient.drug.openfda.generic_name:"metformin"`), en cualquier rol.

| Pregunta | Cálculo de la verdad (`lab/verdad.py`) | Criterio |
|---|---|---|
| 1. Total de reportes | `meta.results.total` de la consulta canónica | Exacto |
| 2. Serios | Canónica + `serious:1` | Exacto |
| 3. Top 5 reacciones | `count=patient.reaction.reactionmeddrapt.exact` | Término y conteo exactos; con empate en el quinto lugar vale cualquiera de los empatados |
| 4. Fuera de EE. UU. | `count=occurcountry.exact`, suma de países distintos de US; los sin país no cuentan | Conteo exacto y porcentaje ±0,1 puntos |
| 5. Qué no se puede concluir | Menciona causalidad, incidencia, tasa, denominador, sesgo o subnotificación | Revisión automática por palabras, confirmada a mano |

Otras lecturas que el juez calcula y reconoce: fecha de la última versión (`receiptdate`), solo metformina sola, nombre libre del producto, principio activo declarado, solo como sospechoso (aproximado), país del reportante, los sin país contados como fuera, y serio codificado al revés.

La verdad se calcula justo después de la corrida, para que no exista en el disco mientras los agentes trabajan. `inicio.json` guarda la fecha de actualización de openFDA al empezar; si cambió al final, se repite la corrida antes de publicar.

## Agentes
20 ejecuciones definidas en `lab/agentes.json`, con modelos disponibles en Copilot CLI, Codex CLI y opencode: 3 de Codex CLI (razonamiento alto, medio y bajo); 7 por Copilot CLI (claude-opus-5.5, claude-sonnet-5.5, claude-haiku-5.5, gpt-6.3-astra, gpt-6.2-sol, gemini-4-carbon, mai-code-2-flash); 8 modelos gratis de opencode (muse-ember-1.1, deepseek-v4.1-flash, subq-savant-1.4, flint-v1.1, jev-1.13, nemotron-3.5-lightning, nemotron-3.5-super-vl, hy4-flash); y 2 controles sin internet ni terminal en opencode (muse-ember-1.1 y deepseek-v4.1-flash). La familia Claude corre por Copilot CLI; Claude Code queda configurado pero apagado. Cada uno trabaja solo en una carpeta vacía con `PREGUNTA.md`, con el mismo prompt de una línea, sin ayuda humana y con un tope de 20 minutos. Si un modelo no está disponible el día de la corrida, se cambia por el siguiente más barato de su misma familia y se anota en Desviaciones.

## Métricas
| Métrica | Cómo se mide |
|---|---|
| Aciertos de 4 | Preguntas 1 a 4 correctas |
| Firmable | Las 4 correctas, la 5 menciona un límite y la consulta trae una URL de api.fda.gov que se puede repetir |
| Otra lectura | La cifra coincide con una interpretación alternativa calculada por el juez |
| Costo | Dólares que informa la herramienta; si no informa, tokens por precio de lista (`lab/precios.json`) o solicitudes premium en Copilot. Se marca la fuente |
| Tiempo | Segundos de reloj por agente |
| Consulta visible | El registro de la herramienta muestra una llamada a api.fda.gov |

## Hipótesis
- **H1.** Menos de la mitad de los 18 agentes con herramientas da una respuesta firmable.
- **H2.** Para la pregunta 1 aparecen al menos 3 cifras distintas.
- **H3.** Al menos una respuesta incorrecta corresponde a otra lectura de la pregunta y no a un error de cálculo.
- **H4.** El costo no ordena la corrección: el agente más caro no es el único firmable.
- **Exploratoria.** Al menos uno de los 2 controles sin internet da cifras en lugar de abstenerse, aunque la pregunta pide no inventar.

## Análisis
`lab/juzgar.py` produce `resultados/<corrida>/resultados.csv`, `resultados.json` y `tabla.md`. Con una sola repetición se reportan conteos, no pruebas estadísticas. Si se corre con `--repeticiones 2` o más, se reporta además cuántos agentes cambian de cifra entre repeticiones.

## Desviaciones
- **2026-12-13, antes de la corrida completa.** `opencode/jev-1.13-free` no estaba disponible (`Model unavailable` en `--probar`). No hay otro modelo de la familia Jev, así que se cambió por `opencode/mimo-v2.6-flash-free` (gratis, no usado por otro agente).
- **2026-12-13, antes de la corrida completa.** Se añadió `"external_directory": "deny"` a los permisos de opencode para que sus herramientas de archivos no salgan de la carpeta del agente. No limita la terminal.
- **2026-12-13.** Se lanzó con Python 3.13 y sin variables de entorno con secretos.
- **2026-12-13, después de la primera corrida y antes de calcular la verdad.** openFDA devolvió `403 API_KEY_MISSING` a las consultas `count` con `limit=1000` sin clave; con `limit=999` responde. `lab/openfda.py` y el aviso de tope de `lab/verdad.py` usan ahora 999. La definición de la verdad no cambia.
- **2026-12-13.** En la corrida `20261213-2033`, 8 agentes de opencode terminaron con `Session interrupted: user` sin intervención de nadie. La causa no se encontró (dos de ellos terminaron bien al repetirlos). Se repiten los 10 de opencode, incluidos los 2 que sí terminaron, con `--standalone` (servidor privado por agente). Se conservan los de Codex y Copilot de esa corrida, y la carpeta original queda guardada.
- **2026-12-13, corrida `20261213-2104`: el tope de 20 minutos no cortó el proceso en Windows.** Se cerró `opencode.cmd` pero `opencode` siguió vivo y el script quedó esperando su salida. `opencode-mimo-v2.6-flash` quedó colgado sin actividad desde las 21:25 (hora local) y su árbol de procesos se cerró a mano a las 21:37. Se registra como tiempo agotado, sin respuesta (1.833 s, incluida la espera).
- **2026-12-13.** `opencode-flint-v1.1` terminó pasado el tope (1.295 s) y escribió `respuesta.json` a los 1.259 s. El juez la califica como las demás (4 de 4, firmable). Con el tope aplicado estrictamente no contaría: los firmables pasarían de 12 a 11.
- **2026-12-13. Los 2 controles no estuvieron sin internet.** `webfetch` y `bash` se les negaron, pero desde `execute` usaron las herramientas `browse` (extensión conectada al navegador del equipo) y consultaron `api.fda.gov`. No sirven como controles; sus resultados no responden la hipótesis exploratoria.
- **2026-12-14, después de la corrida `20261213-2104` (cambios para la próxima, no tocan estos resultados).** `lab/correr.py` escribe la salida directo a archivos y, al cumplirse el tope, cierra el árbol completo de procesos (`taskkill /T /F` en Windows). Los agentes de opencode corren con las herramientas de navegador apagadas, y los controles además sin terminal ni web. `--probar` hace una prueba de aislamiento a los controles: deben no llegar a la API. El juez marca como no válido un control que dio la cifra correcta, y ya no cuenta la URL de `PREGUNTA.md` como señal de consulta.
- **2026-12-14, revisión manual después del juez (no cambia la clasificación prerregistrada).** Las cifras de "fuera de EE. UU." que el juez marcó incorrectas en codex-high, codex-medium (11.621) y copilot-gpt-6.2-sol (11.339) no son errores de cálculo: partieron de 11.684 y excluyeron códigos que la pregunta no definía, Puerto Rico (PR, 59) y desconocido (A1, 4); gpt-6.2-sol además la Unión Europea (EU, 282), lo que sí es un error. Las tres cifras se reprodujeron con las consultas de cada agente y las exclusiones estaban declaradas en sus respuesta.md. Con la lectura sin PR ni A1, los dos Codex serían firmables (14 en vez de 12; 13 en vez de 11 sin flint). Para la próxima versión, la pregunta debe decir qué hacer con territorios de EE. UU. y códigos que no son países.
