import 'package:material_ui/material_ui.dart';

import '../../core/theme.dart';
import '../../core/widgets.dart';
import '../../services/models.dart';

class SenseCard extends StatelessWidget {
  const SenseCard({super.key, required this.sense, required this.onFavorite});

  final Sense sense;
  final VoidCallback onFavorite;

  @override
  Widget build(BuildContext context) => CardBox(
    padding: const EdgeInsets.fromLTRB(20, 16, 20, 18),
    corner: FavoriteButton(on: sense.favorite, onPressed: onFavorite),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(sense.learned ? '학습함' : '', style: noteStyle),
        const SizedBox(height: 18),
        SizedBox(
          width: double.infinity,
          child: Column(
            children: [
              Text(
                sense.verb,
                textAlign: TextAlign.center,
                style: const TextStyle(
                  fontSize: 40,
                  height: 1.15,
                  letterSpacing: -1.4,
                  fontWeight: FontWeight.w700,
                ),
              ),
              const SizedBox(height: 10),
              KoText(
                sense.meaning,
                textAlign: TextAlign.center,
                style: const TextStyle(fontSize: 21, fontWeight: FontWeight.w600),
              ),
              const SizedBox(height: 4),
              KoText(sense.usage, textAlign: TextAlign.center, style: noteStyle),
            ],
          ),
        ),
        const SizedBox(height: 28),
        for (final example in sense.examples) ...[
          const Divider(height: 1, color: AppColors.line),
          const SizedBox(height: 16),
          Text(
            example.en,
            style: const TextStyle(fontSize: 20, height: 1.4, fontWeight: FontWeight.w600),
          ),
          const SizedBox(height: 4),
          KoText(example.ko, style: const TextStyle(fontSize: 17, color: AppColors.muted)),
          const SizedBox(height: 16),
        ],
        const Divider(height: 1, color: AppColors.line),
        const SizedBox(height: 12),
        KoText(sense.separable ? '목적어를 가운데 넣을 수 있어요.' : '떼지 않고 붙여서 써요.', style: noteStyle),
      ],
    ),
  );
}
