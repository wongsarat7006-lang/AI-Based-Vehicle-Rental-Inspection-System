import 'package:flutter/material.dart';

import '../api.dart';
import '../main.dart' show brand50, brand600, lineColor;
import 'jobs_screen.dart';

class LoginScreen extends StatefulWidget {
  final bool expired;
  const LoginScreen({super.key, this.expired = false});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _email = TextEditingController();
  final _pw = TextEditingController();
  final _server = TextEditingController(text: apiUrl);
  late String? _err = widget.expired ? 'เซสชันหมดอายุ กรุณาเข้าสู่ระบบใหม่' : null;
  String? _serverMsg;
  bool _busy = false;
  bool _obscurePw = true;
  // ยังไม่เคยตั้งเซิร์ฟเวอร์ (ค่าเริ่มต้นของ emulator) -> เปิดช่องตั้งค่าไว้ให้เลย
  late bool _showServer = apiUrl.contains('10.0.2.2');

  @override
  void dispose() {
    _email.dispose();
    _pw.dispose();
    _server.dispose();
    super.dispose();
  }

  Future<bool> _applyServer() async {
    if (normalizeServer(_server.text) == apiUrl && _serverMsg != null) return true;
    try {
      final mode = await Api.setServer(_server.text);
      _server.text = apiUrl;
      setState(() => _serverMsg = 'เชื่อมต่อสำเร็จ · AI: ${mode == 'yolov8' ? 'YOLOv8' : 'โหมดสาธิต (DEMO)'}');
      return true;
    } catch (e) {
      setState(() { _serverMsg = null; _err = e is ApiException ? e.message : 'เชื่อมต่อเซิร์ฟเวอร์ไม่ได้ — ตรวจลิงก์และอินเทอร์เน็ต'; });
      return false;
    }
  }

  Future<void> _submit() async {
    if (_email.text.trim().isEmpty || _pw.text.isEmpty) {
      setState(() => _err = 'กรุณากรอกอีเมลและรหัสผ่าน');
      return;
    }
    setState(() { _busy = true; _err = null; });
    try {
      if (normalizeServer(_server.text) != apiUrl && !await _applyServer()) return;
      await Api.login(_email.text.trim(), _pw.text);
      if (!mounted) return;
      Navigator.of(context).pushReplacement(MaterialPageRoute(builder: (_) => const JobsScreen()));
    } on ApiException catch (e) {
      setState(() => _err = e.message);
    } catch (e) {
      setState(() => _err = 'เชื่อมต่อเซิร์ฟเวอร์ไม่ได้ — ตรวจที่อยู่เซิร์ฟเวอร์และอินเทอร์เน็ต');
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _test() async {
    setState(() { _busy = true; _err = null; _serverMsg = null; });
    await _applyServer();
    if (mounted) setState(() => _busy = false);
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(24),
            child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              Container(
                width: 56, height: 56, margin: const EdgeInsets.only(bottom: 18),
                decoration: BoxDecoration(color: brand600, borderRadius: BorderRadius.circular(16)),
                child: const Icon(Icons.document_scanner_outlined, color: Colors.white, size: 28),
              ),
              Text('ระบบตรวจสภาพรถเช่าด้วย AI',
                  style: Theme.of(context).textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.w800)),
              const SizedBox(height: 4),
              Text('สำหรับพนักงานตรวจสภาพรถ', style: TextStyle(color: Colors.grey.shade600)),
              const SizedBox(height: 28),
              TextField(controller: _email, keyboardType: TextInputType.emailAddress, autocorrect: false,
                  decoration: const InputDecoration(labelText: 'อีเมล', prefixIcon: Icon(Icons.mail_outline))),
              const SizedBox(height: 12),
              TextField(controller: _pw, obscureText: _obscurePw, onSubmitted: (_) => _busy ? null : _submit(),
                  decoration: InputDecoration(
                    labelText: 'รหัสผ่าน',
                    prefixIcon: const Icon(Icons.lock_outline),
                    suffixIcon: IconButton(
                      icon: Icon(_obscurePw ? Icons.visibility_outlined : Icons.visibility_off_outlined),
                      onPressed: () => setState(() => _obscurePw = !_obscurePw),
                    ),
                  )),
              if (_err != null)
                Padding(padding: const EdgeInsets.only(top: 12), child: Text(_err!, style: const TextStyle(color: Colors.red))),
              const SizedBox(height: 22),
              SizedBox(height: 50, child: FilledButton(onPressed: _busy ? null : _submit, child: Text(_busy ? 'กำลังเชื่อมต่อ…' : 'เข้าสู่ระบบ'))),
              const SizedBox(height: 16),
              TextButton.icon(
                icon: Icon(_showServer ? Icons.expand_less : Icons.dns_outlined, size: 18),
                label: Text(_showServer ? 'ซ่อนการตั้งค่าเซิร์ฟเวอร์' : 'เซิร์ฟเวอร์: $apiUrl',
                    maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 12)),
                onPressed: () => setState(() => _showServer = !_showServer),
              ),
              if (_showServer) ...[
                Container(
                  padding: const EdgeInsets.all(14),
                  decoration: BoxDecoration(color: brand50, borderRadius: BorderRadius.circular(16), border: Border.all(color: lineColor)),
                  child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                    TextField(
                      controller: _server, keyboardType: TextInputType.url, autocorrect: false,
                      decoration: const InputDecoration(
                        labelText: 'ที่อยู่เซิร์ฟเวอร์', filled: true, fillColor: Colors.white,
                        hintText: 'https://xxxx.trycloudflare.com',
                        helperText: 'ใช้ลิงก์เดียวกับที่เปิดหน้าเว็บของระบบ',
                      ),
                    ),
                    const SizedBox(height: 10),
                    OutlinedButton(onPressed: _busy ? null : _test, child: const Text('ทดสอบการเชื่อมต่อ')),
                    if (_serverMsg != null)
                      Padding(padding: const EdgeInsets.only(top: 8),
                          child: Text(_serverMsg!, style: TextStyle(color: Colors.green.shade700))),
                  ]),
                ),
              ],
              const SizedBox(height: 8),
              Text('ภาคนิพนธ์ วท.บ. วิทยาการคอมพิวเตอร์ มหาวิทยาลัยพะเยา',
                  textAlign: TextAlign.center, style: TextStyle(color: Colors.grey.shade400, fontSize: 11)),
            ]),
          ),
        ),
      ),
    );
  }
}
