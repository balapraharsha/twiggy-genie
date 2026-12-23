-- PostgreSQL reference baseline for a new database. Existing installations use metadata.create_all.

BEGIN;

CREATE TABLE IF NOT EXISTS restaurants (
	id VARCHAR NOT NULL,
	info JSON,
	PRIMARY KEY (id)
);

CREATE TABLE IF NOT EXISTS users (
	id VARCHAR NOT NULL,
	email VARCHAR,
	password VARCHAR,
	state JSON NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (email)
);

CREATE TABLE IF NOT EXISTS dishes (
	id VARCHAR NOT NULL,
	rid VARCHAR,
	info JSON,
	PRIMARY KEY (id),
	FOREIGN KEY(rid) REFERENCES restaurants (id)
);

CREATE TABLE IF NOT EXISTS order_groups (
	invite VARCHAR NOT NULL,
	host VARCHAR NOT NULL,
	expires FLOAT(53) NOT NULL,
	state JSON NOT NULL,
	PRIMARY KEY (invite),
	FOREIGN KEY(host) REFERENCES users (id)
);

CREATE TABLE IF NOT EXISTS orders (
	id VARCHAR NOT NULL,
	uid VARCHAR NOT NULL,
	created FLOAT(53),
	cart JSON,
	cancelled BOOLEAN,
	PRIMARY KEY (id),
	FOREIGN KEY(uid) REFERENCES users (id)
);

CREATE INDEX IF NOT EXISTS ix_orders_uid ON orders (uid);

COMMIT;
