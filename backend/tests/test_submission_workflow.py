import uuid
from dataclasses import replace
from datetime import datetime, timedelta, timezone

from backend.app.domain import enqueue, now
from backend.app.worker import ControlledAdapter, LocalInboxAdapter, run_once


def create_session(admin, number):
    start = datetime.now(timezone.utc) - timedelta(days=number + 1)
    response = admin.post('/api/sessions', json={
        'class_id': 1, 'title': f'Attendance check {number}',
        'starts_at': start.isoformat(), 'ends_at': (start + timedelta(hours=1)).isoformat(),
    })
    assert response.status_code == 201
    return response.json()['id']


def record(teacher, session_id, status, finalize=True):
    result = teacher.put(f'/api/sessions/{session_id}/attendance', json={
        'version': 0, 'items': [{'student_id': 1, 'status': status}, {'student_id': 2, 'status': 'excused'}],
    }, headers={'Idempotency-Key': uuid.uuid4().hex})
    assert result.status_code == 200
    if finalize:
        result = teacher.post(f'/api/sessions/{session_id}/finalize', json={'version': 1},
                              headers={'Idempotency-Key': uuid.uuid4().hex})
        assert result.status_code == 200


def test_threshold_follow_up_and_correction(system, admin, teacher):
    supervisor = system['clients']['supervisor']
    record(teacher, create_session(admin, 40), 'absent')
    record(teacher, create_session(admin, 0), 'absent')
    record(teacher, create_session(admin, 1), 'absent')
    record(teacher, create_session(admin, 2), 'late')
    final_session = create_session(admin, 3)
    record(teacher, final_session, 'absent', finalize=False)
    assert supervisor.get('/api/interventions').json() == []
    finalize_response = teacher.post(f'/api/sessions/{final_session}/finalize', json={'version': 1},
                                    headers={'Idempotency-Key': 'finalize-threshold'})
    assert finalize_response.status_code == 200
    [case] = supervisor.get('/api/interventions').json()
    assert (case['absence_count'], case['threshold'], case['status']) == (3, 3, 'open')
    path = f'/api/interventions/{case["id"]}'
    assert system['clients']['other'].get('/api/interventions').json() == []
    assert teacher.post(path + '/acknowledge').status_code == 403
    assert supervisor.post(path + '/follow-up', json={'note': 'Agreed on a check-in.'}).status_code == 409
    assert supervisor.post(path + '/acknowledge').status_code == 200
    assert supervisor.post(path + '/acknowledge').status_code == 200
    assert supervisor.post(path + '/follow-up', json={'note': 'short'}).status_code == 422
    follow_up = {'note': 'Agreed on a check-in.'}
    assert supervisor.post(path + '/follow-up', json=follow_up).status_code == 200
    assert supervisor.post(path + '/follow-up', json=follow_up).status_code == 200
    assert supervisor.get('/api/interventions').json()[0]['follow_up_note'] == follow_up['note']
    assert teacher.get('/api/interventions').json()[0]['follow_up_note'] is None
    run_once(system['db'], system['settings'])
    run_once(system['db'], system['settings'])
    with system['db'].connect() as con:
        assert con.execute("SELECT COUNT(*) FROM notifications WHERE kind='intervention_notice' AND recipient_id=3").fetchone()[0] == 1
        for action in ('intervention_acknowledged', 'intervention_followed_up'):
            assert con.execute('SELECT COUNT(*) FROM audit WHERE action=? AND actor_id=3', (action,)).fetchone()[0] == 1
    correction = teacher.post(f'/api/sessions/{final_session}/corrections',
                              json={'version': 2, 'student_id': 1, 'status': 'excused', 'reason': 'Approved correction to the record'},
                              headers={'Idempotency-Key': 'correct-threshold'})
    assert correction.status_code == 200
    assert supervisor.get('/api/interventions').json()[0]['status'] == 'resolved'
    record(teacher, create_session(admin, 4), 'absent')
    assert [item['status'] for item in supervisor.get('/api/interventions').json()] == ['open', 'resolved']


def test_unacknowledged_case_escalates_once(system, admin, teacher):
    for number in range(3):
        record(teacher, create_session(admin, number), 'absent')
    settings = replace(system['settings'], intervention_escalation_seconds=30)
    clock = now() + 31
    run_once(system['db'], settings, timestamp=clock)
    run_once(system['db'], settings, timestamp=clock + 5)
    [case] = admin.get('/api/interventions').json()
    assert case['status'] == 'open' and case['escalated_at'] is not None
    with system['db'].connect() as con:
        deliveries = con.execute("SELECT recipient_id,status FROM notifications WHERE kind='intervention_escalation'").fetchall()
        assert [tuple(row) for row in deliveries] == [(1, 'delivered')]


def test_intervention_delivery_retries_and_routes_permanent_failure(system, admin, teacher):
    class InterventionAdapter(LocalInboxAdapter):
        def __init__(self, mode):
            self.fault = ControlledAdapter(mode)

        def deliver(self, db, event):
            if event['kind'] == 'intervention_notice':
                return self.fault.deliver(db, event)
            return super().deliver(db, event)

    for number in range(3):
        record(teacher, create_session(admin, number), 'absent')
    clock = now()
    transient = InterventionAdapter('transient')
    run_once(system['db'], system['settings'], adapter=transient, timestamp=clock)
    run_once(system['db'], system['settings'], adapter=transient, timestamp=clock + 10)
    with system['db'].connect(write=True) as con:
        row = con.execute("SELECT status,attempts FROM notifications WHERE kind='intervention_notice'").fetchone()
        assert tuple(row) == ('delivered', 2)
        enqueue(con, 'intervention-fixture:permanent', None, 3, 'intervention_notice', 'Controlled intervention notice', clock)
    run_once(system['db'], system['settings'], adapter=InterventionAdapter('permanent'), timestamp=clock + 11)
    with system['db'].connect() as con:
        row = con.execute("SELECT status,attempts FROM notifications WHERE event_id='intervention-fixture:permanent'").fetchone()
        assert tuple(row) == ('action_required', 1)
        assert con.execute("SELECT recipient_id FROM notifications WHERE event_id='escalation:intervention-fixture:permanent:1'").fetchone()[0] == 1


def test_inactive_roster_keeps_existing_snapshot_and_excludes_new_session(admin):
    assert admin.put('/api/students/1', json={'student_code': 'TEST-1', 'display_name': 'Learner 1', 'active': False}).status_code == 200
    assert [row['student_id'] for row in admin.get('/api/sessions/1').json()['students']] == [1, 2]
    session_id = create_session(admin, 0)
    assert [row['student_id'] for row in admin.get(f'/api/sessions/{session_id}').json()['students']] == [2]
    assert admin.put('/api/classes/1/roster', json={'student_ids': [2]}).status_code == 200


def test_reassignment_moves_undelivered_reminder(system, admin):
    timestamp = now()
    with system['db'].connect(write=True) as con:
        enqueue(con, 'reminder:1', 1, 2, 'reminder', 'Attendance reminder', timestamp)
    assert admin.put('/api/classes/1', json={'code': 'TEST-A', 'title': 'Test class A', 'teacher_id': 4}).status_code == 200
    run_once(system['db'], system['settings'], timestamp=timestamp + 1)
    with system['db'].connect() as con:
        assert con.execute("SELECT recipient_id FROM inbox WHERE event_id='reminder:1'").fetchone()[0] == 4


def test_date_and_integer_bounds_have_controlled_responses(admin):
    assert admin.get('/api/reports?to_date=9999-12-31').status_code == 200
    assert admin.get('/api/students?offset=9223372036854775808').status_code == 422
    assert admin.get('/api/sessions/9223372036854775808').status_code == 422


def test_repeat_recovery_reports_existing_delivery(system, admin):
    timestamp = now()
    with system['db'].connect(write=True) as con:
        enqueue(con, 'recovery-fixture', 1, 2, 'reminder', 'Controlled reminder', timestamp)
        alert = con.execute("SELECT id FROM notifications WHERE event_id='recovery-fixture'").fetchone()[0]
        con.execute("UPDATE notifications SET status='action_required' WHERE id=?", (alert,))
    path = f'/api/alerts/{alert}/retry'
    assert admin.post(path).json()['message'].startswith('Recovery queued')
    assert admin.post(path).json()['message'].startswith('Existing recovery status: pending')
    with system['db'].connect() as con:
        assert con.execute("SELECT COUNT(*) FROM notifications WHERE kind='recovery'").fetchone()[0] == 1
