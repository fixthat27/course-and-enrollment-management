-- Run after 06_functions_thinh.sql and 07_views_thinh.sql in the application database.
-- Deployment administrators manage role membership separately.
SET XACT_ABORT ON;
BEGIN TRANSACTION;
IF DATABASE_PRINCIPAL_ID(N'cem_directory_reader') IS NULL
    CREATE ROLE cem_directory_reader AUTHORIZATION dbo;
IF NOT EXISTS (SELECT 1 FROM sys.database_principals
               WHERE name = N'cem_directory_reader' AND type = 'R')
    THROW 50001, 'Directory reader principal must be a database role.', 1;
GRANT SELECT ON OBJECT::dbo.vw_PublicLecturers TO cem_directory_reader;
GRANT EXECUTE ON OBJECT::dbo.fn_RemoveVietnameseDiacritics TO cem_directory_reader;
COMMIT TRANSACTION;
