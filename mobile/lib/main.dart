import 'package:flutter/material.dart';

import 'api.dart';
import 'screens/jobs_screen.dart';
import 'screens/login_screen.dart';

final navigatorKey = GlobalKey<NavigatorState>();

const brand50 = Color(0xFFF1F4FD);
const brand100 = Color(0xFFE3E9FB);
const brand400 = Color(0xFF5B78D8);
const brand600 = Color(0xFF1C398E);
const brand700 = Color(0xFF162F75);
const pageBg = Color(0xFFFAFBFF);
const lineColor = Color(0xFFE6E9F2);

ThemeData buildVrisTheme() {
  final scheme = ColorScheme.fromSeed(seedColor: brand600, primary: brand600, brightness: Brightness.light);
  final base = ThemeData(colorScheme: scheme, useMaterial3: true, scaffoldBackgroundColor: pageBg);
  return base.copyWith(
    textTheme: base.textTheme.copyWith(
      headlineSmall: base.textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.w800, letterSpacing: -0.3, color: brand700),
      titleLarge: base.textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w700, color: brand700),
      titleMedium: base.textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700),
    ),
    appBarTheme: const AppBarTheme(
      backgroundColor: pageBg, surfaceTintColor: Colors.transparent, elevation: 0, scrolledUnderElevation: 1,
      foregroundColor: brand700, titleTextStyle: TextStyle(color: brand700, fontWeight: FontWeight.w800, fontSize: 19),
    ),
    cardTheme: CardTheme(
      elevation: 0, color: Colors.white, margin: const EdgeInsets.only(bottom: 10),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20), side: const BorderSide(color: lineColor)),
    ),
    filledButtonTheme: FilledButtonThemeData(style: FilledButton.styleFrom(
      backgroundColor: brand600, foregroundColor: Colors.white, padding: const EdgeInsets.symmetric(vertical: 15, horizontal: 20),
      shape: const StadiumBorder(), textStyle: const TextStyle(fontWeight: FontWeight.w700, fontSize: 15),
      elevation: 0,
    )),
    outlinedButtonTheme: OutlinedButtonThemeData(style: OutlinedButton.styleFrom(
      foregroundColor: brand700, side: const BorderSide(color: lineColor), padding: const EdgeInsets.symmetric(vertical: 13, horizontal: 18),
      shape: const StadiumBorder(), textStyle: const TextStyle(fontWeight: FontWeight.w600),
    )),
    textButtonTheme: TextButtonThemeData(style: TextButton.styleFrom(foregroundColor: brand600, shape: const StadiumBorder())),
    inputDecorationTheme: InputDecorationTheme(
      filled: true, fillColor: Colors.white,
      border: OutlineInputBorder(borderRadius: BorderRadius.circular(14), borderSide: const BorderSide(color: lineColor)),
      enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(14), borderSide: const BorderSide(color: lineColor)),
      focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(14), borderSide: const BorderSide(color: brand400, width: 1.6)),
      contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
    ),
    chipTheme: base.chipTheme.copyWith(
      backgroundColor: brand50, labelStyle: const TextStyle(color: brand700, fontWeight: FontWeight.w700, fontSize: 11),
      shape: const StadiumBorder(side: BorderSide(color: Colors.transparent)), padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
    ),
    progressIndicatorTheme: const ProgressIndicatorThemeData(color: brand600),
    dividerTheme: const DividerThemeData(color: lineColor),
  );
}

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await Api.loadToken();
  Api.onUnauthorized = () {
    final nav = navigatorKey.currentState;
    if (nav == null) return;
    nav.pushAndRemoveUntil(MaterialPageRoute(builder: (_) => const LoginScreen(expired: true)), (_) => false);
  };
  runApp(const VrisApp());
}

class VrisApp extends StatelessWidget {
  const VrisApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'ตรวจสภาพรถเช่า AI',
      navigatorKey: navigatorKey,
      debugShowCheckedModeBanner: false,
      theme: buildVrisTheme(),
      home: Api.loggedIn ? const JobsScreen() : const LoginScreen(),
    );
  }
}
