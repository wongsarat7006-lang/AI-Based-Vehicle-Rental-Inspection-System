import 'package:flutter/material.dart';

import 'api.dart';
import 'screens/jobs_screen.dart';
import 'screens/login_screen.dart';

final navigatorKey = GlobalKey<NavigatorState>();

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
      theme: ThemeData(colorSchemeSeed: const Color(0xFF1F56E0), useMaterial3: true),
      home: Api.loggedIn ? const JobsScreen() : const LoginScreen(),
    );
  }
}
