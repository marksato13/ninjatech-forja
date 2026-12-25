# Facturación electrónica por OSE (T-25)

Módulo del núcleo FastAPI (T-11) que emite factura y boleta electrónicas por un
OSE (decisión T-24). Vive aparte del núcleo de T-14 (`plantillas/nucleo-servicios`)
y se enlaza a él por una interfaz mínima (ver «Enlace con T-14»).

## Qué hace la rebanada 1

| Paso | Archivo | Regla y fuente |
|---|---|---|
| Datos del comprobante | `dominio.py` | Serie de 4 caracteres que empieza con F (factura) o B (boleta), correlativo de hasta 8: guía XML factura p. 29, guía boleta p. 21 |
| Cálculo | `calculo.py` | `Decimal` y redondeo comercial. Montos n(12,2), cantidades y precios n(12,10): guía factura, sección 2.1. Tasa 18 % (16 % IGV + 2 % IPM): Cartilla IGV SUNAT 2025 |
| XML UBL 2.1 | `ubl.py` | UBLVersionID 2.1, CustomizationID 2.0, tipo de operación 0101, emisor con RUC (6), TaxScheme 1000/IGV/VAT, afectación 10/20/30: guía factura p. 25-71 y Anexo 8 (RS 318-2017) |
| Firma XMLDSig | `firma.py` | Enveloped en `ext:ExtensionContent`, documento completo (`URI=""`), C14N 20010315, X.509 v3 y clave ≥ 1024 bits: manual del programador SEE p. 26-28 y 47 |
| ZIP | `empaquetado.py` | `RUC-TT-SERIE-CORRELATIVO`, un XML por ZIP: manual SEE p. 6-10 |
| Envío | `ose/` | Adaptador intercambiable. Hoy solo existe el falso, para pruebas |
| CDR | `cdr.py` | `ResponseCode` 0 aceptado, 0100-0999 excepción del OSE/SUNAT, 1000-1999 formato (sin CDR), 2000-3999 rechazo, 4000+ observaciones; observaciones en `cbc:Note`: manual SEE p. 29 y 42-45 |
| Guardado | `almacen.py` | XML firmado, CDR, estado e historial. Fechas en UTC, montos en `Numeric`. Se guarda antes de enviar |
| Reenvío | `servicio.py` | Sin respuesta o excepción 0100-0999: reintento con espera creciente. Antes de reenviar consulta el CDR para no duplicar (getStatusCdr, manual SEE p. 21-22). Pasados 3 días queda fuera de plazo (RS 117-2017 art. 15.1) |
| API | `api.py` | `POST /facturacion/comprobantes`, `GET /facturacion/comprobantes/{id}`. Montos como texto en el JSON, nunca número |

Estados: `pendiente_envio`, `pendiente_reenvio`, `pendiente_resumen`, `aceptado`,
`aceptado_con_observaciones`, `rechazado`, `error_formato`, `fuera_de_plazo`.

## Contingencia

- **OSE sin respuesta:** se reintenta dentro del plazo. Con OSE no se puede pasar a
  SUNAT directo ni a SEE-SOL (RS 117-2017 art. 12.2). La salida es autorizar un
  segundo OSE en Clave SOL (art. 11.1): en el código es cambiar el adaptador.
- **Fuera de plazo:** el comprobante deja de valer como electrónico. Queda marcado
  y lo resuelve una persona; el código no hace nada automático.
- **Papel de contingencia:** es un formato preimpreso que se informa por Clave SOL
  (RS 113-2018 y siguientes). No se automatiza aquí.

## Probar

```bash
cd servicios/facturacion
uv sync
uv run pytest -q
```

Las pruebas generan sus propios certificados y usan el OSE falso. El RUC
`20000000001` es ficticio. No hay certificados, claves ni datos reales en el repo:
la configuración está en `.env.example`.

## Enlace con T-14

`nucleo.py` define `contexto_facturacion`, que hoy responde 501 para que ninguna
ruta quede abierta sin la guardia del núcleo. Al enlazar:

1. La app del núcleo hace `app.dependency_overrides[contexto_facturacion]` con un
   adaptador que toma `trabajo.contexto.organizacion_id` y la transacción de
   `Trabajo` (guardia de T-14).
2. Las tablas `fact_comprobantes` y `fact_eventos` pasan a una migración Alembic
   del núcleo, con RLS por `organization_id` como el resto.
3. El emisor (RUC, razón social) sale de la configuración de la empresa, nunca del
   cuerpo de la petición.
4. Se agrega el permiso `facturacion:emitir` al catálogo de roles.
5. `reenviar_pendientes` se programa en Celery beat.

## Qué falta (rebanadas siguientes)

1. Adaptador del OSE real (SOAP `sendBill` y `getStatusCdr`), cuando se elija el OSE.
2. Resumen diario de boletas (`sendSummary` + ticket), si el OSE no acepta boletas una por una.
3. Notas de crédito y débito, y comunicación de baja.
4. Enlace con el núcleo de T-14 (pasos de arriba) y numeración con bloqueo de fila en PostgreSQL.
5. Revisar los cambios que entran el 1 ene 2027 (RS 000048-2026 y 000049-2026) antes de producción.

## Por verificar antes de producción

- Algoritmo de firma que acepta el OSE elegido (el manual solo muestra RSA-SHA1).
- Si el OSE acepta boletas individuales o exige resumen diario.
- Cómputo exacto del plazo de 3 días (aquí: fin del día en Lima).
- Tasa reducida de IGV por ley especial (no se verificó).
- El XML se probó contra las guías, no contra el validador de un OSE.
