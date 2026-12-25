"""El embudo de ventas. Es un ejemplo: se levanta con cada cliente.

Cambiar una `clave` que ya tiene oportunidades exige una migración de datos. El nombre,
los días y la tarea se cambian sin más.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Etapa:
    clave: str
    nombre: str
    dias: int  # pasados estos días sin moverse, la oportunidad se marca como detenida
    tarea: str  # lo que hay que hacer al llegar aquí
    plazo: int  # en cuántos días


ETAPAS = {
    e.clave: e
    for e in (
        Etapa("nuevo", "Nuevo", 2, "Hacer el primer contacto", 1),
        Etapa("contactado", "Contactado", 7, "Definir qué necesita", 3),
        Etapa("propuesta", "Propuesta enviada", 10, "Preguntar por la propuesta", 3),
        Etapa("negociacion", "En negociación", 10, "Acordar las condiciones", 3),
    )
}
PRIMERA = next(iter(ETAPAS))

MOTIVOS_DE_PERDIDA = (
    "El precio",
    "Eligió a otra empresa",
    "No tiene presupuesto ahora",
    "Dejó de responder",
    "No ofrecemos lo que necesita",
)
