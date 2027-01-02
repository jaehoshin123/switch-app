import 'package:flutter_svg/flutter_svg.dart';
import 'package:material_ui/material_ui.dart';

import '../../core/compare.dart';
import '../../core/theme.dart';
import '../../core/widgets.dart';
import '../../services/api.dart';
import '../../services/models.dart';
import '../../services/stores.dart';

class StudyCardView extends StatelessWidget {
  const StudyCardView({super.key, required this.store, required this.card, required this.onSubmit});

  final StudyStore store;
  final StudyCard card;
  final VoidCallback onSubmit;

  @override
  Widget build(BuildContext context) {
    final answer = card.answer;
    final favorite = FavoriteButton(on: card.favorite, onPressed: store.toggleFavorite);
    final answers = answer == null ? null : _Answers(store: store, answer: answer, past: card.past);

    if (card.imageSrc != null) {
      return Column(
        children: [
          Stack(
            children: [
              ClipRRect(
                borderRadius: BorderRadius.circular(14),
                child: AspectRatio(
                  aspectRatio: 436 / 315,
                  child: SvgPicture.network(
                    '$apiUrl${card.imageSrc}',
                    fit: BoxFit.cover,
                    semanticsLabel: card.imageAlt,
                    placeholderBuilder: (_) => const ColoredBox(color: AppColors.track),
                    errorBuilder: (_, _, _) => const ColoredBox(
                      color: AppColors.track,
                      child: Center(child: Text('그림을 불러오지 못했어요.', style: noteStyle)),
                    ),
                  ),
                ),
              ),
              Positioned(
                top: 8,
                right: 8,
                child: Material(
                  color: Colors.white.withValues(alpha: .94),
                  shape: const CircleBorder(),
                  child: favorite,
                ),
              ),
            ],
          ),
          SizedBox(height: answers == null ? 24 : 16),
          answers ??
              KoText(
                card.prompt,
                textAlign: TextAlign.center,
                style: const TextStyle(fontSize: 21, fontWeight: FontWeight.w600),
              ),
        ],
      );
    }

    final typing = store.track == Track.word || store.track == Track.sentence;
    return CardBox(
      minHeight: promptCardHeight(context),
      corner: favorite,
      alignment: answers == null ? Alignment.center : null,
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Padding(
            padding: EdgeInsets.symmetric(vertical: answers == null ? 24 : 0),
            child: KoText(
              card.prompt,
              textAlign: TextAlign.center,
              style: TextStyle(
                fontSize: answers == null ? 32 : 24,
                height: 1.45,
                letterSpacing: -.8,
                fontWeight: FontWeight.w700,
              ),
            ),
          ),
          if (answers != null) const SizedBox(height: 20),
          answers ??
              (typing
                  ? _Draft(store: store, onSubmit: onSubmit)
                  : _Hints(card: card, onHint: store.hint)),
        ],
      ),
    );
  }
}

class _Draft extends StatelessWidget {
  const _Draft({required this.store, required this.onSubmit});

  final StudyStore store;
  final VoidCallback onSubmit;

  @override
  Widget build(BuildContext context) {
    final word = store.track == Track.word;
    return TextField(
      controller: store.draft,
      minLines: word ? 1 : 2,
      maxLines: word ? 1 : 4,
      maxLength: 300,
      autocorrect: false,
      enableSuggestions: false,
      keyboardType: TextInputType.text,
      textCapitalization: word ? TextCapitalization.none : TextCapitalization.sentences,
      textInputAction: TextInputAction.done,
      onSubmitted: (_) => onSubmit(),
      style: const TextStyle(fontSize: 19, height: 1.4),
      decoration: InputDecoration(
        counterText: '',
        hintText: word ? '영단어를 써 보세요 (선택)' : '영어로 써 보세요 (선택)',
      ),
    );
  }
}

class _Hints extends StatelessWidget {
  const _Hints({required this.card, required this.onHint});

  final StudyCard card;
  final VoidCallback onHint;

  @override
  Widget build(BuildContext context) => Column(
    spacing: 10,
    children: [
      if (card.learnedVerbs.isNotEmpty) ...[
        const Text('학습한 구동사', style: TextStyle(fontSize: 15, color: AppColors.muted)),
        Wrap(
          spacing: 8,
          runSpacing: 8,
          alignment: WrapAlignment.center,
          children: [
            for (final verb in card.learnedVerbs)
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 7),
                decoration: BoxDecoration(
                  color: AppColors.accentSoft,
                  borderRadius: BorderRadius.circular(9),
                ),
                child: Text(
                  verb,
                  style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w600),
                ),
              ),
          ],
        ),
      ],
      if (card.hint != null)
        Text(card.hint!, style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w700)),
      if (card.hintLevel < 2)
        TextButton(onPressed: onHint, child: Text(card.hintLevel == 0 ? '첫 글자 보기' : '구동사 보기')),
    ],
  );
}

class _Answers extends StatelessWidget {
  const _Answers({required this.store, required this.answer, required this.past});

  final StudyStore store;
  final Answer answer;
  final bool past;

  static const _heading = TextStyle(fontSize: 15, fontWeight: FontWeight.w600);
  static const _mark = TextStyle(backgroundColor: AppColors.accentSoft);

  @override
  Widget build(BuildContext context) {
    final typed = answer.typed;
    final word = store.track == Track.word;
    return Semantics(
      liveRegion: true,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          if (answer.verb != null) ...[
            Text.rich(
              TextSpan(
                children: [
                  TextSpan(
                    text: '${answer.verb}  ',
                    style: const TextStyle(
                      fontSize: 20,
                      fontWeight: FontWeight.w700,
                      color: AppColors.accent,
                    ),
                  ),
                  TextSpan(text: answer.meaning),
                ],
              ),
              style: const TextStyle(fontSize: 17),
            ),
            if (answer.form != null) KoText(answer.form!, style: noteStyle),
            if (!past)
              CheckboxListTile(
                value: store.usedTarget,
                onChanged: (value) => store.setUsedTarget(value ?? false),
                contentPadding: EdgeInsets.zero,
                controlAffinity: ListTileControlAffinity.leading,
                title: const Text('이 구동사를 써서 말했어요', style: TextStyle(fontSize: 17)),
              ),
          ],
          if (typed != null) ...[
            const Text('내 답', style: _heading),
            const SizedBox(height: 6),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
              decoration: BoxDecoration(
                color: AppColors.quiet,
                borderRadius: BorderRadius.circular(10),
              ),
              child: Text(typed, style: const TextStyle(fontSize: 19, height: 1.4)),
            ),
            const SizedBox(height: 16),
            const Text('정답', style: _heading),
            const SizedBox(height: 6),
          ],
          for (final text in answer.answers) _AnswerLine(text: text, typed: typed),
          if (typed != null)
            word
                ? KoText(
                    sameAsAny(answer.answers, typed) ? '정답과 같아요.' : '정답과 달라요. 철자를 비교해 보세요.',
                    style: noteStyle,
                  )
                : const Text.rich(
                    TextSpan(
                      children: [
                        TextSpan(text: '색칠한 단어', style: _mark),
                        TextSpan(text: '는 내 답에도 있어요.'),
                      ],
                    ),
                    style: noteStyle,
                  ),
          KoText(switch (store.track) {
            Track.word => '비슷한 뜻의 다른 단어도 있을 수 있어요.',
            Track.image => '이 밖에도 여러 가지로 표현할 수 있어요.',
            _ => '뜻이 통하면 다른 표현도 좋아요.',
          }, style: noteStyle),
        ],
      ),
    );
  }
}

class _AnswerLine extends StatelessWidget {
  const _AnswerLine({required this.text, required this.typed});

  final String text;
  final String? typed;

  @override
  Widget build(BuildContext context) => Container(
    margin: const EdgeInsets.only(bottom: 10),
    padding: const EdgeInsets.all(12),
    decoration: BoxDecoration(
      border: Border.all(color: AppColors.line),
      borderRadius: BorderRadius.circular(10),
    ),
    child: IntrinsicHeight(
      child: Row(
        children: [
          Container(
            width: 4,
            decoration: BoxDecoration(
              color: AppColors.accent,
              borderRadius: BorderRadius.circular(2),
            ),
          ),
          const SizedBox(width: 14),
          Expanded(
            child: Text.rich(
              TextSpan(
                children: typed == null
                    ? [TextSpan(text: text)]
                    : [
                        for (final (i, part) in matchWords(text, typed!).indexed) ...[
                          if (i > 0) const TextSpan(text: ' '),
                          TextSpan(text: part.word, style: part.same ? _Answers._mark : null),
                        ],
                      ],
              ),
              style: const TextStyle(fontSize: 19, height: 1.4, fontWeight: FontWeight.w600),
            ),
          ),
        ],
      ),
    ),
  );
}
