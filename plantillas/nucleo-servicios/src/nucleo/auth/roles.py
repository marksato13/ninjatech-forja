"""Catálogo de roles y permisos (T-13, con las decisiones de Mark del 19 dic 2026).

El código comprueba permisos (`cliente:crear`), nunca nombres de rol.
Roles fijos en la versión 1: los cambia el código, no el cliente.

Roles de la empresa cliente (decisión de Mark: dos roles):
- admin:   administra su organización, sus usuarios y lee su auditoría.
- usuario: opera lo que su rol incluye.

Persona externa:
- cliente: pertenece a un cliente de la empresa. Aquí no puede nada; cada plantilla
  le concede lo suyo con `conceder`, y la base solo le entrega filas de ese cliente.

Roles de Ninja Tech:
- plataforma_admin: crea organizaciones y nombra a su primer admin. No lee
  datos de negocio de ninguna organización (para eso, acceso de soporte).
- soporte: acceso temporal aprobado por el admin del cliente. Pendiente
  (rebanada 3), ver README.
"""

from collections.abc import Iterable
from enum import StrEnum


class Permiso(StrEnum):
    CLIENTE_LEER = "cliente:leer"
    CLIENTE_CREAR = "cliente:crear"
    MIEMBRO_LEER = "miembro:leer"
    MIEMBRO_INVITAR = "miembro:invitar"
    MIEMBRO_DESACTIVAR = "miembro:desactivar"
    MIEMBRO_CAMBIAR_ROL = "miembro:cambiar_rol"
    AUDITORIA_LEER = "auditoria:leer"


ROL_CLIENTE = "cliente"

ROLES_DE_EMPRESA: dict[str, frozenset[StrEnum]] = {
    "admin": frozenset(Permiso),
    "usuario": frozenset({Permiso.CLIENTE_LEER, Permiso.CLIENTE_CREAR}),
    ROL_CLIENTE: frozenset(),
}

ROLES_DE_PLATAFORMA = frozenset({"plataforma_admin"})


def conceder(rol: str, permisos: Iterable[StrEnum]) -> None:
    """Una plantilla suma sus permisos a un rol que ya existe. Se llama una vez, al arrancar."""
    if rol not in ROLES_DE_EMPRESA:
        raise ValueError(f"Rol desconocido: {rol}")
    ROLES_DE_EMPRESA[rol] |= frozenset(permisos)


def permisos_de(rol: str) -> frozenset[StrEnum]:
    """Rol desconocido equivale a ningún permiso (denegar por defecto)."""
    return ROLES_DE_EMPRESA.get(rol, frozenset())
