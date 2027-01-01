import 'package:material_ui/material_ui.dart';

import '../../core/theme.dart';
import '../../core/widgets.dart';
import '../../services/models.dart';
import '../../services/stores.dart';
import 'login_view.dart';

/// 로그인하지 않았으면 로그인 화면, 로그인했으면 마이페이지
class AccountTab extends StatefulWidget {
  const AccountTab({super.key, required this.stores});

  final Stores stores;

  @override
  State<AccountTab> createState() => _AccountTabState();
}

class _AccountTabState extends State<AccountTab> {
  late final _store = widget.stores.account;
  String? _error;

  @override
  void initState() {
    super.initState();
    _store.reload();
  }

  Future<void> _logout() async {
    final error = await _store.logout();
    if (mounted) setState(() => _error = error);
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: _store,
    builder: (context, _) {
      final account = _store.data;
      if (account == null) {
        return AppFrame(
          title: '마이페이지',
          child: Waiting(failed: _store.failed, onRetry: _store.reload),
        );
      }
      final profile = account.profile;
      if (profile == null) return LoginView(store: _store, account: account);
      return AppFrame(
        title: '마이페이지',
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            if (_store.failed) OfflineNote(onRetry: _store.reload),
            _ProfileHeader(profile: profile),
            const SizedBox(height: 24),
            Row(
              spacing: 8,
              children: [
                _Count(label: '지금까지 푼 문제', value: account.answered),
                _Count(label: '학습한 구동사 뜻', value: account.learned),
              ],
            ),
            const SizedBox(height: 16),
            _Detail(label: '아이디', value: profile.username),
            _Detail(label: '이메일', value: profile.email),
            _Detail(label: '가입일', value: _date(profile.createdAt)),
            const SizedBox(height: 12),
            if (_error != null) FormError(_error!),
            TextButton(
              onPressed: _logout,
              style: TextButton.styleFrom(
                foregroundColor: AppColors.danger,
                padding: EdgeInsets.zero,
              ),
              child: const Text('로그아웃'),
            ),
          ],
        ),
      );
    },
  );
}

String _date(DateTime date) => '${date.year}년 ${date.month}월 ${date.day}일';

class _ProfileHeader extends StatelessWidget {
  const _ProfileHeader({required this.profile});

  final Profile profile;

  @override
  Widget build(BuildContext context) => Row(
    spacing: 16,
    children: [
      ExcludeSemantics(
        child: CircleAvatar(
          radius: 30,
          backgroundColor: AppColors.accentSoft,
          foregroundColor: AppColors.accent,
          child: Text(
            profile.name.characters.first,
            style: const TextStyle(fontSize: 24, fontWeight: FontWeight.w700),
          ),
        ),
      ),
      Expanded(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(profile.name, style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w700)),
            Text(profile.email, style: noteStyle),
          ],
        ),
      ),
    ],
  );
}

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
