"""Compare documented projections and safe errors with the local test API."""

from pydantic import TypeAdapter

from backend.app.response_contract import ApiError, InvalidFields, OPERATIONS


def test_every_api_json_success_has_a_documented_projection(admin):
    schema = admin.get('/api/openapi.json').json()
    for path, operations in schema['paths'].items():
        for method, operation in operations.items():
            assert (method, path) in OPERATIONS
            for code, response in operation['responses'].items():
                if code.startswith('2'):
                    assert response['content']['application/json']['schema']


def test_current_serialized_responses_match_documented_models(admin, system):
    schema = admin.get('/api/openapi.json').json()
    for route in ('/api/auth/me', '/api/users', '/api/students', '/api/classes', '/api/sessions', '/api/reports', '/api/dashboard', '/api/alerts', '/api/interventions', '/api/audit', '/api/metrics'):
        response = admin.get(route)
        assert response.status_code == 200, route
        model = OPERATIONS['get', route][0]
        TypeAdapter(model).validate_json(response.content)
    for route, pattern in (('/api/classes/1/roster', '/api/classes/{class_id}/roster'), ('/api/sessions/1', '/api/sessions/{session_id}')):
        response = admin.get(route)
        assert response.status_code == 200, route
        TypeAdapter(OPERATIONS['get', pattern][0]).validate_json(response.content)

    with system['db'].connect(write=True) as con:
        con.execute("INSERT INTO interventions(class_id,student_id,absence_count,threshold,status,created_at,updated_at) VALUES (1,1,3,3,'open',1.0,1.0)")
    response = admin.get('/api/interventions')
    assert len(response.json()) == 1
    TypeAdapter(OPERATIONS['get', '/api/interventions'][0]).validate_json(response.content)
    contract = schema['paths']['/api/interventions/{intervention_id}/acknowledge']['post']['responses']['200']
    assert contract['content']['application/json']['schema'] == {'$ref': '#/components/schemas/Message'}
    acknowledgement = admin.post('/api/interventions/1/acknowledge')
    assert acknowledgement.status_code == 200
    TypeAdapter(OPERATIONS['post', '/api/interventions/{intervention_id}/acknowledge'][0]).validate_json(acknowledgement.content)


def test_validation_response_contract_matches_form_and_business_errors(admin, teacher):
    schema = admin.get('/api/openapi.json').json()
    contract = schema['paths']['/api/sessions/{session_id}/finalize']['post']['responses']['422']['content']['application/json']['schema']
    assert set(item['$ref'] for item in contract['anyOf']) == {'#/components/schemas/InvalidFields', '#/components/schemas/ApiError'}
    invalid = teacher.post('/api/sessions/1/finalize', headers={'Idempotency-Key': 'contract-form'}, json={'version': -1})
    assert invalid.status_code == 422
    assert InvalidFields.model_validate_json(invalid.content).errors[0].field == 'body.version'
    pending = teacher.post('/api/sessions/1/finalize', headers={'Idempotency-Key': 'contract-pending'}, json={'version': 0})
    assert pending.status_code == 422
    assert ApiError.model_validate_json(pending.content).detail == 'Explicitly mark every student before finalizing'
