"""Response schemas for routes that return database projections and safe errors."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, TypeAdapter

from .schemas import Envelope


Role = Literal['admin', 'teacher', 'supervisor']
Status = Literal['present', 'late', 'absent', 'excused']


class Projection(BaseModel):
    model_config = ConfigDict(extra='forbid')


class Live(Projection):
    status: Literal['alive']
    version: str


class Ready(Projection):
    database: Literal['ready']
    worker: Literal['ready', 'stale_or_not_started']
    ready: bool


class Identifier(Projection):
    id: int


class Identity(Identifier):
    username: str
    display_name: str
    role: Role


class SignedIn(Identity):
    csrf: str


class User(Identity):
    active: Literal[0, 1]


class Student(Identifier):
    student_code: str
    display_name: str
    active: Literal[0, 1]
    created_at: float


class SchoolClass(Identifier):
    code: str
    title: str
    teacher_id: int
    created_at: float
    teacher_name: str
    roster_count: int


class Session(Identifier):
    class_id: int
    class_code: str
    title: str
    starts_at: str
    ends_at: str
    finalized_at: str | None
    version: int
    created_at: str
    counts: dict[Status, int]
    roster_count: int
    pending_count: int


class SessionSummary(Session):
    class_title: str
    teacher_name: str


class AttendanceRow(Projection):
    student_id: int
    student_code: str
    display_name: str
    status: Status | None


class SessionDetail(Session):
    students: list[AttendanceRow]


class Message(Projection):
    message: str


class Saved(Message):
    version: int


class Finalized(Saved):
    finalized_at: str


class AttendanceTotals(Projection):
    present: int
    late: int
    absent: int
    excused: int


class Report(Projection):
    sessions: list[SessionSummary]
    totals: AttendanceTotals
    scope: str
    limit: int
    offset: int


class Dashboard(Projection):
    sessions: int
    finalized: int
    pending_students: int
    totals: AttendanceTotals
    recent_sessions: list[SessionSummary]
    scope: str


class Alert(Identifier):
    event_id: str
    session_id: int | None
    kind: str
    message: str
    status: Literal['pending', 'retry', 'delivered', 'action_required']
    attempts: int
    created_at: float
    updated_at: float
    last_error: str | None
    escalated_at: float | None
    recipient: str


class Intervention(Identifier):
    student_id: int
    student_code: str
    student_name: str
    class_id: int
    class_code: str
    absence_count: int
    threshold: int
    status: Literal['open', 'acknowledged', 'followed_up', 'resolved']
    created_at: float
    updated_at: float
    acknowledged_at: float | None
    follow_up_at: float | None
    follow_up_note: str | None
    escalated_at: float | None


class AuditEntry(Identifier):
    actor_id: int | None
    action: str
    target: str
    detail: str
    correlation_id: str
    created_at: float
    actor: str | None


class Metrics(Projection):
    notifications: dict[str, int]
    attempts: int
    delivery: str


class VerifiedReport(Projection):
    verified: Literal[True]
    message_id: str
    session_count: int


class ApiError(Projection):
    detail: str
    correlation_id: str | None = None


class FieldError(Projection):
    field: str
    message: str
    type: str


class InvalidFields(Projection):
    detail: str
    errors: list[FieldError]


OPERATIONS = {
    ('get', '/api/health/live'): (Live, ()),
    ('get', '/api/health/ready'): (Ready, (503,)),
    ('post', '/api/auth/login'): (SignedIn, (401, 409, 422, 429)),
    ('get', '/api/auth/me'): (SignedIn, ()),
    ('post', '/api/auth/logout'): (Message, ()),
    ('get', '/api/users'): (list[User], (403, 422)),
    ('post', '/api/users'): (Identifier, (409, 422)),
    ('put', '/api/users/{user_id}'): (Message, (404, 409, 422)),
    ('post', '/api/users/{user_id}/password'): (Message, (404, 422)),
    ('get', '/api/students'): (list[Student], (422,)),
    ('post', '/api/students'): (Identifier, (409, 422)),
    ('put', '/api/students/{student_id}'): (Message, (404, 409, 422)),
    ('get', '/api/classes'): (list[SchoolClass], (422,)),
    ('post', '/api/classes'): (Identifier, (409, 422)),
    ('put', '/api/classes/{class_id}'): (Message, (404, 409, 422)),
    ('get', '/api/classes/{class_id}/roster'): (list[Student], (403, 404, 422)),
    ('put', '/api/classes/{class_id}/roster'): (Message, (404, 422)),
    ('get', '/api/sessions'): (list[SessionSummary], (403, 404, 422)),
    ('post', '/api/sessions'): (Identifier, (404, 409, 422)),
    ('get', '/api/sessions/{session_id}'): (SessionDetail, (403, 404, 422)),
    ('put', '/api/sessions/{session_id}/attendance'): (Saved, (404, 409, 422)),
    ('post', '/api/sessions/{session_id}/finalize'): (Finalized, (404, 409, 422)),
    ('post', '/api/sessions/{session_id}/corrections'): (Saved, (404, 409, 422)),
    ('get', '/api/reports'): (Report, (403, 404, 422)),
    ('get', '/api/dashboard'): (Dashboard, ()),
    ('get', '/api/alerts'): (list[Alert], (422,)),
    ('post', '/api/alerts/{alert_id}/retry'): (Message, (404, 409, 422)),
    ('get', '/api/interventions'): (list[Intervention], (422,)),
    ('post', '/api/interventions/{intervention_id}/acknowledge'): (Message, (404, 409, 422)),
    ('post', '/api/interventions/{intervention_id}/follow-up'): (Message, (404, 409, 422)),
    ('get', '/api/audit'): (list[AuditEntry], (422,)),
    ('get', '/api/metrics'): (Metrics, (403,)),
    ('post', '/api/reports/exchange/send'): (Envelope, ()),
    ('post', '/api/reports/exchange/receive'): (VerifiedReport, (409, 422)),
}

ERROR_TEXT = {
    401: 'Sign-in required or invalid credentials',
    403: 'Operation denied',
    404: 'Resource not found',
    409: 'State or uniqueness conflict',
    413: 'Request body too large',
    422: 'Invalid field or business rule',
    429: 'Too many sign-in attempts',
    500: 'Unexpected service error',
    503: 'Service temporarily unavailable',
}


def enrich_openapi(schema):
    """Document the JSON actually returned, including the custom 422 handler."""
    components = schema.setdefault('components', {}).setdefault('schemas', {})

    def model_schema(model):
        item = TypeAdapter(model).json_schema(ref_template='#/components/schemas/{model}', mode='serialization')
        components.update(item.pop('$defs', {}))
        if isinstance(model, type) and issubclass(model, BaseModel):
            name = model.__name__
            components[name] = item
            return {'$ref': f'#/components/schemas/{name}'}
        return item

    generic_error = model_schema(ApiError)
    validation_error = model_schema(InvalidFields)
    for (method, path), (model, documented_errors) in OPERATIONS.items():
        operation = schema['paths'].get(path, {}).get(method)
        if operation is None:
            continue
        responses = operation['responses']
        errors = set(documented_errors) | {500, 503}
        if operation.get('security'):
            errors.add(401)
        if method != 'get':
            errors.update((403, 413))
        if '422' in responses:
            errors.add(422)
        for code, response in responses.items():
            if code.startswith('2'):
                response['content'] = {'application/json': {'schema': model_schema(model)}}
        for code in sorted(errors):
            response_schema = generic_error
            if code == 422:
                response_schema = {'anyOf': [validation_error, generic_error]}
            elif code == 503 and model is Ready:
                response_schema = {'anyOf': [model_schema(Ready), generic_error]}
            responses[str(code)] = {'description': ERROR_TEXT[code], 'content': {'application/json': {'schema': response_schema}}}

    components.pop('HTTPValidationError', None)
    components.pop('ValidationError', None)
    return schema
