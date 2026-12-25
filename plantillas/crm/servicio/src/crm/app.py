"""API del CRM: las rutas del núcleo más las propias."""

from fastapi import FastAPI
from nucleo.app import crear_app

from crm import captacion, contactos, correos, inicio, oportunidades, permisos, tareas
from crm.config import configuracion


def crear_crm() -> FastAPI:
    configuracion()  # si falta algo, no arranca
    permisos.instalar()
    app = crear_app()
    app.title = "CRM"
    for router in (
        inicio.router,
        oportunidades.router,
        contactos.router,
        tareas.router,
        correos.router,
        captacion.router,
        captacion.publico,
    ):
        app.include_router(router)
    return app


app = crear_crm()
