"""Attendance threshold evaluation and authorized follow-up state transitions."""

from fastapi import HTTPException

from .domain import audit, enqueue, visible_class


def notice(con, case_id, kind, timestamp, administrators=False):
    role = 'admin' if administrators else 'supervisor'
    recipients = con.execute('SELECT id FROM users WHERE role=? AND active=1', (role,)).fetchall()
    if not recipients and not administrators:
        recipients = con.execute("SELECT id FROM users WHERE role='admin' AND active=1").fetchall()
    for recipient in recipients:
        enqueue(con, f'{kind}:{case_id}:{recipient[0]}', None, recipient[0], kind,
                f'Attendance review case #{case_id} requires staff attention', timestamp)


def synchronize(con, settings, timestamp, class_id=None, student_id=None, correlation='worker'):
    """Count only recorded absences from finalized sessions inside the rolling window."""
    attendance_filters, case_filters, parameters = [], [], []
    for column, value in [('class_id', class_id), ('student_id', student_id)]:
        if value is not None:
            source = 's' if column == 'class_id' else 'a'
            attendance_filters.append(f' AND {source}.{column}=?')
            case_filters.append(f' AND {column}=?')
            parameters.append(value)
    start = timestamp - settings.intervention_window_days * 86400
    counts = {(r['class_id'], r['student_id']): r['n'] for r in con.execute(
        "SELECT s.class_id,a.student_id,COUNT(*) n FROM attendance a JOIN sessions s ON s.id=a.session_id "
        "WHERE a.status='absent' AND s.finalized_at IS NOT NULL AND s.starts_at BETWEEN ? AND ?"
        + ''.join(attendance_filters) + ' GROUP BY s.class_id,a.student_id', (start, timestamp, *parameters))}
    existing = {(r['class_id'], r['student_id']): r for r in con.execute(
        "SELECT * FROM interventions WHERE status <> 'resolved'" + ''.join(case_filters), parameters)}
    threshold = settings.absence_threshold
    for key, row in existing.items():
        count = counts.pop(key, 0)
        status = 'resolved' if count < threshold else row['status']
        if (count, threshold, status) == (row['absence_count'], row['threshold'], row['status']):
            continue
        con.execute('UPDATE interventions SET absence_count=?,threshold=?,status=?,updated_at=? WHERE id=?',
                    (count, threshold, status, timestamp, row['id']))
        if status == 'resolved':
            audit(con, None, 'intervention_resolved', row['id'], {'absence_count': count}, correlation)
    for (class_key, learner_key), count in counts.items():
        if count < threshold:
            continue
        case_id = con.execute(
            "INSERT INTO interventions(class_id,student_id,absence_count,threshold,status,created_at,updated_at) VALUES (?,?,?,?,'open',?,?)",
            (class_key, learner_key, count, threshold, timestamp, timestamp)).lastrowid
        notice(con, case_id, 'intervention_notice', timestamp)
        audit(con, None, 'intervention_opened', case_id, {'absence_count': count, 'threshold': threshold}, correlation)


def escalate_open_cases(con, settings, timestamp):
    due = con.execute("SELECT id FROM interventions WHERE status='open' AND escalated_at IS NULL AND created_at<=?",
                      (timestamp - settings.intervention_escalation_seconds,)).fetchall()
    for case in due:
        case_id = case[0]
        notice(con, case_id, 'intervention_escalation', timestamp, administrators=True)
        con.execute('UPDATE interventions SET escalated_at=?,updated_at=? WHERE id=?', (timestamp, timestamp, case_id))
        audit(con, None, 'intervention_escalated', case_id, {}, f'intervention:{case_id}')


def advance_case(con, case_id, user, timestamp, correlation, note=None):
    if user['role'] not in ('admin', 'supervisor'):
        raise HTTPException(403, 'Administrator or supervisor access required for intervention follow-up')
    row = con.execute('SELECT * FROM interventions WHERE id=?', (case_id,)).fetchone()
    if not row:
        raise HTTPException(404, 'Intervention not found')
    visible_class(con, user, row['class_id'])
    if row['status'] == 'resolved':
        raise HTTPException(409, 'This intervention has already been resolved')
    if note is None:
        if row['status'] in ('acknowledged', 'followed_up'):
            return {'message': 'Intervention already acknowledged'}
        con.execute("UPDATE interventions SET status='acknowledged',acknowledged_at=?,updated_at=? WHERE id=?",
                    (timestamp, timestamp, case_id))
        audit(con, user['id'], 'intervention_acknowledged', case_id, {}, correlation)
        return {'message': 'Intervention acknowledged'}
    if row['status'] == 'followed_up' and row['follow_up_note'] == note:
        return {'message': 'Follow-up already recorded'}
    if row['status'] != 'acknowledged':
        raise HTTPException(409, 'Follow-up requires an acknowledged intervention with no recorded follow-up')
    con.execute("UPDATE interventions SET status='followed_up',follow_up_at=?,follow_up_note=?,updated_at=? WHERE id=?",
                (timestamp, note, timestamp, case_id))
    audit(con, user['id'], 'intervention_followed_up', case_id, {}, correlation)
    return {'message': 'Follow-up recorded'}
