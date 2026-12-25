# CRM

- Lee la documentación de Next 16 en `node_modules/next/dist/docs/` antes de usar una API: cambió respecto a versiones anteriores.
- **Nada de fuera se llama desde una ruta.** Se encola con `crm.cola.encolar` y lo manda el trabajador. Un canal nuevo va en `servicio/src/crm/canales.py`.
- Lo que pasa cuando una venta se crea, se mueve o se cierra vive solo en `servicio/src/crm/reacciones.py`.
- Las etapas, los plazos y los motivos están en `servicio/src/crm/embudo.py` y se levantan con cada cliente.
- `POST /captacion` es la única ruta sin sesión. No le agregues datos en la respuesta.
- Quien autoriza es la API. La web solo decide qué se dibuja.
- Una tabla nueva lleva política de empresa y de alcance, y entra en `servicio/tests/test_aislamiento.py`.
- Una ruta nueva usa `Depends(requiere(...), scope="function")` y registra en auditoría lo que cambia.
- Sin animaciones: se usa todo el día. Lo que sirva a otra plantilla con sesión va a `paquetes/panel`.
