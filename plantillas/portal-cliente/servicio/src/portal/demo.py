"""Datos ficticios para probar el portal en local.

    uv run python -m portal.demo

Solo funciona en una base sin empresas, para que nadie lo corra por error donde hay
datos reales. La clave se genera en cada corrida: no hay cuentas por defecto.
"""

import hashlib
import secrets
import sys
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import UUID, uuid4

from nucleo.auth.seguridad import hashear_clave
from nucleo.comun.documento import ruc_valido
from nucleo.db import EQUIPO, fijar_contexto, transaccion
from nucleo.modelos import Cliente, Membresia, Organizacion, Usuario
from sqlalchemy import select, text

from portal.almacen import almacen
from portal.comun import hoy
from portal.modelos import Cobro, Documento, Mensaje, Solicitud

CLIENTES = ("Ferretería Los Robles (ficticia)", "Clínica Dental Alba (ficticia)", "Transportes Quilla (ficticia)")
# (cliente, asunto, estado, mensajes: (del equipo, texto))
SOLICITUDES = (
    (0, "La impresora de caja no imprime comprobantes", "esperando_cliente", (
        (False, "Desde esta mañana la impresora de la caja 2 no imprime. La luz está en naranja."),
        (True, "La luz naranja indica que falta papel o que la tapa quedó abierta.\n\n"
               "¿Puede abrirla, cerrarla con fuerza y decirnos si cambia a verde?"),
    )),
    (0, "Crear correo para una vendedora nueva", "resuelta", (
        (False, "Entra el lunes. Necesita correo y acceso a la carpeta de ventas."),
        (True, "Listo. Le enviamos a usted la clave temporal por teléfono."),
    )),
    (0, "Internet lento en el almacén", "en_curso", (
        (False, "En la oficina va bien, pero en el almacén casi no carga."),
        (True, "Vamos a revisar el punto de acceso del almacén esta tarde."),
    )),
    (1, "No abre la agenda de citas", "recibida", (
        (False, "Al abrir la agenda sale «Sin conexión» en las dos computadoras."),
    )),
    (2, "Cambiar el teléfono que sale en la web", "esperando_cliente", (
        (False, "Cambiamos de número. ¿Lo pueden actualizar?"),
        (True, "Claro. ¿Cuál es el número nuevo y desde qué día?"),
    )),
)  # fmt: skip
# (cliente, concepto, moneda, importe, días hasta que vence, pagado)
COBROS = (
    (0, "Soporte mensual, noviembre", "PEN", "850.00", -24, True),
    (0, "Soporte mensual, diciembre", "PEN", "850.00", 6, False),
    (0, "Cambio de disco del servidor", "PEN", "420.50", -5, False),
    (1, "Soporte mensual, diciembre", "PEN", "600.00", 6, False),
    (2, "Renovación del dominio", "USD", "18.00", 20, False),
)
DOCUMENTOS = ((0, "Contrato de soporte.pdf"), (0, "Informe de visita, diciembre.pdf"), (1, "Contrato de soporte.pdf"))


def _ruc_ficticio(n: int) -> str:
    base = f"20{99999000 + n:08d}"
    return next(base + str(d) for d in range(10) if ruc_valido(base + str(d)))


def _pdf(titulo: str) -> bytes:
    """Un PDF válido de una página con un texto."""
    letra = titulo.encode("cp1252", "replace").replace(b"(", b"").replace(b")", b"")
    dibujo = b"BT /F1 18 Tf 72 740 Td (" + letra + b") Tj 0 -28 Td (Documento ficticio de prueba) Tj ET"
    objetos = (
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R"
        b" /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n%s\nendstream" % (len(dibujo), dibujo),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
    )
    salida, posiciones = b"%PDF-1.4\n", []
    for i, objeto in enumerate(objetos, 1):
        posiciones.append(len(salida))
        salida += b"%d 0 obj\n%s\nendobj\n" % (i, objeto)
    tabla = b"".join(b"%010d 00000 n \n" % p for p in posiciones)
    return (
        salida
        + b"xref\n0 6\n0000000000 65535 f \n%strailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n"
        % (
            tabla,
            len(salida),
        )
    )


def sembrar() -> dict[str, str]:
    """Crea la empresa de prueba. Devuelve la clave común y los correos."""
    clave = secrets.token_urlsafe(12)
    org, ahora = uuid4(), datetime.now(UTC)
    archivos: list[tuple[UUID, bytes]] = []
    with transaccion() as db:
        if db.scalar(select(Organizacion.id).limit(1)):
            raise SystemExit("La base ya tiene empresas. Los datos de prueba solo se crean en una base vacía.")
    with transaccion(organizacion=org, alcance=EQUIPO) as db:
        db.add(Organizacion(id=org, razon_social="Soporte Andino (ficticia)", ruc=_ruc_ficticio(0), estado="activa"))
        personas = {
            nombre: Usuario(id=uuid4(), correo=correo, nombre=nombre, clave_hash=hashear_clave(clave), estado="activo")
            for nombre, correo in (
                ("Administra Demo", "admin@demo.example.com"),
                ("Atiende Demo", "equipo@demo.example.com"),
                ("Rosa Demo", "robles@demo.example.com"),
                ("Alba Demo", "alba@demo.example.com"),
                ("Quilla Demo", "quilla@demo.example.com"),
            )
        }
        db.add_all(personas.values())
        db.flush()
        admin, equipo, *externas = personas.values()
        clientes = [
            Cliente(id=uuid4(), organization_id=org, ruc=_ruc_ficticio(i), razon_social=nombre, creado_por=admin.id)
            for i, nombre in enumerate(CLIENTES, 1)
        ]
        db.add_all(clientes)
        db.flush()
        for usuario, rol, cliente in (
            (admin, "admin", None),
            (equipo, "usuario", None),
            *((persona, "cliente", c.id) for persona, c in zip(externas, clientes, strict=True)),
        ):
            db.add(Membresia(organization_id=org, usuario_id=usuario.id, rol=rol, cliente_id=cliente, estado="activa"))
        for numero, (i, asunto, estado, mensajes) in enumerate(SOLICITUDES, 1):
            quien = externas[i]
            inicio = ahora - timedelta(days=len(SOLICITUDES) - numero, hours=5)
            s = Solicitud(
                id=uuid4(),
                organization_id=org,
                cliente_id=clientes[i].id,
                numero=numero,
                asunto=asunto,
                estado=estado,
                creada_por=quien.id,
                creada_en=inicio,
                actualizada_en=inicio + timedelta(minutes=40 * (len(mensajes) - 1)),
            )
            db.add(s)
            db.flush()
            for j, (del_equipo, mensaje) in enumerate(mensajes):
                # La base solo deja firmar como cliente con el alcance de ese cliente.
                fijar_contexto(db, organizacion=org, usuario=None, alcance=EQUIPO if del_equipo else str(s.cliente_id))
                db.add(
                    Mensaje(
                        organization_id=org,
                        cliente_id=s.cliente_id,
                        solicitud_id=s.id,
                        autor_id=equipo.id if del_equipo else quien.id,
                        del_equipo=del_equipo,
                        texto=mensaje,
                        creado_en=inicio + timedelta(minutes=40 * j),
                    )
                )
                db.flush()
            fijar_contexto(db, organizacion=org, usuario=None, alcance=EQUIPO)
        db.execute(
            text("INSERT INTO contadores_solicitud (organization_id, ultimo) VALUES (:o, :n)"),
            {"o": org, "n": len(SOLICITUDES)},
        )
        for i, concepto, moneda, importe, dias, pagado in COBROS:
            vence = hoy() + timedelta(days=dias)
            db.add(
                Cobro(
                    organization_id=org,
                    cliente_id=clientes[i].id,
                    concepto=concepto,
                    moneda=moneda,
                    importe=Decimal(importe),
                    vence_el=vence,
                    estado="pagado" if pagado else "pendiente",
                    pagado_el=vence if pagado else None,
                    referencia="Operación 000123" if pagado else None,
                    creado_por=admin.id,
                )
            )
        for i, nombre in DOCUMENTOS:
            contenido, documento = _pdf(nombre), uuid4()
            archivos.append((documento, contenido))
            db.add(
                Documento(
                    id=documento,
                    organization_id=org,
                    cliente_id=clientes[i].id,
                    nombre=nombre,
                    tipo="application/pdf",
                    tamano=len(contenido),
                    sha256=hashlib.sha256(contenido).hexdigest(),
                    subido_por=equipo.id,
                )
            )
        correos = {u.nombre: u.correo for u in personas.values()}
    for documento, contenido in archivos:
        almacen().guardar(org, documento, contenido)
    return {"clave": clave, **correos}


if __name__ == "__main__":
    datos = sembrar()
    clave = datos.pop("clave")
    sys.stdout.reconfigure(encoding="utf-8")
    print("Datos ficticios creados. Clave de todas las cuentas (se muestra una vez):", clave)
    for nombre, correo in datos.items():
        print(f"  {correo:28} {nombre}")
    print("Al entrar por primera vez, cada cuenta registra su código en una aplicación de autenticación.")
