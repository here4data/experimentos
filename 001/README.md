# Experimento 001 · El interés de la deuda

El piloto y el torneo midieron un traspaso de código entre agentes en dos tareas con datos sintéticos, tienda y suscripciones. A delegó el análisis. B pidió además comentarios por bloque y un registro de decisiones. Tras la entrega se sembró un error. Otro agente buscó el error sin el chat del autor y, en una sesión nueva, recibió un cambio de requisito. El calificador automático verificó el hallazgo y el resultado del cambio.

## Archivos y reproducción

- [Informe y explorador](index.html)
- [45 observaciones sanitizadas](observaciones.csv) y [agregados de referencia](datos.csv)
- [Verificador en Python](verificar.py)

Descargue los dos CSV y el verificador a la misma carpeta. Ejecute `python verificar.py` con Python 3. El script recalcula las métricas y sus denominadores y devuelve un código de salida distinto de cero si encuentra diferencias. Reproduce el análisis de los registros históricos.

## Método

- **Piloto.** Diez intentos, cinco por modo. Hubo cinco negativas sin código. Los resultados de entrega, hallazgo y cambio se cuentan sobre las cinco corridas evaluables y los tiempos de esas corridas se resumen con medianas. Para las negativas se suma el tiempo del autor. Se usa el hallazgo del calificador aun cuando la ejecución reportó error.
- **Torneo, fase 1.** Doce pares A/B, uno por autor con los mismos datos en ambos modos. Gana el modo que encuentra el error si el otro falla. Si ambos lo encuentran, gana el que tarda al menos un minuto menos. El resto empata. La prueba de signos bilateral exacta usa los siete pares sin empate. Las medianas incluyen todos los tiempos registrados por modo.
- **Torneo, fase 2.** Once agentes distintos heredaron el mismo código de suscripciones, preparado en modo A. Se cuentan hallazgos y cambios con puntaje completo y se publica el rango observado de tiempos de búsqueda.
- **Columnas.** Fase, identificador, modo, tarea sintética, indicador de evaluación, tiempos en minutos, veredicto binario de búsqueda y puntajes de entrega y cambio de 0 a 1. Un campo vacío indica una medición ausente. Los identificadores P conservan el emparejamiento A/B y los H distinguen observaciones de la fase 2.

## Límites

El piloto usó un solo par de modelos y tuvo cinco negativas. Cambiaron los datos y el error sembrado entre corridas. La fase 1 del torneo cambió de heredero para algunos autores. Los tiempos incluyen latencia del modelo y no cuantifican esfuerzo humano ni costo. La muestra no permite declarar un ganador ni demostrar equivalencia. Una corrida por heredero en la fase 2 no sustenta un ranking general. No participaron humanos.
