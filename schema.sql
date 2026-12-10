-- Database schema for the Blood Bank Management System (SQLite).

CREATE TABLE IF NOT EXISTS donors (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name    TEXT    NOT NULL,
    age          INTEGER NOT NULL CHECK (age BETWEEN 18 AND 65),
    blood_group  TEXT    NOT NULL CHECK (blood_group IN ('A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-')),
    phone        TEXT    NOT NULL CHECK (length(phone) = 10),
    city         TEXT    NOT NULL COLLATE NOCASE,
    created_at   TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Each city keeps its own stock, so the network is de-centralized:
-- one row per (city, blood group).
CREATE TABLE IF NOT EXISTS blood_stock (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    city         TEXT    NOT NULL COLLATE NOCASE,
    blood_group  TEXT    NOT NULL CHECK (blood_group IN ('A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-')),
    units        INTEGER NOT NULL DEFAULT 0 CHECK (units >= 0),
    updated_at   TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (city, blood_group)
);
