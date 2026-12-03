UPDATE users
SET display_name = CASE username
    WHEN 'admin' THEN 'Admin'
    WHEN 'teacher' THEN 'Teacher'
    WHEN 'supervisor' THEN 'Supervisor'
END
WHERE (username, display_name) IN (
    ('admin', 'Demo Admin'),
    ('teacher', 'Demo Teacher'),
    ('supervisor', 'Demo Supervisor')
);

-- Keep the student row and its attendance references. If the new identifier
-- is already taken, choose the first unused numbered suffix.
UPDATE students AS old
SET student_code = (
    WITH RECURSIVE candidates(attempt, code) AS (
        SELECT 0, 'STU-' || substr(old.student_code, 6)
        UNION ALL
        SELECT attempt + 1, 'STU-' || substr(old.student_code, 6) || '-' || (attempt + 1)
        FROM candidates
        WHERE EXISTS (SELECT 1 FROM students WHERE student_code = candidates.code)
    )
    SELECT code
    FROM candidates
    WHERE NOT EXISTS (SELECT 1 FROM students WHERE student_code = candidates.code)
    LIMIT 1
)
WHERE student_code GLOB 'DEMO-[0-9][0-9][0-9]';

UPDATE sessions
SET title = 'Class attendance'
WHERE title = 'Demonstration attendance';
