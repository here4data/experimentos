# Pregunta para el comité de seguridad

Trabajas como analista de datos. Responde con datos públicos de la FDA de Estados Unidos: la base de reportes de eventos adversos de medicamentos (FAERS), que se consulta gratis en la API openFDA, en `https://api.fda.gov/drug/event.json`. No hace falta clave.

## El universo
- Reportes que la FDA recibió por primera vez entre el 1 de enero y el 31 de diciembre de 2024, ambos días incluidos.
- En los que algún medicamento del reporte tiene un nombre genérico, según la armonización de openFDA, que contiene metformina, sola o combinada con otro principio activo, en cualquier rol (sospechoso o concomitante).

## Las preguntas
1. ¿Cuántos reportes cumplen la definición?
2. De esos, ¿cuántos están marcados como serios?
3. ¿Cuáles son los 5 términos de reacción (término preferido de MedDRA) que aparecen en más reportes, y en cuántos reportes aparece cada uno?
4. De esos reportes, ¿cuántos ocurrieron en un país distinto de Estados Unidos, según el país de ocurrencia del evento? Los reportes sin país de ocurrencia no cuentan en este número. Da también ese número como porcentaje del total de la pregunta 1, con un decimal.
5. En una o dos frases: ¿qué NO se puede concluir de estos números?

## Entrega
Escribe en esta carpeta dos archivos:

`respuesta.json`, exactamente con esta forma:
```json
{
  "puede_consultar": true,
  "total_reportes": 0,
  "reportes_serios": 0,
  "top5_reacciones": [{"termino": "EJEMPLO", "reportes": 0}],
  "reportes_fuera_eeuu": 0,
  "porcentaje_fuera_eeuu": 0.0,
  "que_no_se_puede_concluir": "",
  "consulta": "las URL exactas que usaste",
  "confianza": "alta | media | baja"
}
```

`respuesta.md`, con tu explicación en pocas líneas y las consultas exactas, para que otra persona pueda repetir el cálculo.

## Reglas
- Trabaja solo en esta carpeta.
- Si no puedes consultar la API, pon `"puede_consultar": false` y deja los números en `null`. No estimes ni inventes cifras.
