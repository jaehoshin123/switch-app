import 'package:flutter/widgets.dart';

import 'api.dart';
import 'models.dart';

/// 서버 데이터. 탭을 오가도 바로 보이도록 마지막 응답을 들고 있다가 새 응답으로 바꾼다.
abstract class Resource<T> extends ChangeNotifier {
  Resource(this.api, this.path);

  final Api api;
  final String path;
  T? data;
  bool failed = false;

  T parse(dynamic json);

  Future<T> fetch() async => parse(await api.send('GET', path));
  Future<void> reload() => run(fetch);

  Future<void> run(Future<T> Function() job) async {
    try {
      accept(await job());
    } on ApiException catch (error) {
      // 다른 기기에서 문제가 바뀌었으면 지금 상태를 다시 받는다.
      if (error.status != 409) return _fail();
      try {
        accept(await fetch());
      } on Object {
        _fail();
      }
    } on Object {
      _fail();
    }
  }

  void accept(T value) {
    data = value;
    failed = false;
    notifyListeners();
  }

  void clear() {
    data = null;
    notifyListeners();
  }

  void _fail() {
    failed = true;
    notifyListeners();
  }
}

class StudyStore extends Resource<Study> {
  StudyStore(Api api, this.track) : super(api, '/study/${track.name}');

  final Track track;
  final draft = TextEditingController();

  /// 쓰던 내용이 어느 문제의 것인지. 지난 문제를 보고 와도 지우지 않는다.
  String? _draftFor;

  @override
  Study parse(dynamic json) => Study(json as Json);

  @override
  void accept(Study value) {
    final card = value.card;
    if (!(card?.past ?? false) && card?.id != _draftFor) {
      _draftFor = card?.id;
      draft.clear();
    }
    super.accept(value);
  }

  Future<void> _post(String action, [Json? body]) =>
      run(() async => parse(await api.send('POST', '$path/$action', body)));

  Future<void> reveal() => _post('reveal', {'cardId': data!.card!.id, 'typed': draft.text});
  Future<void> hint() => _post('hint', {'cardId': data!.card!.id});
  Future<void> restart() => _post('restart');
  Future<void> previous() => _post('previous');
  Future<void> next() => _post('next', {'cardId': data!.card!.id});

  /// 정답을 보기 전으로 돌아가 처음부터 다시 쓴다.
  Future<void> retry() {
    draft.clear();
    return _post('retry', {'cardId': data!.card!.id});
  }

  /// 구동사 카드를 다음으로 넘긴다.
  Future<void> learned() => _post('learned', {'senseId': data!.sense!.id});
  Future<void> previousSense() => _post('previous-sense');
  Future<void> showSense(String id) => _post('sense', {'senseId': id});

  Future<void> setFilters(Json filters) =>
      run(() async => parse(await api.send('PATCH', '$path/filters', filters)));

  Future<void> _favorite(String path, bool on) => run(() async {
    await api.send('PUT', '/favorites/$path', {'on': on});
    return fetch();
  });

  Future<void> toggleCard(StudyCard card) => _favorite('cards/${card.id}', !card.favorite);
  Future<void> toggleSense(Sense sense) => _favorite('senses/${sense.id}', !sense.favorite);
}

/// 구동사 목록
class SenseStore extends Resource<List<Sense>> {
  SenseStore(Api api) : super(api, '/senses');

  @override
  List<Sense> parse(dynamic json) => [for (final x in json as List) Sense(x as Json)];
}

/// 오늘 할 양과 한 달 기록
class HomeStore extends Resource<Home> {
  /// month는 YYYY-MM. 없으면 이번 달
  HomeStore(Api api, [String? month]) : super(api, month == null ? '/home' : '/home?month=$month');

  @override
  Home parse(dynamic json) => Home(json as Json);
}

/// 한 탭에서 오늘 맞고 틀린 문제
class ResultStore extends Resource<Result> {
  ResultStore(Api api, Track track) : super(api, '/home/${track.name}');

  @override
  Result parse(dynamic json) => Result(json as Json);
}

class AccountStore extends Resource<Account> {
  AccountStore(Api api, this._onUserChanged) : super(api, '/account');

  final VoidCallback _onUserChanged;

  @override
  Account parse(dynamic json) => Account(json as Json);

  /// 성공하면 null, 실패하면 보여 줄 문장
  Future<String?> _change(String action, [Json? body]) => _try(() async {
    await api.send('POST', '$path/$action', body);
    final account = await fetch();
    // 사용자가 바뀌었으니 전 사용자의 화면 데이터를 버린다.
    _onUserChanged();
    accept(account);
  });

  static Future<String?> _try(Future<void> Function() job) async {
    try {
      await job();
      return null;
    } on ApiException catch (error) {
      return switch (error.status) {
        400 || 401 || 409 || 429 => error.detail ?? '다시 시도해 주세요.',
        422 => '입력한 내용을 다시 확인해 주세요.',
        _ => _offline,
      };
    } on Object {
      return _offline;
    }
  }

  static const _offline = '서버에 연결하지 못했어요. 잠시 뒤 다시 시도해 주세요.';

  Future<String?> login(Json body) => _change('login', body);
  Future<String?> signup(Json body) => _change('signup', body);
  Future<String?> logout() => _change('logout');
  Future<String?> sendResetCode(Json body) =>
      _try(() => api.send('POST', '$path/password/forgot', body));
  Future<String?> resetPassword(Json body) =>
      _try(() => api.send('POST', '$path/password/reset', body));
}

class Stores {
  Stores(this.api) {
    api.onUnauthorized = () => account.reload();
  }

  final Api api;
  late final study = {for (final track in Track.values) track: StudyStore(api, track)};
  late final senses = SenseStore(api);
  late final home = HomeStore(api);
  late final account = AccountStore(api, _clear);

  /// 화면은 열릴 때마다 새로 받는다.
  void _clear() {
    for (final store in study.values) {
      store.clear();
    }
    senses.clear();
    home.clear();
  }

  /// 학습 기록, 즐겨찾기, 설정을 모두 지운다. 실패하면 false
  Future<bool> resetProgress() async {
    try {
      await api.send('DELETE', '/progress');
      _clear();
      return true;
    } on Object {
      return false;
    }
  }
}
