import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:material_ui/material_ui.dart';
import 'package:switch_app/main.dart';
import 'package:switch_app/services/api.dart';
import 'package:switch_app/services/stores.dart';

class MemorySession implements SessionStore {
  String? value;

  @override
  Future<String?> read() async => value;

  @override
  Future<void> write(String? session) async => value = session;
}

/// 서버 대신 답하는 가짜 백엔드
class FakeBackend {
  final requests = <http.Request>[];
  final learned = <String>{};
  String? typed;
  bool revealed = false;
  int solved = 0;

  Iterable<String> get calls => requests.map((r) => '${r.method} ${r.url.path}');

  Map<String, Object?> study(String track) => {
    'card': {
      'id': '$track-$solved',
      'prompt': '문제 $solved',
      'image': null,
      'favorite': false,
      'hint': null,
      'hintLevel': 0,
      'learnedVerbs': track == 'exam' ? ['verb 1'] : <String>[],
      'answer': revealed
          ? {
              'answers': ['I forgot my wallet.'],
              'typed': typed,
              'target': null,
            }
          : null,
    },
    'filters': {
      'mode': 'new',
      'scope': 'learned',
      'topic': null,
      'difficulty': null,
      'pattern': null,
      'favoritesOnly': false,
      'goal': 1000,
      'reviewRatio': 30,
    },
    'today': solved,
    'freshCount': 3,
    'dueCount': 0,
    'total': 30,
    'seenCount': 0,
    'topics': <String>[],
    'patterns': <String>[],
    'lastTyped': false,
  };

  List<Object?> get senses => [
    for (var i = 1; i <= 8; i++)
      {
        'id': 's$i',
        'verb': 'verb $i',
        'meaning': '뜻 $i',
        'usage': '쓰임',
        'separable': true,
        'examples': [
          {'en': 'Example $i.', 'ko': '예문 $i.'},
        ],
        'learned': learned.contains('s$i'),
        'favorite': false,
      },
  ];

  Future<http.Response> handle(http.Request request) async {
    requests.add(request);
    final path = request.url.pathSegments.skip(1).toList();
    final body = request.body.isEmpty ? null : jsonDecode(request.body) as Map;
    Object? reply;
    switch (path) {
      case ['study', final track]:
        reply = study(track);
      case ['study', final track, 'reveal']:
        typed = body!['typed'] as String;
        revealed = true;
        reply = study(track);
      case ['study', final track, 'rate']:
        revealed = false;
        solved++;
        reply = study(track);
      case ['senses']:
        reply = senses;
      case ['senses', final id, 'learned']:
        learned.add(id);
      case ['account']:
        reply = {'profile': null, 'answered': 0, 'learned': 0};
    }
    return http.Response.bytes(
      reply == null ? [] : utf8.encode(jsonEncode(reply)),
      200,
      headers: {'set-cookie': 'switch_session=token; HttpOnly; Path=/; SameSite=lax'},
    );
  }
}

void main() {
  late FakeBackend backend;
  late MemorySession session;

  Future<void> open(WidgetTester tester) async {
    tester.view.physicalSize = const Size(412, 915);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    backend = FakeBackend();
    session = MemorySession();
    final api = Api(client: MockClient(backend.handle), session: session);
    await tester.pumpWidget(SwitchApp(stores: Stores(api)));
    await tester.pumpAndSettle();
  }

  testWidgets('문장을 쓰고 정답과 비교한 뒤 평가하면 다음 문제로 넘어간다', (tester) async {
    await open(tester);
    expect(tester.getRect(find.byTooltip('필터와 설정')).right, greaterThan(400));
    await tester.enterText(find.byType(TextField), 'I forgot it');
    await tester.tap(find.text('정답 확인'));
    await tester.pumpAndSettle();
    expect(find.text('I forgot it'), findsOneWidget);
    expect(find.text('I forgot my wallet.', findRichText: true), findsOneWidget);

    await tester.tap(find.text('잘함'));
    await tester.pumpAndSettle();
    expect(backend.solved, 1);
    expect(tester.widget<TextField>(find.byType(TextField)).controller!.text, isEmpty);
  });

  testWidgets('첫 응답으로 받은 세션을 저장하고 다음 요청에 보낸다', (tester) async {
    await open(tester);
    await tester.tap(find.text('마이페이지'));
    await tester.pumpAndSettle();
    expect(session.value, 'token');
    expect(backend.requests.first.headers, isNot(contains('cookie')));
    expect(backend.requests.last.headers['cookie'], 'switch_session=token');
    expect(find.text('회원가입'), findsOneWidget);
  });

  testWidgets('구동사 네 개를 보면 시험이 열리고 나가면 돌아온다', (tester) async {
    await open(tester);
    await tester.tap(find.text('구동사'));
    await tester.pumpAndSettle();
    for (var i = 0; i < 3; i++) {
      expect(find.text('활용 시험 보기'), findsNothing);
      await tester.tap(find.text('다음'));
      await tester.pumpAndSettle();
    }
    expect(find.text('verb 4'), findsOneWidget);

    await tester.tap(find.text('활용 시험 보기'));
    await tester.pumpAndSettle();
    expect(backend.learned, {'s1', 's2', 's3', 's4'});
    expect(
      backend.calls.toList().indexOf('PUT /api/senses/s4/learned'),
      lessThan(backend.calls.toList().indexOf('GET /api/study/exam')),
    );
    expect(find.text('학습한 구동사'), findsWidgets);

    await tester.tap(find.text('나가기'));
    await tester.pumpAndSettle();
    expect(find.text('verb 4'), findsOneWidget);
  });
}
