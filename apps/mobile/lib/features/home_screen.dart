import 'package:material_ui/material_ui.dart';

import '../core/icons.dart';
import '../core/theme.dart';
import '../services/models.dart';
import '../services/stores.dart';
import 'home/home_tab.dart';
import 'study/study_screen.dart';

const _tabs = [
  (label: '영단어', icon: AppIcon.word),
  (label: '문장 한영 전환', icon: AppIcon.swap),
  (label: '홈', icon: AppIcon.home),
  (label: '구동사', icon: AppIcon.speak),
  (label: '이미지 전환', icon: AppIcon.image),
];

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key, required this.stores});

  final Stores stores;

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  // 가운데 홈부터 연다.
  int _index = 2;

  static const _tabOf = {Track.word: 0, Track.sentence: 1, Track.exam: 3, Track.image: 4};

  void _select(int index) => setState(() => _index = index);

  Widget _study(Track track) => StudyScreen(
    key: ValueKey(track),
    stores: widget.stores,
    track: track,
    title: _tabs[_index].label,
    onHome: () => _select(2),
  );

  @override
  Widget build(BuildContext context) => Scaffold(
    body: SafeArea(
      bottom: false,
      child: switch (_index) {
        0 => _study(Track.word),
        1 => _study(Track.sentence),
        2 => HomeTab(stores: widget.stores, onOpen: (track) => _select(_tabOf[track]!)),
        3 => _study(Track.exam),
        _ => _study(Track.image),
      },
    ),
    bottomNavigationBar: _BottomNav(index: _index, onSelect: _select),
  );
}

class _BottomNav extends StatelessWidget {
  const _BottomNav({required this.index, required this.onSelect});

  final int index;
  final ValueChanged<int> onSelect;

  @override
  Widget build(BuildContext context) => DecoratedBox(
    decoration: const BoxDecoration(
      color: Colors.white,
      border: Border(top: BorderSide(color: AppColors.line)),
    ),
    child: SafeArea(
      top: false,
      child: MediaQuery.withClampedTextScaling(
        maxScaleFactor: 1.15,
        child: SizedBox(
          height: 80,
          child: Row(
            children: [
              for (final (i, tab) in _tabs.indexed)
                Expanded(
                  child: _NavItem(
                    label: tab.label,
                    icon: tab.icon,
                    selected: i == index,
                    ring: tab.icon == AppIcon.home,
                    onTap: () => onSelect(i),
                  ),
                ),
            ],
          ),
        ),
      ),
    ),
  );
}

class _NavItem extends StatelessWidget {
  const _NavItem({
    required this.label,
    required this.icon,
    required this.selected,
    required this.ring,
    required this.onTap,
  });

  final String label;
  final AppIcon icon;
  final bool selected;

  /// 홈은 이름 없이 큰 아이콘만 원 한가운데에 둔다.
  final bool ring;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final color = selected ? AppColors.accent : AppColors.muted;
    final content = Column(
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        AppIconView(icon, color: color),
        const SizedBox(height: 3),
        Text(
          label,
          maxLines: 1,
          softWrap: false,
          overflow: TextOverflow.visible,
          style: TextStyle(
            fontSize: 11.5,
            height: 1.2,
            letterSpacing: -.35,
            fontWeight: FontWeight.w600,
            color: color,
          ),
        ),
      ],
    );
    return Semantics(
      button: true,
      selected: selected,
      label: ring ? label : null,
      child: InkResponse(
        onTap: onTap,
        radius: 40,
        child: Center(
          child: ring
              ? Container(
                  width: 60,
                  height: 60,
                  alignment: Alignment.center,
                  decoration: BoxDecoration(
                    shape: BoxShape.circle,
                    color: selected ? AppColors.accentSoft : const Color(0xFFF3F6FB),
                    border: Border.all(
                      width: 1.5,
                      color: selected ? AppColors.accent : const Color(0xFFC3CCDB),
                    ),
                  ),
                  child: AppIconView(icon, size: 36, color: color),
                )
              : content,
        ),
      ),
    );
  }
}
