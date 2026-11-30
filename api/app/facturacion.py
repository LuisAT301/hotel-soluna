"""Factura y nota de crédito electrónicas con el formato de Costa Rica, enviadas al simulador de Hacienda.

  Consecutivo (20 dígitos): establecimiento (3) + terminal (5) + tipo de
      comprobante (2: "01" = factura electrónica, "03" = nota de crédito) +
      número (10). Cada tipo lleva su propia numeración.
  Clave (50 dígitos): país "506" (3) + fecha DDMMAA (6) + cédula del emisor (12)
      + consecutivo (20) + situación "1" = normal (1) + código de seguridad (8).

Flujo: ``crear`` (hospedaje pagado en línea) o ``crear_cuenta_final`` (lo
cobrado en el hotel al registrar la salida) registran la factura en la base
dentro de la transacción del pago; después ``enviar_a_hacienda`` la manda al
simulador y guarda la respuesta. Si Hacienda no contesta, la factura queda
pendiente y el pago no se pierde. ``crear_nota_credito`` anula la factura
del hospedaje cuando se cancela una reserva pagada y se devuelve el dinero:
mismo monto, con la referencia a la factura anulada, como pide Hacienda.
"""
import secrets
from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import text
from sqlalchemy.orm import Session

from . import config, servicios_externos
from .modelos import Factura, Reserva

CENTIMOS = Decimal("0.01")


def impuesto_de(subtotal: Decimal) -> Decimal:
    """IVA del subtotal, redondeado a céntimos con redondeo comercial (0,005 sube).

    Se usa Decimal y no float: los montos de dinero deben ser exactos.
    """
    return (subtotal * config.IVA).quantize(CENTIMOS, rounding=ROUND_HALF_UP)


# Tipos de comprobante de Hacienda y la secuencia de la base que numera cada uno
FACTURA, NOTA_CREDITO = "01", "03"
SECUENCIAS = {FACTURA: "consecutivo_factura", NOTA_CREDITO: "consecutivo_nota_credito"}


def consecutivo(numero: int, tipo: str = FACTURA) -> str:
    """Arma el consecutivo de 20 dígitos a partir del número correlativo.

    Ejemplo: el número 7 produce "00100001010000000007" (establecimiento 001,
    terminal 00001, tipo 01 y el número con ceros a la izquierda); la nota de
    crédito número 7, "00100001030000000007".
    """
    establecimiento, terminal = "001", "00001"
    return f"{establecimiento}{terminal}{tipo}{numero:010d}"


def clave_numerica(fecha: datetime, consec: str) -> str:
    """Arma la clave numérica de 50 dígitos que identifica la factura ante Hacienda.

    Los últimos 8 dígitos son un código de seguridad al azar, generado con
    ``secrets`` (apto para criptografía), para que la clave no sea predecible.
    """
    seguridad = f"{secrets.randbelow(10**8):08d}"
    return f"506{fecha:%d%m%y}{config.EMISOR_CEDULA:0>12}{consec}1{seguridad}"


def crear(sesion: Session, reserva: Reserva) -> Factura:
    """Registra la factura en la misma transacción que confirma el pago.

    El número sale de la secuencia ``consecutivo_factura`` de PostgreSQL, que
    nunca entrega el mismo valor dos veces, aunque varias réplicas facturen
    al mismo tiempo. ``flush`` envía el INSERT sin confirmar la transacción,
    para obtener el id de la factura antes del commit.
    """
    return _nueva_factura(sesion, reserva, reserva.total, "hospedaje", None)


def crear_cuenta_final(sesion: Session, reserva: Reserva, lineas: list[dict], subtotal: Decimal) -> Factura:
    """Registra la factura de la cuenta final: lo cobrado en el hotel, con una línea por concepto.

    ``lineas`` son diccionarios con detalle, cantidad, precio_unitario y
    subtotal (montos como texto); deben sumar ``subtotal``. El IVA se calcula
    sobre el subtotal completo, como lo revisa Hacienda.
    """
    return _nueva_factura(sesion, reserva, subtotal, "cuenta_final", lineas)


def crear_nota_credito(sesion: Session, factura: Factura) -> Factura:
    """Registra la nota de crédito que anula por completo la factura indicada.

    Lleva el mismo subtotal, IVA y total que la factura (anulación total) y
    su propio consecutivo de tipo 03. Se llama dentro de la transacción que
    cancela la reserva y registra la devolución del pago.
    """
    return _nueva_factura(sesion, factura.reserva, factura.subtotal, "nota_credito", None,
                          tipo=NOTA_CREDITO, referencia=factura)


def _nueva_factura(sesion: Session, reserva: Reserva, subtotal: Decimal, concepto: str,
                   lineas: list[dict] | None, tipo: str = FACTURA,
                   referencia: Factura | None = None) -> Factura:
    """Crea un comprobante con el siguiente consecutivo de su secuencia y su clave numérica."""
    numero = sesion.execute(text(f"SELECT nextval('{SECUENCIAS[tipo]}')")).scalar_one()
    consec = consecutivo(numero, tipo)
    impuesto = impuesto_de(subtotal)
    factura = Factura(
        reserva_id=reserva.id,
        clave=clave_numerica(datetime.now(config.ZONA_HORARIA), consec),
        consecutivo=consec,
        subtotal=subtotal,
        impuesto=impuesto,
        total=subtotal + impuesto,
        concepto=concepto,
        lineas=lineas,
        referencia_id=referencia.id if referencia is not None else None,
    )
    sesion.add(factura)
    sesion.flush()
    return factura


def enviar_a_hacienda(sesion: Session, factura: Factura) -> None:
    """Envía la factura y guarda la respuesta. Si Hacienda no responde, queda
    "pendiente" y se reintenta la próxima vez que alguien la consulte."""
    reserva = factura.reserva
    noches = (reserva.fecha_salida - reserva.fecha_entrada).days
    # Hospedaje en línea: una sola línea por la estadía completa (la tarifa por
    # noche puede cambiar de temporada a mitad de la reserva). Cuenta final:
    # las líneas que se guardaron al emitirla.
    detalle = (f"Hospedaje en habitación {reserva.habitacion.tipo.nombre}, {noches} "
               f"{'noche' if noches == 1 else 'noches'}, del {reserva.fecha_entrada:%d/%m/%Y} "
               f"al {reserva.fecha_salida:%d/%m/%Y} (reserva {reserva.codigo})")
    if factura.concepto == "nota_credito":
        detalle = f"Anulación por cancelación de la reserva. {detalle}"
    lineas = factura.lineas if factura.concepto == "cuenta_final" else [{
        "detalle": detalle,
        "cantidad": 1,
        "precio_unitario": str(factura.subtotal),
        "subtotal": str(factura.subtotal),
    }]
    comprobante = {
        "clave": factura.clave,
        "consecutivo": factura.consecutivo,
        "fecha_emision": factura.emitida_en.isoformat(),
        "emisor": {"nombre": config.EMISOR_NOMBRE, "identificacion": config.EMISOR_CEDULA},
        "receptor": {"nombre": reserva.nombre_huesped, "correo": reserva.correo_huesped},
        "lineas": lineas,
        # Los montos viajan como texto para no perder precisión decimal en JSON
        "subtotal": str(factura.subtotal),
        "impuesto": str(factura.impuesto),
        "total": str(factura.total),
    }
    if factura.concepto == "nota_credito":
        # Información de referencia: qué comprobante se anula (código 01 = anula el documento de referencia)
        comprobante["referencia"] = {
            "clave": factura.referencia.clave,
            "codigo": "01",
            "razon": f"Cancelación de la reserva {reserva.codigo} con devolución del pago",
        }
    try:
        respuesta = servicios_externos.enviar_comprobante(comprobante)
    except (servicios_externos.ServicioNoDisponible, servicios_externos.SolicitudRechazada):
        # La factura ya está guardada como "pendiente": no se interrumpe el pago
        return
    factura.estado = respuesta["estado"]
    factura.mensaje = respuesta["mensaje"]
    factura.respondida_en = datetime.now(timezone.utc)
    sesion.commit()
