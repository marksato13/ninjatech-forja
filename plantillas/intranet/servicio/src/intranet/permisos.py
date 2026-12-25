"""Lo que la intranet suma a los roles del núcleo."""

from enum import StrEnum

from nucleo.auth.roles import conceder


class PermisoIntranet(StrEnum):
    LEER = "intranet:leer"
    TRAMITE_CREAR = "tramite:crear"
    DOCUMENTO_PROPONER = "documento:proponer"
    DOCUMENTO_APROBAR = "documento:aprobar"
    COMUNICADO_PUBLICAR = "comunicado:publicar"
    PERSONA_GESTIONAR = "persona:gestionar"


DE_TODOS = frozenset({PermisoIntranet.LEER, PermisoIntranet.TRAMITE_CREAR, PermisoIntranet.DOCUMENTO_PROPONER})


def instalar() -> None:
    conceder("admin", PermisoIntranet)
    conceder("usuario", DE_TODOS)
