"""API de la intranet: sesión y auditoría del núcleo, entrada única y módulos propios."""

from fastapi import FastAPI
from nucleo.app import crear_app

from intranet import comunicados, documentos, inicio, permisos, personas, sso, tramites
from intranet.config import configuracion


def crear_intranet() -> FastAPI:
    configuracion()  # si falta algo, no arranca
    permisos.instalar()
    app = crear_app(entrada_unica=True)
    app.title = "Intranet"
    for modulo in (sso, inicio, personas, documentos, tramites, comunicados):
        app.include_router(modulo.router)
    return app


app = crear_intranet()
