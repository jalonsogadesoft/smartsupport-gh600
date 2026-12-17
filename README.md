# smartsupport-gh600
Laboratorio integrador de desarrollo agéntico, datos ficticios

## API de ejemplo local

Ejecutar desde la raíz con `python -m app.api`. Escucha únicamente en
`127.0.0.1:8000` y no debe desplegarse públicamente. Las incidencias se
mantienen en memoria y se pierden al detener el servidor.

- `GET /health` devuelve `{"status": "ok"}`.
- `GET /incidents` devuelve la lista de incidencias.
- `POST /incidents` recibe un objeto JSON con `title`, `description` y
  `severity` (y opcionalmente `category`, por defecto `general`). Devuelve
  la incidencia creada con estado HTTP 201; los datos inválidos o duplicados
  producen un error 400.

Ejemplo:

```sh
curl -X POST http://127.0.0.1:8000/incidents \
  -H 'Content-Type: application/json' \
  -d '{"title":"Acceso bloqueado","description":"No entra","severity":"alta"}'
```

## Exportación CSV por severidad

La función `app.incidents.export_csv(incidents, severity=None)` exporta todas
las incidencias si se omite `severity`, o filtra por una severidad exacta:
`baja`, `media`, `alta` o `critica`. Los filtros no admitidos provocan
`ValueError("Severidad no valida")`. El CSV conserva las columnas
`id,title,description,severity,category,status`; si no hay incidencias que
coincidan, devuelve únicamente la cabecera.

Ejecutar las pruebas con `python -m unittest discover -s tests -v`.

## SLA por severidad

| Severidad | SLA (horas) |
| --- | ---: |
| baja | 72 |
| media | 24 |
| alta | 8 |
| critica | 2 |

Decisión: el SLA de severidad crítica es de 2 horas, no de 24; se mantienen
los valores de las demás severidades. Cualquier cambio de SLA debe documentar
la decisión correspondiente.
