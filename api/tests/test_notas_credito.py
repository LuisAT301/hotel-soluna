"""Notas de crédito electrónicas al cancelar una reserva cuyo hospedaje ya se facturó.

Comprueban la numeración propia (tipo 03), el monto igual al de la factura,
la referencia a la factura anulada que recibe Hacienda, el correo, la
consulta de la factura con su anulación, que una reserva sin factura no
genera nota, que una factura rechazada no se anula, que el simulador de
Hacienda exige la referencia y las reglas de la base.
"""
import httpx
import psycopg
import pytest

from .conftest import iniciar_sesion
from .test_comprobantes import enviar as enviar_comprobante
from .test_comprobantes import pendiente
from .test_integraciones import reserva_pendiente, tokenizar


@pytest.fixture(autouse=True)
def _simulador(simulador):
    """El pago, la factura y la nota de crédito pasan por el simulador."""
    return simulador


def pagada_con_tarjeta(cliente_http, simulador, habitacion_id=1):
    """Reserva en línea pagada con tarjeta: confirmada y facturada."""
    reserva, cliente = reserva_pendiente(cliente_http, habitacion_id)
    r = cliente_http.post(f"/api/reservas/{reserva['codigo']}/pago", headers=cliente,
                          json={"token": tokenizar(simulador)})
    assert r.status_code == 200, r.text
    return reserva, cliente, r.json()["factura"]


def test_cancelar_emite_la_nota_que_anula_la_factura(cliente_http, simulador, admin_db, correos):
    """La nota lleva su propio consecutivo tipo 03, el total de la factura y la referencia que pide Hacienda."""
    reserva, cliente, factura = pagada_con_tarjeta(cliente_http, simulador)
    correos.clear()
    r = cliente_http.post(f"/api/reservas/{reserva['codigo']}/cancelar", headers=cliente)
    assert r.status_code == 200, r.text

    concepto, consecutivo, clave, total, estado, referencia = admin_db.execute(
        "SELECT n.concepto, n.consecutivo, n.clave, n.total, n.estado, f.consecutivo FROM facturas n "
        "JOIN facturas f ON f.id = n.referencia_id").fetchone()
    assert concepto == "nota_credito" and estado == "aceptada"
    assert consecutivo == "00100001030000000001" and clave[21:41] == consecutivo
    assert str(total) == factura["total"] and referencia == factura["consecutivo"]

    # Hacienda recibió la nota con la referencia a la factura anulada
    recibido = httpx.get(f"{simulador}/hacienda/comprobantes/{clave}").json()
    assert recibido["comprobante"]["referencia"]["clave"] == factura["clave"]
    assert recibido["comprobante"]["referencia"]["codigo"] == "01"
    assert recibido["comprobante"]["lineas"][0]["detalle"].startswith("Anulación por cancelación")

    # El correo de cancelación la menciona
    assert f"nota de crédito electrónica {consecutivo}" in correos[-1]["cuerpo"]
    assert f"anula la factura {factura['consecutivo']}" in correos[-1]["cuerpo"]
    # Bitácora
    detalle = admin_db.execute("SELECT detalle FROM bitacora WHERE accion = 'nota_credito'").fetchone()[0]
    assert {k: detalle[k] for k in ("consecutivo", "factura", "total")} == \
        {"consecutivo": consecutivo, "factura": factura["consecutivo"], "total": factura["total"]}

    # La factura se consulta con su anulación
    vista = cliente_http.get(f"/api/reservas/{reserva['codigo']}/factura", headers=cliente).json()
    assert vista["consecutivo"] == factura["consecutivo"]
    assert vista["anulada_por"]["consecutivo"] == consecutivo and vista["anulada_por"]["estado"] == "aceptada"


def test_las_notas_tienen_numeracion_propia(cliente_http, simulador, admin_db):
    """Dos facturas y una nota: la nota es la número 1 de su serie, aunque ya haya dos facturas."""
    primera, cliente, _ = pagada_con_tarjeta(cliente_http, simulador, habitacion_id=1)
    pagada_con_tarjeta(cliente_http, simulador, habitacion_id=2)
    cliente_http.post(f"/api/reservas/{primera['codigo']}/cancelar", headers=cliente)
    filas = admin_db.execute("SELECT concepto, consecutivo FROM facturas ORDER BY id").fetchall()
    assert filas == [("hospedaje", "00100001010000000001"), ("hospedaje", "00100001010000000002"),
                     ("nota_credito", "00100001030000000001")]


def test_pagada_con_comprobante_tambien_se_anula(cliente_http, admin_db, correos):
    """Una reserva pagada por SINPE Móvil (comprobante aceptado) también recibe su nota de crédito."""
    cliente = iniciar_sesion(cliente_http, "cliente@soluna.test")
    recepcion = iniciar_sesion(cliente_http, "recepcion@soluna.test")
    reserva, _ = reserva_pendiente(cliente_http)
    enviar_comprobante(cliente_http, cliente, reserva)
    cid = pendiente(cliente_http, recepcion)["id"]
    assert cliente_http.post(f"/api/gestion/comprobantes/{cid}/aceptar", headers=recepcion).status_code == 200
    assert cliente_http.post(f"/api/reservas/{reserva['codigo']}/cancelar", headers=recepcion).status_code == 200
    assert admin_db.execute("SELECT count(*) FROM facturas WHERE concepto = 'nota_credito'").fetchone()[0] == 1
    assert "Le devolveremos" in correos[-1]["cuerpo"] and "nota de crédito" in correos[-1]["cuerpo"]


def test_sin_factura_no_hay_nota(cliente_http, admin_db, correos):
    """Cancelar una reserva que no se pagó en línea no emite nada."""
    reserva, cliente = reserva_pendiente(cliente_http)
    assert cliente_http.post(f"/api/reservas/{reserva['codigo']}/cancelar", headers=cliente).status_code == 200
    assert admin_db.execute("SELECT count(*) FROM facturas").fetchone()[0] == 0
    assert "nota de crédito" not in correos[-1]["cuerpo"]


def test_factura_rechazada_no_se_anula(cliente_http, simulador, admin_db):
    """Un comprobante que Hacienda rechazó no tiene validez: no se emite nota de crédito por él."""
    reserva, cliente, _ = pagada_con_tarjeta(cliente_http, simulador)
    admin_db.execute("UPDATE facturas SET estado = 'rechazada'")
    assert cliente_http.post(f"/api/reservas/{reserva['codigo']}/cancelar", headers=cliente).status_code == 200
    assert admin_db.execute("SELECT count(*) FROM facturas WHERE concepto = 'nota_credito'").fetchone()[0] == 0


def test_hacienda_exige_la_referencia(cliente_http, simulador, admin_db):
    """El simulador rechaza una nota de crédito que no indica qué comprobante anula."""
    reserva, cliente, factura = pagada_con_tarjeta(cliente_http, simulador)
    clave = factura["clave"]
    consecutivo = "00100001030000000099"
    nota = {"clave": clave[:21] + consecutivo + clave[41:], "consecutivo": consecutivo,
            "fecha_emision": "2026-11-30T10:00:00-06:00", "emisor": {}, "receptor": {},
            "lineas": [{"detalle": "Anulación", "cantidad": 1, "precio_unitario": "100.00", "subtotal": "100.00"}],
            "subtotal": "100.00", "impuesto": "13.00", "total": "113.00"}
    llave = {"Authorization": "Bearer llave-de-servicios-para-pruebas"}
    r = httpx.post(f"{simulador}/hacienda/recepcion", headers=llave, json=nota)
    assert r.json()["estado"] == "rechazada" and "debe indicar el comprobante" in r.json()["mensaje"]


def test_reglas_de_la_base(admin_db, cliente_http, simulador):
    """Solo las notas de crédito llevan referencia, y una factura se anula una sola vez."""
    reserva, cliente, _ = pagada_con_tarjeta(cliente_http, simulador)
    cliente_http.post(f"/api/reservas/{reserva['codigo']}/cancelar", headers=cliente)
    factura_id, reserva_id = admin_db.execute(
        "SELECT id, reserva_id FROM facturas WHERE concepto = 'hospedaje'").fetchone()
    insertar = ("INSERT INTO facturas (reserva_id, clave, consecutivo, subtotal, impuesto, total, concepto, "
                "referencia_id) VALUES (%s, repeat('5', 50), repeat('7', 20), 1, 0, 1, %s, %s)")
    with pytest.raises(psycopg.errors.CheckViolation):
        admin_db.execute(insertar, (reserva_id, "cuenta_final", factura_id))     # referencia en una factura
    with pytest.raises(psycopg.errors.UniqueViolation):
        admin_db.execute(insertar, (reserva_id, "nota_credito", factura_id))     # segunda nota de la misma
