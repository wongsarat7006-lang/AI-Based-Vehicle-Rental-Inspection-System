import 'package:flutter/material.dart';

import '../api.dart';
import '../main.dart' show brand50, brand700;
import 'handover_screen.dart';
import 'inspection_screen.dart';
import 'login_screen.dart';
import 'review_screen.dart';

/// หน้าหลักพนักงาน: การ์ดสถิติ + คิวงาน (ปุ่มเปลี่ยนตามสถานะ) — ตามภาพที่ 3.6
class JobsScreen extends StatefulWidget {
  const JobsScreen({super.key});

  @override
  State<JobsScreen> createState() => _JobsScreenState();
}

class _JobsScreenState extends State<JobsScreen> {
  Map<String, dynamic>? _data;
  String? _err;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final d = await Api.get('/api/staff/jobs');
      setState(() { _data = d; _err = null; });
    } catch (e) {
      setState(() => _err = e.toString());
    }
  }

  void _open(Map<String, dynamic> r) async {
    final action = r['next_action'];
    final int id = r['rental_id'];
    final Widget page = switch (action) {
      'pre' || 'post' => InspectionScreen(rentalId: id, phase: action),
      'review' => ReviewScreen(rentalId: id),
      _ => HandoverScreen(rentalId: id),
    };
    await Navigator.of(context).push(MaterialPageRoute(builder: (_) => page));
    _load();
  }

  @override
  Widget build(BuildContext context) {
    final items = (_data?['items'] as List?) ?? [];
    final st = _data?['stats'] ?? {};
    return Scaffold(
      appBar: AppBar(title: const Text('งานตรวจสภาพรถ'), actions: [
        IconButton(icon: const Icon(Icons.logout), onPressed: () async {
          await Api.logout();
          if (!context.mounted) return;
          Navigator.of(context).pushReplacement(MaterialPageRoute(builder: (_) => const LoginScreen()));
        }),
      ]),
      body: RefreshIndicator(
        onRefresh: _load,
        child: ListView(padding: const EdgeInsets.all(12), children: [
          if (_err != null) Text(_err!, style: const TextStyle(color: Colors.red)),
          Row(children: [
            _stat('รอส่งมอบ', st['pending_pickup'], Icons.photo_camera_outlined, Colors.amber.shade700, Colors.amber.shade50),
            const SizedBox(width: 8),
            _stat('รอรับคืน', st['awaiting_return'], Icons.qr_code_scanner, brand700, brand50),
            const SizedBox(width: 8),
            _stat('เสร็จวันนี้', st['done_today'], Icons.check_circle_outline, Colors.green.shade700, Colors.green.shade50),
          ]),
          const SizedBox(height: 10),
          for (final r in items) _card(r as Map<String, dynamic>),
        ]),
      ),
    );
  }

  Widget _stat(String label, dynamic v, IconData icon, Color fg, Color bg) => Expanded(
        child: Card(child: Padding(padding: const EdgeInsets.all(12), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Container(width: 28, height: 28, alignment: Alignment.center,
              decoration: BoxDecoration(color: bg, shape: BoxShape.circle), child: Icon(icon, size: 15, color: fg)),
          const SizedBox(height: 8),
          Text('${v ?? '-'}', style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w800)),
          Text(label, style: TextStyle(fontSize: 11.5, color: Colors.grey.shade600)),
        ]))),
      );

  Widget _card(Map<String, dynamic> r) {
    final v = r['vehicle'], c = r['customer'];
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            Container(width: 40, height: 40, margin: const EdgeInsets.only(right: 10),
                decoration: BoxDecoration(color: brand50, borderRadius: BorderRadius.circular(12)),
                child: const Icon(Icons.directions_car_filled_outlined, color: brand700, size: 20)),
            Expanded(
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text('${v['brand']} ${v['model']}', style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 15.5)),
                Text('${v['license_plate']}', style: TextStyle(fontSize: 12.5, color: Colors.grey.shade600)),
              ]),
            ),
          ]),
          const SizedBox(height: 10),
          Text('${c['name']} · ${c['phone']}', style: const TextStyle(fontSize: 13.5)),
          const SizedBox(height: 4),
          Text('ความคุ้มครอง: ${r['coverage']?['name'] ?? 'ยังไม่เลือก'}', style: TextStyle(fontSize: 12, color: Colors.grey.shade600)),
          const SizedBox(height: 10),
          SizedBox(width: double.infinity, height: 46, child: FilledButton(onPressed: () => _open(r), child: Text(r['action_label']))),
        ]),
      ),
    );
  }
}
