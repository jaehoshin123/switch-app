/// 내 답과 고친 답에서 고친 곳을 찾는다. 웹의 compare.ts와 같은 규칙이다.
library;

String _normalize(String word) => word
    .toLowerCase()
    .replaceAll(RegExp('[‘’]'), "'")
    .replaceAll(RegExp(r"[^\p{L}\p{N}']", unicode: true), '');

List<String> _words(String text) =>
    text.split(RegExp(r'\s+')).where((word) => word.isNotEmpty).toList();

/// 같은 순서로 겹치는 단어를 찾는다(최장 공통 부분열).
List<({String word, bool same})> matchWords(String answer, String typed) {
  final words = _words(answer);
  final a = words.map(_normalize).toList();
  final b = _words(typed).map(_normalize).where((word) => word.isNotEmpty).toList();
  final length = List.generate(a.length + 1, (_) => List.filled(b.length + 1, 0));
  for (var i = a.length - 1; i >= 0; i--) {
    for (var j = b.length - 1; j >= 0; j--) {
      length[i][j] = a[i] == b[j]
          ? length[i + 1][j + 1] + 1
          : (length[i + 1][j] > length[i][j + 1] ? length[i + 1][j] : length[i][j + 1]);
    }
  }
  final same = <int>{};
  for (var i = 0, j = 0; i < a.length && j < b.length;) {
    if (a[i] == b[j]) {
      same.add(i);
      i++;
      j++;
    } else if (length[i + 1][j] >= length[i][j + 1]) {
      i++;
    } else {
      j++;
    }
  }
  return [for (final (i, word) in words.indexed) (word: word, same: same.contains(i))];
}
