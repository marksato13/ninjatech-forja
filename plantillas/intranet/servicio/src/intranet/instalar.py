"""Crea la empresa y su primer administrador. Se corre una vez.

    uv run --env-file .env python -m intranet.instalar RUC "Razón social" correo@empresa.pe "Nombre Apellido"

Esa persona entra con su cuenta de la empresa y ya administra. No se crea ninguna clave.
Imprime el INTRANET_ORGANIZACION_ID que necesita la API.
"""

import sys
from uuid import UUID, uuid4

from nucleo.comun.documento import ruc_valido
from nucleo.db import EQUIPO, transaccion
from nucleo.modelos import Membresia, Organizacion, Usuario
from sqlalchemy import select


def instalar(ruc: str, razon_social: str, correo: str, nombre: str, org: UUID | None = None) -> UUID:
    org = org or uuid4()
    with transaccion(organizacion=org, alcance=EQUIPO) as db:
        if db.scalar(select(Organizacion.id).limit(1)):
            raise SystemExit("La base ya tiene una empresa. No se cambió nada.")
        db.add(Organizacion(id=org, razon_social=razon_social, ruc=ruc, estado="activa"))
        admin = Usuario(correo=correo.lower(), nombre=nombre, estado="activo")
        db.add(admin)
        db.flush()
        db.add(Membresia(organization_id=org, usuario_id=admin.id, rol="admin", estado="activa"))
    return org


if __name__ == "__main__":
    if len(sys.argv) != 5 or not ruc_valido(sys.argv[1]) or "@" not in sys.argv[3]:
        raise SystemExit(__doc__)
    print(f"INTRANET_ORGANIZACION_ID={instalar(*sys.argv[1:])}")
