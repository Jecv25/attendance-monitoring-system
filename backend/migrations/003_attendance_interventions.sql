CREATE TABLE interventions (
 id INTEGER PRIMARY KEY,
 class_id INTEGER NOT NULL REFERENCES classes(id),
 student_id INTEGER NOT NULL REFERENCES students(id),
 absence_count INTEGER NOT NULL CHECK (absence_count >= 0),
 threshold INTEGER NOT NULL CHECK (threshold > 0),
 status TEXT NOT NULL CHECK (status IN ('open','acknowledged','followed_up','resolved')),
 created_at REAL NOT NULL,
 updated_at REAL NOT NULL,
 acknowledged_at REAL,
 follow_up_at REAL,
 follow_up_note TEXT,
 escalated_at REAL
);
CREATE UNIQUE INDEX interventions_one_active ON interventions(class_id,student_id) WHERE status <> 'resolved';
CREATE INDEX interventions_open_age ON interventions(status,created_at);
CREATE INDEX attendance_absence_by_student ON attendance(student_id,session_id) WHERE status='absent';
