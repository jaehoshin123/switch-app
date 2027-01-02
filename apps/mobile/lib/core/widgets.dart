import 'package:material_ui/material_ui.dart';

import 'icons.dart';
import 'theme.dart';

/// 한국어를 단어 중간에서 줄바꿈하지 않는 글
class KoText extends StatelessWidget {
  const KoText(this.text, {super.key, this.style, this.textAlign});

  final String text;
  final TextStyle? style;
  final TextAlign? textAlign;

  static final _inWord = RegExp(r'(?<=\S)(?=\S)', unicode: true);

  @override
  Widget build(BuildContext context) => Text(
    text.replaceAll(_inWord, '\u2060'),
    semanticsLabel: text,
    style: style,
    textAlign: textAlign,
  );
}

/// 모든 탭이 함께 쓰는 틀: 로고, 스크롤되는 본문, 고정된 버튼 영역, 설정 창
class AppFrame extends StatelessWidget {
  const AppFrame({
    super.key,
    required this.title,
    required this.child,
    this.action,
    this.settings,
    this.onHome,
    this.onBack,
    this.onClose,
  });

  final String title;
  final Widget child;
  final Widget? action;

  /// 없으면 설정 버튼을 감춘다.
  final WidgetBuilder? settings;

  /// 로고를 누르면 홈으로 간다. 이미 홈이면 비워 둔다.
  final VoidCallback? onHome;

  /// 없으면 뒤로 버튼을 감춘다.
  final VoidCallback? onBack;

  /// 겹쳐 뜬 창이면 닫는 동작. 로고 대신 제목과 나가기 버튼을 보여 준다.
  final VoidCallback? onClose;

  @override
  Widget build(BuildContext context) => Column(
    children: [
      SizedBox(
        height: 60,
        width: double.infinity,
        child: Stack(
          alignment: Alignment.center,
          children: [
            // 탭 이름은 화면 낭독기에만 읽힌다. 지금 위치는 하단 탭이 알려 준다.
            if (onClose != null)
              Semantics(
                header: true,
                child: Text(
                  title,
                  style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700),
                ),
              )
            else ...[
              Semantics(header: true, label: title, child: const SizedBox.shrink()),
              Semantics(
                button: onHome != null,
                label: onHome != null ? 'Switch 홈으로' : 'Switch',
                excludeSemantics: true,
                onTap: onHome,
                child: InkWell(
                  onTap: onHome,
                  borderRadius: BorderRadius.circular(12),
                  child: const Padding(
                    padding: EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                    child: Text(
                      'Switch',
                      style: TextStyle(
                        fontSize: 23,
                        fontWeight: FontWeight.w700,
                        color: AppColors.brand,
                      ),
                    ),
                  ),
                ),
              ),
            ],
            if (onBack != null)
              Positioned(
                left: 6,
                child: IconButton(
                  tooltip: '뒤로',
                  onPressed: onBack,
                  icon: const Icon(Icons.arrow_back, color: AppColors.ink),
                ),
              ),
            if (onClose != null)
              Positioned(
                left: 6,
                child: TextButton.icon(
                  onPressed: onClose,
                  style: TextButton.styleFrom(foregroundColor: AppColors.ink),
                  icon: const Icon(Icons.close),
                  label: const Text('나가기'),
                ),
              ),
            if (settings != null)
              Positioned(
                right: 6,
                child: IconButton(
                  tooltip: '필터와 설정',
                  onPressed: () => _openSettings(context, settings!),
                  icon: const AppIconView(AppIcon.sliders, size: 24, color: AppColors.muted),
                ),
              ),
          ],
        ),
      ),
      Expanded(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(pagePadding, 2, pagePadding, 16),
          child: child,
        ),
      ),
      if (action != null)
        Padding(padding: const EdgeInsets.fromLTRB(pagePadding, 4, pagePadding, 18), child: action),
    ],
  );
}

void _openSettings(BuildContext context, WidgetBuilder builder) => showModalBottomSheet<void>(
  context: context,
  isScrollControlled: true,
  useSafeArea: true,
  useRootNavigator: true,
  backgroundColor: Colors.white,
  constraints: BoxConstraints(maxHeight: MediaQuery.sizeOf(context).height * .85),
  builder: (context) => Padding(
    padding: EdgeInsets.only(bottom: MediaQuery.viewInsetsOf(context).bottom),
    child: Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(pagePadding, 12, 8, 4),
          child: Row(
            children: [
              const Expanded(
                child: Text('필터와 설정', style: TextStyle(fontSize: 20, fontWeight: FontWeight.w700)),
              ),
              IconButton(
                tooltip: '닫기',
                onPressed: () => Navigator.pop(context),
                icon: const Icon(Icons.close, color: AppColors.muted),
              ),
            ],
          ),
        ),
        Flexible(
          child: SingleChildScrollView(
            padding: const EdgeInsets.fromLTRB(pagePadding, 4, pagePadding, 24),
            child: builder(context),
          ),
        ),
      ],
    ),
  ),
);

/// 카드 왼쪽 위에서 처음 보는 것과 복습을 나눠 알려 준다.
class SeenTag extends StatelessWidget {
  const SeenTag({super.key, required this.seen, required this.noun});

  final bool seen;
  final String noun;

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
    decoration: BoxDecoration(
      color: seen ? AppColors.accentSoft : AppColors.quiet,
      borderRadius: BorderRadius.circular(8),
    ),
    child: Text(
      seen ? '복습' : '새로운 $noun',
      style: TextStyle(
        fontSize: 14,
        fontWeight: FontWeight.w600,
        color: seen ? AppColors.accent : AppColors.muted,
      ),
    ),
  );
}

/// 테두리 카드. 왼쪽 위에 표시를, 오른쪽 위에 즐겨찾기 같은 버튼을 둘 수 있다.
class CardBox extends StatelessWidget {
  const CardBox({
    super.key,
    required this.child,
    this.tag,
    this.corner,
    this.minHeight = 0,
    this.padding = const EdgeInsets.fromLTRB(20, 52, 20, 20),
    this.alignment,
  });

  final Widget child;
  final Widget? tag;
  final Widget? corner;
  final double minHeight;
  final EdgeInsets padding;
  final AlignmentGeometry? alignment;

  @override
  Widget build(BuildContext context) => Stack(
    children: [
      Container(
        width: double.infinity,
        constraints: BoxConstraints(minHeight: minHeight),
        padding: padding,
        alignment: alignment,
        decoration: BoxDecoration(
          border: Border.all(color: AppColors.line),
          borderRadius: BorderRadius.circular(14),
        ),
        child: child,
      ),
      if (tag != null) Positioned(top: 12, left: 12, child: tag!),
      if (corner != null) Positioned(top: 4, right: 4, child: corner!),
    ],
  );
}

/// 문제 카드의 최소 높이. 화면을 따라 끝없이 늘어나지 않는다.
double promptCardHeight(BuildContext context) =>
    (MediaQuery.sizeOf(context).height - 400).clamp(0, 280).toDouble();

class FavoriteButton extends StatelessWidget {
  const FavoriteButton({super.key, required this.on, required this.onPressed});

  final bool on;
  final VoidCallback onPressed;

  @override
  Widget build(BuildContext context) => IconButton(
    tooltip: '즐겨찾기',
    isSelected: on,
    onPressed: onPressed,
    icon: const Icon(Icons.star_border_rounded, color: AppColors.muted),
    selectedIcon: const Icon(Icons.star_rounded, color: AppColors.accent),
  );
}

class ProgressHeader extends StatelessWidget {
  const ProgressHeader({
    super.key,
    required this.label,
    required this.value,
    required this.max,
    required this.semantics,
  });

  final String label;
  final int value;
  final int max;
  final String semantics;

  @override
  Widget build(BuildContext context) => Column(
    children: [
      Row(
        children: [
          Expanded(
            child: Text(label, style: const TextStyle(fontSize: 15, color: AppColors.muted)),
          ),
          Text.rich(
            TextSpan(
              children: [
                TextSpan(
                  text: '$value',
                  style: const TextStyle(fontWeight: FontWeight.w600),
                ),
                TextSpan(text: ' / ${grouped(max)}'),
              ],
            ),
            semanticsLabel: semantics,
            style: const TextStyle(fontSize: 17),
          ),
        ],
      ),
      const SizedBox(height: 10),
      ExcludeSemantics(
        child: LinearProgressIndicator(
          value: max <= 0 ? 0 : (value / max).clamp(0, 1).toDouble(),
          minHeight: 10,
          borderRadius: BorderRadius.circular(5),
          backgroundColor: AppColors.track,
        ),
      ),
      const SizedBox(height: 24),
    ],
  );
}

String grouped(int n) => '$n'.replaceAllMapped(RegExp(r'(?<=\d)(?=(\d{3})+$)'), (_) => ',');

/// 아직 받은 데이터가 없을 때
class Waiting extends StatelessWidget {
  const Waiting({super.key, required this.failed, required this.onRetry});

  final bool failed;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) => CardBox(
    minHeight: promptCardHeight(context),
    alignment: Alignment.center,
    child: failed
        ? MessageAction(message: '서버에 연결하지 못했어요.', action: '다시 시도', onPressed: onRetry)
        : const CircularProgressIndicator(),
  );
}

class MessageAction extends StatelessWidget {
  const MessageAction({super.key, required this.message, this.action, this.onPressed});

  final String message;
  final String? action;
  final VoidCallback? onPressed;

  @override
  Widget build(BuildContext context) => Column(
    mainAxisSize: MainAxisSize.min,
    children: [
      KoText(
        message,
        textAlign: TextAlign.center,
        style: const TextStyle(fontSize: 19, height: 1.5),
      ),
      if (action != null) ...[
        const SizedBox(height: 12),
        TextButton(onPressed: onPressed, child: Text(action!)),
      ],
    ],
  );
}

/// 화면은 있지만 방금 요청이 실패했을 때
class OfflineNote extends StatelessWidget {
  const OfflineNote({super.key, required this.onRetry});

  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) => Semantics(
    liveRegion: true,
    child: Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Row(
        children: [
          const Expanded(
            child: KoText('서버에 연결하지 못했어요. 방금 한 동작이 저장되지 않았을 수 있어요.', style: noteStyle),
          ),
          TextButton(onPressed: onRetry, child: const Text('다시 연결')),
        ],
      ),
    ),
  );
}

/// 이전은 좁게, 다음은 넓게 놓은 버튼 줄
class StepButtons extends StatelessWidget {
  const StepButtons({super.key, required this.onPrevious, this.onAgain, this.next, this.onNext});

  /// 없으면 이전 버튼을 누를 수 없다.
  final VoidCallback? onPrevious;

  /// 없으면 다시 버튼을 감춘다.
  final VoidCallback? onAgain;

  /// 없으면 이전 버튼만 보여 준다.
  final String? next;
  final VoidCallback? onNext;

  @override
  Widget build(BuildContext context) => Row(
    spacing: 8,
    children: [
      Expanded(
        child: OutlinedButton(
          onPressed: onPrevious,
          style: OutlinedButton.styleFrom(padding: EdgeInsets.zero),
          child: const Text('이전'),
        ),
      ),
      if (onAgain != null)
        Expanded(
          child: OutlinedButton(
            onPressed: onAgain,
            style: OutlinedButton.styleFrom(padding: EdgeInsets.zero),
            child: const Text('다시'),
          ),
        ),
      if (next != null)
        Expanded(
          flex: 2,
          child: FilledButton(onPressed: onNext, child: Text(next!)),
        ),
    ],
  );
}
