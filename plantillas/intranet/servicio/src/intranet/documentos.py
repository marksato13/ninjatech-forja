"""Documentos internos: qué versión rige, quién la aprobó y cuáles hubo antes."""

from datetime import datetime
from functools import lru_cache
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from nucleo.auditoria.servicio import registrar
from nucleo.auth.guardia import NO_ENCONTRADO, Trabajo, requiere
from nucleo.comun.archivos import AlmacenLocal, recibir
from nucleo.comun.consultas import contiene, nombres
from nucleo.comun.entrada import FILAS_POR_PAGINA, Entrada, Pagina
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select

from intranet.comun import es_admin
from intranet.config import configuracion
from intranet.modelos import Documento, Version
from intranet.permisos import PermisoIntranet

router = APIRouter(prefix="/intranet/documentos", tags=["documentos"])

Titulo = Form(min_length=3, max_length=200)


@lru_cache
def almacen() -> AlmacenLocal:
    return AlmacenLocal(configuracion().carpeta_archivos)


class VersionSalida(BaseModel):
    numero: int
    estado: str
    nombre: str
    tamano: int
    subida_por: str
    subida_en: datetime
    resuelta_por: str | None
    resuelta_en: datetime | None
    motivo: str | None
    puede_resolver: bool


class DocumentoFila(BaseModel):
    id: UUID
    titulo: str
    # La que rige. Nula si todavía no se aprobó ninguna.
    vigente: int | None
    vigente_desde: datetime | None
    pendiente: int | None


class DocumentoDetalle(DocumentoFila):
    versiones: list[VersionSalida]


class ListaDeDocumentos(BaseModel):
    filas: list[DocumentoFila]
    hay_mas: bool


class Resolucion(Entrada):
    aprobar: bool
    motivo: str = Field(default="", max_length=1000)


def _visible(t: Trabajo):
    """Lo que rige lo ven todos. Lo demás, quien lo subió y quien aprueba."""
    if es_admin(t):
        return Version.id.is_not(None)
    return or_(Version.estado == "vigente", Version.subida_por == t.contexto.usuario_id)


def consulta(t: Trabajo, ver: str = "todos"):
    vigente = Version.estado == "vigente"
    pendiente = Version.estado == "pendiente"
    c = (
        select(
            Documento.id,
            Documento.titulo,
            func.max(Version.numero).filter(vigente).label("vigente"),
            func.max(Version.resuelta_en).filter(vigente).label("vigente_desde"),
            func.max(Version.numero).filter(pendiente).label("pendiente"),
        )
        .join(Version, Version.documento_id == Documento.id)
        .where(Documento.retirado_en.is_(None), _visible(t))
        .group_by(Documento.id)
        .order_by(Documento.titulo, Documento.id)
    )
    return c.having(func.bool_or(pendiente)) if ver == "por_aprobar" else c


def buscar(t: Trabajo, palabras: list[str], limite: int) -> list[DocumentoFila]:
    filas = t.db.execute(consulta(t).where(contiene(Documento.titulo, palabras)).limit(limite))
    return [DocumentoFila(**f._mapping) for f in filas]


@router.get("", response_model=ListaDeDocumentos)
def listar(
    ver: Literal["todos", "por_aprobar"] = "todos",
    pagina: int = Pagina,
    t: Trabajo = Depends(requiere(PermisoIntranet.LEER), scope="function"),
) -> ListaDeDocumentos:
    filas = t.db.execute(consulta(t, ver).offset((pagina - 1) * FILAS_POR_PAGINA).limit(FILAS_POR_PAGINA + 1)).all()
    return ListaDeDocumentos(
        filas=[DocumentoFila(**f._mapping) for f in filas[:FILAS_POR_PAGINA]], hay_mas=len(filas) > FILAS_POR_PAGINA
    )


@router.get("/{documento_id}", response_model=DocumentoDetalle)
def detalle(
    documento_id: UUID, t: Trabajo = Depends(requiere(PermisoIntranet.LEER), scope="function")
) -> DocumentoDetalle:
    fila = t.db.execute(consulta(t).where(Documento.id == documento_id)).first()
    if fila is None:
        raise NO_ENCONTRADO
    versiones = t.db.scalars(
        select(Version).where(Version.documento_id == documento_id, _visible(t)).order_by(Version.numero.desc())
    ).all()
    quien = nombres(t, {v.subida_por for v in versiones} | {v.resuelta_por for v in versiones})
    return DocumentoDetalle(
        **fila._mapping,
        versiones=[
            VersionSalida(
                numero=v.numero,
                estado=v.estado,
                nombre=v.nombre,
                tamano=v.tamano,
                subida_por=quien[v.subida_por],
                subida_en=v.subida_en,
                resuelta_por=quien.get(v.resuelta_por),
                resuelta_en=v.resuelta_en,
                motivo=v.motivo,
                puede_resolver=v.estado == "pendiente" and es_admin(t) and v.subida_por != t.contexto.usuario_id,
            )
            for v in versiones
        ],
    )


def _subir(t: Trabajo, documento_id: UUID, numero: int, archivo: UploadFile) -> None:
    recibido = recibir(archivo, configuracion().archivo_maximo_mb)
    v = Version(
        id=uuid4(),
        organization_id=t.contexto.organizacion_id,
        documento_id=documento_id,
        numero=numero,
        nombre=recibido.nombre,
        tipo=recibido.tipo,
        tamano=recibido.tamano,
        sha256=recibido.sha256,
        subida_por=t.contexto.usuario_id,
    )
    t.db.add(v)
    t.db.flush()
    registrar(
        t,
        accion="documento.subir_version",
        entidad="documento",
        entidad_id=documento_id,
        despues={"numero": numero, "nombre": v.nombre, "sha256": v.sha256},
    )
    # Al final: si algo falló antes, no queda un archivo huérfano.
    almacen().guardar(v.organization_id, v.id, recibido.contenido)


@router.post("", response_model=DocumentoDetalle, status_code=status.HTTP_201_CREATED)
def crear(
    archivo: UploadFile,
    titulo: str = Titulo,
    t: Trabajo = Depends(requiere(PermisoIntranet.DOCUMENTO_PROPONER), scope="function"),
) -> DocumentoDetalle:
    d = Documento(
        id=uuid4(),
        organization_id=t.contexto.organizacion_id,
        titulo=titulo.strip(),
        creado_por=t.contexto.usuario_id,
    )
    t.db.add(d)
    t.db.flush()
    _subir(t, d.id, 1, archivo)
    return detalle(d.id, t)


def _bloquear(t: Trabajo, documento_id: UUID) -> Documento:
    """Una operación a la vez por documento: numera y reemplaza versiones sin cruces."""
    detalle(documento_id, t)  # 404 si no puede verlo
    return t.db.scalar(select(Documento).where(Documento.id == documento_id).with_for_update())


@router.post("/{documento_id}/versiones", response_model=DocumentoDetalle, status_code=status.HTTP_201_CREATED)
def nueva_version(
    documento_id: UUID,
    archivo: UploadFile,
    t: Trabajo = Depends(requiere(PermisoIntranet.DOCUMENTO_PROPONER), scope="function"),
) -> DocumentoDetalle:
    _bloquear(t, documento_id)
    ultima, hay_pendiente = t.db.execute(
        select(func.max(Version.numero), func.bool_or(Version.estado == "pendiente")).where(
            Version.documento_id == documento_id
        )
    ).one()
    if hay_pendiente:
        raise HTTPException(status.HTTP_409_CONFLICT, "Ya hay una versión esperando aprobación")
    _subir(t, documento_id, ultima + 1, archivo)
    return detalle(documento_id, t)


@router.post("/{documento_id}/versiones/{numero}/resolver", response_model=DocumentoDetalle)
def resolver(
    documento_id: UUID,
    numero: int,
    datos: Resolucion,
    t: Trabajo = Depends(requiere(PermisoIntranet.DOCUMENTO_APROBAR), scope="function"),
) -> DocumentoDetalle:
    _bloquear(t, documento_id)
    v = t.db.scalar(select(Version).where(Version.documento_id == documento_id, Version.numero == numero))
    if v is None:
        raise NO_ENCONTRADO
    if v.estado != "pendiente":
        raise HTTPException(status.HTTP_409_CONFLICT, "Esa versión ya se resolvió")
    if v.subida_por == t.contexto.usuario_id:
        raise HTTPException(status.HTTP_409_CONFLICT, "La subió usted. Debe aprobarla otra persona")
    if not datos.aprobar and not datos.motivo:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Escriba por qué la rechaza")
    if datos.aprobar:
        anterior = t.db.scalar(select(Version).where(Version.documento_id == documento_id, Version.estado == "vigente"))
        if anterior is not None:
            anterior.estado = "reemplazada"
            t.db.flush()  # antes que la nueva: la base no admite dos vigentes
    v.estado = "vigente" if datos.aprobar else "rechazada"
    v.resuelta_por, v.resuelta_en, v.motivo = t.contexto.usuario_id, func.now(), datos.motivo or None
    t.db.flush()
    registrar(
        t,
        accion="documento.aprobar_version" if datos.aprobar else "documento.rechazar_version",
        entidad="documento",
        entidad_id=documento_id,
        despues={"numero": numero, "motivo": v.motivo},
    )
    return detalle(documento_id, t)


@router.get("/{documento_id}/versiones/{numero}/archivo", response_class=FileResponse)
def descargar(
    documento_id: UUID, numero: int, t: Trabajo = Depends(requiere(PermisoIntranet.LEER), scope="function")
) -> FileResponse:
    v = t.db.scalar(
        select(Version)
        .join(Documento, Documento.id == Version.documento_id)
        .where(Documento.id == documento_id, Documento.retirado_en.is_(None), Version.numero == numero, _visible(t))
    )
    if v is None:
        raise NO_ENCONTRADO
    respuesta = almacen().entregar(v.organization_id, v.id, nombre=v.nombre, tipo=v.tipo)
    registrar(t, accion="documento.descargar", entidad="documento", entidad_id=documento_id, despues={"numero": numero})
    return respuesta


@router.post("/{documento_id}/retirar", status_code=status.HTTP_204_NO_CONTENT)
def retirar(
    documento_id: UUID, t: Trabajo = Depends(requiere(PermisoIntranet.DOCUMENTO_APROBAR), scope="function")
) -> None:
    """Deja de verse. Los archivos y su historia se conservan."""
    d = _bloquear(t, documento_id)
    d.retirado_en = func.now()
    t.db.flush()
    registrar(t, accion="documento.retirar", entidad="documento", entidad_id=documento_id)
