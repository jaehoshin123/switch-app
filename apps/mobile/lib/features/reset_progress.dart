import 'package:material_ui/material_ui.dart';

import '../core/theme.dart';
import '../services/stores.dart';

class ResetProgress extends StatelessWidget {
  const ResetProgress({super.key, required this.stores, required this.onDone});

  final Stores stores;
  final VoidCallback onDone;

  Future<void> _ask(BuildContext context) async {
    final messenger = ScaffoldMessenger.of(context);
    final navigator = Navigator.of(context);
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('학습 기록 초기화'),
        content: const Text('모든 탭의 학습 기록, 즐겨찾기, 설정이 모두 지워지고 되돌릴 수 없어요.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('취소')),
          TextButton(
            onPressed: () => Navigator.pop(context, true),
            style: TextButton.styleFrom(foregroundColor: AppColors.danger),
            child: const Text('모두 지우기'),
          ),
        ],
      ),
    );
    if (confirmed != true) return;
    final done = await stores.resetProgress();
    if (done) onDone();
    navigator.pop();
    messenger.showSnackBar(
      SnackBar(content: Text(done ? '학습 기록을 지웠어요.' : '지우지 못했어요. 서버 연결을 확인해 주세요.')),
    );
  }

  @override
  Widget build(BuildContext context) => TextButton(
    onPressed: () => _ask(context),
    style: TextButton.styleFrom(foregroundColor: AppColors.danger, padding: EdgeInsets.zero),
    child: const Text('학습 기록 초기화'),
  );
}
