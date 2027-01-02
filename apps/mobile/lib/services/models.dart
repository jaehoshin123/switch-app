/// 백엔드 응답 모양. services/backend/app/schemas.py와 맞춘다.
library;

typedef Json = Map<String, dynamic>;

enum Track {
  word('영단어', '단어'),
  sentence('문장 한영 전환', '문장'),
  exam('구동사', '구동사'),
  image('이미지 전환', '이미지');

  const Track(this.label, this.noun);

  final String label;

  /// "오늘의 단어", "새로운 단어"처럼 붙여 쓰는 말
  final String noun;
}

const modes = {'auto': '이어서 학습', 'new': '신규', 'review': '복습', 'mixed': '혼합', 'random': '전체 랜덤'};
const scopes = {'learned': '이어서 학습', 'all': '전체 구동사', 'review': '복습 필요', 'favorite': '즐겨찾기'};

List<String> _strings(Object? value) => (value as List).cast<String>();

class Answer {
  Answer(Json json)
    : answers = _strings(json['answers']),
      typed = json['typed'] as String?,
      correct = json['correct'] as bool?,
      corrected = json['corrected'] as String?,
      note = json['note'] as String?,
      verb = (json['target'] as Json?)?['verb'] as String?,
      meaning = (json['target'] as Json?)?['meaning'] as String?,
      form = (json['target'] as Json?)?['form'] as String?,
      used = ((json['target'] as Json?)?['used'] as List?)?.cast<bool>();

  final List<String> answers;
  final String? typed;

  /// 채점하지 못했으면 null
  final bool? correct;

  /// 틀린 곳만 고친 영어와 짧은 설명
  final String? corrected;
  final String? note;
  final String? verb;
  final String? meaning;
  final String? form;

  /// 정답 문장마다 목표 구동사를 썼는지. 구동사 문제가 아니면 null
  final List<bool>? used;
}

class StudyCard {
  StudyCard(Json json)
    : id = json['id'] as String,
      prompt = json['prompt'] as String,
      imageSrc = (json['image'] as Json?)?['src'] as String?,
      imageAlt = (json['image'] as Json?)?['alt'] as String?,
      favorite = json['favorite'] as bool,
      hint = json['hint'] as String?,
      hintLevel = json['hintLevel'] as int,
      learnedVerbs = _strings(json['learnedVerbs']),
      answer = json['answer'] == null ? null : Answer(json['answer'] as Json),
      past = json['past'] as bool,
      seen = json['seen'] as bool;

  final String id;
  final String prompt;
  final String? imageSrc;
  final String? imageAlt;
  final bool favorite;
  final String? hint;
  final int hintLevel;
  final List<String> learnedVerbs;

  /// 정답을 확인하기 전에는 서버가 보내지 않는다.
  final Answer? answer;

  /// 이전 버튼으로 다시 보는 지난 문제
  final bool past;

  /// 전에 푼 적이 있는 문제
  final bool seen;
}

class Filters {
  Filters(Json json)
    : mode = json['mode'] as String,
      scope = json['scope'] as String,
      topic = json['topic'] as String?,
      difficulty = json['difficulty'] as int?,
      pattern = json['pattern'] as String?,
      favoritesOnly = json['favoritesOnly'] as bool,
      goal = json['goal'] as int,
      reviewRatio = json['reviewRatio'] as int;

  final String mode;
  final String scope;
  final String? topic;
  final int? difficulty;
  final String? pattern;
  final bool favoritesOnly;
  final int goal;
  final int reviewRatio;
}

class Study {
  Study(Json json)
    : card = json['card'] == null ? null : StudyCard(json['card'] as Json),
      hasPrevious = json['hasPrevious'] as bool,
      sense = json['sense'] == null ? null : Sense(json['sense'] as Json),
      hasPreviousSense = json['hasPreviousSense'] as bool,
      tested = (json['exam'] as Json?)?['done'] as int? ?? 0,
      testTotal = (json['exam'] as Json?)?['total'] as int? ?? 0,
      filters = Filters(json['filters'] as Json),
      today = json['today'] as int,
      target = json['target'] as int,
      freshCount = json['freshCount'] as int,
      dueCount = json['dueCount'] as int,
      total = json['total'] as int,
      seenCount = json['seenCount'] as int,
      topics = _strings(json['topics']),
      patterns = _strings(json['patterns']);

  /// 구동사 탭에서는 시험 문제
  final StudyCard? card;
  final bool hasPrevious;

  /// 구동사 학습 카드
  final Sense? sense;
  final bool hasPreviousSense;

  /// 구동사 시험에서 오늘 푼 수와, 남은 것까지 더한 수
  final int tested;
  final int testTotal;
  final Filters filters;
  final int today;

  /// 오늘 할 양
  final int target;
  final int freshCount;
  final int dueCount;
  final int total;
  final int seenCount;
  final List<String> topics;
  final List<String> patterns;
}

class Sense {
  Sense(Json json)
    : id = json['id'] as String,
      verb = json['verb'] as String,
      meaning = json['meaning'] as String,
      usage = json['usage'] as String,
      separable = json['separable'] as bool,
      examples = [
        for (final x in json['examples'] as List) (en: x['en'] as String, ko: x['ko'] as String),
      ],
      learned = json['learned'] as bool,
      favorite = json['favorite'] as bool;

  final String id;
  final String verb;
  final String meaning;
  final String usage;
  final bool separable;
  final List<({String en, String ko})> examples;
  final bool learned;
  final bool favorite;
}

class Profile {
  Profile(Json json)
    : name = json['name'] as String,
      email = json['email'] as String,
      username = json['username'] as String,
      createdAt = DateTime.parse(json['createdAt'] as String).toLocal();

  final String name;
  final String email;
  final String username;
  final DateTime createdAt;
}

class Account {
  Account(Json json)
    : profile = json['profile'] == null ? null : Profile(json['profile'] as Json),
      answered = json['answered'] as int,
      learned = json['learned'] as int;

  /// 로그인하지 않았으면 null
  final Profile? profile;
  final int answered;
  final int learned;
}

class TodayTrack {
  TodayTrack(Json json)
    : track = Track.values.byName(json['track'] as String),
      done = json['done'] as int,
      target = json['target'] as int,
      reviews = json['reviews'] as int,
      carried = json['carried'] as int;

  final Track track;
  final int done;
  final int target;

  /// target 가운데 복습할 것과 전날에서 넘어온 새 문제
  final int reviews;
  final int carried;
}

class Mistake {
  Mistake(Json json)
    : prompt = json['prompt'] as String,
      imageSrc = (json['image'] as Json?)?['src'] as String?,
      imageAlt = (json['image'] as Json?)?['alt'] as String?,
      answers = _strings(json['answers']),
      typed = json['typed'] as String?,
      corrected = json['corrected'] as String?,
      note = json['note'] as String?;

  final String prompt;
  final String? imageSrc;
  final String? imageAlt;
  final List<String> answers;
  final String? typed;
  final String? corrected;
  final String? note;
}

/// 한 탭의 오늘 결과
class Result {
  Result(Json json)
    : done = json['done'] as int,
      target = json['target'] as int,
      correct = json['correct'] as int,
      mistakes = [for (final x in json['mistakes'] as List) Mistake(x as Json)];

  final int done;
  final int target;
  final int correct;
  final List<Mistake> mistakes;
}

enum DayLevel { none, some, full }

class DayRecord {
  DayRecord(Json json)
    : date = json['date'] as String,
      solved = json['solved'] as int,
      done = json['done'] as int,
      target = json['target'] as int;

  /// YYYY-MM-DD
  final String date;
  final int solved;
  final int done;
  final int target;

  DayLevel get level => solved == 0
      ? DayLevel.none
      : done >= target
      ? DayLevel.full
      : DayLevel.some;
}

class Home {
  Home(Json json)
    : day = json['day'] as String,
      today = [for (final x in json['today'] as List) TodayTrack(x as Json)],
      days = {for (final x in json['days'] as List) (x as Json)['date'] as String: DayRecord(x)};

  final String day;
  final List<TodayTrack> today;
  final Map<String, DayRecord> days;
}
