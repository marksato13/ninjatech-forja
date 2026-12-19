"""Catálogo de roles y permisos (T-13, con las decisiones de Mark del 19 dic 2026).

El código comprueba permisos (`cliente:crear`), nunca nombres de rol.
Roles fijos en la versión 1: los cambia el código, no el cliente.

Roles de la empresa cliente (decisión de Mark: dos roles):
- admin:   administra su organización, sus usuarios y lee su auditoría.
- usuario: opera lo que su rol incluye.

Roles de Ninja Tech:
- plataforma_admin: crea organizaciones y nombra a su primer admin. No lee
  datos de negocio de ninguna organización (para eso, acceso de soporte).
- soporte: acceso temporal aprobado por el admin del cliente. Pendiente
  (rebanada 3), ver README.
"""

from enum import StrEnum


class Permiso(StrEnum):
    CLIENTE_LEER = "cliente:leer"
    CLIENTE_CREAR = "cliente:crear"
    MIEMBRO_LEER = "miembro:leer"
    MIEMBRO_INVITAR = "miembro:invitar"
    MIEMBRO_DESACTIVAR = "miembro:desactivar"
    MIEMBRO_CAMBIAR_ROL = "miembro:cambiar_rol"
    AUDITORIA_LEER = "auditoria:leer"


ROLES_DE_EMPRESA: dict[str, frozenset[Permiso]] = {
    "admin": frozenset(Permiso),
    "usuario": frozenset({Permiso.CLIENTE_LEER, Permiso.CLIENTE_CREAR}),
}

ROLES_DE_PLATAFORMA = frozenset({"plataforma_admin"})


def permisos_de(rol: str) -> frozenset[Permiso]:
    """Rol desconocido equivale a ningún permiso (denegar por defecto)."""
    return ROLES_DE_EMPRESA.get(rol, frozenset())
