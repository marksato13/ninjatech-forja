from nucleo.comun.documento import ruc_valido


def test_ruc_validos():
    # RUC publicados de entidades conocidas (SUNAT y BCP).
    assert ruc_valido("20131312955")
    assert ruc_valido("20100047218")


def test_ruc_invalidos():
    assert not ruc_valido("20131312956")  # verificador mal
    assert not ruc_valido("2013131295")  # 10 dígitos
    assert not ruc_valido("2013131295a")
    assert not ruc_valido("99131312955")  # prefijo inexistente
