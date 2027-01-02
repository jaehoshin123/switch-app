import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import 'core/theme.dart';
import 'features/account_gate.dart';
import 'services/api.dart';
import 'services/stores.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  LicenseRegistry.addLicense(() async* {
    final license = await rootBundle.loadString('assets/fonts/LICENSE.txt');
    yield LicenseEntryWithLineBreaks(['Pretendard'], license);
  });
  runApp(SwitchApp(stores: Stores(Api())));
}

class SwitchApp extends StatelessWidget {
  const SwitchApp({super.key, required this.stores});

  final Stores stores;

  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'Switch',
    theme: appTheme,
    debugShowCheckedModeBanner: false,
    home: AccountGate(stores: stores),
  );
}
