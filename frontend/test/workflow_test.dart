import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:attendance_monitoring_system/api.dart';
import 'package:attendance_monitoring_system/main.dart';
import 'package:attendance_monitoring_system/attendance.dart';

class FakeApi extends Api {
  bool signedIn = true,
      failDashboard = false,
      failSave = false,
      denyAlerts = false;
  Completer<dynamic>? waiting;
  Future<dynamic>? Function(
    String method,
    String path,
    Object? body,
    String? key,
  )?
  scenario;
  final List<Map<String, dynamic>> writes = [];
  final user = {
    'id': 2,
    'display_name': 'Teacher',
    'username': 'teacher',
    'role': 'teacher',
    'csrf': 'test-only-placeholder',
  };
  @override
  Future<dynamic> request(
    String method,
    String path, {
    Object? body,
    String? key,
  }) async {
    final controlled = scenario?.call(method, path, body, key);
    if (controlled != null) return controlled;
    if (waiting != null && path == '/auth/me') return waiting!.future;
    if (path == '/auth/me') {
      if (!signedIn) throw ApiError(401, 'Sign in to continue');
      return user;
    }
    if (path == '/auth/login') {
      signedIn = true;
      return user;
    }
    if (path == '/dashboard') {
      if (failDashboard) {
        throw ApiError(
          0,
          'Cannot reach the service. Check your connection and retry.',
        );
      }
      return {
        'sessions': 0,
        'finalized': 0,
        'pending_students': 0,
        'totals': {'present': 0, 'late': 0, 'absent': 0, 'excused': 0},
        'recent_sessions': [],
      };
    }
    if (path.startsWith('/alerts') && denyAlerts) {
      throw ApiError(403, 'Your role has read-only access');
    }
    if (method == 'PUT') {
      writes.add({'body': body, 'key': key});
      if (failSave) {
        throw ApiError(0, 'Connection lost; entries are preserved.');
      }
      return {'version': 1};
    }
    return <dynamic>[];
  }
}

Map<String, dynamic> session() => {
  'id': 1,
  'version': 0,
  'title': 'Test session',
  'class_code': 'BSIT-3A',
  'starts_at': '2026-11-08T01:00:00Z',
  'finalized_at': null,
  'students': [
    {
      'student_id': 1,
      'student_code': 'TEST-01',
      'display_name': 'Learner One',
      'status': null,
    },
    {
      'student_id': 2,
      'student_code': 'TEST-02',
      'display_name': 'Learner Two',
      'status': null,
    },
  ],
};

Future<void> width(WidgetTester tester, double value) async {
  tester.view.physicalSize = Size(value, 1000);
  tester.view.devicePixelRatio = 1;
  addTearDown(() {
    tester.view.resetPhysicalSize();
    tester.view.resetDevicePixelRatio();
  });
}

void main() {
  testWidgets('session restoration displays loading state', (tester) async {
    final api = FakeApi()..waiting = Completer();
    await tester.pumpWidget(AttendanceApp(api: api));
    expect(find.byType(CircularProgressIndicator), findsOneWidget);
    api.waiting!.complete(api.user);
    await tester.pumpAndSettle();
  });
  testWidgets('unauthenticated login validates required inputs', (
    tester,
  ) async {
    await width(tester, 390);
    await tester.pumpWidget(AttendanceApp(api: FakeApi()..signedIn = false));
    await tester.pumpAndSettle();
    expect(find.text('Welcome back'), findsOneWidget);
    await tester.tap(find.widgetWithText(FilledButton, 'Sign in'));
    await tester.pumpAndSettle();
    expect(find.textContaining('Enter your username'), findsOneWidget);
    expect(find.text('Enter your password'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
  testWidgets('login opens real client success and empty states', (
    tester,
  ) async {
    await width(tester, 1400);
    await tester.pumpWidget(AttendanceApp(api: FakeApi()..signedIn = false));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextFormField).at(0), 'teacher');
    await tester.enterText(find.byType(TextFormField).at(1), 'test-input-only');
    await tester.tap(find.widgetWithText(FilledButton, 'Sign in'));
    await tester.pumpAndSettle();
    expect(find.text('Your attendance overview'), findsOneWidget);
    expect(find.text('No attendance sessions yet.'), findsOneWidget);
  });
  testWidgets('network failure can recover using Retry', (tester) async {
    final api = FakeApi()..failDashboard = true;
    await width(tester, 1400);
    await tester.pumpWidget(AttendanceApp(api: api));
    await tester.pumpAndSettle();
    expect(find.textContaining('Cannot reach the service'), findsOneWidget);
    api.failDashboard = false;
    await tester.tap(find.widgetWithText(OutlinedButton, 'Retry'));
    await tester.pumpAndSettle();
    expect(find.text('Attendance at a glance'), findsOneWidget);
  });
  testWidgets('forbidden state is understandable', (tester) async {
    await width(tester, 1400);
    await tester.pumpWidget(AttendanceApp(api: FakeApi()..denyAlerts = true));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(ListTile, 'Alerts'));
    await tester.pumpAndSettle();
    expect(find.text('Your role has read-only access'), findsOneWidget);
  });
  testWidgets('failed save preserves selections and retry idempotency key', (
    tester,
  ) async {
    final api = FakeApi()..failSave = true;
    await width(tester, 800);
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: SingleChildScrollView(
            child: AttendanceEditor(
              api: api,
              session: session(),
              readOnly: false,
              onChanged: () {},
            ),
          ),
        ),
      ),
    );
    await tester.tap(find.text('Mark all present'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Save attendance'));
    await tester.pumpAndSettle();
    expect(
      find.text('Connection lost; entries are preserved.'),
      findsOneWidget,
    );
    expect(find.text('Unsaved changes'), findsOneWidget);
    api.failSave = false;
    await tester.tap(find.text('Save attendance'));
    await tester.pumpAndSettle();
    expect(find.text('Saved to the attendance record.'), findsOneWidget);
    expect(find.text('Unsaved changes'), findsNothing);
    expect(api.writes.length, 2);
    expect(api.writes[0]['key'], api.writes[1]['key']);
    expect(api.writes[0]['body'], api.writes[1]['body']);
  });
  testWidgets('finalization requires explicit marking and saved changes', (
    tester,
  ) async {
    await width(tester, 800);
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: SingleChildScrollView(
            child: AttendanceEditor(
              api: FakeApi(),
              session: session(),
              readOnly: false,
              onChanged: () {},
            ),
          ),
        ),
      ),
    );
    await tester.tap(find.text('Finalize session'));
    await tester.pumpAndSettle();
    expect(
      find.text('Explicitly mark every learner before finalizing.'),
      findsOneWidget,
    );
    await tester.tap(find.text('Mark all present'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Finalize session'));
    await tester.pumpAndSettle();
    expect(find.text('Save your changes before finalizing.'), findsOneWidget);
  });
  testWidgets('supervisor attendance has read-only controls', (tester) async {
    await width(tester, 390);
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: SingleChildScrollView(
            child: AttendanceEditor(
              api: FakeApi(),
              session: session(),
              readOnly: true,
              onChanged: () {},
            ),
          ),
        ),
      ),
    );
    expect(find.text('Mark all present'), findsNothing);
    expect(find.text('Save attendance'), findsNothing);
    expect(tester.takeException(), isNull);
  });
  testWidgets('a late overview response cannot replace student records', (
    tester,
  ) async {
    final overview = Completer<dynamic>();
    final api = FakeApi()
      ..scenario = (method, path, body, key) {
        if (path == '/dashboard') return overview.future;
        if (path.startsWith('/students')) {
          return Future.value([
            {
              'id': 1,
              'student_code': 'STU-001',
              'display_name': 'Learner One',
              'active': 1,
            },
          ]);
        }
        return null;
      };
    await width(tester, 1400);
    await tester.pumpWidget(AttendanceApp(api: api));
    await tester.pump();
    await tester.tap(find.widgetWithText(ListTile, 'Students'));
    await tester.pumpAndSettle();
    expect(find.text('Learner One'), findsOneWidget);
    overview.complete({'sessions': 1, 'recent_sessions': []});
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
    expect(find.text('Learner One'), findsOneWidget);
  });
  testWidgets('layout rebuild preserves a workspace attendance draft', (
    tester,
  ) async {
    final record = session();
    final api = FakeApi()
      ..scenario = (method, path, body, key) {
        if (path.startsWith('/sessions?')) {
          return Future.value([
            {...record, 'roster_count': 2, 'pending_count': 2},
          ]);
        }
        if (path == '/sessions/1') return Future.value(record);
        return null;
      };
    await width(tester, 1400);
    await tester.pumpWidget(AttendanceApp(api: api));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(ListTile, 'Sessions'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Test session'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Mark all present'));
    await tester.pumpAndSettle();
    expect(find.text('Unsaved changes'), findsOneWidget);
    tester.view.physicalSize = const Size(1300, 1000);
    await tester.pumpAndSettle();
    expect(find.text('Unsaved changes'), findsOneWidget);
    expect(find.text('2 / 2 marked'), findsOneWidget);
  });
  for (final correction in [false, true]) {
    testWidgets(
      '${correction ? 'correction' : 'finalization'} retry preserves the operation key',
      (tester) async {
        final record = session();
        for (final learner in record['students']) {
          learner['status'] = 'present';
        }
        if (correction) record['finalized_at'] = record['starts_at'];
        final api = FakeApi();
        api.scenario = (method, path, body, key) async {
          api.writes.add({'body': body, 'key': key});
          if (api.writes.length == 1) {
            throw ApiError(0, 'The response was interrupted.');
          }
          return {'version': 1};
        };
        var changes = 0;
        await width(tester, 800);
        await tester.pumpWidget(
          MaterialApp(
            home: Scaffold(
              body: SingleChildScrollView(
                child: AttendanceEditor(
                  api: api,
                  session: record,
                  readOnly: false,
                  onChanged: () {
                    changes++;
                  },
                ),
              ),
            ),
          ),
        );
        if (correction) {
          await tester.tap(
            find.byTooltip('Correct attendance for Learner One'),
          );
          await tester.pumpAndSettle();
          await tester.enterText(
            find.byType(TextFormField),
            'Verified attendance correction',
          );
        }
        for (var attempt = 0; attempt < 2; attempt++) {
          if (!correction) {
            await tester.tap(find.text('Finalize session'));
            await tester.pumpAndSettle();
          }
          await tester.tap(find.text(correction ? 'Save' : 'Confirm'));
          await tester.pumpAndSettle();
          if (attempt == 0) {
            expect(find.text('The response was interrupted.'), findsOneWidget);
          }
        }
        expect(api.writes.length, 2);
        expect(api.writes.first['key'], isNotNull);
        expect(api.writes.first, api.writes.last);
        expect(changes, 1);
      },
    );
  }
  testWidgets('admin can remove an inactive student from a roster', (
    tester,
  ) async {
    final api = FakeApi();
    api.user['role'] = 'admin';
    const inactive = {
      'id': 2,
      'student_code': 'STU-002',
      'display_name': 'Learner Two',
      'active': 0,
    };
    const active = {
      'id': 1,
      'student_code': 'STU-001',
      'display_name': 'Learner One',
      'active': 1,
    };
    api.scenario = (method, path, body, key) {
      if (path.startsWith('/classes?')) {
        return Future.value([
          {
            'id': 1,
            'code': 'BSIT-3A',
            'title': 'Class A',
            'teacher_name': 'Teacher',
            'roster_count': 2,
          },
        ]);
      }
      if (path == '/students') return Future.value([active]);
      if (path == '/classes/1/roster' && method == 'GET') {
        return Future.value([active, inactive]);
      }
      if (path == '/classes/1/roster' && method == 'PUT') {
        api.writes.add({'body': body});
        return Future.value({'message': 'Roster updated'});
      }
      return null;
    };
    await width(tester, 1400);
    await tester.pumpWidget(AttendanceApp(api: api));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(ListTile, 'Classes'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Manage roster'));
    await tester.pumpAndSettle();
    final save = find.widgetWithText(FilledButton, 'Save roster');
    expect(tester.widget<FilledButton>(save).onPressed, isNull);
    await tester.tap(find.widgetWithText(CheckboxListTile, 'Learner Two'));
    await tester.pumpAndSettle();
    await tester.tap(save);
    await tester.pumpAndSettle();
    expect(api.writes.single['body'], {
      'student_ids': [1],
    });
  });
  for (final supervisor in [true, false]) {
    testWidgets(
      '${supervisor ? 'supervisor records' : 'teacher can only review'} an intervention',
      (tester) async {
        final api = FakeApi();
        if (supervisor) api.user['role'] = 'supervisor';
        final intervention = <String, dynamic>{
          'id': 1,
          'student_code': 'STU-001',
          'student_name': 'Learner One',
          'class_code': 'BSIT-3A',
          'absence_count': 3,
          'threshold': 3,
          'status': 'open',
          'created_at': 0,
        };
        api.scenario = (method, path, body, key) {
          if (method == 'GET' && path.startsWith('/interventions?')) {
            return Future.value([intervention]);
          }
          if (path == '/interventions/1/acknowledge') {
            intervention['status'] = 'acknowledged';
            intervention['acknowledged_at'] = 100;
            return Future.value({'message': 'Acknowledged'});
          }
          if (path == '/interventions/1/follow-up') {
            api.writes.add({'body': body});
            intervention['status'] = 'followed_up';
            intervention['follow_up_at'] = 200;
            intervention['follow_up_note'] = (body as Map)['note'];
            return Future.value({'message': 'Follow-up recorded'});
          }
          return null;
        };
        await width(tester, 1400);
        await tester.pumpWidget(AttendanceApp(api: api));
        await tester.pumpAndSettle();
        await tester.tap(find.widgetWithText(ListTile, 'Interventions'));
        await tester.pumpAndSettle();
        expect(find.text('Learner One'), findsOneWidget);
        expect(find.text('3 finalized absences · Threshold 3'), findsOneWidget);
        if (!supervisor) {
          expect(find.text('Acknowledge'), findsNothing);
          expect(find.text('Record follow-up'), findsNothing);
          return;
        }
        await tester.tap(find.text('Acknowledge'));
        await tester.pumpAndSettle();
        await tester.tap(find.text('Record follow-up'));
        await tester.pumpAndSettle();
        await tester.enterText(
          find.byType(TextFormField),
          'Reviewed the attendance record.',
        );
        await tester.tap(find.text('Save'));
        await tester.pumpAndSettle();
        expect(api.writes.single['body'], {
          'note': 'Reviewed the attendance record.',
        });
        expect(find.text('Followed up'), findsOneWidget);
        expect(
          find.text('Follow-up note: Reviewed the attendance record.'),
          findsOneWidget,
        );
      },
    );
  }
  for (final size in [390.0, 768.0, 1440.0]) {
    testWidgets('overview responsive at width $size', (tester) async {
      await width(tester, size);
      await tester.pumpWidget(AttendanceApp(api: FakeApi()));
      await tester.pumpAndSettle();
      expect(find.text('Your attendance overview'), findsOneWidget);
      expect(tester.takeException(), isNull);
    });
  }
}
