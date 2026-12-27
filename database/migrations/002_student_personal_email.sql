-- Existing student logins and password hashes remain valid.
IF COL_LENGTH(N'dbo.Students', N'personal_email') IS NULL
    ALTER TABLE dbo.Students ADD personal_email NVARCHAR(254) NULL;
GO
