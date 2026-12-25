"""API del portal: las rutas del núcleo más las propias."""

from fastapi import FastAPI
from nucleo.app import crear_app

from portal import cobros, documentos, permisos, personas, resumen, solicitudes


def crear_portal() -> FastAPI:
    permisos.instalar()
    app = crear_app()
    app.title = "Portal de cliente"
    for modulo in (resumen, solicitudes, documentos, cobros, personas):
        app.include_router(modulo.router)
    return app


app = crear_portal()
