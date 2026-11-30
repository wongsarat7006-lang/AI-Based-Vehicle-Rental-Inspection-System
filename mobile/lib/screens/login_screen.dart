import 'package:flutter/material.dart';

import '../api.dart';
import 'jobs_screen.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _email = TextEditingController(text: 'staff@vris.local');
  final _pw = TextEditingController(text: 'staff1234');
  String? _err;
  bool _busy = false;

  Future<void> _submit() async {
    setState(() { _busy = true; _err = null; });
    try {
      await Api.login(_email.text.trim(), _pw.text);
      if (!mounted) return;
      Navigator.of(context).pushReplacement(MaterialPageRoute(builder: (_) => const JobsScreen()));
    } catch (e) {
      setState(() => _err = e.toString());
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(mainAxisAlignment: MainAxisAlignment.center, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            Text('ระบบตรวจสภาพรถเช่าด้วย AI', style: Theme.of(context).textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.bold)),
            const SizedBox(height: 4),
            const Text('สำหรับพนักงานตรวจสภาพรถ'),
            const SizedBox(height: 24),
            TextField(controller: _email, decoration: const InputDecoration(labelText: 'อีเมล', border: OutlineInputBorder())),
            const SizedBox(height: 12),
            TextField(controller: _pw, obscureText: true, decoration: const InputDecoration(labelText: 'รหัสผ่าน', border: OutlineInputBorder())),
            if (_err != null) Padding(padding: const EdgeInsets.only(top: 12), child: Text(_err!, style: const TextStyle(color: Colors.red))),
            const SizedBox(height: 20),
            FilledButton(onPressed: _busy ? null : _submit, child: Text(_busy ? 'กำลังเข้าสู่ระบบ…' : 'เข้าสู่ระบบ')),
          ]),
        ),
      ),
    );
  }
}
