-- =====================================================================
-- Hotel Soluna: notas de crédito electrónicas
-- Cuando se cancela una reserva cuyo hospedaje ya se facturó (pagada en
-- línea con tarjeta, SINPE Móvil o transferencia), el pago se devuelve y la
-- factura no puede quedar vigente: se emite una nota de crédito electrónica
-- (tipo de comprobante 03 en Costa Rica) por el mismo monto, que la anula y
-- la referencia. Se guarda en la misma tabla de facturas, con concepto
-- "nota_credito" y su propia numeración, como exige Hacienda: cada tipo de
-- comprobante lleva su consecutivo.
-- Si cambia este archivo, actualice también supabase/migrations.
-- =====================================================================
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
