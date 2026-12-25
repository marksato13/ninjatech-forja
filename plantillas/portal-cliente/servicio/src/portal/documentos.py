"""Documentos que el equipo entrega a cada cliente.

No hay URL pública: cada descarga pasa por la guardia y por el alcance de la base.
"""

from datetime import datetime
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Form, UploadFile, status
from fastapi.responses import FileResponse
from nucleo.auditoria.servicio import registrar
from nucleo.auth.guardia import NO_ENCONTRADO, Trabajo, requiere
from nucleo.comun.archivos import recibir
from nucleo.modelos import Cliente
from pydantic import BaseModel
from sqlalchemy import func, select

from portal.almacen import almacen, configuracion_portal
from portal.comun import FILAS_POR_PAGINA, Pagina, cliente_destino
from portal.modelos import Documento
from portal.permisos import PermisoPortal

router = APIRouter(prefix="/portal/documentos", tags=["documentos"])


class DocumentoSalida(BaseModel):
    id: UUID
    nombre: str
    tamano: int
    cliente_id: UUID
    cliente: str
    creado_en: datetime


class ListaDeDocumentos(BaseModel):
    filas: list[DocumentoSalida]
    hay_mas: bool


def _salida(d: Documento, cliente: str) -> DocumentoSalida:
    return DocumentoSalida(
        id=d.id, nombre=d.nombre, tamano=d.tamano, cliente_id=d.cliente_id, cliente=cliente, creado_en=d.creado_en
    )


@router.get("", response_model=ListaDeDocumentos)
def listar(
    cliente_id: UUID | None = None,
    pagina: int = Pagina,
    t: Trabajo = Depends(requiere(PermisoPortal.LEER), scope="function"),
) -> ListaDeDocumentos:
    consulta = (
        select(Documento, Cliente.razon_social)
        .join(Cliente, Cliente.id == Documento.cliente_id)
        .where(Documento.retirado_en.is_(None))
        .order_by(Documento.creado_en.desc(), Documento.id)
        .offset((pagina - 1) * FILAS_POR_PAGINA)
        .limit(FILAS_POR_PAGINA + 1)
    )
    if cliente_id is not None:
        consulta = consulta.where(Documento.cliente_id == cliente_id)
    filas = t.db.execute(consulta).all()
    return ListaDeDocumentos(
        filas=[_salida(*f) for f in filas[:FILAS_POR_PAGINA]], hay_mas=len(filas) > FILAS_POR_PAGINA
    )


@router.post("", response_model=DocumentoSalida, status_code=status.HTTP_201_CREATED)
def subir(
    archivo: UploadFile,
    cliente_id: UUID = Form(),
    t: Trabajo = Depends(requiere(PermisoPortal.DOCUMENTO_GESTIONAR), scope="function"),
) -> DocumentoSalida:
    cliente_id = cliente_destino(t, cliente_id)
    recibido = recibir(archivo, configuracion_portal().archivo_maximo_mb)
    org = t.contexto.organizacion_id
    d = Documento(
        id=uuid4(),
        organization_id=org,
        cliente_id=cliente_id,
        nombre=recibido.nombre,
        tipo=recibido.tipo,
        tamano=recibido.tamano,
        sha256=recibido.sha256,
        subido_por=t.contexto.usuario_id,
    )
    t.db.add(d)
    t.db.flush()
    registrar(
        t,
        accion="documento.subir",
        entidad="documento",
        entidad_id=d.id,
        despues={"nombre": d.nombre, "cliente_id": str(cliente_id), "sha256": d.sha256},
    )
    razon_social = t.db.scalar(select(Cliente.razon_social).where(Cliente.id == cliente_id))
    # Al final: si algo falló antes, no queda un archivo huérfano.
    almacen().guardar(org, d.id, recibido.contenido)
    return _salida(d, razon_social)


def _vigente(t: Trabajo, documento_id: UUID) -> Documento:
    d = t.db.scalar(select(Documento).where(Documento.id == documento_id, Documento.retirado_en.is_(None)))
    if d is None:
        raise NO_ENCONTRADO
    return d


@router.get("/{documento_id}/archivo", response_class=FileResponse)
def descargar(documento_id: UUID, t: Trabajo = Depends(requiere(PermisoPortal.LEER), scope="function")) -> FileResponse:
    d = _vigente(t, documento_id)
    respuesta = almacen().entregar(d.organization_id, d.id, nombre=d.nombre, tipo=d.tipo)
    registrar(t, accion="documento.descargar", entidad="documento", entidad_id=d.id)
    return respuesta


@router.post("/{documento_id}/retirar", status_code=status.HTTP_204_NO_CONTENT)
def retirar(
    documento_id: UUID, t: Trabajo = Depends(requiere(PermisoPortal.DOCUMENTO_GESTIONAR), scope="function")
) -> None:
    """Deja de verse. El archivo y su registro se conservan."""
    d = _vigente(t, documento_id)
    d.retirado_en = func.now()
    t.db.flush()
    registrar(t, accion="documento.retirar", entidad="documento", entidad_id=documento_id)
