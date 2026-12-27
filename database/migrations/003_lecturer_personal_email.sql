IF COL_LENGTH(N'dbo.Lecturers', N'personal_email') IS NULL
    ALTER TABLE dbo.Lecturers ADD personal_email NVARCHAR(254) NULL;
GO
