"""Los trámites de esta empresa: quién aprueba, en qué orden y en cuántos días.

ESTO CAMBIA CON CADA CLIENTE. Los de abajo son un ejemplo. Se levantan con el cliente
antes de presupuestar: es la parte de una intranet que no se reutiliza.

Quién aprueba un paso:
- `jefe`          la persona que figura como jefe en la ficha de quien pide
- `admin`         cualquiera que administre
- `area:Nombre`   cualquiera de esa área

Si el paso vence sin respuesta, también puede resolverlo quien administra. Nadie aprueba
lo suyo. Si no hay jefe o el área está vacía, el paso pasa a quien administra.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Paso:
    nombre: str
    aprueba: str
    dias: int


@dataclass(frozen=True)
class Flujo:
    clave: str
    nombre: str
    ayuda: str
    pasos: tuple[Paso, ...]


FLUJOS = {
    f.clave: f
    for f in (
        Flujo(
            "vacaciones",
            "Vacaciones",
            "Indique desde qué día, hasta qué día y quién le cubre.",
            (Paso("Visto bueno del jefe", "jefe", 3), Paso("Registro", "admin", 3)),
        ),
        Flujo(
            "compra",
            "Compra",
            "Indique qué hace falta, para qué y el importe aproximado.",
            (Paso("Visto bueno del jefe", "jefe", 2), Paso("Presupuesto", "area:Administración", 3)),
        ),
        Flujo(
            "permiso",
            "Permiso",
            "Indique el día, las horas y el motivo.",
            (Paso("Visto bueno del jefe", "jefe", 2),),
        ),
    )
}
