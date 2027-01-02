import 'package:flutter_svg/flutter_svg.dart';
import 'package:material_ui/material_ui.dart';

import '../../core/theme.dart';
import '../../core/widgets.dart';
import '../../services/api.dart';
import '../../services/models.dart';
import '../../services/stores.dart';

const _title = TextStyle(fontSize: 23, height: 1.35, fontWeight: FontWeight.w700);

/// 한 탭의 오늘 정답률. 학습하기를 누르면 true를 돌려주고 닫힌다.
class ResultScreen extends StatefulWidget {
  const ResultScreen({super.key, required this.api, required this.track});

  final Api api;
  final Track track;

  @override
  State<ResultScreen> createState() => _ResultScreenState();
}

class _ResultScreenState extends State<ResultScreen> {
  late final _store = ResultStore(widget.api, widget.track)..reload();

  @override
  void dispose() {
    _store.dispose();
    super.dispose();
  }

  void _back() => Navigator.pop(context);

  void _openMistakes(List<Mistake> mistakes) => Navigator.push(
    context,
    MaterialPageRoute<void>(
      builder: (_) => _MistakesScreen(track: widget.track, mistakes: mistakes),
    ),
  );

  @override
  Widget build(BuildContext context) => Scaffold(
    body: SafeArea(
      child: ListenableBuilder(
        listenable: _store,
        builder: (context, _) {
          final track = widget.track;
          final title = '오늘의 ${track.label}';
          final result = _store.data;
          if (result == null) {
            return AppFrame(
              title: title,
              onBack: _back,
              onHome: _back,
              child: Waiting(failed: _store.failed, onRetry: _store.reload),
            );
          }
          final Result(:done, :target, :correct, :mistakes) = result;
          final graded = correct + mistakes.length;
          return AppFrame(
            title: title,
            onBack: _back,
            onHome: _back,
            action: FilledButton(
              onPressed: () => Navigator.pop(context, true),
              child: Text(done > 0 ? '이어서 학습하기' : '학습 시작하기'),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                if (_store.failed) OfflineNote(onRetry: _store.reload),
                KoText(title, style: _title),
                const SizedBox(height: 16),
                Center(
                  child: _Ring(correct: correct, done: graded),
                ),
                const SizedBox(height: 22),
                Row(
                  children: [
                    _Tally(label: '푼 문제', value: '$done / $target'),
                    _Tally(label: '정답', value: '$correct'),
                    _Tally(label: '오답', value: '${mistakes.length}'),
                  ],
                ),
                const SizedBox(height: 16),
                if (mistakes.isNotEmpty) ...[
                  OutlinedButton(
                    onPressed: () => _openMistakes(mistakes),
                    child: Text('오답 ${mistakes.length}개 보기'),
                  ),
                  const SizedBox(height: 14),
                ],
                KoText(
                  '틀리게 쓰거나 비워 둔 문제는 오답이에요. 같은 문제를 여러 번 풀면 오늘 처음 푼 결과로 세요.'
                  '${done > graded ? ' 채점하지 않은 ${done - graded}문제는 정답률에서 빠져요.' : ''}',
                  style: noteStyle,
                ),
              ],
            ),
          );
        },
      ),
    ),
  );
}

class _Ring extends StatelessWidget {
  const _Ring({required this.correct, required this.done});

  final int correct;
  final int done;

  @override
  Widget build(BuildContext context) {
    final percent = done == 0 ? 0 : (correct / done * 100).round();
    return Semantics(
      label: done == 0 ? '아직 채점한 문제가 없어요' : '정답률 $percent퍼센트',
      excludeSemantics: true,
      child: SizedBox.square(
        dimension: 210,
        child: Stack(
          alignment: Alignment.center,
          children: [
            SizedBox.square(
              dimension: 190,
              child: CircularProgressIndicator(
                value: percent / 100,
                strokeWidth: 20,
                color: AppColors.accent,
                backgroundColor: AppColors.track,
              ),
            ),
            Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                if (done > 0)
                  Text(
                    '$percent%',
                    style: const TextStyle(fontSize: 42, height: 1.1, fontWeight: FontWeight.w700),
                  ),
                Text(
                  done > 0 ? '정답률' : '아직 채점한\n문제가 없어요',
                  textAlign: TextAlign.center,
                  style: noteStyle,
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _Tally extends StatelessWidget {
  const _Tally({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) => Expanded(
    child: Column(
      children: [
        Text(label, style: noteStyle),
        Text(value, style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w700)),
      ],
    ),
  );
}

/// 오늘 틀린 문제 목록
class _MistakesScreen extends StatelessWidget {
  const _MistakesScreen({required this.track, required this.mistakes});

  final Track track;
  final List<Mistake> mistakes;

  @override
  Widget build(BuildContext context) {
    final title = '오늘의 ${track.label} 오답';
    return Scaffold(
      body: SafeArea(
        child: AppFrame(
          title: title,
          onBack: () => Navigator.pop(context),
          onHome: () => Navigator.popUntil(context, (route) => route.isFirst),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            spacing: 12,
            children: [
              KoText('$title ${mistakes.length}개', style: _title),
              for (final mistake in mistakes) _MistakeCard(mistake),
            ],
          ),
        ),
      ),
    );
  }
}

class _MistakeCard extends StatelessWidget {
  const _MistakeCard(this.mistake);

  final Mistake mistake;

  @override
  Widget build(BuildContext context) => CardBox(
    padding: const EdgeInsets.all(18),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (mistake.imageSrc case final src?)
          ClipRRect(
            borderRadius: BorderRadius.circular(10),
            child: AspectRatio(
              aspectRatio: 436 / 315,
              child: SvgPicture.network(
                '$apiUrl$src',
                fit: BoxFit.cover,
                semanticsLabel: mistake.imageAlt,
                placeholderBuilder: (_) => const ColoredBox(color: AppColors.track),
                errorBuilder: (_, _, _) => const ColoredBox(color: AppColors.track),
              ),
            ),
          )
        else
          KoText(
            mistake.prompt,
            style: const TextStyle(fontSize: 20, height: 1.4, fontWeight: FontWeight.w700),
          ),
        const SizedBox(height: 8),
        if (mistake.typed case final typed?) _line('내 답', typed, AppColors.muted),
        if (mistake.corrected case final corrected?) _line('고침', corrected, AppColors.ink),
        for (final (i, answer) in mistake.answers.indexed)
          _line(i == 0 ? '정답' : '', answer, AppColors.ink, bullet: mistake.answers.length > 1),
        if (mistake.note case final note?) KoText(note, style: noteStyle),
      ],
    ),
  );

  Widget _line(String label, String text, Color color, {bool bullet = false}) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 5),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        SizedBox(width: 48, child: Text(label, style: noteStyle)),
        if (bullet)
          const ExcludeSemantics(
            child: Padding(
              padding: EdgeInsets.only(right: 8),
              child: Text('•', style: TextStyle(fontSize: 18, height: 1.4)),
            ),
          ),
        Expanded(
          child: Text(
            text,
            style: TextStyle(fontSize: 18, height: 1.4, fontWeight: FontWeight.w600, color: color),
          ),
        ),
      ],
    ),
  );
}
