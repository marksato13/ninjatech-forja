"""La guardia: el único punto por donde pasa toda ruta protegida (03-CAPAS-BASE).

En cada petición, sin confiar en lo que dice el token más allá de quién es:
1. Valida el token de acceso y que su sesión siga viva en el servidor (V7.4.1).
2. Comprueba que el usuario siga activo.
3. Lee la empresa elegida (cabecera X-Organizacion). Es solo un selector, nunca
   prueba de acceso (ASVS V8.3.1): se comprueba en la base que la membresía y la
   organización estén activas. Si no, 404, para no confirmar que existe.
4. Resuelve los permisos del rol en el servidor, así un cambio rige en la
   petición siguiente (V8.3.2).
5. Abre la transacción con la empresa fijada; RLS hace el resto.

Cualquier error al comprobar termina en rechazo, nunca en paso (V16.5.3).
"""

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from uuid import UUID

from fastapi import Depends, Header, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from nucleo.auditoria.bitacora import registrar_evento
from nucleo.auth.roles import ROL_CLIENTE, ROLES_DE_PLATAFORMA, permisos_de
from nucleo.auth.seguridad import leer_token
from nucleo.comun.peticion import DatosPeticion, datos_de_peticion
from nucleo.config import configuracion
from nucleo.db import EQUIPO, transaccion
from nucleo.modelos import Membresia, Organizacion, SesionUsuario, Usuario

_portador = HTTPBearer(auto_error=False)

NO_AUTENTICADO = HTTPException(status.HTTP_401_UNAUTHORIZED, "No autenticado", headers={"WWW-Authenticate": "Bearer"})
NO_ENCONTRADO = HTTPException(status.HTTP_404_NOT_FOUND, "No encontrado")
SIN_PERMISO = HTTPException(status.HTTP_403_FORBIDDEN, "Sin permiso para esta acción")
# El cliente lo reconoce por la cabecera y pide clave + código en /auth/reautenticar.
REAUTENTICACION_REQUERIDA = HTTPException(
    status.HTTP_403_FORBIDDEN, "Confirme su identidad para esta operación", headers={"X-Reautenticacion": "requerida"}
)


@dataclass(frozen=True)
class Identidad:
    usuario_id: UUID
    sesion_id: UUID
    rol_plataforma: str | None
    peticion: DatosPeticion
    reautenticada_en: datetime | None = None


@dataclass(frozen=True)
class Contexto:
    usuario_id: UUID
    organizacion_id: UUID
    rol: str
    permisos: frozenset[StrEnum]
    peticion: DatosPeticion
    sesion_id: UUID | None = None
    reautenticada_en: datetime | None = None
    cliente_id: UUID | None = None

    @property
    def alcance(self) -> str | UUID | None:
        """Un `cliente` sin cliente no recibe alcance: la base no le entrega nada."""
        return self.cliente_id if self.rol == ROL_CLIENTE else EQUIPO


@dataclass
class Trabajo:
    """Lo que recibe una ruta de empresa: el contexto verificado y su transacción."""

    contexto: Contexto
    db: Session


def identidad(
    request: Request,
    credenciales: HTTPAuthorizationCredentials | None = Depends(_portador),
) -> Identidad:
    peticion = datos_de_peticion(request)
    if credenciales is None:
        raise NO_AUTENTICADO
    datos = leer_token(credenciales.credentials, "access")
    if datos is None or "sid" not in datos:
        registrar_evento("token_invalido", "negado", peticion)
        raise NO_AUTENTICADO
    try:
        usuario_id, sesion_id = UUID(datos["sub"]), UUID(datos["sid"])
    except ValueError:
        raise NO_AUTENTICADO from None

    with transaccion(usuario=usuario_id) as db:
        fila = db.execute(
            select(SesionUsuario, Usuario)
            .join(Usuario, Usuario.id == SesionUsuario.usuario_id)
            .where(SesionUsuario.id == sesion_id, SesionUsuario.usuario_id == usuario_id)
        ).first()
    if fila is None:
        raise NO_AUTENTICADO
    sesion, usuario = fila
    ahora = datetime.now(UTC)
    inactiva = sesion.ultima_actividad + timedelta(minutes=configuracion().sesion_minutos_inactividad) <= ahora
    if sesion.revocada_en is not None or sesion.vence_en <= ahora or inactiva or usuario.estado != "activo":
        registrar_evento("sesion_no_vigente", "negado", peticion, usuario_id=usuario_id)
        raise NO_AUTENTICADO
    return Identidad(usuario_id, sesion_id, usuario.rol_plataforma, peticion, sesion.reautenticada_en)


def contexto_de_empresa(
    ident: Identidad = Depends(identidad),
    x_organizacion: str | None = Header(default=None),
) -> Contexto:
    try:
        organizacion_id = UUID(x_organizacion or "")
    except ValueError:
        raise NO_ENCONTRADO from None

    with transaccion(usuario=ident.usuario_id) as db:
        fila = db.execute(
            select(Membresia.rol, Membresia.cliente_id)
            .join(Organizacion, Organizacion.id == Membresia.organization_id)
            .where(
                Membresia.usuario_id == ident.usuario_id,
                Membresia.organization_id == organizacion_id,
                Membresia.estado == "activa",
                Organizacion.estado == "activa",
            )
        ).first()
    if fila is None:
        registrar_evento(
            "organizacion_no_autorizada",
            "negado",
            ident.peticion,
            usuario_id=ident.usuario_id,
            detalle={"organizacion_pedida": str(organizacion_id)},
        )
        raise NO_ENCONTRADO
    rol, cliente_id = fila
    return Contexto(
        ident.usuario_id,
        organizacion_id,
        rol,
        permisos_de(rol),
        ident.peticion,
        ident.sesion_id,
        ident.reautenticada_en,
        cliente_id,
    )


def reautenticacion_vigente(reautenticada_en: datetime | None) -> bool:
    if reautenticada_en is None:
        return False
    return reautenticada_en + timedelta(minutes=configuracion().reautenticacion_minutos) > datetime.now(UTC)


def requiere(permiso: StrEnum, *, reautenticacion: bool = False) -> Callable[..., Iterator[Trabajo]]:
    """Dependencia de ruta: exige un permiso y entrega la transacción con contexto.

    Se usa como `Depends(requiere(...), scope="function")`: así la transacción se
    confirma antes de responder. Con el alcance normal, FastAPI responde primero.

    Con `reautenticacion=True` exige además clave + código confirmados hace poco
    (V7.5.3, L3 adoptado): asignar roles, invitar y desactivar usuarios.
    """

    def dependencia(ctx: Contexto = Depends(contexto_de_empresa)) -> Iterator[Trabajo]:
        if permiso not in ctx.permisos:
            registrar_evento(
                "autorizacion",
                "negado",
                ctx.peticion,
                usuario_id=ctx.usuario_id,
                organizacion_id=ctx.organizacion_id,
                detalle={"permiso": permiso.value, "rol": ctx.rol},
            )
            raise SIN_PERMISO
        if reautenticacion and not reautenticacion_vigente(ctx.reautenticada_en):
            registrar_evento(
                "reautenticacion_requerida",
                "negado",
                ctx.peticion,
                usuario_id=ctx.usuario_id,
                organizacion_id=ctx.organizacion_id,
                detalle={"permiso": permiso.value},
            )
            raise REAUTENTICACION_REQUERIDA
        with transaccion(organizacion=ctx.organizacion_id, usuario=ctx.usuario_id, alcance=ctx.alcance) as db:
            yield Trabajo(ctx, db)

    dependencia.permiso = permiso  # type: ignore[attr-defined]  # lo lee la prueba de rutas
    dependencia.reautenticacion = reautenticacion  # type: ignore[attr-defined]
    return dependencia


def requiere_plataforma(ident: Identidad = Depends(identidad)) -> Identidad:
    if ident.rol_plataforma not in ROLES_DE_PLATAFORMA:
        registrar_evento("autorizacion_plataforma", "negado", ident.peticion, usuario_id=ident.usuario_id)
        raise SIN_PERMISO
    # T-13: en sesiones de plataforma se registran también las permitidas (V16.3.2, parte L3).
    registrar_evento("autorizacion_plataforma", "permitido", ident.peticion, usuario_id=ident.usuario_id)
    return ident
