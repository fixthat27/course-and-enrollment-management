-- Constraints for Student Enrollments Table
ALTER TABLE dbo.StudentEnrollments
    ADD CONSTRAINT CK_Enrollment_Status
        CHECK (status IN ('Verified', 'Studying', 'Completed', 'Dropped')),

    ADD CONSTRAINT CK_Enrollment_ProgressScore
        CHECK (progress_score BETWEEN 0 AND 10),

    ADD CONSTRAINT CK_Enrollment_FinalScore
        CHECK (final_score BETWEEN 0 AND 10),

    ADD CONSTRAINT CK_Enrollment_LetterGrade
        CHECK (letter_grade IN ('A+', 'A', 'B+', 'B', 'C+', 'C', 'D+', 'D', 'F')),
    ADD CONSTRAINT CK_Enrollment_Completed
        CHECK (
            status <> 'Completed'
            OR (
                progress_score IS NOT NULL
                AND final_score IS NOT NULL
                AND letter_grade IS NOT NULL
            )
        );