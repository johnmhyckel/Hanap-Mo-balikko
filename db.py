import os
import re

import mysql.connector
from dotenv import load_dotenv
from mysql.connector import errorcode

load_dotenv()

_DB_NAME_RE = re.compile(r"^[A-Za-z0-9_]+$")


class AuthError(Exception):
    def __init__(self, message):
        self.message = message
        super().__init__(message)


class DbError(Exception):
    def __init__(self, message):
        self.message = message
        super().__init__(message)


def _settings():
    name = os.getenv("DB_NAME", "hanapmo_balikko")
    if not _DB_NAME_RE.match(name):
        raise DbError("DB_NAME may only contain letters, numbers, and underscores.")
    return {
        "host": os.getenv("DB_HOST", "127.0.0.1"),
        "user": os.getenv("DB_USER", "root"),
        "password": os.getenv("DB_PASSWORD", ""),
        "port": int(os.getenv("DB_PORT", "3306")),
        "database": name,
        "charset": "utf8mb4",
        "collation": "utf8mb4_unicode_ci",
        "autocommit": True,
    }


def get_conn():
    cfg = _settings()
    database = cfg.pop("database")
    try:
        return mysql.connector.connect(database=database, **cfg)
    except mysql.connector.Error as error:
        if error.errno != errorcode.ER_BAD_DB_ERROR:
            raise DbError(
                "Could not connect to MySQL. Start Apache and MySQL in XAMPP, then try again."
            ) from error
        bootstrap = mysql.connector.connect(**cfg)
        cursor = bootstrap.cursor()
        try:
            cursor.execute(
                f"CREATE DATABASE `{database}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
        finally:
            cursor.close()
            bootstrap.close()
        return mysql.connector.connect(database=database, **cfg)


def query(sql, args=()):
    try:
        with get_conn() as conn:
            cursor = conn.cursor(dictionary=True)
            try:
                cursor.execute(sql, args)
                return list(cursor.fetchall())
            finally:
                cursor.close()
    except mysql.connector.Error as error:
        raise DbError("Database query failed.") from error


def query_one(sql, args=()):
    rows = query(sql, args)
    return rows[0] if rows else None


def execute(sql, args=()):
    try:
        with get_conn() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute(sql, args)
                return cursor.lastrowid
            finally:
                cursor.close()
    except mysql.connector.Error as error:
        if error.errno == errorcode.ER_DUP_ENTRY:
            raise AuthError("An account with this email already exists.") from error
        raise DbError("Database update failed.") from error


def init_schema():
    statements = [
        """
        CREATE TABLE IF NOT EXISTS users (
          id CHAR(36) NOT NULL,
          email VARCHAR(255) NOT NULL,
          password_hash VARCHAR(255) NOT NULL,
          full_name VARCHAR(255) NOT NULL,
          is_admin TINYINT(1) NOT NULL DEFAULT 0,
          created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
          PRIMARY KEY (id),
          UNIQUE KEY users_email_idx (email)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """,
        """
        CREATE TABLE IF NOT EXISTS password_resets (
          token CHAR(64) NOT NULL,
          user_id CHAR(36) NOT NULL,
          expires_at DATETIME NOT NULL,
          PRIMARY KEY (token),
          KEY password_resets_user_idx (user_id),
          CONSTRAINT password_resets_user_fk
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """,
        """
        CREATE TABLE IF NOT EXISTS profiles (
          client_id VARCHAR(64) NOT NULL,
          name VARCHAR(255) NOT NULL,
          email VARCHAR(255) NOT NULL,
          username VARCHAR(255) NOT NULL DEFAULT '',
          phone VARCHAR(64) NOT NULL DEFAULT '',
          bio TEXT NOT NULL,
          photo_path VARCHAR(512) NOT NULL DEFAULT '',
          updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
          PRIMARY KEY (client_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """,
        """
        CREATE TABLE IF NOT EXISTS reports (
          id BIGINT NOT NULL AUTO_INCREMENT,
          client_id VARCHAR(64) NOT NULL,
          name VARCHAR(255) NOT NULL,
          category VARCHAR(128) NOT NULL,
          item_date DATE NOT NULL,
          lost_time TIME NULL,
          location VARCHAR(255) NOT NULL,
          status VARCHAR(16) NOT NULL,
          reporter VARCHAR(255) NOT NULL,
          description TEXT NOT NULL,
          contact_method VARCHAR(16) NOT NULL DEFAULT 'in_app',
          reward VARCHAR(255) NOT NULL DEFAULT '',
          photo_paths JSON NOT NULL,
          created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
          PRIMARY KEY (id),
          KEY reports_status_date_idx (status, item_date),
          KEY reports_client_created_idx (client_id, created_at),
          CONSTRAINT reports_status_chk CHECK (status IN ('lost', 'found', 'matched')),
          CONSTRAINT reports_contact_chk CHECK (contact_method IN ('in_app', 'email', 'phone'))
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """,
        """
        CREATE TABLE IF NOT EXISTS claims (
          id BIGINT NOT NULL AUTO_INCREMENT,
          client_id VARCHAR(64) NOT NULL,
          item_id BIGINT NOT NULL,
          item_name VARCHAR(255) NOT NULL,
          delivery_method VARCHAR(16) NOT NULL,
          payment_method VARCHAR(16) NOT NULL,
          created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
          PRIMARY KEY (id),
          KEY claims_client_created_idx (client_id, created_at),
          CONSTRAINT claims_delivery_chk CHECK (delivery_method IN ('pickup', 'delivery', 'dropoff')),
          CONSTRAINT claims_payment_chk CHECK (payment_method IN ('GCash', 'PayMaya', 'Cash'))
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """,
        """
        CREATE TABLE IF NOT EXISTS concerns (
          id BIGINT NOT NULL AUTO_INCREMENT,
          client_id VARCHAR(64) NOT NULL,
          item_id BIGINT NOT NULL,
          item_name VARCHAR(255) NOT NULL,
          reason VARCHAR(255) NOT NULL DEFAULT 'Other',
          created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
          PRIMARY KEY (id),
          KEY concerns_client_created_idx (client_id, created_at)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """,
        """
        CREATE TABLE IF NOT EXISTS chat_messages (
          id BIGINT NOT NULL AUTO_INCREMENT,
          client_id VARCHAR(64) NOT NULL,
          item_id BIGINT NOT NULL,
          message TEXT NOT NULL,
          attachment_name VARCHAR(255) NOT NULL DEFAULT '',
          attachment_path VARCHAR(512) NOT NULL DEFAULT '',
          created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
          PRIMARY KEY (id),
          KEY chat_messages_client_item_idx (client_id, item_id, id),
          CONSTRAINT chat_messages_body_chk CHECK (CHAR_LENGTH(message) > 0 OR CHAR_LENGTH(attachment_name) > 0)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """,
    ]
    with get_conn() as conn:
        cursor = conn.cursor()
        try:
            for statement in statements:
                cursor.execute(statement)
        finally:
            cursor.close()
