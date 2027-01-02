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
  bool usedTarget = false;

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
      usedTarget = false;
    }
    super.accept(value);
  }

  Future<void> _post(String action, [Json? body]) =>
      run(() async => parse(await api.send('POST', '$path/$action', body)));

  Future<void> reveal() => _post('reveal', {'cardId': data!.card!.id, 'typed': draft.text});
  Future<void> hint() => _post('hint', {'cardId': data!.card!.id});
  Future<void> restart() => _post('restart');
  Future<void> previous() => _post('previous');
  Future<void> next() => _post('next', {'cardId': data!.card!.id, 'usedTarget': usedTarget});

  Future<void> setFilters(Json filters) =>
      run(() async => parse(await api.send('PATCH', '$path/filters', filters)));

  Future<void> toggleFavorite() {
    final card = data!.card!;
    return run(() async {
      await api.send('PUT', '/favorites/cards/${card.id}', {'on': !card.favorite});
      return fetch();
    });
  }

  void setUsedTarget(bool value) {
    usedTarget = value;
    notifyListeners();
  }
}

class SenseStore extends Resource<List<Sense>> {
  SenseStore(Api api) : super(api, '/senses');

  /// 네 개씩 묶고, 묶음의 마지막 것까지 보면 활용 시험을 볼 수 있다.
  static const setSize = 4;
  String? _currentId;

  @override
  List<Sense> parse(dynamic json) => [for (final x in json as List) Sense(x as Json)];

  /// 보던 것. 앱을 새로 열면 아직 학습하지 않은 첫 번째부터 시작한다.
  int get index {
    final list = data!;
    final at = list.indexWhere((x) => x.id == _currentId);
    if (at >= 0) return at;
    final next = list.indexWhere((x) => !x.learned);
    return next < 0 ? 0 : next;
  }

  Sense get current => data![index];

  List<Sense> get currentSet {
    final start = index ~/ setSize * setSize;
    return data!.skip(start).take(setSize).toList();
  }

  /// 지금 보고 있는 것까지 센다.
  int get seenInSet => currentSet.where((x) => x.learned || x.id == current.id).length;

  void show(String id) {
    _currentId = id;
    notifyListeners();
  }

  void previous() => show(data![index - 1].id);

  /// 다음으로 넘기면 지금 것은 학습한 것으로 기록한다.
  Future<void> next() {
    final sense = current;
    show(data![(index + 1) % data!.length].id);
    return _learn(sense);
  }

  Future<void> learnCurrent() {
    show(current.id);
    return _learn(current);
  }

  Future<void> _learn(Sense sense) async {
    if (!sense.learned) await _put('/senses/${sense.id}/learned');
  }

  Future<void> toggleFavorite() {
    final sense = current;
    show(sense.id);
    return _put('/favorites/senses/${sense.id}', {'on': !sense.favorite});
  }

  Future<void> _put(String url, [Json? body]) => run(() async {
    await api.send('PUT', url, body);
    return fetch();
  });

  @override
  void clear() {
    _currentId = null;
    super.clear();
  }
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
        400 || 401 || 409 => error.detail ?? '다시 시도해 주세요.',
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
  Stores(this.api);

  final Api api;
  late final study = {for (final track in Track.values) track: StudyStore(api, track)};
  late final senses = SenseStore(api);
  late final account = AccountStore(api, _clear);

  void _clear() {
    for (final store in study.values) {
      store.clear();
    }
    senses.clear();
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
