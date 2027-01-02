import 'package:material_ui/material_ui.dart';

import '../core/widgets.dart';
import '../services/stores.dart';
import 'account/login_view.dart';
import 'home_screen.dart';

/// 로그인 전에는 로그인 화면만, 로그인하면 앱을 보여 준다.
class AccountGate extends StatefulWidget {
  const AccountGate({super.key, required this.stores});

  final Stores stores;

  @override
  State<AccountGate> createState() => _AccountGateState();
}

class _AccountGateState extends State<AccountGate> {
  late final _store = widget.stores.account;

  @override
  void initState() {
    super.initState();
    _store.reload();
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: _store,
    builder: (context, _) {
      final account = _store.data;
      if (account?.profile != null) return HomeScreen(stores: widget.stores);
      return Scaffold(
        body: SafeArea(
          child: account == null
              ? AppFrame(
                  title: 'Switch',
                  child: Waiting(failed: _store.failed, onRetry: _store.reload),
                )
              : LoginView(store: _store, account: account),
        ),
      );
    },
  );
}
