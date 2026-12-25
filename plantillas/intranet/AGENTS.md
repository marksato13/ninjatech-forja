# Intranet

- Lee la documentación de Next 16 en `node_modules/next/dist/docs/` antes de usar una API: cambió respecto a versiones anteriores.
- **No agregues claves propias.** La única puerta es `servicio/src/intranet/sso.py`. Un cambio ahí lleva su prueba en `servicio/tests/test_sso.py`.
- Los flujos de aprobación viven en `servicio/src/intranet/flujos.py` y se levantan con cada cliente.
- Quien autoriza es la API. La web solo decide qué se dibuja.
- Una tabla nueva lleva política de empresa y de alcance, y entra en `servicio/tests/test_aislamiento.py`.
- Una ruta nueva usa `Depends(requiere(...), scope="function")` y registra en auditoría lo que cambia.
- Lo que sirva a otra plantilla con sesión va a `paquetes/panel`.
- `servicio/demo/` no se despliega: es un directorio de empresa simulado que deja entrar sin clave.
