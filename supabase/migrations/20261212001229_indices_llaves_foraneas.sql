-- =====================================================================
-- Hotel Soluna: índices en las llaves foráneas (esquema "hotel")
-- Equivale a db/init/16_indices_llaves_foraneas.sql, que explica el
-- motivo: PostgreSQL no indexa por sí solo las columnas que referencian
-- otra tabla, y el asesor de rendimiento de Supabase marcaba estas 13
-- llaves foráneas sin índice ("unindexed foreign keys"). Las tablas son
-- pequeñas, así que crear los índices toma milisegundos.
-- =====================================================================
SET search_path = hotel, extensions;

-- Catálogo: las habitaciones de cada tipo (disponibilidad y página de inicio)
CREATE INDEX habitaciones_tipo_idx ON habitaciones (tipo_id);

-- Cuenta de la habitación: consumos de cada servicio del catálogo
CREATE INDEX cargos_servicio_idx ON cargos (servicio_id);

-- Avisos por correo: los de cada reserva (se borran en cascada con ella)
CREATE INDEX avisos_correo_reserva_idx ON avisos_correo (reserva_id);

-- Columnas que guardan quién hizo cada operación (referencias a usuarios).
-- Sirven para las consultas por persona (por ejemplo, las solicitudes que
-- tiene asignadas un empleado) y para que borrar un usuario
-- no recorra cada tabla completa.
CREATE INDEX reservas_creada_por_idx ON reservas (creada_por);
CREATE INDEX bitacora_usuario_idx ON bitacora (usuario_id);
CREATE INDEX resenas_usuario_idx ON resenas (usuario_id);
CREATE INDEX solicitudes_asignada_idx ON solicitudes (asignada_a);
CREATE INDEX mensajes_usuario_idx ON mensajes (usuario_id);
CREATE INDEX cargos_creado_por_idx ON cargos (creado_por);
CREATE INDEX cargos_anulado_por_idx ON cargos (anulado_por);
CREATE INDEX pagos_caja_recibido_por_idx ON pagos_caja (recibido_por);
CREATE INDEX comprobantes_enviado_por_idx ON comprobantes (enviado_por);
CREATE INDEX comprobantes_revisado_por_idx ON comprobantes (revisado_por);
