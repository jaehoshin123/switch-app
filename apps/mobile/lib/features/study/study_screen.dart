import 'package:material_ui/material_ui.dart';

import '../../core/theme.dart';
import '../../core/widgets.dart';
import '../../services/models.dart';
import '../../services/stores.dart';
import '../home/result_screen.dart';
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
    this.exam = false,
  });

  final Stores stores;
  final Track track;
  final String title;
  final VoidCallback onHome;

  /// 구동사 시험. 구동사 탭에서는 학습 카드만 보여 준다.
  final bool exam;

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

  bool _checking = false;

  Future<void> _reveal() async {
    FocusManager.instance.primaryFocus?.unfocus();
    if (_checking) return;
    setState(() => _checking = true);
    await _store.reveal();
    if (mounted) setState(() => _checking = false);
  }

  /// 구동사 화면이 뒤에 보이게 시험을 겹쳐 띄운다.
  void _openExam() => showModalBottomSheet<void>(
    context: context,
    isScrollControlled: true,
    useSafeArea: true,
    useRootNavigator: true,
    backgroundColor: Colors.white,
    clipBehavior: Clip.antiAlias,
    builder: (context) => Padding(
      padding: EdgeInsets.only(bottom: MediaQuery.viewInsetsOf(context).bottom),
      child: FractionallySizedBox(
        heightFactor: .92,
        child: StudyScreen(
          stores: widget.stores,
          track: Track.exam,
          title: '구동사 시험',
          exam: true,
          onHome: widget.onHome,
        ),
      ),
    ),
  );

  /// 정답률 화면에서 이어서 학습하기를 누르면 구동사 탭으로 돌아온다.
  Future<void> _openResult() async {
    final study = await Navigator.push(
      context,
      MaterialPageRoute<bool>(
        builder: (_) => ResultScreen(api: widget.stores.api, track: Track.exam),
      ),
    );
    if (widget.exam && (study ?? false) && mounted) Navigator.pop(context);
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: _store,
    builder: (context, _) {
      final exam = widget.exam;
      final cards = widget.track == Track.exam && !exam;
      final onClose = exam ? () => Navigator.pop(context) : null;
      final study = _store.data;
      if (study == null) {
        return AppFrame(
          onHome: widget.onHome,
          onClose: onClose,
          title: widget.title,
          child: Waiting(failed: _store.failed, onRetry: _store.reload),
        );
      }
      final card = cards ? null : study.card;
      final sense = cards ? study.sense : null;
      final hasPrevious = cards ? study.hasPreviousSense : study.hasPrevious;
      final today = exam ? study.tested : study.today;
      final target = exam ? study.testTotal : study.target;
      final answered = card?.answer != null;
      return AppFrame(
        onHome: widget.onHome,
        onClose: onClose,
        title: widget.title,
        settings: exam ? null : (_) => StudySettings(stores: widget.stores, store: _store),
        action: card == null && sense == null && !hasPrevious
            ? null
            : StepButtons(
                onPrevious: !hasPrevious
                    ? null
                    : cards
                    ? _store.previousSense
                    : _store.previous,
                onAgain: answered && !card!.past ? _store.retry : null,
                next: sense != null || answered
                    ? '다음'
                    : card == null
                    ? null
                    : _checking
                    ? '채점하고 있어요'
                    : '정답 확인',
                onNext: _checking
                    ? null
                    : sense != null
                    ? _store.learned
                    : answered
                    ? _store.next
                    : _reveal,
              ),
        child: Column(
          children: [
            if (_store.failed) OfflineNote(onRetry: _store.reload),
            ProgressHeader(
              label: exam ? '학습한 구동사로 말해 보기' : '오늘의 ${widget.track.noun}',
              value: today,
              max: target,
              semantics: exam ? '$target문제 중 $today문제 풂' : '오늘 $today문제, 목표 $target문제',
            ),
            if (sense != null)
              SenseCard(sense: sense, onFavorite: () => _store.toggleSense(sense))
            else if (card == null && exam)
              CardBox(
                minHeight: promptCardHeight(context),
                alignment: Alignment.center,
                child: MessageAction(
                  message: today > 0 ? '학습한 구동사 시험을 모두 봤어요.' : '아직 시험 볼 구동사가 없어요.',
                  action: today > 0 ? '결과 보기' : '구동사 학습하기',
                  onPressed: today > 0 ? _openResult : onClose,
                ),
              )
            else if (card == null)
              _Empty(store: _store, study: study)
            else
              StudyCardView(
                key: ValueKey((card.id, card.past)),
                store: _store,
                card: card,
                tag: exam ? null : SeenTag(seen: card.seen, noun: widget.track.noun),
                onSubmit: _reveal,
              ),
            if (cards) _ExamButton(study: study, onExam: _openExam, onResult: _openResult),
            if (exam && card != null)
              const Padding(
                padding: EdgeInsets.only(top: 14),
                child: KoText('나가도 여기까지 저장돼서 이어서 볼 수 있어요.', style: noteStyle),
              ),
          ],
        ),
      );
    },
  );
}

/// 학습한 구동사 시험으로 가는 버튼
class _ExamButton extends StatelessWidget {
  const _ExamButton({required this.study, required this.onExam, required this.onResult});

  final Study study;
  final VoidCallback onExam;
  final VoidCallback onResult;

  @override
  Widget build(BuildContext context) {
    final Study(:tested, :testTotal) = study;
    final finished = tested == testTotal;
    return Padding(
      padding: const EdgeInsets.only(top: 12),
      child: OutlinedButton(
        onPressed: testTotal == 0
            ? null
            : finished
            ? onResult
            : onExam,
        child: Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            Text(
              testTotal == 0
                  ? '구동사 시험'
                  : finished
                  ? '시험 결과 보기'
                  : tested > 0
                  ? '시험 이어서 보기'
                  : '구동사 시험 보기',
            ),
            if (testTotal == 0)
              const Text('학습한 뒤에 볼 수 있어요', style: noteStyle)
            else
              Text(
                tested > 0 ? '$tested / $testTotal' : '$testTotal문제',
                style: const TextStyle(color: AppColors.accent),
              ),
          ],
        ),
      ),
    );
  }
}

class _Empty extends StatelessWidget {
  const _Empty({required this.store, required this.study});

  final StudyStore store;
  final Study study;

  @override
  Widget build(BuildContext context) {
    final exam = store.track == Track.exam;
    final Filters(:mode, :scope) = study.filters;
    final repeatable = exam ? scope == 'favorite' || scope == 'all' : mode == 'random';
    final reviewing = exam ? scope == 'review' : mode == 'review';
    final guided = exam ? scope == 'learned' : mode == 'auto';
    final message = guided && exam
        ? '지금 볼 구동사를 모두 봤어요.'
        : guided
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
