"""Alta del primer administrador de plataforma (no hay cuentas por defecto, V6.3.2).

Uso, desde el pipeline o una consola del servidor:
    uv run python -m nucleo.instalar admin@ninjatech.pe "Nombre Apellido"

Imprime el token de activación una sola vez. Con él, la persona fija su clave
en POST /auth/activar e inscribe su MFA al entrar.
"""

import sys

from sqlalchemy import select

from nucleo.db import transaccion
from nucleo.modelos import Usuario
from nucleo.organizaciones.servicio import usuario_por_invitacion


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    correo, nombre = argv
    with transaccion() as db:
        if db.scalar(select(Usuario.id).where(Usuario.rol_plataforma == "plataforma_admin")):
            print("Ya existe un administrador de plataforma. Use la aplicación para lo demás.")
            return 1
        usuario, token = usuario_por_invitacion(db, correo, nombre)
        usuario.rol_plataforma = "plataforma_admin"
    print(f"Administrador de plataforma creado: {usuario.id}")
    if token:
        print(f"Token de activación (se muestra una vez): {token}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
