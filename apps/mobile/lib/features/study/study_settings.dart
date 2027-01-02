import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import '../../core/theme.dart';
import '../../core/widgets.dart';
import '../../services/models.dart';
import '../../services/stores.dart';
import '../phrasal_verbs/sense_list.dart';
import '../reset_progress.dart';

class StudySettings extends StatelessWidget {
  const StudySettings({super.key, required this.stores, required this.store});

  final Stores stores;
  final StudyStore store;

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: store,
    builder: (context, _) {
      final study = store.data;
      if (study == null) return const SizedBox(height: 200);
      final filters = study.filters;
      final track = store.track;
      final exam = track == Track.exam;
      void change(String name, Object? value) => store.setFilters({name: value});

      return Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        spacing: 14,
        children: [
          if (exam)
            _Choices(
              label: '학습 모드',
              options: scopes,
              value: filters.scope,
              onChanged: (value) => change('scope', value),
            )
          else
            _Choices(
              label: '학습 모드',
              options: modes,
              value: filters.mode,
              onChanged: (value) => change('mode', value),
            ),
          _Select<String>(
            label: '주제',
            value: filters.topic,
            options: {for (final topic in study.topics) topic: topic},
            onChanged: (value) => change('topic', value),
          ),
          _Select<int>(
            label: '난이도',
            value: filters.difficulty,
            options: const {1: '쉬움', 2: '보통', 3: '어려움'},
            onChanged: (value) => change('difficulty', value),
          ),
          if (track == Track.word || track == Track.sentence)
            _Select<String>(
              label: track == Track.word ? '품사' : '문장 구조',
              value: filters.pattern,
              options: {for (final pattern in study.patterns) pattern: pattern},
              onChanged: (value) => change('pattern', value),
            ),
          if (!exam) ...[
            _Field(
              label: '즐겨찾기만 보기',
              child: Switch(
                value: filters.favoritesOnly,
                onChanged: (value) => change('favoritesOnly', value),
              ),
            ),
          ],
          _NumberField(
            key: ValueKey('goal-${filters.goal}'),
            label: '하루 새 문제 수',
            value: filters.goal,
            min: 1,
            max: 1000,
            onChanged: (value) => change('goal', value),
          ),
          const KoText('복습할 문제는 여기에 더해져요. 못 한 새 문제는 다음 날로 넘어가요.', style: noteStyle),
          if (!exam && filters.mode == 'mixed')
            _NumberField(
              key: ValueKey('ratio-${filters.reviewRatio}'),
              label: '복습 비율(%)',
              value: filters.reviewRatio,
              min: 0,
              max: 100,
              onChanged: (value) => change('reviewRatio', value),
            ),
          KoText('남은 신규 ${study.freshCount}개, 지금 복습할 표현 ${study.dueCount}개', style: noteStyle),
          KoText(
            '지금은 예시 콘텐츠 ${study.total}${track == Track.word ? '단어' : '문제'}만 들어 있고 '
            '아직 사람 검수를 받지 않았어요.',
            style: noteStyle,
          ),
          if (exam) SenseList(stores: stores),
          ResetProgress(stores: stores, onDone: store.reload),
        ],
      );
    },
  );
}

class _Choices extends StatelessWidget {
  const _Choices({
    required this.label,
    required this.options,
    required this.value,
    required this.onChanged,
  });

  final String label;
  final Map<String, String> options;
  final String value;
  final ValueChanged<String> onChanged;

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    spacing: 8,
    children: [
      Text(label, style: const TextStyle(fontSize: 15, color: AppColors.muted)),
      Wrap(
        spacing: 8,
        runSpacing: 4,
        children: [
          for (final MapEntry(:key, value: text) in options.entries)
            ChoiceChip(
              label: Text(text),
              selected: key == value,
              showCheckmark: false,
              selectedColor: AppColors.accentSoft,
              onSelected: (_) => onChanged(key),
            ),
        ],
      ),
    ],
  );
}

class _Field extends StatelessWidget {
  const _Field({required this.label, required this.child});

  final String label;
  final Widget child;

  @override
  Widget build(BuildContext context) => Row(
    children: [
      Expanded(child: Text(label, style: const TextStyle(fontSize: 17))),
      child,
    ],
  );
}

class _Select<T> extends StatelessWidget {
  const _Select({
    required this.label,
    required this.value,
    required this.options,
    required this.onChanged,
  });

  final String label;
  final T? value;
  final Map<T, String> options;
  final ValueChanged<T?> onChanged;

  @override
  Widget build(BuildContext context) => _Field(
    label: label,
    child: DropdownButton<T?>(
      value: options.containsKey(value) ? value : null,
      // null은 전체를 뜻한다.
      items: [
        DropdownMenuItem<T?>(value: null, child: const Text('전체')),
        for (final MapEntry(:key, value: text) in options.entries)
          DropdownMenuItem<T?>(value: key, child: Text(text)),
      ],
      onChanged: onChanged,
    ),
  );
}

class _NumberField extends StatefulWidget {
  const _NumberField({
    super.key,
    required this.label,
    required this.value,
    required this.min,
    required this.max,
    required this.onChanged,
  });

  final String label;
  final int value;
  final int min;
  final int max;
  final ValueChanged<int> onChanged;

  @override
  State<_NumberField> createState() => _NumberFieldState();
}

class _NumberFieldState extends State<_NumberField> {
  late final _text = TextEditingController(text: '${widget.value}');

  void _commit() {
    final number = (int.tryParse(_text.text) ?? widget.value).clamp(widget.min, widget.max);
    _text.text = '$number';
    if (number != widget.value) widget.onChanged(number);
  }

  @override
  void dispose() {
    _text.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => _Field(
    label: widget.label,
    child: SizedBox(
      width: 96,
      child: Focus(
        onFocusChange: (focused) {
          if (!focused) _commit();
        },
        child: TextField(
          controller: _text,
          keyboardType: TextInputType.number,
          inputFormatters: [
            FilteringTextInputFormatter.digitsOnly,
            LengthLimitingTextInputFormatter(4),
          ],
          textAlign: TextAlign.end,
          onTapOutside: (_) => FocusManager.instance.primaryFocus?.unfocus(),
        ),
      ),
    ),
  );
}
