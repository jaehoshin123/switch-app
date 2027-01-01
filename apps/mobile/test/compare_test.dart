import 'package:flutter_test/flutter_test.dart';
import 'package:switch_app/core/compare.dart';

List<String> same(String answer, String typed) => [
  for (final part in matchWords(answer, typed))
    if (part.same) part.word,
];

// apps/web/tests/typing.test.ts와 같은 규칙
void main() {
  test('대소문자, 문장부호, 둥근 따옴표가 달라도 같은 단어로 본다', () {
    expect(same("It wasn't that hard.", 'it WASN’T, hard'), ['It', "wasn't", 'hard.']);
  });

  test('순서가 다르거나 없는 단어는 표시하지 않는다', () {
    expect(same('I forgot my wallet.', 'wallet my'), hasLength(1));
    expect(same('I forgot my wallet.', '...'), isEmpty);
  });

  test('영단어는 정답 중 하나와 같으면 맞은 것으로 본다', () {
    expect(sameAsAny(['postpone', 'put off'], ' Put  off '), isTrue);
    expect(sameAsAny(['postpone', 'put off'], 'postpon'), isFalse);
  });
}
