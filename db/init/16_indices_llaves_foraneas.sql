-- =====================================================================
-- Hotel Soluna: índices en las llaves foráneas
-- PostgreSQL crea un índice para cada llave primaria, pero no para las
-- columnas que la referencian. Sin ese índice, dos operaciones recorren la
-- tabla completa:
--   - Buscar o unir por la llave foránea (por ejemplo, las habitaciones de
--     un tipo al calcular la disponibilidad, o los consumos de un servicio).
--   - Borrar o cambiar la fila referenciada: la base revisa que ninguna
--     fila hija la siga usando, y sin índice la busca en toda la tabla
--     hija (por ejemplo, al borrar un usuario o una reserva).
-- Con pocas filas la diferencia no se nota, pero crece con los datos. Este
-- archivo completa los índices que faltaban, de modo que toda llave
-- foránea del esquema tenga uno; la prueba test_esquema.py lo comprueba.
-- Las llaves que ya tenían índice (por ejemplo, reservas.habitacion_id
-- dentro de la regla sin_traslape contra la sobreventa) no se repiten.
-- Si cambia este archivo, actualice también supabase/migrations.
-- =====================================================================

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
