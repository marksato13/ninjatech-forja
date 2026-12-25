"""Lo que el CRM suma a los roles del núcleo.

Todo el equipo ve y trabaja todas las ventas. Repartirlas, abrir entradas de interesados
y volver a permitir correos a quien pidió no recibirlos es de quien administra.
"""

from enum import StrEnum

from nucleo.auth.roles import conceder


class PermisoCrm(StrEnum):
    LEER = "crm:leer"
    ESCRIBIR = "crm:escribir"
    ASIGNAR = "crm:asignar"
    CAPTACION_GESTIONAR = "captacion:gestionar"
    CORREO_VOLVER_A_PERMITIR = "correo:volver_a_permitir"


def instalar() -> None:
    conceder("admin", PermisoCrm)
    conceder("usuario", {PermisoCrm.LEER, PermisoCrm.ESCRIBIR})
