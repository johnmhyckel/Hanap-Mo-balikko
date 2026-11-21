-- Select your EXISTING database in phpMyAdmin before running this file.
-- Requires existing users.is_admin and all existing application tables.
-- Additive only. No existing accounts or records are deleted.
CREATE TABLE IF NOT EXISTS auth_sessions (
    token_hash CHAR(64) NOT NULL PRIMARY KEY,
    user_id CHAR(36) NOT NULL,
    created_at DATETIME NOT NULL,
    expires_at DATETIME NOT NULL,
    KEY auth_sessions_user_idx (user_id),
    KEY auth_sessions_expiry_idx (expires_at),
    CONSTRAINT auth_sessions_user_fk FOREIGN KEY (user_id)
        REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE IF NOT EXISTS admin_account_state (
    user_id CHAR(36) NOT NULL PRIMARY KEY,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    CONSTRAINT admin_account_state_user_fk FOREIGN KEY(user_id)
        REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE IF NOT EXISTS admin_audit_log (
    id BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    actor_id CHAR(36) NOT NULL,
    action VARCHAR(100) NOT NULL,
    record_type VARCHAR(64) NOT NULL,
    record_id VARCHAR(64) NOT NULL,
    previous_values JSON NOT NULL,
    updated_values JSON NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    KEY admin_audit_created_idx(created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
