-- Proteção real de append-only no MySQL/MariaDB para a trilha de auditoria.
-- Adicione esta migration após criar a tabela `AuditLogEntry` pelo Prisma Migrate.
--
-- Limitação: MySQL não dispara triggers em TRUNCATE TABLE.
-- TRUNCATE exige privilégio DROP; sem DROP efetivo (e sem DELETE), a role não esvazia a trilha.
--
-- Atenção ao escopo dos grants: o MySQL une privilégios de global (*.*), database (db.*)
-- e tabela. Um REVOKE só em `AuditLogEntry` NÃO remove DROP herdado de GRANT no banco/global
-- nem de roles herdadas. Remova DROP nesses escopos e preserve SELECT/INSERT de forma estreita.

DROP TRIGGER IF EXISTS trg_audit_log_entry_no_update;
CREATE TRIGGER trg_audit_log_entry_no_update
BEFORE UPDATE ON `AuditLogEntry`
FOR EACH ROW
SIGNAL SQLSTATE '45000'
  SET MESSAGE_TEXT = 'Append-only violation: UPDATE is prohibited on table AuditLogEntry';

DROP TRIGGER IF EXISTS trg_audit_log_entry_no_delete;
CREATE TRIGGER trg_audit_log_entry_no_delete
BEFORE DELETE ON `AuditLogEntry`
FOR EACH ROW
SIGNAL SQLSTATE '45000'
  SET MESSAGE_TEXT = 'Append-only violation: DELETE is prohibited on table AuditLogEntry';

-- Hardening recomendado para a role usada pela aplicação web (ajuste o nome da role).
-- O REVOKE abaixo é necessário, mas insuficiente sozinho se existir DROP em escopo maior.
-- Em escopo de banco/global, revogue só DROP: um REVOKE ALL no database tiraria
-- SELECT/INSERT de outras tabelas que a aplicação ainda precisa.
-- UPDATE/DELETE em AuditLogEntry já são barrados pelos triggers; revogue-os na tabela.
--
-- 1) Remova DROP em global/database/roles herdadas, por exemplo:
-- REVOKE DROP ON `seu_banco`.* FROM 'app_runtime'@'%';
-- REVOKE DROP ON *.* FROM 'app_runtime'@'%';
--
-- 2) Na tabela da trilha, preserve SELECT/INSERT e tire UPDATE/DELETE/DROP:
-- GRANT SELECT, INSERT ON `AuditLogEntry` TO 'app_runtime'@'%';
-- REVOKE UPDATE, DELETE, DROP ON `AuditLogEntry` FROM 'app_runtime'@'%';
