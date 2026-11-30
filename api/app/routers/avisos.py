"""Avisos por correo de las tareas automáticas de la base.

Ruta:
  POST /api/avisos/enviar   envía los avisos pendientes (sin iniciar sesión).

Las tareas que la base ejecuta por su cuenta (pg_cron en Supabase) cancelan
reservas, pero no pueden enviar correos. Dejan el aviso en la tabla
avisos_correo y esta ruta lo redacta y lo envía:
  - reserva_liberada: la reserva que se paga al llegar se liberó porque el
    huésped no se presentó antes de la hora de garantía;
  - reserva_vencida: la reserva en línea se canceló porque no se pagó dentro
    del plazo.

En Supabase, pg_cron llama a esta ruta cada 15 minutos con pg_net, solo si
hay avisos pendientes. Los botones de recepción que liberan o vencen
reservas también la ejecutan al terminar.

No exige sesión a propósito: lo único que puede hacer es enviar, una sola
vez, los avisos que la base ya decidió enviar. No recibe datos ni devuelve
información de las reservas, solo cuántos avisos procesó. Un aviso que
falla se reintenta en las pasadas siguientes, hasta MAX_INTENTOS veces.
"""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import config, correo
from ..db import obtener_sesion
from ..esquemas import ResultadoAvisos
from ..modelos import AvisoCorreo, Reserva
from .reservas import hora_legible

router = APIRouter(prefix="/api/avisos", tags=["avisos"])

# Avisos por pasada: cada envío tarda hasta unos segundos y la función de Vercel tiene 30
POR_PASADA = 15
MAX_INTENTOS = 5


def redactar(tipo: str, reserva: Reserva) -> tuple[str, str]:
    """Asunto y cuerpo del aviso para el huésped."""
    if tipo == "reserva_liberada":
        return (
            f"Reserva liberada {reserva.codigo}",
            f"Hola, {reserva.nombre_huesped}:\n\n"
            f"Su reserva {reserva.codigo}, con llegada el {reserva.fecha_entrada:%d/%m/%Y}, se liberó "
            f"automáticamente: no registramos su ingreso antes de las {hora_legible(config.HORA_GARANTIA)} de ese "
            f"día, la hora de garantía que indicaba la confirmación, y no tenía un adelanto pagado. La "
            f"habitación {reserva.habitacion.numero} quedó disponible para otros huéspedes y no se hizo ningún "
            f"cobro.\n\n"
            f"Si todavía desea hospedarse con nosotros, llámenos al {config.TELEFONO_HOTEL} o responda este "
            f"correo y con gusto revisamos la disponibilidad y la tarifa vigente.\n")
    return (
        f"Reserva sin pagar cancelada {reserva.codigo}",
        f"Hola, {reserva.nombre_huesped}:\n\n"
        f"Su reserva {reserva.codigo}, del {reserva.fecha_entrada:%d/%m/%Y} al {reserva.fecha_salida:%d/%m/%Y}, "
        f"se canceló automáticamente porque no recibimos el pago dentro del plazo de "
        f"{config.PLAZO_PAGO_HORAS} horas. La habitación quedó disponible para otros huéspedes y no se hizo "
        f"ningún cobro.\n\n"
        f"Si aún desea hospedarse con nosotros, puede hacer una nueva reserva en nuestro sitio web o "
        f"llamarnos al {config.TELEFONO_HOTEL}.\n")


def enviar_pendientes(sesion: Session, limite: int = POR_PASADA) -> ResultadoAvisos:
    """Envía hasta ``limite`` avisos pendientes y guarda el resultado de cada uno.

    FOR UPDATE SKIP LOCKED: si dos pasadas coinciden (pg_cron y un botón de
    recepción, o dos réplicas), cada aviso lo toma una sola, así que nadie
    recibe el mismo correo dos veces. Debe llamarse sin cambios pendientes en
    la sesión, porque confirma la transacción al terminar.
    """
    avisos = sesion.scalars(
        select(AvisoCorreo)
        .where(AvisoCorreo.enviado_en.is_(None), AvisoCorreo.intentos < MAX_INTENTOS)
        .order_by(AvisoCorreo.id).limit(limite)
        .with_for_update(skip_locked=True)).all()
    resultado = ResultadoAvisos(enviados=0, omitidos=0, fallidos=0)
    for aviso in avisos:
        reserva = sesion.get(Reserva, aviso.reserva_id)
        asunto, cuerpo = redactar(aviso.tipo, reserva)
        estado = correo.enviar(reserva.correo_huesped, asunto, cuerpo)
        aviso.intentos += 1
        if estado == "error":
            aviso.ultimo_error = "El servidor de correo no aceptó el mensaje; se reintentará."
            resultado.fallidos += 1
        else:
            aviso.enviado_en = datetime.now(timezone.utc)
            aviso.ultimo_error = "Omitido: dominio de prueba o correo desactivado." if estado == "omitido" else None
            if estado == "omitido":
                resultado.omitidos += 1
            else:
                resultado.enviados += 1
    sesion.commit()
    return resultado


@router.post("/enviar", response_model=ResultadoAvisos)
def enviar(sesion: Session = Depends(obtener_sesion)):
    """Envía los avisos automáticos pendientes. La llama pg_cron cada 15 minutos (ver el módulo)."""
    return enviar_pendientes(sesion)
