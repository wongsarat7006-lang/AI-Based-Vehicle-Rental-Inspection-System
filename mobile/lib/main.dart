import 'package:flutter/material.dart';

import 'api.dart';
import 'screens/jobs_screen.dart';
import 'screens/login_screen.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await Api.loadToken();
  runApp(const VrisApp());
}

class VrisApp extends StatelessWidget {
  const VrisApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'ตรวจสภาพรถเช่า AI',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(colorSchemeSeed: const Color(0xFF1F56E0), useMaterial3: true),
      home: Api.loggedIn ? const JobsScreen() : const LoginScreen(),
    );
  }
}
