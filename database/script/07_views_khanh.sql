-- BR-15: all official enrollments occupy a seat, including Dropped.
CREATE OR ALTER VIEW dbo.vw_ClassOccupancy AS
SELECT cl.id AS class_id, cl.capacity, ISNULL(n.occupied, 0) AS enrolled_count,
       cl.capacity - ISNULL(n.occupied, 0) AS remaining_seats
FROM dbo.CourseClasses cl
LEFT JOIN (
    SELECT x.class_id, COUNT(*) AS occupied
    FROM dbo.StudentClassRequests x JOIN dbo.StudentEnrollments e ON e.class_request_id=x.id
    GROUP BY x.class_id
) n ON n.class_id=cl.id;
GO
