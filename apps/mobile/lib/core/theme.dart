import 'package:material_ui/material_ui.dart';

/// 웹의 globals.css와 같은 색
abstract final class AppColors {
  static const accent = Color(0xFF0050F5);
  static const accentSoft = Color(0xFFE0EAFD);
  static const brand = Color(0xFF062A78);
  static const ink = Color(0xFF0A1633);
  static const muted = Color(0xFF5A6479);
  static const line = Color(0xFFD5DBE6);
  static const inputLine = Color(0xFF8490A6);
  static const track = Color(0xFFDDE4F0);
  static const quiet = Color(0xFFF1F4F9);
  static const danger = Color(0xFFB3261E);
  static const dangerSoft = Color(0xFFFDEEEC);
  static const good = Color(0xFF12693C);
  static const goodSoft = Color(0xFFE5F5EC);
}

const pagePadding = 18.0;
const noteStyle = TextStyle(fontSize: 15, height: 1.5, color: AppColors.muted);

final appTheme = ThemeData(
  fontFamily: 'Pretendard',
  colorScheme: ColorScheme.fromSeed(
    seedColor: AppColors.accent,
    primary: AppColors.accent,
    surface: Colors.white,
    onSurface: AppColors.ink,
    error: AppColors.danger,
  ),
  scaffoldBackgroundColor: Colors.white,
  filledButtonTheme: FilledButtonThemeData(
    style: FilledButton.styleFrom(
      minimumSize: const Size.fromHeight(56),
      shape: _shape,
      textStyle: _buttonText,
    ),
  ),
  outlinedButtonTheme: OutlinedButtonThemeData(
    style: OutlinedButton.styleFrom(
      minimumSize: const Size.fromHeight(56),
      foregroundColor: AppColors.ink,
      side: const BorderSide(color: AppColors.line),
      shape: _shape,
      textStyle: _buttonText,
    ),
  ),
  textButtonTheme: TextButtonThemeData(
    style: TextButton.styleFrom(
      minimumSize: const Size(44, 44),
      textStyle: const TextStyle(fontSize: 17, fontWeight: FontWeight.w600),
    ),
  ),
  inputDecorationTheme: InputDecorationTheme(
    hintStyle: const TextStyle(color: AppColors.muted),
    contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 13),
    enabledBorder: _inputBorder(AppColors.inputLine, 1),
    focusedBorder: _inputBorder(AppColors.accent, 2),
    errorBorder: _inputBorder(AppColors.danger, 1),
    focusedErrorBorder: _inputBorder(AppColors.danger, 2),
  ),
);

final _shape = RoundedRectangleBorder(borderRadius: BorderRadius.circular(12));
const _buttonText = TextStyle(fontSize: 19, fontWeight: FontWeight.w700);

OutlineInputBorder _inputBorder(Color color, double width) => OutlineInputBorder(
  borderRadius: BorderRadius.circular(10),
  borderSide: BorderSide(color: color, width: width),
);
