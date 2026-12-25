# Portal de cliente

- Lee la documentación de Next 16 en `node_modules/next/dist/docs/` antes de usar una API: cambió respecto a versiones anteriores.
- Quien autoriza es la API. La web solo decide qué se dibuja.
- Una tabla nueva lleva política de empresa y de alcance, y entra en `servicio/tests/test_aislamiento.py`.
- Una ruta nueva usa `Depends(requiere(...), scope="function")` y registra en auditoría lo que cambia.
- Lo que sirva a otra plantilla con sesión va a `paquetes/panel`.
