"""Aplicación FastAPI del núcleo de servicios."""

from fastapi import FastAPI
from sqlalchemy import text

from nucleo.auditoria.rutas import router as auditoria
from nucleo.auth.rutas import con_clave as entrada_con_clave
from nucleo.auth.rutas import router as auth
from nucleo.auth.sesion_rutas import con_clave as cambios_con_clave
from nucleo.auth.sesion_rutas import router as sesion
from nucleo.clientes.rutas import router as clientes
from nucleo.comun.peticion import middleware_de_peticion
from nucleo.db import motor
from nucleo.organizaciones.rutas import miembros, plataforma


def crear_app(*, entrada_unica: bool = False) -> FastAPI:
    """Con `entrada_unica` la identidad la da el directorio de la empresa: no se publican
    las rutas de clave, ni las de alta de empresas y clientes, que ahí no tienen sentido."""
    app = FastAPI(title="Ninja Tech · Núcleo de servicios", version="0.1.0")
    app.middleware("http")(middleware_de_peticion)
    rutas = [auth, sesion, miembros, auditoria]
    if not entrada_unica:
        rutas += [entrada_con_clave, cambios_con_clave, plataforma, clientes]
    for router in rutas:
        app.include_router(router)

    @app.get("/salud", tags=["operación"])
    def salud() -> dict[str, str]:
        with motor().connect() as c:
            c.execute(text("SELECT 1"))
        return {"estado": "ok"}

    return app


app = crear_app()
