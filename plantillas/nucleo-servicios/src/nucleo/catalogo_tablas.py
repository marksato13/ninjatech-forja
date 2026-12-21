"""Clasificación de toda tabla del esquema (T-12, sección Migraciones).

Toda tabla nueva se añade aquí en la misma migración que la crea. La prueba
`tests/test_catalogo_tablas.py` compara este catálogo con `pg_class` y
`pg_policies` y falla si una tabla no está clasificada, si una tabla de empresa
no tiene RLS activado y forzado, o si no tiene política.
"""

# Datos de una empresa cliente: organization_id NOT NULL, RLS activado y forzado.
TABLAS_DE_EMPRESA: frozenset[str] = frozenset(
    {
        "membresias",  # además deja ver al usuario sus propias membresías
        "clientes",
        "auditoria",
    }
)

# Globales a propósito, sin RLS de empresa.
TABLAS_GLOBALES: frozenset[str] = frozenset(
    {
        "organizaciones",
        "usuarios",
        "sesiones",
        "tokens_refresco",
        "bitacora_seguridad",
        "alembic_version",
    }
)
