"""Avisos por correo de las tareas automáticas y vencimiento de las reservas en línea sin pagar.

La base libera las reservas no presentadas y cancela las reservas en línea
que no se pagaron a tiempo; como no puede enviar correos, deja un aviso en
avisos_correo y la API lo envía (POST /api/avisos/enviar, que en Supabase
llama pg_cron). Las pruebas comprueban el plazo de pago (24 horas desde la
creación o desde el último rechazo, y sin plazo mientras un comprobante se
revisa), qué vence y qué no, el texto de los avisos, que cada uno se envía
una sola vez, los reintentos, la concurrencia con un pago en curso, los
permisos y la retención.
"""
import os
from datetime import date, datetime, timedelta

import psycopg
import pytest

from app import config, correo
from app.routers import avisos

from .conftest import iniciar_sesion
from .test_comprobantes import PNG_B64
from .test_gestion import H101, reserva_bd

ENTRADA = date.today() + timedelta(days=40)
SALIDA = ENTRADA + timedelta(days=3)


@pytest.fixture
def cliente(cliente_http):
    """Sesión del cliente de prueba."""
    return iniciar_sesion(cliente_http, "cliente@soluna.test")


@pytest.fixture
def recepcion(cliente_http):
    """Sesión de recepción."""
    return iniciar_sesion(cliente_http, "recepcion@soluna.test")


def reservar(cliente_http, cliente, habitacion_id=1):
    """Reserva en línea del cliente, pendiente de pago."""
    r = cliente_http.post("/api/reservas", headers=cliente, json={
        "habitacion_id": habitacion_id, "fecha_entrada": str(ENTRADA), "fecha_salida": str(SALIDA), "personas": 2})
    assert r.status_code == 201, r.text
    return r.json()


def envejecer(admin_db, codigo, horas):
    """Mueve la creación de la reserva tantas horas al pasado."""
    admin_db.execute("UPDATE reservas SET creada_en = now() - make_interval(hours => %s) WHERE codigo = %s",
                     (horas, codigo))


def comprobante(cliente_http, cliente, reserva, numero="FT26110042"):
    """Envía un comprobante de SINPE Móvil por el monto exacto."""
    r = cliente_http.post(f"/api/reservas/{reserva['codigo']}/comprobantes", headers=cliente, json={
        "metodo": "sinpe", "numero": numero, "monto": reserva["total_con_impuesto"], "archivo": PNG_B64})
    assert r.status_code == 201, r.text
    return next(c["id"] for c in r.json()["comprobantes"] if c["estado"] == "pendiente")


def vencer_en_la_base(admin_db):
    """Ejecuta la función como lo hace pg_cron (sin pasar por la API) y devuelve los códigos cancelados."""
    return [f[0] for f in admin_db.execute("SELECT codigo_reserva FROM vencer_reservas_sin_pago()").fetchall()]


def estado(admin_db, codigo):
    """Estado actual de una reserva en la base."""
    return admin_db.execute("SELECT estado FROM reservas WHERE codigo = %s", (codigo,)).fetchone()[0]


def avisos_de(admin_db):
    """Avisos de la tabla: tipo, código de la reserva, si se envió e intentos."""
    return admin_db.execute(
        "SELECT a.tipo, r.codigo, a.enviado_en IS NOT NULL, a.intentos FROM avisos_correo a "
        "JOIN reservas r ON r.id = a.reserva_id ORDER BY a.id").fetchall()


# ---------------------------------------------------------------------
# Plazo de pago
# ---------------------------------------------------------------------
def test_la_reserva_en_linea_muestra_su_plazo_de_pago(cliente_http, cliente):
    """Una reserva en línea recién creada debe pagarse dentro de 24 horas; las de recepción no tienen plazo."""
    reserva = reservar(cliente_http, cliente)
    plazo = datetime.fromisoformat(reserva["pagar_antes_de"]) - datetime.fromisoformat(reserva["creada_en"])
    assert plazo == timedelta(hours=config.PLAZO_PAGO_HORAS)
    recepcion = iniciar_sesion(cliente_http, "recepcion@soluna.test")
    otra = cliente_http.post("/api/reservas", headers=recepcion, json={
        "habitacion_id": 2, "fecha_entrada": str(ENTRADA), "fecha_salida": str(SALIDA), "personas": 2,
        "nombre_huesped": "Ana Mora", "correo_huesped": "ana@correo.test"}).json()
    assert otra["estado"] == "confirmada" and otra["pagar_antes_de"] is None


def test_el_plazo_se_detiene_en_revision_y_se_renueva_al_rechazar(cliente_http, cliente, recepcion, correos):
    """Con un comprobante en revisión no hay plazo; al rechazarlo, vuelve a contar 24 horas y el correo lo dice."""
    reserva = reservar(cliente_http, cliente)
    cid = comprobante(cliente_http, cliente, reserva)
    vista = cliente_http.get(f"/api/reservas/{reserva['codigo']}", headers=cliente).json()
    assert vista["comprobante_estado"] == "pendiente" and vista["pagar_antes_de"] is None

    correos.clear()
    r = cliente_http.post(f"/api/gestion/comprobantes/{cid}/rechazar", headers=recepcion, json={"motivo": "Ilegible"})
    assert r.status_code == 200, r.text
    vista = cliente_http.get(f"/api/reservas/{reserva['codigo']}", headers=cliente).json()
    plazo = datetime.fromisoformat(vista["pagar_antes_de"])
    assert plazo - datetime.fromisoformat(r.json()["revisado_en"]) == timedelta(hours=config.PLAZO_PAGO_HORAS)
    local = plazo.astimezone(config.ZONA_HORARIA)
    assert f"hasta el {local:%d/%m/%Y} a las {local:%H:%M}" in correos[-1]["cuerpo"]
    assert "se cancelará automáticamente" in correos[-1]["cuerpo"]


# ---------------------------------------------------------------------
# Vencimiento
# ---------------------------------------------------------------------
def test_vence_la_reserva_sin_pagar_y_avisa(cliente_http, admin_db, cliente, recepcion, correos):
    """Pasadas 24 horas sin pago, la reserva se cancela, la habitación se libera y el huésped recibe el aviso."""
    vieja = reservar(cliente_http, cliente, habitacion_id=1)["codigo"]
    nueva = reservar(cliente_http, cliente, habitacion_id=2)["codigo"]
    envejecer(admin_db, vieja, config.PLAZO_PAGO_HORAS + 1)
    envejecer(admin_db, nueva, config.PLAZO_PAGO_HORAS - 1)
    correos.clear()

    r = cliente_http.post("/api/gestion/vencer-sin-pago", headers=recepcion)
    assert r.status_code == 200, r.text
    assert [(v["codigo"], v["habitacion"]) for v in r.json()] == [(vieja, "101")]
    assert estado(admin_db, vieja) == "cancelada" and estado(admin_db, nueva) == "pendiente_pago"

    # Constancia del sistema (sin usuario) y de quién pulsó el botón
    usuario, detalle = admin_db.execute(
        "SELECT usuario_id, detalle FROM bitacora WHERE accion = 'vencer_sin_pago' AND entidad_id = %s",
        (vieja,)).fetchone()
    assert usuario is None and detalle["horas"] == config.PLAZO_PAGO_HORAS
    assert admin_db.execute("SELECT count(*) FROM bitacora WHERE accion = 'vencer_sin_pago_manual'").fetchone()[0] == 1

    # El aviso se envió una sola vez, con el texto esperado
    [aviso] = correos
    assert aviso["destino"] == "cliente@soluna.test"
    assert aviso["asunto"] == f"Reserva sin pagar cancelada {vieja}"
    assert f"dentro del plazo de {config.PLAZO_PAGO_HORAS} horas" in aviso["cuerpo"]
    assert avisos_de(admin_db) == [("reserva_vencida", vieja, True, 1)]

    # La habitación vuelve a ofrecerse en esas fechas
    libres = cliente_http.get("/api/disponibilidad", params={
        "entrada": str(ENTRADA), "salida": str(SALIDA), "personas": 2}).json()
    assert 1 in [h["habitacion_id"] for h in libres]
    # Idempotente
    assert cliente_http.post("/api/gestion/vencer-sin-pago", headers=recepcion).json() == []


def test_no_vence_con_comprobante_en_revision(cliente_http, admin_db, cliente):
    """Un comprobante en revisión detiene el plazo aunque la reserva tenga días de creada."""
    reserva = reservar(cliente_http, cliente)
    comprobante(cliente_http, cliente, reserva)
    envejecer(admin_db, reserva["codigo"], 72)
    assert vencer_en_la_base(admin_db) == []
    assert estado(admin_db, reserva["codigo"]) == "pendiente_pago"


@pytest.mark.parametrize("horas_desde_rechazo, vence", [(2, False), (25, True)])
def test_el_rechazo_renueva_el_plazo(cliente_http, admin_db, cliente, recepcion, horas_desde_rechazo, vence):
    """Tras un rechazo, el plazo cuenta desde ese momento: vence solo si pasaron más de 24 horas."""
    reserva = reservar(cliente_http, cliente)
    cid = comprobante(cliente_http, cliente, reserva)
    cliente_http.post(f"/api/gestion/comprobantes/{cid}/rechazar", headers=recepcion, json={"motivo": "Ilegible"})
    envejecer(admin_db, reserva["codigo"], 72)
    admin_db.execute("UPDATE comprobantes SET revisado_en = now() - make_interval(hours => %s)",
                     (horas_desde_rechazo,))
    assert vencer_en_la_base(admin_db) == ([reserva["codigo"]] if vence else [])


@pytest.mark.parametrize("estado_inicial", ["confirmada", "en_curso"])
def test_solo_vencen_las_pendientes_en_linea(admin_db, estado_inicial):
    """Las reservas confirmadas o en curso, y las de otros canales, nunca vencen por falta de pago."""
    reserva_bd(admin_db, "SOL-OTRAS1", ENTRADA, SALIDA, estado=estado_inicial)
    reserva_bd(admin_db, "SOL-OTRAS2", ENTRADA, SALIDA, estado="pendiente_pago", habitacion_id=2)  # canal recepción
    envejecer(admin_db, "SOL-OTRAS1", 72)
    envejecer(admin_db, "SOL-OTRAS2", 72)
    assert vencer_en_la_base(admin_db) == []


def test_no_cancela_una_reserva_que_se_esta_pagando(cliente_http, admin_db, cliente):
    """Si un pago tiene bloqueada la fila de la reserva, la función la salta; la próxima pasada decide."""
    reserva = reservar(cliente_http, cliente)
    envejecer(admin_db, reserva["codigo"], config.PLAZO_PAGO_HORAS + 1)
    with psycopg.connect(host=os.environ["DB_HOST"], port=os.environ.get("DB_PORT", "5432"), dbname="hotel",
                         user="postgres", password=os.environ["ADMIN_DB_PASSWORD"]) as pago_en_curso:
        pago_en_curso.execute("SELECT id FROM reservas WHERE codigo = %s FOR UPDATE", (reserva["codigo"],))
        assert vencer_en_la_base(admin_db) == []
        # El pago se confirma mientras tanto
        pago_en_curso.execute("UPDATE reservas SET estado = 'confirmada' WHERE codigo = %s", (reserva["codigo"],))
        pago_en_curso.commit()
    assert vencer_en_la_base(admin_db) == []
    assert estado(admin_db, reserva["codigo"]) == "confirmada"


def test_vencer_solo_para_recepcion_y_gerencia(cliente_http, cliente):
    """El cliente no puede forzar el vencimiento."""
    assert cliente_http.post("/api/gestion/vencer-sin-pago", headers=cliente).status_code == 403


# ---------------------------------------------------------------------
# Avisos de reservas liberadas y envío
# ---------------------------------------------------------------------
def test_la_liberacion_avisa_al_huesped(cliente_http, admin_db, recepcion, correos):
    """Al liberar una reserva no presentada, el huésped recibe un correo con la hora de garantía y el teléfono."""
    ayer = date.today() - timedelta(days=1)
    reserva_bd(admin_db, "SOL-NOVINO", ayer, ayer + timedelta(days=2), habitacion_id=H101)
    correos.clear()
    assert len(cliente_http.post("/api/gestion/liberar-no-presentados", headers=recepcion).json()) == 1
    [aviso] = correos
    assert aviso["destino"] == "ana@correo.test" and aviso["asunto"] == "Reserva liberada SOL-NOVINO"
    assert "5:00 p. m." in aviso["cuerpo"] and config.TELEFONO_HOTEL in aviso["cuerpo"]
    assert "habitación 101 quedó disponible" in aviso["cuerpo"]
    assert avisos_de(admin_db) == [("reserva_liberada", "SOL-NOVINO", True, 1)]


def test_lo_que_hace_pg_cron_se_envia_una_sola_vez(cliente_http, admin_db, correos):
    """La tarea de la base deja el aviso pendiente; la ruta pública lo envía y no lo repite."""
    ayer = date.today() - timedelta(days=1)
    reserva_bd(admin_db, "SOL-NOVINO", ayer, ayer + timedelta(days=2), habitacion_id=H101)
    admin_db.execute("SELECT * FROM liberar_no_presentados()")
    assert avisos_de(admin_db) == [("reserva_liberada", "SOL-NOVINO", False, 0)]
    correos.clear()

    r = cliente_http.post("/api/avisos/enviar")      # sin sesión, como pg_net
    assert r.status_code == 200 and r.json() == {"enviados": 1, "omitidos": 0, "fallidos": 0}
    assert cliente_http.post("/api/avisos/enviar").json() == {"enviados": 0, "omitidos": 0, "fallidos": 0}
    assert len(correos) == 1


def test_reintenta_si_el_correo_falla_y_se_rinde(cliente_http, admin_db, monkeypatch):
    """Un envío fallido se reintenta en cada pasada hasta agotar los intentos."""
    ayer = date.today() - timedelta(days=1)
    reserva_bd(admin_db, "SOL-NOVINO", ayer, ayer + timedelta(days=2), habitacion_id=H101)
    admin_db.execute("SELECT * FROM liberar_no_presentados()")
    monkeypatch.setattr(correo, "enviar", lambda destino, asunto, cuerpo: "error")
    for _ in range(avisos.MAX_INTENTOS):
        assert cliente_http.post("/api/avisos/enviar").json()["fallidos"] == 1
    assert cliente_http.post("/api/avisos/enviar").json()["fallidos"] == 0     # ya no se intenta más
    enviado, intentos, error = admin_db.execute(
        "SELECT enviado_en, intentos, ultimo_error FROM avisos_correo").fetchone()
    assert enviado is None and intentos == avisos.MAX_INTENTOS and "reintentará" in error


def test_dominio_de_prueba_cuenta_como_omitido(cliente_http, admin_db, monkeypatch):
    """Un aviso descartado a propósito (correo .test con un proveedor real) no se reintenta."""
    ayer = date.today() - timedelta(days=1)
    reserva_bd(admin_db, "SOL-NOVINO", ayer, ayer + timedelta(days=2), habitacion_id=H101)
    admin_db.execute("SELECT * FROM liberar_no_presentados()")
    monkeypatch.setattr(correo, "enviar", lambda destino, asunto, cuerpo: "omitido")
    assert cliente_http.post("/api/avisos/enviar").json() == {"enviados": 0, "omitidos": 1, "fallidos": 0}
    assert avisos_de(admin_db)[0][2:] == (True, 1)


def test_la_api_no_crea_ni_borra_avisos(admin_db):
    """El usuario de la base de la API solo lee los avisos y marca el resultado del envío."""
    reserva_bd(admin_db, "SOL-OTRAS1", ENTRADA, SALIDA)
    with psycopg.connect(host=os.environ["DB_HOST"], port=os.environ.get("DB_PORT", "5432"), dbname="hotel",
                         user="app_hotel", password=os.environ["DB_PASSWORD"], autocommit=True) as api:
        for sentencia in ("INSERT INTO avisos_correo (tipo, reserva_id) SELECT 'reserva_liberada', id FROM reservas",
                          "DELETE FROM avisos_correo", "UPDATE avisos_correo SET tipo = 'reserva_vencida'"):
            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                api.execute(sentencia)


def test_el_mantenimiento_borra_los_avisos_viejos(admin_db):
    """Los avisos enviados hace más de 90 días se borran; los recientes y los pendientes se conservan."""
    for codigo, habitacion in (("SOL-VIEJO1", 1), ("SOL-NUEVO1", 2), ("SOL-PENDI1", 3)):
        reserva_bd(admin_db, codigo, ENTRADA, SALIDA, habitacion_id=habitacion)
    admin_db.execute(
        "INSERT INTO avisos_correo (tipo, reserva_id, creado_en, enviado_en) "
        "SELECT 'reserva_liberada', id, now() - interval '100 days', "
        "       CASE WHEN codigo = 'SOL-PENDI1' THEN NULL ELSE now() END FROM reservas WHERE codigo <> 'SOL-NUEVO1' "
        "UNION ALL SELECT 'reserva_liberada', id, now(), now() FROM reservas WHERE codigo = 'SOL-NUEVO1'")
    admin_db.execute("SELECT mantenimiento()")
    quedan = [f[1] for f in avisos_de(admin_db)]
    assert sorted(quedan) == ["SOL-NUEVO1", "SOL-PENDI1"]
    detalle = admin_db.execute("SELECT detalle FROM bitacora WHERE accion = 'mantenimiento'").fetchone()[0]
    assert detalle["avisos_correo"] == 1
