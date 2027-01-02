import 'package:material_ui/material_ui.dart';

import '../../core/widgets.dart';
import '../../services/models.dart';
import '../../services/stores.dart';

/// 구동사 목록. 고르면 그 구동사 카드를 바로 보여 준다.
class SenseList extends StatefulWidget {
  const SenseList({super.key, required this.stores});

  final Stores stores;

  @override
  State<SenseList> createState() => _SenseListState();
}

class _SenseListState extends State<SenseList> {
  late final _store = widget.stores.senses;

  @override
  void initState() {
    super.initState();
    _store.reload();
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: _store,
    builder: (context, _) => Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text('구동사 목록', style: TextStyle(fontSize: 17, fontWeight: FontWeight.w600)),
        if (_store.failed) OfflineNote(onRetry: _store.reload),
        for (final sense in _store.data ?? const <Sense>[])
          ListTile(
            contentPadding: EdgeInsets.zero,
            title: Text(sense.verb, style: const TextStyle(fontWeight: FontWeight.w600)),
            subtitle: Text(sense.meaning),
            trailing: sense.learned ? const Text('완료') : null,
            onTap: () {
              widget.stores.study[Track.exam]!.showSense(sense.id);
              Navigator.pop(context);
            },
          ),
      ],
    ),
  );
}
