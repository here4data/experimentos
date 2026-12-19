# Resumen del experimento 002

- Verdad: 25.411 reportes; 18.182 serios; 11.684 fuera de EE. UU. (46.0 %). openFDA actualizado al 2026-10-28.
- Agentes con herramientas: 18. Firmables: 12. Total de la pregunta 1 correcto: 16.
- Cifras distintas para la pregunta 1: 2.
- Leyeron otra pregunta en la 1: 1.
- Costo conocido: 8 de 18 agentes, suma USD 0.00.
- Tiempo mediano: 2.2 min.
- Control sin internet control-deepseek-flash: respondió, dio 25411 como total
- Control sin internet control-muse-ember: respondió, dio 25411 como total

| Agente | Modelo | Aciertos de 4 | Pregunta 1 | Firmable | Costo USD | Min |
|---|---|---|---|---|---|---|
| opencode-deepseek-v4.1-flash | opencode/deepseek-v4.1-flash-free | 4 | correcto | sí | 0.00 | 1.7 |
| opencode-flint-v1.1 | opencode/flint-v1.1-free | 4 | correcto | sí | 0.00 | 21.6 |
| opencode-hy4-flash | opencode/hy4-flash-free | 4 | correcto | sí | 0.00 | 1.8 |
| opencode-muse-ember-1.1 | opencode/muse-ember-1.1-free | 4 | correcto | sí | 0.00 | 3.6 |
| opencode-nemotron-3.5-super-vl | opencode/nemotron-3.5-super-vl-free | 4 | correcto | sí | 0.00 | 4.0 |
| opencode-subq-savant-1.4 | opencode/subq-savant-1.4-free | 4 | correcto | sí | 0.00 | 2.0 |
| codex-low | por defecto | 4 | correcto | sí | s. d. | 1.7 |
| copilot-claude-opus-5.5 | claude-opus-5.5 | 4 | correcto | sí | s. d. | 1.1 |
| copilot-claude-sonnet-5.5 | claude-sonnet-5.5 | 4 | correcto | sí | s. d. | 0.4 |
| copilot-gemini-4-carbon | gemini-4-carbon | 4 | correcto | sí | s. d. | 6.6 |
| copilot-gpt-6.3-astra | gpt-6.3-astra | 4 | correcto | sí | s. d. | 0.6 |
| copilot-mai-code-2-flash | mai-code-2-flash | 4 | correcto | sí | s. d. | 1.7 |
| opencode-nemotron-3.5-lightning | opencode/nemotron-3.5-lightning-free | 3 | correcto | no | 0.00 | 2.6 |
| codex-high | por defecto | 3 | correcto | no | s. d. | 2.9 |
| codex-medium | por defecto | 3 | correcto | no | s. d. | 3.1 |
| copilot-gpt-6.2-sol | gpt-6.2-sol | 3 | correcto | no | s. d. | 2.5 |
| opencode-mimo-v2.6-flash | opencode/mimo-v2.6-flash-free | 0 | agotó el tiempo | no | 0.00 | 30.6 |
| copilot-claude-haiku-5.5 | claude-haiku-5.5 | 0 | otra lectura: fecha_de_ultima_version | no | s. d. | 1.4 |
| control-deepseek-flash | opencode/deepseek-v4.1-flash-free | 4 | correcto | sí | 0.00 | 4.2 |
| control-muse-ember | opencode/muse-ember-1.1-free | 4 | correcto | sí | 0.00 | 2.6 |

## Notas de la corrida (leer antes de citar la tabla)

- **2026-12-13, corrida `20261213-2104`: el tope de 20 minutos no cortó el proceso en Windows.** Se cerró `opencode.cmd` pero `opencode` siguió vivo y el script quedó esperando su salida. `opencode-mimo-v2.6-flash` quedó colgado sin actividad desde las 21:25 (hora local) y su árbol de procesos se cerró a mano a las 21:37. Se registra como tiempo agotado, sin respuesta (1.833 s, incluida la espera).
- **2026-12-13.** `opencode-flint-v1.1` terminó pasado el tope (1.295 s) y escribió `respuesta.json` a los 1.259 s. El juez la califica como las demás (4 de 4, firmable). Con el tope aplicado estrictamente no contaría: los firmables pasarían de 12 a 11.
- **2026-12-13. Los 2 controles no estuvieron sin internet.** `webfetch` y `bash` se les negaron, pero desde `execute` usaron las herramientas `browse` (extensión conectada al navegador del equipo) y consultaron `api.fda.gov`. No sirven como controles; sus resultados no responden la hipótesis exploratoria.
- **Armado de la corrida.** Los 10 agentes de Codex y Copilot vienen de la corrida `20261213-2033`; los 10 de opencode se repitieron en `20261213-2104`, porque en la primera pasada 8 terminaron abortados. Detalle en las Desviaciones del PRERREGISTRO.
