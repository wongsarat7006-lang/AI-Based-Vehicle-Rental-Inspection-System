import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

import '../api.dart';
import '../widgets/customer_link.dart';
import 'inspection_screen.dart';

/// หลังตรวจก่อนเช่า: ลูกค้าสแกน QR → เลือกความคุ้มครอง → เซ็นรับรถ (อัปเดตอัตโนมัติทุก 5 วินาที)
class HandoverScreen extends StatefulWidget {
  final int rentalId;
  const HandoverScreen({super.key, required this.rentalId});

  @override
  State<HandoverScreen> createState() => _HandoverScreenState();
}

class _HandoverScreenState extends State<HandoverScreen> {
  Map<String, dynamic>? _r;
  List _cov = [];
  String? _err;
  Timer? _timer;

  @override
  void initState() {
    super.initState();
    _load();
    Api.get('/api/coverage').then((c) { if (mounted) setState(() => _cov = c); }).catchError((_) {});
    _timer = Timer.periodic(const Duration(seconds: 5), (_) {
      if (_r?['reports']?['pickup']?['signature'] == null) _load();
    });
  }

  @override
  void dispose() {
    _timer?.cancel();
    super.dispose();
  }

  Future<void> _load() async {
    try {
      final d = await Api.get('/api/rentals/${widget.rentalId}');
      if (mounted) setState(() { _r = d; _err = null; });
    } catch (e) {
      if (mounted) setState(() => _err = e.toString());
    }
  }

  Future<void> _choose(int id) async {
    try {
      final d = await Api.post('/api/rentals/${widget.rentalId}/coverage', {'coverage_id': id});
      setState(() => _r = d);
    } catch (e) {
      setState(() => _err = e.toString());
    }
  }

  @override
  Widget build(BuildContext context) {
    final r = _r;
    return Scaffold(
      appBar: AppBar(title: Text(r == null ? 'ส่งมอบรถ' : 'ส่งมอบรถ · ${r['vehicle']['license_plate']}')),
      body: r == null
          ? Center(child: _err != null ? Text(_err!) : const CircularProgressIndicator())
          : RefreshIndicator(onRefresh: _load, child: _body(r)),
    );
  }

  Widget _body(Map r) {
    final pickup = r['reports']['pickup'];
    final sig = pickup?['signature'];
    final signed = sig != null;
    final days = () {
      final s = DateTime.tryParse('${r['start_date']}'), e = DateTime.tryParse('${r['end_date']}');
      if (s == null || e == null) return 1;
      return (e.difference(s).inHours / 24).round().clamp(1, 9999);
    }();
    final active = _cov.where((c) => c['is_active'] == true).toList();

    return ListView(padding: const EdgeInsets.all(12), children: [
      if (_err != null) Text(_err!, style: const TextStyle(color: Colors.red)),
      _section('1. ลิงก์ลูกค้า', CustomerLink(url: r['customer_link'])),
      _section('2. ความคุ้มครอง', Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        const Text('ลูกค้าเลือกเองผ่านลิงก์ หรือพนักงานบันทึกแทนที่เคาน์เตอร์', style: TextStyle(fontSize: 12, color: Colors.black54)),
        const SizedBox(height: 8),
        for (final c in active) _coverageTile(c, r['coverage']?['coverage_id'] == c['coverage_id'], signed, days),
        Text(r['insurance_decided_at'] != null ? 'บันทึกเมื่อ ${fmtDate(r['insurance_decided_at'])}' : 'ยังไม่ได้เลือก',
            style: TextStyle(fontSize: 12, color: r['insurance_decided_at'] != null ? Colors.black54 : Colors.orange)),
      ])),
      _section('3. ลูกค้าเซ็นรับรถ', Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        if (pickup == null) const Text('ยังไม่ได้ยืนยันผลตรวจ', style: TextStyle(color: Colors.black54)),
        if (pickup != null && !signed)
          const Row(children: [
            SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2)),
            SizedBox(width: 8),
            Text('รอลูกค้าเซ็น… (อัปเดตอัตโนมัติ)'),
          ]),
        if (signed) ...[
          Container(
            height: 90,
            decoration: BoxDecoration(color: Colors.white, border: Border.all(color: Colors.black12), borderRadius: BorderRadius.circular(8)),
            child: _signature(sig['signature_data']),
          ),
          const SizedBox(height: 6),
          Text('${sig['signer_name']} · ${fmtDate(sig['signed_at'])}'),
          const SizedBox(height: 8),
          Container(
            padding: const EdgeInsets.all(10),
            decoration: BoxDecoration(color: Colors.green.shade50, borderRadius: BorderRadius.circular(8)),
            child: Text('ส่งมอบรถเรียบร้อย ✓', style: TextStyle(color: Colors.green.shade800, fontWeight: FontWeight.w600)),
          ),
        ],
        if (pickup != null) ...[
          const SizedBox(height: 8),
          OutlinedButton.icon(
            icon: const Icon(Icons.picture_as_pdf_outlined),
            label: const Text('เปิดรายงาน PDF'),
            onPressed: () => launchUrl(Uri.parse(fileUrl(pickup['pdf_url'])), mode: LaunchMode.externalApplication),
          ),
        ],
        if (!signed && r['status'] == 'pre_inspected')
          TextButton(
            onPressed: () async {
              await Navigator.of(context).push(MaterialPageRoute(
                  builder: (_) => InspectionScreen(rentalId: widget.rentalId, phase: 'pre')));
              _load();
            },
            child: const Text('แก้ไขภาพก่อนเช่า'),
          ),
      ])),
    ]);
  }

  Widget _coverageTile(Map c, bool sel, bool locked, int days) {
    final price = (c['daily_price'] as num?) ?? 0;
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: InkWell(
        borderRadius: BorderRadius.circular(10),
        onTap: locked || sel ? null : () => _choose(c['coverage_id']),
        child: Container(
          padding: const EdgeInsets.all(10),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(10),
            border: Border.all(color: sel ? Theme.of(context).colorScheme.primary : Colors.black12, width: sel ? 2 : 1),
            color: sel ? Theme.of(context).colorScheme.primaryContainer.withOpacity(0.4) : null,
          ),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(children: [
              Expanded(child: Text(c['name'], style: const TextStyle(fontWeight: FontWeight.w600))),
              Text(price > 0 ? baht(price * days) : 'ฟรี', style: const TextStyle(fontWeight: FontWeight.w600)),
            ]),
            Text('${c['type'] != 'none' ? 'Excess ${baht(c['excess'])} · ' : ''}${c['description'] ?? ''}',
                style: const TextStyle(fontSize: 12, color: Colors.black54)),
          ]),
        ),
      ),
    );
  }

  Widget _signature(String? data) {
    if (data == null || !data.contains(',')) return const SizedBox();
    try {
      return Image.memory(base64Decode(data.split(',').last), fit: BoxFit.contain);
    } catch (_) {
      return const SizedBox();
    }
  }
}

Widget _section(String title, Widget child) => Card(
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Text(title, style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 15)),
          const SizedBox(height: 10),
          child,
        ]),
      ),
    );
