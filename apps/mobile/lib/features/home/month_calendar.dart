import 'package:material_ui/material_ui.dart';

import '../../core/theme.dart';
import '../../core/widgets.dart';
import '../../services/api.dart';
import '../../services/models.dart';
import '../../services/stores.dart';

/// 그날 할 양을 얼마나 했는지 보여 주는 한 달 달력
class MonthCalendar extends StatefulWidget {
  const MonthCalendar({super.key, required this.api, required this.home});

  final Api api;

  /// 이번 달 기록
  final Home home;

  @override
  State<MonthCalendar> createState() => _MonthCalendarState();
}

class _MonthCalendarState extends State<MonthCalendar> {
  late final _today = DateTime.parse(widget.home.day);
  late DateTime _month = DateTime(_today.year, _today.month);
  late String? _picked = widget.home.day;

  /// 지난달을 볼 때만 따로 받는다.
  HomeStore? _other;

  void _move(int by) {
    _other?.dispose();
    setState(() {
      _month = DateTime(_month.year, _month.month + by);
      final current = _isCurrent;
      _picked = current ? widget.home.day : null;
      _other = current ? null : (HomeStore(widget.api, _key(_month).substring(0, 7))..reload());
    });
  }

  bool get _isCurrent => _month.year == _today.year && _month.month == _today.month;

  static String _key(DateTime date) =>
      '${date.year}-${'${date.month}'.padLeft(2, '0')}-${'${date.day}'.padLeft(2, '0')}';

  @override
  void dispose() {
    _other?.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final other = _other;
    return other == null
        ? _card(widget.home.days)
        : ListenableBuilder(
            listenable: other,
            builder: (context, _) => _card(other.data?.days ?? const {}, other),
          );
  }

  Widget _card(Map<String, DayRecord> days, [HomeStore? other]) {
    final blanks = _month.weekday % 7;
    final length = DateTime(_month.year, _month.month + 1, 0).day;
    final cells = [
      for (var i = 0; i < blanks; i++) null,
      for (var day = 1; day <= length; day++) DateTime(_month.year, _month.month, day),
    ];
    while (cells.length % 7 != 0) {
      cells.add(null);
    }
    final studied = days.values.where((d) => d.solved > 0).length;
    final full = days.values.where((d) => d.level == DayLevel.full).length;
    return CardBox(
      padding: const EdgeInsets.fromLTRB(14, 8, 14, 16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              IconButton(
                tooltip: '이전 달',
                onPressed: () => _move(-1),
                icon: const Icon(Icons.chevron_left),
              ),
              Expanded(
                child: Text(
                  '${_month.year}년 ${_month.month}월',
                  textAlign: TextAlign.center,
                  style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700),
                ),
              ),
              IconButton(
                tooltip: '다음 달',
                onPressed: _isCurrent ? null : () => _move(1),
                icon: const Icon(Icons.chevron_right),
              ),
            ],
          ),
          if (other != null && other.failed) OfflineNote(onRetry: other.reload),
          ExcludeSemantics(
            child: Row(
              children: [
                for (final name in const ['일', '월', '화', '수', '목', '금', '토'])
                  Expanded(
                    child: Text(
                      name,
                      textAlign: TextAlign.center,
                      style: const TextStyle(fontSize: 14, color: AppColors.muted),
                    ),
                  ),
              ],
            ),
          ),
          const SizedBox(height: 4),
          for (var week = 0; week < cells.length; week += 7)
            Row(
              children: [
                for (final date in cells.sublist(week, week + 7))
                  Expanded(
                    child: SizedBox(height: 46, child: date == null ? null : _day(date, days)),
                  ),
              ],
            ),
          const SizedBox(height: 10),
          KoText(_detail(days), style: const TextStyle(fontSize: 16, height: 1.5)),
          const SizedBox(height: 6),
          Wrap(
            spacing: 18,
            runSpacing: 4,
            children: [
              _Legend(color: AppColors.accentSoft, text: '학습한 날 $studied일'),
              _Legend(color: AppColors.accent, text: '목표 완료 $full일'),
            ],
          ),
        ],
      ),
    );
  }

  Widget _day(DateTime date, Map<String, DayRecord> days) {
    final key = _key(date);
    final level = days[key]?.level ?? DayLevel.none;
    final future = key.compareTo(widget.home.day) > 0;
    final today = key == widget.home.day;
    final state = switch (level) {
      DayLevel.none => '학습 안 함',
      DayLevel.some => '학습함',
      DayLevel.full => '목표 완료',
    };
    return Semantics(
      button: !future,
      selected: _picked == key,
      label: '${date.month}월 ${date.day}일, $state',
      excludeSemantics: true,
      onTap: future ? null : () => setState(() => _picked = key),
      child: InkResponse(
        onTap: future ? null : () => setState(() => _picked = key),
        radius: 22,
        child: Center(
          child: Container(
            width: 40,
            height: 40,
            alignment: Alignment.center,
            decoration: BoxDecoration(
              shape: BoxShape.circle,
              color: switch (level) {
                DayLevel.none => null,
                DayLevel.some => AppColors.accentSoft,
                DayLevel.full => AppColors.accent,
              },
              border: _picked == key
                  ? Border.all(color: AppColors.ink, width: 2)
                  : today
                  ? Border.all(color: AppColors.accent, width: 1.5)
                  : null,
            ),
            child: MediaQuery.withClampedTextScaling(
              maxScaleFactor: 1.3,
              child: Text(
                '${date.day}',
                style: TextStyle(
                  fontSize: 16,
                  fontWeight: today ? FontWeight.w700 : null,
                  color: level == DayLevel.full
                      ? Colors.white
                      : future
                      ? AppColors.inputLine
                      : AppColors.ink,
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }

  String _detail(Map<String, DayRecord> days) {
    final picked = _picked;
    if (picked == null) return '날짜를 누르면 그날 기록을 볼 수 있어요';
    final date = DateTime.parse(picked);
    final day = days[picked];
    final label = '${date.month}월 ${date.day}일';
    if (day == null || day.solved == 0) return '$label 푼 문제가 없어요';
    final goal = day.target > 0 ? ' · 목표 ${day.done}/${day.target}' : '';
    return '$label ${day.solved}문제 풀었어요$goal';
  }
}

class _Legend extends StatelessWidget {
  const _Legend({required this.color, required this.text});

  final Color color;
  final String text;

  @override
  Widget build(BuildContext context) => Row(
    mainAxisSize: MainAxisSize.min,
    spacing: 6,
    children: [
      Container(
        width: 14,
        height: 14,
        decoration: BoxDecoration(shape: BoxShape.circle, color: color),
      ),
      Text(text, style: noteStyle),
    ],
  );
}
