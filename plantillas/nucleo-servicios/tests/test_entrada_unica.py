"""Con entrada única, el núcleo no publica ninguna ruta que reciba claves."""

from nucleo.app import crear_app


def rutas(app):
    return {r for r in app.openapi()["paths"]}


def test_sin_rutas_de_clave():
    unica, normal = rutas(crear_app(entrada_unica=True)), rutas(crear_app())
    assert unica < normal
    assert not [r for r in unica if any(p in r for p in ("/entrar", "/clave", "/mfa", "/activar", "/reautenticar"))]
    assert {"/auth/yo", "/auth/salir", "/auth/refrescar", "/auth/sesiones", "/miembros", "/auditoria"} <= unica
