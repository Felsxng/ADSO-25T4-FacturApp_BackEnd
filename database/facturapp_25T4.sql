-- FacturApp ADSO 25T4 - Script de base de datos para phpMyAdmin (XAMPP)
-- Nota: Flask también crea estas tablas solo al arrancar (Base.metadata.create_all).
-- Este script sirve para crear la base desde phpMyAdmin o para mostrar el modelo.

CREATE DATABASE IF NOT EXISTS facturapp_25T4 CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;
USE facturapp_25T4;

CREATE TABLE IF NOT EXISTS categories (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	name VARCHAR(255) NOT NULL, 
	description VARCHAR(255), 
	active INTEGER, 
	PRIMARY KEY (id)
);

CREATE TABLE IF NOT EXISTS clients (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	document_type VARCHAR(10) NOT NULL, 
	document_number VARCHAR(20) NOT NULL, 
	name VARCHAR(255) NOT NULL, 
	email VARCHAR(255), 
	phone VARCHAR(20), 
	address VARCHAR(255), 
	active INTEGER, 
	PRIMARY KEY (id), 
	UNIQUE (document_number)
);

CREATE TABLE IF NOT EXISTS users (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	email VARCHAR(255) NOT NULL, 
	password_hash VARCHAR(255) NOT NULL, 
	name VARCHAR(255) NOT NULL, 
	`role` VARCHAR(50) NOT NULL, 
	active INTEGER, 
	PRIMARY KEY (id), 
	UNIQUE (email)
);

CREATE TABLE IF NOT EXISTS invoices (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	client_id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	date DATETIME NOT NULL, 
	total FLOAT, 
	completed BOOL, 
	active INTEGER, 
	PRIMARY KEY (id), 
	FOREIGN KEY(client_id) REFERENCES clients (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE TABLE IF NOT EXISTS products (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	name VARCHAR(255) NOT NULL, 
	description VARCHAR(255), 
	price FLOAT NOT NULL, 
	stock FLOAT, 
	category_id INTEGER NOT NULL, 
	active INTEGER, 
	PRIMARY KEY (id), 
	UNIQUE (name), 
	FOREIGN KEY(category_id) REFERENCES categories (id)
);

CREATE TABLE IF NOT EXISTS invoice_details (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	invoice_id INTEGER NOT NULL, 
	product_id INTEGER NOT NULL, 
	quantity FLOAT NOT NULL, 
	unit_price FLOAT NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(invoice_id) REFERENCES invoices (id), 
	FOREIGN KEY(product_id) REFERENCES products (id)
);

-- -------------------------------------------------------------
-- PRIMER ADMINISTRADOR
-- 1) Registre el usuario con POST /api/v1/register
-- 2) Ejecute esta línea en phpMyAdmin (pestaña SQL) cambiando el correo:
-- UPDATE users SET role = 'ADMIN' WHERE email = 'admin@facturapp.com';
-- 3) Vuelva a hacer login para obtener un token con rol ADMIN.
