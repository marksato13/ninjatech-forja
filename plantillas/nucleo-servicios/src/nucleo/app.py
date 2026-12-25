"""Aplicación FastAPI del núcleo de servicios."""

from fastapi import FastAPI
from sqlalchemy import text

from nucleo.auditoria.rutas import router as auditoria
from nucleo.auth.rutas import router as auth
from nucleo.auth.sesion_rutas import router as sesion
from nucleo.clientes.rutas import router as clientes
from nucleo.comun.peticion import middleware_de_peticion
from nucleo.db import motor
from nucleo.organizaciones.rutas import miembros, plataforma


def crear_app() -> FastAPI:
    app = FastAPI(title="Ninja Tech · Núcleo de servicios", version="0.1.0")
    app.middleware("http")(middleware_de_peticion)
    for router in (auth, sesion, plataforma, miembros, clientes, auditoria):
        app.include_router(router)

    @app.get("/salud", tags=["operación"])
    def salud() -> dict[str, str]:
        with motor().connect() as c:
            c.execute(text("SELECT 1"))
        return {"estado": "ok"}

    return app


app = crear_app()
