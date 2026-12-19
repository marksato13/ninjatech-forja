"""Validación de documentos peruanos."""

_PESOS_RUC = (5, 4, 3, 2, 7, 6, 5, 4, 3, 2)
_PREFIJOS_RUC = ("10", "15", "16", "17", "20")


def ruc_valido(ruc: str) -> bool:
    """RUC de 11 dígitos, prefijo de tipo de contribuyente y dígito verificador (módulo 11)."""
    if len(ruc) != 11 or not ruc.isdigit() or not ruc.startswith(_PREFIJOS_RUC):
        return False
    suma = sum(int(d) * p for d, p in zip(ruc[:10], _PESOS_RUC, strict=True))
    verificador = 11 - (suma % 11)
    if verificador == 10:
        verificador = 0
    elif verificador == 11:
        verificador = 1
    return verificador == int(ruc[10])
