"""Datos inventados para las demostraciones. No se usa con datos reales."""

from nucleo.comun.documento import ruc_valido


def ruc_ficticio(n: int) -> str:
    base = f"20{99999000 + n:08d}"
    return next(base + str(d) for d in range(10) if ruc_valido(base + str(d)))


def pdf_ficticio(titulo: str) -> bytes:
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
