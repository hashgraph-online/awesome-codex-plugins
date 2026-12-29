-- Proteção real de append-only no PostgreSQL para a trilha de auditoria.
-- Adicione esta migration após criar a tabela "AuditLogEntry" pelo Prisma Migrate.

CREATE OR REPLACE FUNCTION prevent_audit_log_entry_mutation()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
  RAISE EXCEPTION 'Append-only violation: operation % is prohibited on table %', TG_OP, TG_TABLE_NAME
    USING ERRCODE = '55000';
END;
$$;

DROP TRIGGER IF EXISTS trg_audit_log_entry_no_update_delete ON "AuditLogEntry";
CREATE TRIGGER trg_audit_log_entry_no_update_delete
BEFORE UPDATE OR DELETE ON "AuditLogEntry"
FOR EACH ROW
EXECUTE FUNCTION prevent_audit_log_entry_mutation();

DROP TRIGGER IF EXISTS trg_audit_log_entry_no_truncate ON "AuditLogEntry";
CREATE TRIGGER trg_audit_log_entry_no_truncate
BEFORE TRUNCATE ON "AuditLogEntry"
FOR EACH STATEMENT
EXECUTE FUNCTION prevent_audit_log_entry_mutation();

-- Hardening recomendado para a role usada pela aplicação web (ajuste o nome da role):
-- REVOKE UPDATE, DELETE, TRUNCATE ON "AuditLogEntry" FROM app_runtime;
-- GRANT SELECT, INSERT ON "AuditLogEntry" TO app_runtime;
