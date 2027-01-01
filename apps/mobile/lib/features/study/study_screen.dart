import 'package:material_ui/material_ui.dart';

import '../../core/theme.dart';
import '../../core/widgets.dart';
import '../../services/models.dart';
import '../../services/stores.dart';
import 'study_card.dart';
import 'study_settings.dart';

/// 영단어, 문장, 이미지, 활용 시험이 함께 쓰는 문제 풀이 화면
class StudyScreen extends StatefulWidget {
  const StudyScreen({
    super.key,
    required this.stores,
    required this.track,
    required this.title,
    this.onExit,
  });

  final Stores stores;
  final Track track;
  final String title;
  final VoidCallback? onExit;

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
          title: widget.title,
          onExit: widget.onExit,
          child: Waiting(failed: _store.failed, onRetry: _store.reload),
        );
      }
      final exam = widget.track == Track.exam;
      final filters = study.filters;
      final left = (filters.scope == 'review' ? 0 : study.freshCount) + study.dueCount;
      final goal = exam ? study.today + left : filters.goal;
      final card = study.card;
      return AppFrame(
        title: widget.title,
        onExit: widget.onExit,
        settings: (_) => StudySettings(stores: widget.stores, store: _store),
        action: card == null
            ? null
            : card.answer == null
            ? FilledButton(onPressed: _reveal, child: const Text('정답 확인'))
            : _Ratings(onRate: _store.rate),
        child: Column(
          children: [
            if (_store.failed) OfflineNote(onRetry: _store.reload),
            ProgressHeader(
              label: exam ? scopes[filters.scope]! : modes[filters.mode]!,
              value: study.today,
              max: goal,
              semantics: '오늘 ${study.today}문제, 전체 $goal문제',
            ),
            if (card == null)
              _Empty(store: _store, study: study, onExit: widget.onExit)
            else
              StudyCardView(key: ValueKey(card.id), store: _store, card: card, onSubmit: _reveal),
          ],
        ),
      );
    },
  );
}

class _Ratings extends StatelessWidget {
  const _Ratings({required this.onRate});

  final ValueChanged<Rating> onRate;

  @override
  Widget build(BuildContext context) => Row(
    spacing: 8,
    children: [
      for (final rating in Rating.values)
        Expanded(
          child: FilledButton(
            onPressed: () => onRate(rating),
            style: FilledButton.styleFrom(
              padding: EdgeInsets.zero,
              textStyle: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700),
              backgroundColor: switch (rating) {
                Rating.again => Colors.white,
                Rating.hard => AppColors.accentSoft,
                Rating.good => AppColors.accent,
              },
              foregroundColor: rating == Rating.good ? Colors.white : AppColors.ink,
              side: rating == Rating.again ? const BorderSide(color: AppColors.line) : null,
            ),
            child: Text(rating.label),
          ),
        ),
    ],
  );
}

class _Empty extends StatelessWidget {
  const _Empty({required this.store, required this.study, this.onExit});

  final StudyStore store;
  final Study study;
  final VoidCallback? onExit;

  @override
  Widget build(BuildContext context) {
    final exam = store.track == Track.exam;
    final Filters(:mode, :scope) = study.filters;
    final repeatable = exam ? scope == 'favorite' : mode == 'random';
    final reviewing = exam ? scope == 'review' : mode == 'review';
    final message = exam && scope == 'learned'
        ? '지금 볼 시험 문제가 없어요. 구동사를 더 학습하거나 복습할 때가 되면 다시 나와요.'
        : reviewing
        ? '지금 복습할 문제가 없어요.'
        : repeatable
        ? (study.seenCount > 0 ? '이번 세션의 문제를 모두 풀었어요.' : '조건에 맞는 문제가 없어요.')
        : '이 조건에서 풀 수 있는 새 문제를 모두 마쳤어요.';
    final (String, VoidCallback?)? action = repeatable && study.seenCount > 0
        ? ('처음부터 다시 풀기', store.restart)
        : exam
        ? (scope == 'learned'
              ? ('학습으로 돌아가기', onExit)
              : ('학습한 구동사로 풀기', () => store.setFilters({'scope': 'learned'})))
        : mode != 'random'
        ? ('전체 랜덤으로 풀기', () => store.setFilters({'mode': 'random'}))
        : null;
    return CardBox(
      minHeight: promptCardHeight(context),
      alignment: Alignment.center,
      child: MessageAction(message: message, action: action?.$1, onPressed: action?.$2),
    );
  }
}
