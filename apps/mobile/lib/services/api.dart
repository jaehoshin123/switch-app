import 'dart:convert';

import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:http/http.dart' as http;

/// 개발 중에는 `adb reverse tcp:8000 tcp:8000`으로 휴대폰의 이 주소를 PC의 백엔드에 잇는다.
const apiUrl = String.fromEnvironment('API_URL', defaultValue: 'http://127.0.0.1:8000');

class ApiException implements Exception {
  ApiException(this.status, this.detail);

  final int status;
  final String? detail;
}

/// 로그인 세션 보관소
abstract interface class SessionStore {
  Future<String?> read();
  Future<void> write(String? session);
}

/// Android Keystore로 암호화해서 저장한다.
class SecureSessionStore implements SessionStore {
  static const _key = 'session';
  final _storage = const FlutterSecureStorage();

  @override
  Future<String?> read() => _storage.read(key: _key);

  @override
  Future<void> write(String? session) => _storage.write(key: _key, value: session);
}

class Api {
  Api({http.Client? client, SessionStore? session})
    : _client = client ?? http.Client(),
      _sessions = session ?? SecureSessionStore();

  static final _cookie = RegExp('switch_session=([^;]*)');

  final http.Client _client;
  final SessionStore _sessions;
  String? _session;
  bool _restored = false;
  Future<void> _queue = Future.value();

  /// 로그인이 풀린 것을 알았을 때
  void Function()? onUnauthorized;

  /// 요청을 보낸 순서대로 처리한다. 처음 쓰는 사람의 첫 요청이 겹쳐 사용자가 둘 생기는 것도 막는다.
  Future<dynamic> send(String method, String path, [Object? body]) {
    final result = _queue.then((_) => _send(method, path, body));
    _queue = result.then((_) {}, onError: (_) {});
    return result;
  }

  Future<dynamic> _send(String method, String path, Object? body) async {
    if (!_restored) {
      _session = await _sessions.read();
      _restored = true;
    }
    final request = http.Request(method, Uri.parse('$apiUrl/api$path'));
    if (_session != null) request.headers['cookie'] = 'switch_session=$_session';
    if (body != null) {
      request.headers['content-type'] = 'application/json';
      request.body = jsonEncode(body);
    }
    final response = await _client
        .send(request)
        .then(http.Response.fromStream)
        .timeout(const Duration(seconds: 10));
    await _saveSession(response.headers['set-cookie']);

    final text = utf8.decode(response.bodyBytes);
    if (response.statusCode >= 400) {
      // 로그인 요청의 401은 아이디나 비밀번호가 틀린 것이다.
      if (response.statusCode == 401 && !path.startsWith('/account')) onUnauthorized?.call();
      throw ApiException(response.statusCode, _detail(text));
    }
    return text.isEmpty ? null : jsonDecode(text);
  }

  Future<void> _saveSession(String? header) async {
    final value = header == null ? null : _cookie.firstMatch(header)?.group(1);
    if (value == null) return;
    _session = value.isEmpty || value == '""' ? null : value;
    await _sessions.write(_session);
  }

  static String? _detail(String text) {
    try {
      final detail = (jsonDecode(text) as Map)['detail'];
      return detail is String ? detail : null;
    } on Object {
      return null;
    }
  }
}
