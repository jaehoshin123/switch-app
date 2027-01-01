import 'package:material_ui/material_ui.dart';

import '../../core/theme.dart';
import '../../core/widgets.dart';
import '../../services/models.dart';
import '../../services/stores.dart';
import '../reset_progress.dart';
import '../study/study_screen.dart';

class LearnScreen extends StatefulWidget {
  const LearnScreen({super.key, required this.stores});

  final Stores stores;

  @override
  State<LearnScreen> createState() => _LearnScreenState();
}

class _LearnScreenState extends State<LearnScreen> {
  late final _store = widget.stores.senses;

  @override
  void initState() {
    super.initState();
    _store.reload();
  }

  void _startExam() {
    // 요청은 보낸 순서대로 처리되므로, 시험은 지금 것까지 학습한 상태로 열린다.
    _store.learnCurrent();
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      useRootNavigator: true,
      enableDrag: false,
      isDismissible: false,
      backgroundColor: Colors.white,
      clipBehavior: Clip.antiAlias,
      builder: (context) => SafeArea(
        top: false,
        child: SizedBox.expand(
          child: StudyScreen(
            stores: widget.stores,
            track: Track.exam,
            title: '활용 시험',
            onExit: () => Navigator.pop(context),
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: _store,
    builder: (context, _) {
      final senses = _store.data;
      if (senses == null || senses.isEmpty) {
        return AppFrame(
          title: '구동사',
          child: Waiting(failed: _store.failed || senses != null, onRetry: _store.reload),
        );
      }
      final sense = _store.current;
      final size = _store.currentSet.length;
      final seen = _store.seenInSet;
      return AppFrame(
        title: '구동사',
        settings: (_) => _LearnSettings(stores: widget.stores),
        action: Row(
          spacing: 8,
          children: [
            Expanded(
              child: OutlinedButton(
                onPressed: _store.index == 0 ? null : _store.previous,
                child: const Text('이전'),
              ),
            ),
            Expanded(
              flex: 2,
              child: FilledButton(onPressed: _store.next, child: const Text('다음')),
            ),
          ],
        ),
        child: Column(
          children: [
            if (_store.failed) OfflineNote(onRetry: _store.reload),
            if (seen == size)
              _ExamReady(size: size, onStart: _startExam)
            else
              ProgressHeader(
                label: '$size개를 보면 활용 시험',
                value: seen,
                max: size,
                semantics: '$size개 중 $seen번째',
              ),
            _SenseCard(sense: sense, position: _store.index + 1, onFavorite: _store.toggleFavorite),
          ],
        ),
      );
    },
  );
}

class _ExamReady extends StatelessWidget {
  const _ExamReady({required this.size, required this.onStart});

  final int size;
  final VoidCallback onStart;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(bottom: 16),
    child: Row(
      children: [
        Expanded(
          child: Text(
            '$size개를 모두 봤어요',
            style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600),
          ),
        ),
        FilledButton(
          onPressed: onStart,
          style: FilledButton.styleFrom(
            minimumSize: const Size(0, 48),
            backgroundColor: AppColors.accentSoft,
            foregroundColor: AppColors.accent,
            textStyle: const TextStyle(fontSize: 17, fontWeight: FontWeight.w700),
          ),
          child: const Text('활용 시험 보기'),
        ),
      ],
    ),
  );
}

class _SenseCard extends StatelessWidget {
  const _SenseCard({required this.sense, required this.position, required this.onFavorite});

  final Sense sense;
  final int position;
  final VoidCallback onFavorite;

  @override
  Widget build(BuildContext context) => CardBox(
    padding: const EdgeInsets.fromLTRB(20, 16, 20, 18),
    corner: FavoriteButton(on: sense.favorite, onPressed: onFavorite),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text('$position번째${sense.learned ? ' · 학습함' : ''}', style: noteStyle),
        const SizedBox(height: 18),
        SizedBox(
          width: double.infinity,
          child: Column(
            children: [
              Text(
                sense.verb,
                textAlign: TextAlign.center,
                style: const TextStyle(
                  fontSize: 40,
                  height: 1.15,
                  letterSpacing: -1.4,
                  fontWeight: FontWeight.w700,
                ),
              ),
              const SizedBox(height: 10),
              KoText(
                sense.meaning,
                textAlign: TextAlign.center,
                style: const TextStyle(fontSize: 21, fontWeight: FontWeight.w600),
              ),
              const SizedBox(height: 4),
              KoText(sense.usage, textAlign: TextAlign.center, style: noteStyle),
            ],
          ),
        ),
        const SizedBox(height: 28),
        for (final example in sense.examples) ...[
          const Divider(height: 1, color: AppColors.line),
          const SizedBox(height: 16),
          Text(
            example.en,
            style: const TextStyle(fontSize: 20, height: 1.4, fontWeight: FontWeight.w600),
          ),
          const SizedBox(height: 4),
          KoText(example.ko, style: const TextStyle(fontSize: 17, color: AppColors.muted)),
          const SizedBox(height: 16),
        ],
        const Divider(height: 1, color: AppColors.line),
        const SizedBox(height: 12),
        KoText(sense.separable ? '목적어를 가운데 넣을 수 있어요.' : '떼지 않고 붙여서 써요.', style: noteStyle),
      ],
    ),
  );
}

/// 구동사 목록에서 골라 바로 이동한다.
class _LearnSettings extends StatelessWidget {
  const _LearnSettings({required this.stores});

  final Stores stores;

  @override
  Widget build(BuildContext context) {
    final store = stores.senses;
    return ListenableBuilder(
      listenable: store,
      builder: (context, _) {
        final senses = store.data;
        if (senses == null) return const SizedBox(height: 200);
        return Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            for (final sense in senses)
              ListTile(
                contentPadding: EdgeInsets.zero,
                selected: sense.id == store.current.id,
                title: Text(sense.verb, style: const TextStyle(fontWeight: FontWeight.w600)),
                subtitle: Text(sense.meaning),
                trailing: sense.learned ? const Text('완료') : null,
                onTap: () {
                  store.show(sense.id);
                  Navigator.pop(context);
                },
              ),
            const SizedBox(height: 12),
            KoText('지금은 예시 콘텐츠 ${senses.length}개 의미만 들어 있고 아직 사람 검수를 받지 않았어요.', style: noteStyle),
            ResetProgress(stores: stores, onDone: store.reload),
          ],
        );
      },
    );
  }
}
