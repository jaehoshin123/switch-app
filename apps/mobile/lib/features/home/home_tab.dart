import 'package:material_ui/material_ui.dart';

import '../../core/theme.dart';
import '../../core/widgets.dart';
import '../../services/models.dart';
import '../../services/stores.dart';
import '../account/login_view.dart';
import 'month_calendar.dart';

const _labels = {
  Track.word: '영단어',
  Track.sentence: '문장 한영 전환',
  Track.exam: '구동사',
  Track.image: '이미지 전환',
};

/// 인사말, 오늘 할 양, 달력, 계정
class HomeTab extends StatefulWidget {
  const HomeTab({super.key, required this.stores, required this.onOpen});

  final Stores stores;
  final ValueChanged<Track> onOpen;

  @override
  State<HomeTab> createState() => _HomeTabState();
}

class _HomeTabState extends State<HomeTab> {
  late final _home = widget.stores.home;
  late final _account = widget.stores.account;

  @override
  void initState() {
    super.initState();
    _reload();
  }

  void _reload() {
    _home.reload();
    _account.reload();
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: Listenable.merge([_home, _account]),
    builder: (context, _) {
      final home = _home.data;
      final account = _account.data;
      final failed = _home.failed || _account.failed;
      if (home == null || account == null) {
        return AppFrame(
          title: '홈',
          child: Waiting(failed: failed, onRetry: _reload),
        );
      }
      final name = account.profile?.name;
      return AppFrame(
        title: '홈',
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            if (failed) OfflineNote(onRetry: _reload),
            KoText(
              name == null ? '안녕하세요' : '안녕하세요, $name님',
              style: const TextStyle(fontSize: 25, height: 1.35, fontWeight: FontWeight.w700),
            ),
            const SizedBox(height: 16),
            _TodayCard(today: home.today, onOpen: widget.onOpen),
            const SizedBox(height: 16),
            MonthCalendar(
              key: ValueKey(home.day.substring(0, 7)),
              api: widget.stores.api,
              home: home,
            ),
            const SizedBox(height: 16),
            Row(
              spacing: 8,
              children: [
                _Count(label: '지금까지 푼 문제', value: account.answered),
                _Count(label: '학습한 구동사 뜻', value: account.learned),
              ],
            ),
            const SizedBox(height: 16),
            _AccountBox(stores: widget.stores, account: account),
          ],
        ),
      );
    },
  );
}

class _TodayCard extends StatelessWidget {
  const _TodayCard({required this.today, required this.onOpen});

  final List<TodayTrack> today;
  final ValueChanged<Track> onOpen;

  @override
  Widget build(BuildContext context) {
    var done = 0, target = 0, reviews = 0, carried = 0;
    for (final t in today) {
      // 한 탭을 더 풀었다고 다른 탭을 한 것으로 치지 않는다.
      done += t.done < t.target ? t.done : t.target;
      target += t.target;
      reviews += t.reviews;
      carried += t.carried;
    }
    final plan = '새 문제 ${target - reviews}개${reviews > 0 ? ', 복습 $reviews개' : ''}예요.';
    return CardBox(
      padding: const EdgeInsets.all(18),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          ProgressHeader(
            label: '오늘 학습',
            value: done,
            max: target,
            semantics: '오늘 할 $target문제 가운데 $done문제',
          ),
          for (final t in today)
            InkWell(
              onTap: () => onOpen(t.track),
              child: Container(
                constraints: const BoxConstraints(minHeight: 50),
                decoration: const BoxDecoration(
                  border: Border(bottom: BorderSide(color: AppColors.line)),
                ),
                child: Row(
                  children: [
                    Expanded(child: Text(_labels[t.track]!, style: const TextStyle(fontSize: 17))),
                    if (t.done >= t.target)
                      const Text(
                        '완료',
                        style: TextStyle(
                          fontSize: 17,
                          fontWeight: FontWeight.w600,
                          color: AppColors.accent,
                        ),
                      )
                    else
                      Text('${t.done} / ${t.target}', style: const TextStyle(fontSize: 17)),
                    const Icon(Icons.chevron_right, color: AppColors.muted),
                  ],
                ),
              ),
            ),
          const SizedBox(height: 12),
          KoText(
            '${done >= target ? '오늘 할 양을 다 했어요.' : plan}'
            '${carried > 0 ? ' 전에 못 한 $carried개가 넘어왔어요.' : ''}',
            style: noteStyle,
          ),
        ],
      ),
    );
  }
}

class _AccountBox extends StatefulWidget {
  const _AccountBox({required this.stores, required this.account});

  final Stores stores;
  final Account account;

  @override
  State<_AccountBox> createState() => _AccountBoxState();
}

class _AccountBoxState extends State<_AccountBox> {
  String? _error;

  Future<void> _logout() async {
    final error = await widget.stores.account.logout();
    if (mounted) setState(() => _error = error);
  }

  void _login() => Navigator.push(
    context,
    MaterialPageRoute<void>(builder: (_) => LoginPage(store: widget.stores.account)),
  );

  @override
  Widget build(BuildContext context) {
    final profile = widget.account.profile;
    if (profile == null) {
      return CardBox(
        padding: const EdgeInsets.fromLTRB(18, 16, 18, 8),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const KoText(
              '지금 기록은 이 휴대폰에만 이어져요. 가입하면 계정에 저장돼요.',
              style: TextStyle(fontSize: 16, height: 1.5),
            ),
            TextButton(
              onPressed: _login,
              style: TextButton.styleFrom(padding: EdgeInsets.zero),
              child: const Text('로그인 · 회원가입'),
            ),
          ],
        ),
      );
    }
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        _Detail(label: '아이디', value: profile.username),
        _Detail(label: '이메일', value: profile.email),
        _Detail(label: '가입일', value: _date(profile.createdAt)),
        const SizedBox(height: 12),
        if (_error != null) FormError(_error!),
        TextButton(
          onPressed: _logout,
          style: TextButton.styleFrom(foregroundColor: AppColors.danger, padding: EdgeInsets.zero),
          child: const Text('로그아웃'),
        ),
      ],
    );
  }
}

String _date(DateTime date) => '${date.year}년 ${date.month}월 ${date.day}일';

class _Count extends StatelessWidget {
  const _Count({required this.label, required this.value});

  final String label;
  final int value;

  @override
  Widget build(BuildContext context) => Expanded(
    child: Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(color: AppColors.quiet, borderRadius: BorderRadius.circular(12)),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          KoText(label, style: noteStyle),
          Text('$value', style: const TextStyle(fontSize: 24, fontWeight: FontWeight.w700)),
        ],
      ),
    ),
  );
}

class _Detail extends StatelessWidget {
  const _Detail({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(vertical: 14),
    decoration: const BoxDecoration(
      border: Border(bottom: BorderSide(color: AppColors.line)),
    ),
    child: Row(
      spacing: 16,
      children: [
        Text(label, style: const TextStyle(fontSize: 16, color: AppColors.muted)),
        Expanded(
          child: Text(value, textAlign: TextAlign.end, style: const TextStyle(fontSize: 16)),
        ),
      ],
    ),
  );
}
