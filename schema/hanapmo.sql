CREATE DATABASE IF NOT EXISTS hanapmo
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE hanapmo;

CREATE TABLE IF NOT EXISTS users (
  id CHAR(36) NOT NULL,
  email VARCHAR(255) NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  full_name VARCHAR(255) NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY users_email_idx (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS password_resets (
  token CHAR(64) NOT NULL,
  user_id CHAR(36) NOT NULL,
  expires_at DATETIME NOT NULL,
  PRIMARY KEY (token),
  KEY password_resets_user_idx (user_id),
  CONSTRAINT password_resets_user_fk
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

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
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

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
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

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
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS concerns (
  id BIGINT NOT NULL AUTO_INCREMENT,
  client_id VARCHAR(64) NOT NULL,
  item_id BIGINT NOT NULL,
  item_name VARCHAR(255) NOT NULL,
  reason VARCHAR(255) NOT NULL DEFAULT 'Other',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY concerns_client_created_idx (client_id, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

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
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
