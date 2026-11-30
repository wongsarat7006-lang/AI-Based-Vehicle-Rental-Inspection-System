import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

import '../api.dart';
import 'inspection_screen.dart';
import 'login_screen.dart';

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
    if (action == 'pre' || action == 'post') {
      await Navigator.of(context).push(MaterialPageRoute(
          builder: (_) => InspectionScreen(rentalId: r['rental_id'], phase: action)));
      _load();
    } else {
      final path = action == 'review' ? 'review' : 'handover';
      launchUrl(Uri.parse('$webUrl/staff/rentals/${r['rental_id']}/$path'), mode: LaunchMode.externalApplication);
    }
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
            _stat('รอส่งมอบ', st['pending_pickup']),
            _stat('รอรับคืน', st['awaiting_return']),
            _stat('เสร็จวันนี้', st['done_today']),
          ]),
          const SizedBox(height: 8),
          for (final r in items) _card(r as Map<String, dynamic>),
        ]),
      ),
    );
  }

  Widget _stat(String label, dynamic v) => Expanded(
        child: Card(child: Padding(padding: const EdgeInsets.all(12), child: Column(children: [
          Text('${v ?? '-'}', style: const TextStyle(fontSize: 22, fontWeight: FontWeight.bold)),
          Text(label, style: const TextStyle(fontSize: 12)),
        ]))),
      );

  Widget _card(Map<String, dynamic> r) {
    final v = r['vehicle'], c = r['customer'];
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text('${v['brand']} ${v['model']} · ${v['license_plate']}', style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
          Text('${c['name']} · ${c['phone']}'),
          Text('ความคุ้มครอง: ${r['coverage']?['name'] ?? 'ยังไม่เลือก'}', style: const TextStyle(fontSize: 12)),
          const SizedBox(height: 8),
          SizedBox(width: double.infinity, child: FilledButton(onPressed: () => _open(r), child: Text(r['action_label']))),
        ]),
      ),
    );
  }
}
