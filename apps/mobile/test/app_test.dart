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
  bool past = false;
  final passwordRequests = <Map>[];
  bool loggedIn = true;

  Iterable<String> get calls => requests.map((r) => '${r.method} ${r.url.path}');

  Map<String, Object?> study(String track) => {
    'sense': track == 'exam' ? senses[learned.length] : null,
    'hasPreviousSense': learned.isNotEmpty,
    'exam': track == 'exam' ? {'done': solved, 'total': learned.length} : null,
    'card': track == 'exam' && solved >= learned.length
        ? null
        : {
            'id': past ? '$track-old' : '$track-$solved',
            'past': past,
            'seen': past,
            'prompt': past ? '지난 문제' : '문제 $solved',
            'image': null,
            'favorite': false,
            'hint': null,
            'hintLevel': 0,
            'learnedVerbs': track == 'exam' ? ['verb 1'] : <String>[],
            'answer': revealed || past
                ? {
                    'answers': [
                      'I forgot my wallet.',
                      if (track == 'exam') 'My wallet is at home.',
                    ],
                    'typed': typed,
                    'correct': past ? null : false,
                    'corrected': past ? null : 'I forgot my bag.',
                    'note': past ? null : 'it → my bag',
                    'target': track == 'exam'
                        ? {
                            'verb': 'verb 1',
                            'meaning': '뜻',
                            'form': null,
                            'used': [true, false],
                          }
                        : null,
                  }
                : null,
          },
    'hasPrevious': solved > 0 && !past,
    'filters': {
      'mode': 'auto',
      'scope': 'learned',
      'topic': null,
      'difficulty': null,
      'pattern': null,
      'favoritesOnly': false,
      'goal': 3,
      'reviewRatio': 30,
    },
    'today': solved,
    'target': 3,
    'freshCount': 3,
    'dueCount': 0,
    'total': 30,
    'seenCount': 0,
    'topics': <String>[],
    'patterns': <String>[],
    'lastTyped': false,
  };

  Map<String, Object?> home(String? month) => {
    'day': '2027-01-06',
    'today': [
      for (final track in ['word', 'sentence', 'exam', 'image'])
        {
          'track': track,
          'done': solved,
          'target': 3,
          'reviews': 1,
          'carried': track == 'word' ? 1 : 0,
        },
    ],
    'days': month == null
        ? [
            {'date': '2027-01-05', 'solved': 12, 'done': 12, 'target': 12},
            {'date': '2027-01-06', 'solved': 2, 'done': 2, 'target': 12},
          ]
        : [
            {'date': '$month-20', 'solved': 7, 'done': 3, 'target': 10},
          ],
  };

  List<Map<String, Object?>> get senses => [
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
      case ['study', final track, 'retry']:
        revealed = false;
        typed = null;
        reply = study(track);
      case ['study', final track, 'previous']:
        past = true;
        reply = study(track);
      case ['study', final track, 'next']:
        if (!past) {
          revealed = false;
          solved++;
        }
        past = false;
        reply = study(track);
      case ['senses']:
        reply = senses;
      case ['study', final track, 'learned']:
        learned.add(body!['senseId'] as String);
        reply = study(track);
      case ['home', _]:
        reply = {
          'done': 4,
          'target': 50,
          'correct': 3,
          'mistakes': [
            {
              'id': 'w1',
              'prompt': '미루다',
              'image': null,
              'answers': ['postpone'],
              'typed': 'postpon',
              'corrected': 'postpone',
              'note': '철자를 확인해요.',
            },
          ],
        };
      case ['home']:
        reply = home(request.url.queryParameters['month']);
      case ['account', 'login']:
        loggedIn = true;
      case ['account', 'password', _]:
        passwordRequests.add(body!);
      case ['account']:
        reply = {
          'profile': loggedIn
              ? {
                  'name': '재호',
                  'email': 'me@example.com',
                  'username': 'jaeho',
                  'createdAt': '2027-01-01T00:00:00Z',
                }
              : null,
          'answered': 0,
          'learned': 0,
        };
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

  Future<void> open(WidgetTester tester, {bool loggedIn = true}) async {
    tester.view.physicalSize = const Size(412, 915);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    backend = FakeBackend()..loggedIn = loggedIn;
    session = MemorySession();
    final api = Api(client: MockClient(backend.handle), session: session);
    await tester.pumpWidget(SwitchApp(stores: Stores(api)));
    await tester.pumpAndSettle();
  }

  Future<void> openTab(WidgetTester tester, String name) async {
    await tester.tap(find.text(name).last);
    await tester.pumpAndSettle();
  }

  testWidgets('문장을 쓰고 정답과 비교한 뒤 다음을 누르면 새 문제가 나온다', (tester) async {
    await open(tester);
    await openTab(tester, '문장 한영 전환');
    expect(tester.getRect(find.byTooltip('필터와 설정')).right, greaterThan(400));
    await tester.enterText(find.byType(TextField), 'I forgot it');
    await tester.tap(find.text('정답 확인'));
    await tester.pumpAndSettle();
    expect(find.text('I forgot it'), findsOneWidget);
    expect(find.text('I forgot my wallet.'), findsOneWidget);
    expect(find.text('틀렸어요'), findsOneWidget);
    expect(find.text('I forgot my bag.', findRichText: true), findsOneWidget);
    expect(find.bySemanticsLabel(RegExp('it → my bag')), findsWidgets);

    await tester.tap(find.text('다음'));
    await tester.pumpAndSettle();
    expect(backend.solved, 1);
    expect(tester.widget<TextField>(find.byType(TextField)).controller!.text, isEmpty);
  });

  testWidgets('이전 문제를 보고 돌아와도 쓰던 답이 남아 있다', (tester) async {
    await open(tester);
    await openTab(tester, '문장 한영 전환');
    await tester.tap(find.text('정답 확인'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('다음'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField), 'half done');

    await tester.tap(find.text('이전'));
    await tester.pumpAndSettle();
    expect(find.bySemanticsLabel('지난 문제'), findsOneWidget);
    expect(find.byType(TextField), findsNothing);

    await tester.tap(find.text('다음'));
    await tester.pumpAndSettle();
    expect(find.text('half done'), findsOneWidget);
  });

  testWidgets('이메일로 받은 인증번호로 비밀번호를 바꾼다', (tester) async {
    await open(tester, loggedIn: false);
    await tester.tap(find.text('비밀번호를 잊으셨나요?'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField), 'me@example.com');
    await tester.tap(find.text('인증번호 받기'));
    await tester.pumpAndSettle();

    final fields = find.byType(TextField);
    await tester.enterText(fields.at(0), '12345678');
    await tester.enterText(fields.at(1), 'new password');
    await tester.enterText(fields.at(2), 'not the same');
    await tester.tap(find.text('비밀번호 바꾸기'));
    await tester.pumpAndSettle();
    expect(backend.passwordRequests, hasLength(1));

    await tester.enterText(fields.at(2), 'new password');
    await tester.tap(find.text('비밀번호 바꾸기'));
    await tester.pumpAndSettle();
    expect(backend.passwordRequests.last, {
      'email': 'me@example.com',
      'code': '12345678',
      'password': 'new password',
    });
    expect(find.text('로그인'), findsOneWidget);
  });

  testWidgets('첫 응답으로 받은 세션을 저장하고 다음 요청에 보낸다', (tester) async {
    await open(tester);
    expect(session.value, 'token');
    expect(backend.requests.first.headers, isNot(contains('cookie')));
    expect(backend.requests.last.headers['cookie'], 'switch_session=token');
  });

  testWidgets('구동사 카드를 본 뒤 시험을 보다가 나가도 이어서 본다', (tester) async {
    await open(tester);
    await openTab(tester, '구동사');
    for (var i = 1; i <= 3; i++) {
      expect(find.text('verb $i'), findsOneWidget);
      await tester.tap(find.text('다음'));
      await tester.pumpAndSettle();
    }
    expect(backend.learned, {'s1', 's2', 's3'});
    expect(find.text('verb 4'), findsOneWidget);
    expect(find.text('새로운 구동사'), findsOneWidget);
    await tester.ensureVisible(find.text('구동사 시험 보기'));
    expect(find.byType(TextField), findsNothing);
    await tester.tap(find.text('구동사 시험 보기'));
    await tester.pumpAndSettle();
    // 구동사 화면 위에 겹쳐 뜬다.
    expect(find.text('verb 4'), findsOneWidget);
    expect(find.byType(TextField), findsOneWidget);
    await tester.tap(find.text('정답 확인'));
    await tester.pumpAndSettle();
    expect(find.text('구동사를 활용한 문장'), findsOneWidget);
    expect(find.text('구동사를 쓰지 않은 문장'), findsOneWidget);
    await tester.tap(find.text('다음').last);
    await tester.pumpAndSettle();
    await tester.tap(find.text('나가기'));
    await tester.pumpAndSettle();
    expect(find.text('verb 4'), findsOneWidget);
    await tester.ensureVisible(find.text('시험 이어서 보기'));
    await tester.tap(find.text('시험 이어서 보기'));
    await tester.pumpAndSettle();
    expect(find.bySemanticsLabel('문제 1'), findsOneWidget);
    for (var i = 0; i < 2; i++) {
      await tester.tap(find.text('정답 확인'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('다음').last);
      await tester.pumpAndSettle();
    }
    await tester.tap(find.text('결과 보기'));
    await tester.pumpAndSettle();
    expect(find.text('75%'), findsOneWidget);
    await tester.tap(find.text('이어서 학습하기'));
    await tester.pumpAndSettle();
    expect(find.text('verb 4'), findsOneWidget);
  });

  testWidgets('다시를 누르면 같은 문제를 빈 입력 칸부터 다시 푼다', (tester) async {
    await open(tester);
    await openTab(tester, '영단어');
    await tester.enterText(find.byType(TextField), 'wrong');
    await tester.tap(find.text('정답 확인'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('다시'));
    await tester.pumpAndSettle();
    expect(backend.solved, 0);
    expect(find.bySemanticsLabel('문제 0'), findsOneWidget);
    expect(tester.widget<TextField>(find.byType(TextField)).controller!.text, isEmpty);
    expect(find.text('정답 확인'), findsOneWidget);
  });

  testWidgets('홈에서 오늘 할 양과 달력, 오늘 정답률과 오답을 보고 학습으로 간다', (tester) async {
    await open(tester);
    expect(find.bySemanticsLabel('안녕하세요, 재호님'), findsOneWidget);
    expect(find.bySemanticsLabel('새 문제 8개, 복습 4개예요. 전에 못 한 1개가 넘어왔어요.'), findsOneWidget);
    expect(find.bySemanticsLabel('1월 6일 2문제 풀었어요 · 목표 2/12'), findsOneWidget);
    await tester.ensureVisible(find.text('5'));
    await tester.tap(find.text('5'));
    await tester.pumpAndSettle();
    expect(find.bySemanticsLabel('1월 5일 12문제 풀었어요 · 목표 12/12'), findsOneWidget);

    await tester.ensureVisible(find.byTooltip('이전 달'));
    await tester.pumpAndSettle();
    await tester.tap(find.byTooltip('이전 달'));
    await tester.pumpAndSettle();
    expect(find.text('2026년 12월'), findsOneWidget);
    expect(find.text('학습한 날 1일'), findsOneWidget);

    await tester.ensureVisible(find.text('영단어').first);
    await tester.tap(find.text('영단어').first);
    await tester.pumpAndSettle();
    expect(find.text('75%'), findsOneWidget);
    await tester.tap(find.text('오답 1개 보기'));
    await tester.pumpAndSettle();
    expect(find.bySemanticsLabel('미루다'), findsOneWidget);
    expect(find.text('postpon'), findsOneWidget);
    expect(find.bySemanticsLabel('철자를 확인해요.'), findsOneWidget);
    await tester.tap(find.byTooltip('뒤로'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('이어서 학습하기'));
    await tester.pumpAndSettle();
    expect(backend.calls, contains('GET /api/study/word'));
    expect(find.text('새로운 단어'), findsOneWidget);
  });

  testWidgets('상단 Switch를 누르면 홈으로 간다', (tester) async {
    await open(tester);
    await openTab(tester, '영단어');
    expect(find.text('오늘의 학습'), findsNothing);
    await tester.tap(find.text('Switch'));
    await tester.pumpAndSettle();
    expect(find.text('오늘의 학습'), findsOneWidget);
  });

  testWidgets('로그인 전에는 로그인 화면만 보이고, 로그인하면 홈이 열린다', (tester) async {
    await open(tester, loggedIn: false);
    expect(find.text('회원가입'), findsOneWidget);
    expect(find.text('영단어'), findsNothing);
    expect(backend.calls, everyElement('GET /api/account'));
    await tester.enterText(find.byType(TextField).at(0), 'jaeho');
    await tester.enterText(find.byType(TextField).at(1), 'password');
    await tester.tap(find.widgetWithText(FilledButton, '로그인'));
    await tester.pumpAndSettle();
    expect(find.bySemanticsLabel('안녕하세요, 재호님'), findsOneWidget);
  });
}
