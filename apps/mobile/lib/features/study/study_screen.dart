import 'package:material_ui/material_ui.dart';

import '../../core/widgets.dart';
import '../../services/models.dart';
import '../../services/stores.dart';
import '../phrasal_verbs/sense_card.dart';
import 'study_card.dart';
import 'study_settings.dart';

/// 영단어, 문장, 이미지, 구동사가 함께 쓰는 문제 풀이 화면
class StudyScreen extends StatefulWidget {
  const StudyScreen({
    super.key,
    required this.stores,
    required this.track,
    required this.title,
    required this.onHome,
  });

  final Stores stores;
  final Track track;
  final String title;
  final VoidCallback onHome;

  @override
  State<StudyScreen> createState() => _StudyScreenState();
}

class _StudyScreenState extends State<StudyScreen> {
  late final _store = widget.stores.study[widget.track]!;

  @override
  void initState() {
    super.initState();
    _store.reload();
  }

  void _reveal() {
    FocusManager.instance.primaryFocus?.unfocus();
    _store.reveal();
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: _store,
    builder: (context, _) {
      final study = _store.data;
      if (study == null) {
        return AppFrame(
          onHome: widget.onHome,
          title: widget.title,
          child: Waiting(failed: _store.failed, onRetry: _store.reload),
        );
      }
      final exam = widget.track == Track.exam;
      final filters = study.filters;
      final Study(:card, :sense, :today, :target) = study;
      final kind = sense != null
          ? '새 구동사'
          : kinds[card?.kind] ?? (exam ? scopes[filters.scope]! : modes[filters.mode]!);
      final answered = card?.answer != null;
      return AppFrame(
        onHome: widget.onHome,
        title: widget.title,
        settings: (_) => StudySettings(stores: widget.stores, store: _store),
        action: card == null && sense == null && !study.hasPrevious
            ? null
            : StepButtons(
                onPrevious: study.hasPrevious ? _store.previous : null,
                onAgain: answered && !card!.past ? _store.retry : null,
                next: sense != null || answered
                    ? '다음'
                    : card == null
                    ? null
                    : '정답 확인',
                onNext: sense != null
                    ? _store.learned
                    : answered
                    ? _store.next
                    : _reveal,
              ),
        child: Column(
          children: [
            if (_store.failed) OfflineNote(onRetry: _store.reload),
            ProgressHeader(
              label: today >= target ? '오늘 목표 완료 · $kind' : kind,
              value: today,
              max: target,
              semantics: '오늘 $today문제, 목표 $target문제',
            ),
            if (sense != null)
              SenseCard(sense: sense, onFavorite: _store.toggleFavorite)
            else if (card == null)
              _Empty(store: _store, study: study)
            else
              StudyCardView(
                key: ValueKey((card.id, card.past)),
                store: _store,
                card: card,
                onSubmit: _reveal,
              ),
          ],
        ),
      );
    },
  );
}

class _Empty extends StatelessWidget {
  const _Empty({required this.store, required this.study});

  final StudyStore store;
  final Study study;

  @override
  Widget build(BuildContext context) {
    final exam = store.track == Track.exam;
    final Filters(:mode, :scope) = study.filters;
    final repeatable = exam ? scope == 'favorite' : mode == 'random';
    final reviewing = exam ? scope == 'review' : mode == 'review';
    final guided = exam ? scope == 'learned' : mode == 'auto';
    final message = guided
        ? '조건에 맞는 문제가 없어요. 필터를 바꿔 보세요.'
        : reviewing
        ? '지금 복습할 문제가 없어요.'
        : repeatable
        ? (study.seenCount > 0 ? '이번 세션의 문제를 모두 풀었어요.' : '조건에 맞는 문제가 없어요.')
        : '이 조건에서 풀 수 있는 새 문제를 모두 마쳤어요.';
    final (String, VoidCallback?)? action = repeatable && study.seenCount > 0
        ? ('처음부터 다시 풀기', store.restart)
        : guided
        ? null
        : ('이어서 학습하기', () => store.setFilters(exam ? {'scope': 'learned'} : {'mode': 'auto'}));
    return CardBox(
      minHeight: promptCardHeight(context),
      alignment: Alignment.center,
      child: MessageAction(message: message, action: action?.$1, onPressed: action?.$2),
    );
  }
}
