-- FacturApp ADSO 25T4 - Actualizar una base que ya existía (phpMyAdmin, pestaña SQL)
-- Flask solo crea tablas nuevas: no cambia las columnas de las tablas que ya existen.

USE facturapp_25T4;

-- 1. Columnas que faltaban en tablas creadas antes (no toca los datos)
ALTER TABLE categories ADD COLUMN IF NOT EXISTS active INT DEFAULT 1;
UPDATE categories SET active = 1 WHERE active IS NULL;
ALTER TABLE products ADD COLUMN IF NOT EXISTS description VARCHAR(255) NULL;
ALTER TABLE products ADD COLUMN IF NOT EXISTS stock FLOAT DEFAULT 0;
ALTER TABLE products ADD COLUMN IF NOT EXISTS active INT DEFAULT 1;
UPDATE products SET active = 1 WHERE active IS NULL;
ALTER TABLE users ADD COLUMN IF NOT EXISTS active INT DEFAULT 1;
UPDATE users SET active = 1 WHERE active IS NULL;

-- 2. Las facturas cambiaron de estructura (HU2004 y HU2005): se borran y Flask
--    las vuelve a crear al arrancar. OJO: se pierden las facturas de prueba.
DROP TABLE IF EXISTS invoice_details;
DROP TABLE IF EXISTS invoices;

-- 3. Clientes con tipo de documento que el backlog no acepta (solo CC, NIT, CE)
SELECT id, document_type, document_number, name FROM clients
WHERE document_type NOT IN ('CC', 'NIT', 'CE');

-- Después de ejecutar esto: detener Flask (Ctrl+C) y arrancarlo otra vez
-- con  python -m src.app  para que cree las tablas invoices e invoice_details.
