-- =====================================================================
-- Hotel Soluna: avisos por correo de las tareas automáticas, vencimiento de
-- las reservas en línea sin pagar, notas de crédito y reposición de la
-- simulación (equivale a db/init/14_avisos_y_vencimientos.sql y
-- db/init/15_notas_credito.sql, más lo que solo existe en Supabase)
--
-- Solo en Supabase:
--   - pg_net: la base llama a la API (POST /api/avisos/enviar) para que
--     envíe los avisos que dejaron las tareas automáticas. La base no
--     conoce el servidor de correo ni sus claves; la API sí.
--   - pg_cron:
--       soluna-vencer-sin-pago   minuto 35 de cada hora: cancela las
--                                reservas en línea con el plazo vencido.
--       soluna-enviar-avisos     cada 15 minutos: si hay avisos pendientes,
--                                pide a la API que los envíe.
--       soluna-reponer-simulacion todos los días a las 14:20 (hora de Costa
--                                Rica): si quedan 4 o menos huéspedes
--                                simulados alojados, llega un lote nuevo.
-- =====================================================================
SET search_path = hotel, extensions;

-- ---------------------------------------------------------------------
-- Avisos por enviar
-- ---------------------------------------------------------------------
CREATE TABLE avisos_correo (
    id           bigint      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tipo         text        NOT NULL CHECK (tipo IN ('reserva_liberada', 'reserva_vencida')),
    reserva_id   bigint      NOT NULL REFERENCES reservas (id) ON DELETE CASCADE,
    creado_en    timestamptz NOT NULL DEFAULT now(),
    -- Cuándo se entregó al servidor de correo (o se descartó por ser de un dominio de prueba)
    enviado_en   timestamptz,
    intentos     smallint    NOT NULL DEFAULT 0 CHECK (intentos >= 0),
    ultimo_error text,
    UNIQUE (tipo, reserva_id)                      -- un solo aviso de cada tipo por reserva
);

-- La API busca solo los que faltan por enviar
CREATE INDEX avisos_correo_por_enviar_idx ON avisos_correo (id) WHERE enviado_en IS NULL;

-- La API lee los avisos y marca el resultado del envío; no los crea ni los borra
GRANT SELECT ON avisos_correo TO app_hotel;
GRANT UPDATE (enviado_en, intentos, ultimo_error) ON avisos_correo TO app_hotel;
GRANT SELECT ON avisos_correo TO respaldo;

-- ---------------------------------------------------------------------
-- Liberación de no presentados: ahora deja además el aviso para el huésped
-- (reemplaza la función de 12_no_presentados.sql; mismas reglas)
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION liberar_no_presentados(hora_garantia integer DEFAULT 17)
RETURNS TABLE (codigo_reserva text, numero_habitacion text, entrada date)
LANGUAGE plpgsql
-- SECURITY DEFINER: se ejecuta con los permisos de su dueño, el administrador, porque la API (que la
-- llama desde el botón de recepción) no puede crear avisos por su cuenta. La ruta de búsqueda fija
-- impide que quien la llama la desvíe hacia tablas o funciones propias.
SECURITY DEFINER
SET search_path = hotel, pg_catalog
AS $$
-- Devuelve las reservas liberadas. Es idempotente: una reserva liberada
-- queda cancelada y no vuelve a cumplir las condiciones.
BEGIN
    RETURN QUERY
    WITH liberadas AS (
        UPDATE reservas r
        SET estado = 'cancelada', actualizada_en = now()
        WHERE r.estado = 'confirmada'                                   -- no ha ingresado
          AND r.canal IN ('recepcion', 'telefono')                      -- se paga al llegar
          -- pasó la hora de garantía (17:00 hora de Costa Rica del día de entrada)...
          AND (r.fecha_entrada + make_time(hora_garantia, 0, 0)) AT TIME ZONE 'America/Costa_Rica' <= now()
          -- ...y la reserva se tomó antes de esa hora
          AND r.creada_en < (r.fecha_entrada + make_time(hora_garantia, 0, 0)) AT TIME ZONE 'America/Costa_Rica'
          AND NOT EXISTS (SELECT 1 FROM pagos_caja p WHERE p.reserva_id = r.id)   -- sin adelanto
        RETURNING r.id, r.codigo, r.habitacion_id, r.fecha_entrada
    ), constancia AS (
        INSERT INTO bitacora (accion, entidad, entidad_id, detalle)
        SELECT 'liberar_no_presentado', 'reserva', l.codigo,
               jsonb_build_object('fecha_entrada', l.fecha_entrada, 'hora_garantia', hora_garantia)
        FROM liberadas l
    ), aviso AS (
        INSERT INTO avisos_correo (tipo, reserva_id)
        SELECT 'reserva_liberada', l.id FROM liberadas l
        ON CONFLICT DO NOTHING
    )
    SELECT l.codigo, h.numero, l.fecha_entrada
    FROM liberadas l JOIN habitaciones h ON h.id = l.habitacion_id
    ORDER BY l.fecha_entrada, l.codigo;
END;
$$;

-- ---------------------------------------------------------------------
-- Vencimiento de las reservas en línea sin pagar
-- ---------------------------------------------------------------------
CREATE FUNCTION plazo_pago(id_reserva bigint, horas integer DEFAULT 24)
RETURNS timestamptz
LANGUAGE sql
STABLE
SET search_path = hotel, pg_catalog
AS $$
    -- Hasta cuándo puede pagarse una reserva en línea; NULL si no tiene plazo
    -- (no está pendiente de pago, no es en línea o hay un comprobante en revisión).
    SELECT greatest(r.creada_en,
                    (SELECT max(c.revisado_en) FROM comprobantes c
                     WHERE c.reserva_id = r.id AND c.estado = 'rechazado'))
           + make_interval(hours => horas)
    FROM reservas r
    WHERE r.id = id_reserva
      AND r.estado = 'pendiente_pago'
      AND r.canal = 'web'
      AND NOT EXISTS (SELECT 1 FROM comprobantes c WHERE c.reserva_id = r.id AND c.estado = 'pendiente');
$$;

CREATE FUNCTION vencer_reservas_sin_pago(horas integer DEFAULT 24)
RETURNS TABLE (codigo_reserva text, numero_habitacion text, vencio timestamptz)
LANGUAGE plpgsql
SECURITY DEFINER                     -- por la misma razón que liberar_no_presentados
SET search_path = hotel, pg_catalog
AS $$
-- Cancela las reservas en línea cuyo plazo de pago (plazo_pago) ya pasó,
-- libera su habitación, deja constancia en la bitácora (sin usuario: lo
-- hizo el sistema) y deja el aviso para el huésped. Es idempotente.
--
-- Concurrencia: el pago con tarjeta y el envío de un comprobante bloquean
-- la fila de la reserva. Esta función salta las reservas bloqueadas (SKIP
-- LOCKED) y, con la fila ya bloqueada, vuelve a calcular el plazo en una
-- sentencia nueva, que ve lo que esas operaciones confirmaron mientras
-- tanto. Así nunca cancela una reserva que se acaba de pagar.
DECLARE
    candidata record;
    plazo     timestamptz;
BEGIN
    FOR candidata IN
        SELECT r.id FROM reservas r
        WHERE r.estado = 'pendiente_pago' AND r.canal = 'web' AND plazo_pago(r.id, horas) <= now()
        ORDER BY r.id
        FOR UPDATE OF r SKIP LOCKED
    LOOP
        plazo := plazo_pago(candidata.id, horas);
        CONTINUE WHEN plazo IS NULL OR plazo > now();

        UPDATE reservas r SET estado = 'cancelada', actualizada_en = now()
        WHERE r.id = candidata.id
        RETURNING r.codigo, (SELECT h.numero FROM habitaciones h WHERE h.id = r.habitacion_id)
        INTO codigo_reserva, numero_habitacion;
        vencio := plazo;

        INSERT INTO bitacora (accion, entidad, entidad_id, detalle)
        VALUES ('vencer_sin_pago', 'reserva', codigo_reserva,
                jsonb_build_object('plazo', plazo, 'horas', horas));
        INSERT INTO avisos_correo (tipo, reserva_id) VALUES ('reserva_vencida', candidata.id)
        ON CONFLICT DO NOTHING;
        RETURN NEXT;
    END LOOP;
END;
$$;

-- La ejecutan el administrador (pg_cron) y la API (botón de recepción)
REVOKE ALL ON FUNCTION plazo_pago(bigint, integer) FROM PUBLIC;
REVOKE ALL ON FUNCTION vencer_reservas_sin_pago(integer) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION plazo_pago(bigint, integer) TO app_hotel;
GRANT EXECUTE ON FUNCTION vencer_reservas_sin_pago(integer) TO app_hotel;

-- ---------------------------------------------------------------------
-- Mantenimiento: se agrega la retención de los avisos ya enviados
-- (reemplaza la función de 13_comprobantes.sql)
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION mantenimiento(solo_si_alta boolean DEFAULT false, limite_mb integer DEFAULT 500)
RETURNS text
LANGUAGE plpgsql
SET search_path = hotel, pg_catalog
AS $$
-- Parámetros:
--   solo_si_alta  true: solo limpia si la ocupación es alta (la vigilancia de cada hora).
--   limite_mb     cuota de la base; 500 MB en el plan gratuito de Supabase.
-- Política de retención:
--                         ocupación normal   ocupación alta (70 % del límite o más)
--   bitácora              365 días           90 días
--   historial de pg_cron  7 días             3 días
--   idempotencia          7 días             7 días
--   solicitudes resueltas 90 días            30 días (con sus mensajes)
--   imágenes de comprobantes revisados  90 días   30 días (se conserva el resto del registro)
--   avisos por correo enviados o fallidos         90 días   30 días
-- Los 365 días siguen el mínimo de 12 meses de PCI DSS 4.0 (req. 10.5.1); los 90 días, los 3 meses que
-- esa norma exige mantener disponibles de inmediato. Las conversaciones con huéspedes contienen datos
-- personales: se conservan solo lo necesario para atender reclamos posteriores a la estadía.
-- La ocupación alta es una medida de emergencia: evita que la base pase a solo lectura, que detendría
-- las reservas y los pagos.
DECLARE
    tamano          bigint := pg_database_size(current_database());
    limite          bigint := limite_mb::bigint * 1024 * 1024;
    alta            boolean := tamano >= limite * 0.70;
    retencion       interval := CASE WHEN alta THEN interval '90 days' ELSE interval '365 days' END;
    ret_solicitudes interval := CASE WHEN alta THEN interval '30 days' ELSE interval '90 days' END;
    n_archivos      bigint := 0;
    n_avisos        bigint := 0;
    n_bitacora      bigint := 0;
    n_cron          bigint := 0;
    n_idem          bigint := 0;
    n_solicitudes   bigint := 0;
    resumen         text;
BEGIN
    IF solo_si_alta AND NOT alta THEN
        RETURN format('Ocupación normal (%s de %s): no se limpió nada.',
                      pg_size_pretty(tamano), pg_size_pretty(limite));
    END IF;

    -- 1. Bitácora: por lotes de 50 000 filas, para que cada corrida termine rápido
    DELETE FROM bitacora WHERE id IN (
        SELECT id FROM bitacora WHERE fecha < now() - retencion ORDER BY id LIMIT 50000);
    GET DIAGNOSTICS n_bitacora = ROW_COUNT;

    -- 2. Historial de pg_cron: no se borra solo y crece con cada ejecución (solo en Supabase)
    IF to_regclass('cron.job_run_details') IS NOT NULL THEN
        DELETE FROM cron.job_run_details
        WHERE end_time < now() - CASE WHEN alta THEN interval '3 days' ELSE interval '7 days' END;
        GET DIAGNOSTICS n_cron = ROW_COUNT;
    END IF;

    -- 3. Simulador: tokens vencidos y llaves de idempotencia de más de 7 días (solo si guarda en la base)
    IF to_regclass('simulador.idempotencia') IS NOT NULL THEN
        DELETE FROM simulador.idempotencia WHERE creado_en < now() - interval '7 days';
        GET DIAGNOSTICS n_idem = ROW_COUNT;
        DELETE FROM simulador.tokens WHERE vence < now();
    END IF;

    -- 4. Solicitudes resueltas hace tiempo; sus mensajes se borran en cascada
    DELETE FROM solicitudes WHERE id IN (
        SELECT id FROM solicitudes WHERE estado = 'resuelta' AND resuelta_en < now() - ret_solicitudes
        ORDER BY id LIMIT 50000);
    GET DIAGNOSTICS n_solicitudes = ROW_COUNT;

    -- 5. Imágenes de comprobantes de pago ya revisados: se borra el archivo y queda el registro
    --    (método, número, monto, quién lo revisó y cuándo), que es lo que respalda el pago
    UPDATE comprobantes SET archivo = NULL WHERE id IN (
        SELECT id FROM comprobantes WHERE archivo IS NOT NULL AND revisado_en < now() - ret_solicitudes
        ORDER BY id LIMIT 50000);
    GET DIAGNOSTICS n_archivos = ROW_COUNT;

    -- 6. Avisos por correo ya resueltos (enviados o con todos sus intentos agotados): la bitácora
    --    conserva la constancia de la cancelación
    DELETE FROM avisos_correo WHERE creado_en < now() - ret_solicitudes
                                AND (enviado_en IS NOT NULL OR intentos >= 5);
    GET DIAGNOSTICS n_avisos = ROW_COUNT;

    resumen := format('%s de %s%s; borradas: %s de bitácora, %s del historial de pg_cron, %s de idempotencia, '
                      '%s solicitudes resueltas, %s imágenes de comprobantes, %s avisos por correo.',
                      pg_size_pretty(tamano), pg_size_pretty(limite),
                      CASE WHEN alta THEN ' (OCUPACIÓN ALTA)' ELSE '' END, n_bitacora, n_cron, n_idem,
                      n_solicitudes, n_archivos, n_avisos);

    -- Constancia en la bitácora, visible para gerencia en el panel
    INSERT INTO bitacora (accion, entidad, detalle) VALUES ('mantenimiento', 'base_de_datos', jsonb_build_object(
        'tamano_mb', round(tamano / 1048576.0, 1), 'limite_mb', limite_mb, 'ocupacion_alta', alta,
        'retencion_bitacora_dias', extract(day FROM retencion), 'bitacora', n_bitacora,
        'historial_cron', n_cron, 'idempotencia', n_idem, 'solicitudes', n_solicitudes,
        'imagenes_comprobantes', n_archivos, 'avisos_correo', n_avisos));
    RETURN resumen;
END;
$$;

REVOKE ALL ON FUNCTION mantenimiento(boolean, integer) FROM PUBLIC;

CREATE SEQUENCE consecutivo_nota_credito;

ALTER TABLE facturas
    DROP CONSTRAINT facturas_concepto_check,
    ADD CONSTRAINT facturas_concepto_check CHECK (concepto IN ('hospedaje', 'cuenta_final', 'nota_credito')),
    -- La factura que anula la nota de crédito (solo en las notas de crédito)
    ADD COLUMN referencia_id bigint REFERENCES facturas (id),
    ADD CONSTRAINT facturas_referencia_check CHECK ((concepto = 'nota_credito') = (referencia_id IS NOT NULL));

-- Una factura se anula una sola vez
CREATE UNIQUE INDEX facturas_una_nota_por_factura ON facturas (referencia_id) WHERE referencia_id IS NOT NULL;

GRANT USAGE ON SEQUENCE consecutivo_nota_credito TO app_hotel;

-- =====================================================================
-- Solo en Supabase
-- =====================================================================
CREATE EXTENSION IF NOT EXISTS pg_net WITH SCHEMA extensions;

-- Pide a la API que envíe los avisos pendientes. No hace nada si no hay
-- ninguno, para no despertar la función de Vercel sin motivo. La solicitud
-- sale cuando termina la transacción (pg_net la envía en segundo plano) y
-- la API solo procesa avisos ya confirmados en la base.
CREATE FUNCTION hotel.solicitar_envio_avisos()
RETURNS bigint
LANGUAGE plpgsql
SET search_path = hotel, pg_catalog
AS $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM avisos_correo WHERE enviado_en IS NULL AND intentos < 5) THEN
        RETURN NULL;
    END IF;
    -- Dirección pública de la API en Vercel (proyecto hotel-soluna)
    RETURN net.http_post(url := 'https://hotel-soluna.vercel.app/api/avisos/enviar',
                         body := '{}'::jsonb, timeout_milliseconds := 25000);
END;
$$;
REVOKE ALL ON FUNCTION hotel.solicitar_envio_avisos() FROM PUBLIC;

-- Reposición de la simulación: cuando se van casi todos los huéspedes
-- simulados, llega un lote nuevo, para que el historial siga creciendo
-- solo. Completa hasta "cantidad" alojados, con salidas al azar en los
-- próximos "dias" días (ver simulacion.nuevo_lote).
CREATE FUNCTION simulacion.reponer(minimo integer DEFAULT 4, cantidad integer DEFAULT 18, dias integer DEFAULT 14)
RETURNS integer
LANGUAGE plpgsql
SET search_path = hotel, pg_catalog
AS $$
DECLARE
    alojados integer;
    creados  integer := 0;
BEGIN
    SELECT count(*) INTO alojados
    FROM simulacion.estadias e JOIN reservas r ON r.id = e.reserva_id
    WHERE r.estado = 'en_curso';
    IF alojados <= minimo THEN
        SELECT count(*) INTO creados FROM simulacion.nuevo_lote(cantidad - alojados, dias);
    END IF;
    RETURN creados;
END;
$$;
REVOKE ALL ON FUNCTION simulacion.reponer(integer, integer, integer) FROM PUBLIC;

-- Programación (un nombre repetido reemplaza la tarea, así que es idempotente)
SELECT cron.schedule('soluna-vencer-sin-pago', '35 * * * *',
                     'SELECT count(*) FROM hotel.vencer_reservas_sin_pago()');
SELECT cron.schedule('soluna-enviar-avisos', '*/15 * * * *', 'SELECT hotel.solicitar_envio_avisos()');
-- 20:20 UTC = 14:20 en Costa Rica (UTC-6, sin horario de verano)
SELECT cron.schedule('soluna-reponer-simulacion', '20 20 * * *', 'SELECT simulacion.reponer()');
