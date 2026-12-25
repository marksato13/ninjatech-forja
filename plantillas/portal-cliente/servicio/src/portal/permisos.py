"""Lo que el portal suma a los roles del núcleo.

La persona cliente lee lo suyo y conversa. Documentos, cobros y personas los
gestiona el equipo. Que «lo suyo» sea solo lo suyo lo garantiza la base.
"""

from enum import StrEnum

from nucleo.auth.roles import ROL_CLIENTE, conceder


class PermisoPortal(StrEnum):
    LEER = "portal:leer"
    SOLICITUD_ESCRIBIR = "solicitud:escribir"
    SOLICITUD_GESTIONAR = "solicitud:gestionar"
    DOCUMENTO_GESTIONAR = "documento:gestionar"
    COBRO_GESTIONAR = "cobro:gestionar"
    PERSONA_GESTIONAR = "persona:gestionar"


def instalar() -> None:
    del_equipo = set(PermisoPortal) - {PermisoPortal.PERSONA_GESTIONAR}
    conceder("admin", PermisoPortal)
    conceder("usuario", del_equipo)
    conceder(ROL_CLIENTE, {PermisoPortal.LEER, PermisoPortal.SOLICITUD_ESCRIBIR})
