import 'package:flutter_svg/flutter_svg.dart';
import 'package:material_ui/material_ui.dart';

/// 웹의 icons.tsx와 같은 그림
enum AppIcon {
  word('M2.5 18 7.5 6l5 12M4.2 14h6.600M18 11a3.5 3.5 0 1 0 0 7 3.5 3.5 0 0 0 0-7ZM21.5 11v7'),
  swap('M4 8h15m-4-4 4 4-4 4M20 16H5m4-4-4 4 4 4'),
  speak(
    'M9 4.2a3.7 3.7 0 1 0 0 7.4 3.7 3.7 0 0 0 0-7.4ZM2.3 20c.5-3.5 3-5.5 6.7-5.5s6.2 2 6.7 5.5'
    'M15.8 5.3a4.3 4.3 0 0 1 0 5.2M18.7 3a8 8 0 0 1 0 9.8',
  ),
  image(
    'M5 4h14a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2Z'
    'M8.5 7.5a1.5 1.5 0 1 0 0 3 1.5 1.5 0 0 0 0-3ZM3.5 18l6-5.5 3 2.5 4-4.5 4.5 5',
  ),
  home('M3.5 11 12 4l8.5 7M5.5 9.5V19a1 1 0 0 0 1 1h11a1 1 0 0 0 1-1V9.5M10 20v-5.5h4V20'),
  user('M12 3.5a4 4 0 1 0 0 8 4 4 0 0 0 0-8ZM4.2 20.5c.6-3.8 3.6-6 7.8-6s7.2 2.2 7.8 6'),
  sliders(
    'M4 7h9m4 0h3M4 17h3m4 0h9M15 4.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5Z'
    'M9 14.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5Z',
  );

  const AppIcon(this.path);

  final String path;
}

class AppIconView extends StatelessWidget {
  const AppIconView(this.icon, {super.key, this.size = 28, required this.color});

  final AppIcon icon;
  final double size;
  final Color color;

  @override
  Widget build(BuildContext context) => SvgPicture.string(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#000" '
    'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="${icon.path}"/></svg>',
    width: size,
    height: size,
    excludeFromSemantics: true,
    colorFilter: ColorFilter.mode(color, BlendMode.srcIn),
  );
}
