"""Salud del servicio y bitácora.

Rutas:
  GET /api/salud      estado de la API y de la base de datos (sin iniciar sesión).
  GET /api/bitacora   últimos registros de auditoría (solo gerencia).
"""
import logging

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from ..db import obtener_sesion
from ..dependencias import REPLICA, requiere_rol
from ..esquemas import BitacoraSalida
from ..modelos import RegistroBitacora, Usuario

router = APIRouter(prefix="/api", tags=["sistema"])
registro = logging.getLogger("soluna.salud")
# Evita repetir el mismo error en el registro en cada consulta de salud
_aviso_esquema_dado = False


@router.get("/salud")
def salud(respuesta: Response, sesion: Session = Depends(obtener_sesion)):
    """Lo consultan el healthcheck de Docker y Nginx. Indica qué réplica respondió.

    Responde 200 con "ok" si la base responde y tiene todas las tablas;
    "degradado" si le faltan tablas, y 503 si no hay conexión. Docker usa ese
    503 para marcar la réplica como no saludable y Nginx deja de enviarle tráfico.
    """
    global _aviso_esquema_dado
    try:
        sesion.execute(text("SELECT 1"))
        base = "ok"
        # Una base creada con una versión anterior no tiene las tablas nuevas: la
        # API enciende, pero algunas funciones fallan. Se comprueba la tabla más
        # reciente del esquema ("avisos_correo", de db/init/14); si falta, se
        # avisa en vez de fallar en silencio. Al agregar una tabla nueva, cambie
        # aquí el nombre. Sin esquema explícito: sirve con "public" (Docker) y con
        # "hotel" (Supabase).
        if sesion.execute(text("SELECT to_regclass('avisos_correo')")).scalar() is None:
            base = "desactualizada: ejecute docker compose down -v y vuelva a levantar"
            if not _aviso_esquema_dado:
                registro.error("La base de datos es de una versión anterior y le faltan tablas. "
                               "Ejecute 'docker compose down -v' y luego 'docker compose up --build -d'.")
                _aviso_esquema_dado = True
    except Exception:  # noqa: BLE001 - cualquier falla de la base cuenta como caída
        base = "sin conexión"
        respuesta.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return {"estado": "ok" if base == "ok" else "degradado", "base_de_datos": base, "replica": REPLICA}


@router.get("/bitacora", response_model=list[BitacoraSalida], tags=["sistema"])
def bitacora(
    limite: int = 100,
    sesion: Session = Depends(obtener_sesion),
    _: Usuario = Depends(requiere_rol("gerente")),
):
    """RNF-12: solo gerencia consulta la bitácora.

    Devuelve los registros más recientes primero; ``limite`` se acota a 500
    para que una consulta no pueda traer la tabla completa.
    """
    consulta = select(RegistroBitacora).order_by(RegistroBitacora.id.desc()).limit(min(limite, 500))
    return sesion.scalars(consulta).all()
