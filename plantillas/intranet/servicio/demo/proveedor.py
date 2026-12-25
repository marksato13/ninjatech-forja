"""Directorio de empresa SIMULADO. Solo para pruebas y demostración en el propio equipo.

Hace de Google Workspace o Microsoft Entra ID con personas ficticias: se elige quién entra
con un clic, sin clave. No forma parte del paquete `intranet`, así que no viaja a producción.

    uv run uvicorn proveedor:app --app-dir demo --port 8199
"""

import base64
import hashlib
import html
import secrets
import time
from urllib.parse import urlencode

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from jwt.algorithms import RSAAlgorithm

EMISOR = "http://127.0.0.1:8199"
CLIENTE_ID = "intranet-demo"
CLIENTE_SECRETO = "secreto-solo-de-demostracion"
VUELTAS = {"http://127.0.0.1:3121/entrar/volver"}

# sub -> lo que el directorio sabe de cada quien.
PERSONAS: dict[str, dict] = {
    clave: {"email": f"{clave}@demo.example.com", "email_verified": True, "name": nombre}
    for clave, nombre in {
        "elena": "Elena Demo",
        "marco": "Marco Demo",
        "lucia": "Lucía Demo",
        "jorge": "Jorge Demo",
        "paula": "Paula Demo",
        "nuevo": "Nadia Demo",
    }.items()
}
PERSONAS["ajena"] = {"email": "ajena@otra.example.net", "email_verified": True, "name": "Persona de otra empresa"}

app = FastAPI()
_llave = rsa.generate_private_key(public_exponent=65537, key_size=2048)
_codigos: dict[str, dict] = {}


@app.get("/.well-known/openid-configuration")
def configuracion() -> dict:
    return {
        "issuer": EMISOR,
        "authorization_endpoint": f"{EMISOR}/autorizar",
        "token_endpoint": f"{EMISOR}/token",
        "jwks_uri": f"{EMISOR}/llaves",
    }


@app.get("/llaves")
def llaves() -> dict:
    return {"keys": [RSAAlgorithm.to_jwk(_llave.public_key(), as_dict=True) | {"kid": "demo", "alg": "RS256"}]}


@app.get("/autorizar")
def autorizar(request: Request, persona: str | None = None):
    p = dict(request.query_params)
    if p.get("client_id") != CLIENTE_ID or p.get("redirect_uri") not in VUELTAS:
        raise HTTPException(400, "Cliente o dirección de vuelta desconocidos")
    if p.get("code_challenge_method") != "S256" or not p.get("code_challenge"):
        raise HTTPException(400, "Falta PKCE")
    if persona is None:
        opciones = "".join(
            f'<li><a href="?{html.escape(urlencode(p | {"persona": c}))}">{html.escape(d["name"])}</a></li>'
            for c, d in PERSONAS.items()
        )
        return HTMLResponse(
            f'<!doctype html><html lang="es"><title>Directorio simulado</title><h1>Directorio simulado</h1>'
            f"<p>Solo para demostración. Elija quién entra:</p><ul>{opciones}</ul></html>"
        )
    codigo = secrets.token_urlsafe(24)
    _codigos[codigo] = p | {"persona": persona, "auth_time": int(time.time())}
    return RedirectResponse(f"{p['redirect_uri']}?{urlencode({'code': codigo, 'state': p['state']})}", 303)


def firmar(datos: dict, **cabecera) -> str:
    return jwt.encode(datos, _llave, algorithm="RS256", headers={"kid": "demo"} | cabecera)


@app.post("/token")
def token(
    code: str = Form(),
    redirect_uri: str = Form(),
    client_id: str = Form(),
    client_secret: str = Form(),
    code_verifier: str = Form(),
    grant_type: str = Form(),
) -> dict:
    p = _codigos.pop(code, None)  # un solo uso
    reto = base64.urlsafe_b64encode(hashlib.sha256(code_verifier.encode()).digest()).rstrip(b"=").decode()
    if (
        p is None
        or grant_type != "authorization_code"
        or (client_id, client_secret) != (CLIENTE_ID, CLIENTE_SECRETO)
        or redirect_uri != p["redirect_uri"]
        or reto != p["code_challenge"]
    ):
        raise HTTPException(400, "invalid_grant")
    ahora = int(time.time())
    base = {
        "iss": EMISOR,
        "aud": CLIENTE_ID,
        "sub": p["persona"],
        "iat": ahora,
        "exp": ahora + 300,
        "nonce": p["nonce"],
        "auth_time": p["auth_time"],
    }
    # Una prueba puede cambiar cualquier dato; None lo quita.
    datos = {k: v for k, v in (base | PERSONAS[p["persona"]]).items() if v is not None}
    return {"access_token": secrets.token_urlsafe(16), "token_type": "Bearer", "id_token": firmar(datos)}
