"""Monto en letras para la leyenda 1000 (Catálogo 52). La guía la marca opcional.

Formato del ejemplo de la guía factura: "MIL OCHOCIENTOS CINCUENTA Y OCHO CON 59/100 Soles".
"""

from decimal import ROUND_HALF_UP, Decimal

_UNIDADES = (
    "",
    "UNO",
    "DOS",
    "TRES",
    "CUATRO",
    "CINCO",
    "SEIS",
    "SIETE",
    "OCHO",
    "NUEVE",
    "DIEZ",
    "ONCE",
    "DOCE",
    "TRECE",
    "CATORCE",
    "QUINCE",
    "DIECISEIS",
    "DIECISIETE",
    "DIECIOCHO",
    "DIECINUEVE",
    "VEINTE",
    "VEINTIUNO",
    "VEINTIDOS",
    "VEINTITRES",
    "VEINTICUATRO",
    "VEINTICINCO",
    "VEINTISEIS",
    "VEINTISIETE",
    "VEINTIOCHO",
    "VEINTINUEVE",
)
_DECENAS = ("", "", "", "TREINTA", "CUARENTA", "CINCUENTA", "SESENTA", "SETENTA", "OCHENTA", "NOVENTA")
_CENTENAS = (
    "",
    "CIENTO",
    "DOSCIENTOS",
    "TRESCIENTOS",
    "CUATROCIENTOS",
    "QUINIENTOS",
    "SEISCIENTOS",
    "SETECIENTOS",
    "OCHOCIENTOS",
    "NOVECIENTOS",
)

NOMBRE_MONEDA = {"PEN": "SOLES", "USD": "DÓLARES AMERICANOS"}


def _hasta_999(n: int) -> str:
    if n == 0:
        return ""
    if n == 100:
        return "CIEN"
    c, resto = divmod(n, 100)
    partes = [_CENTENAS[c]] if c else []
    if resto < 30:
        if resto:
            partes.append(_UNIDADES[resto])
    else:
        d, u = divmod(resto, 10)
        partes.append(_DECENAS[d] + (f" Y {_UNIDADES[u]}" if u else ""))
    return " ".join(partes)


def entero_a_letras(n: int) -> str:
    if n < 0:
        raise ValueError("Solo montos no negativos")
    if n == 0:
        return "CERO"
    if n >= 10**12:
        raise ValueError("Monto fuera del rango n(12,2)")
    millones, resto = divmod(n, 10**6)
    miles, unidades = divmod(resto, 1000)
    partes: list[str] = []
    if millones:
        partes.append("UN MILLON" if millones == 1 else f"{_apocopar(_hasta_999(millones))} MILLONES")
    if miles:
        partes.append("MIL" if miles == 1 else f"{_apocopar(_hasta_999(miles))} MIL")
    if unidades:
        partes.append(_hasta_999(unidades))
    return " ".join(partes)


def _apocopar(texto: str) -> str:
    """'VEINTIUNO MIL' -> 'VEINTIUN MIL', 'UNO MILLONES' no ocurre."""
    if texto.endswith("VEINTIUNO"):
        return texto[: -len("VEINTIUNO")] + "VEINTIUN"
    if texto.endswith("UNO"):
        return texto[:-3] + "UN"
    return texto


def monto_en_letras(monto: Decimal, moneda: str = "PEN") -> str:
    monto = monto.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    entero = int(monto)
    centimos = int((monto - entero) * 100)
    return f"{entero_a_letras(entero)} CON {centimos:02d}/100 {NOMBRE_MONEDA.get(moneda, moneda)}"
