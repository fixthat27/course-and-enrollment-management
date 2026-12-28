-- Run in the application database with the backend's login. Read-only.
-- All three flags should be 0 for the application. NULL means unknown.
SELECT IS_SRVROLEMEMBER(N'sysadmin') AS is_sysadmin,
       IS_MEMBER(N'db_owner') AS is_db_owner,
       HAS_PERMS_BY_NAME(DB_NAME(), N'DATABASE', N'CONTROL') AS controls_database;

-- Effective database permissions include permissions inherited from roles.
SELECT permission_name
FROM sys.fn_my_permissions(NULL, N'DATABASE')
ORDER BY permission_name;

-- Explicit grants to the directory role, separate from the login's effective rights.
SELECT p.state_desc, p.permission_name, OBJECT_NAME(p.major_id) AS object_name
FROM sys.database_permissions AS p
WHERE p.grantee_principal_id = DATABASE_PRINCIPAL_ID(N'cem_directory_reader')
  AND p.class_desc = N'OBJECT_OR_COLUMN'
ORDER BY object_name, p.permission_name;
