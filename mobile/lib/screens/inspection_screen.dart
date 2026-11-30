import 'dart:io';

import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

import '../api.dart';
import 'capture_screen.dart';

/// รายการ 8 มุมมาตรฐาน + เลขไมล์/น้ำมัน แล้วส่งยืนยัน (ภาพที่ 3.8–3.9)
class InspectionScreen extends StatefulWidget {
  final int rentalId;
  final String phase; // pre | post
  const InspectionScreen({super.key, required this.rentalId, required this.phase});

  @override
  State<InspectionScreen> createState() => _InspectionScreenState();
}

class _InspectionScreenState extends State<InspectionScreen> {
  Map<String, dynamic>? _r;
  String? _busy;
  String? _err;
  final _mileage = TextEditingController();
  double _fuel = 100;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final d = await Api.get('/api/rentals/${widget.rentalId}');
      setState(() => _r = d);
    } catch (e) {
      setState(() => _err = e.toString());
    }
  }

  Future<void> _capture(Map angle) async {
    final ghost = widget.phase == 'post' ? _r!['images']['pre'][angle['code']]?['url'] as String? : null;
    final File? f = await Navigator.of(context).push(MaterialPageRoute(
        builder: (_) => CaptureScreen(title: angle['label'], angle: angle['code'], ghostUrl: ghost)));
    if (f == null) return;
    setState(() { _busy = angle['code']; _err = null; });
    try {
      await Api.uploadImage(widget.rentalId, widget.phase, angle['code'], f);
      await _load();
    } catch (e) {
      setState(() => _err = e.toString());
    } finally {
      setState(() => _busy = null);
    }
  }

  Future<void> _submit() async {
    setState(() { _busy = 'submit'; _err = null; });
    final body = {'mileage': int.tryParse(_mileage.text), 'fuel': _fuel.round(), 'notes': ''};
    try {
      if (widget.phase == 'pre') {
        await Api.post('/api/rentals/${widget.rentalId}/pre/complete', body);
        await launchUrl(Uri.parse('$webUrl/staff/rentals/${widget.rentalId}/handover'), mode: LaunchMode.externalApplication);
      } else {
        await Api.post('/api/rentals/${widget.rentalId}/post/process', body);
        await launchUrl(Uri.parse('$webUrl/staff/rentals/${widget.rentalId}/review'), mode: LaunchMode.externalApplication);
      }
      if (mounted) Navigator.of(context).pop();
    } catch (e) {
      setState(() => _err = e.toString());
    } finally {
      if (mounted) setState(() => _busy = null);
    }
  }

  @override
  Widget build(BuildContext context) {
    final r = _r;
    return Scaffold(
      appBar: AppBar(title: Text(widget.phase == 'pre' ? 'ตรวจสภาพก่อนเช่า' : 'ตรวจสภาพคืนรถ')),
      body: r == null
          ? Center(child: _err != null ? Text(_err!) : const CircularProgressIndicator())
          : ListView(padding: const EdgeInsets.all(12), children: [
              Text('${r['vehicle']['brand']} ${r['vehicle']['model']} · ${r['vehicle']['license_plate']}',
                  style: const TextStyle(fontWeight: FontWeight.bold)),
              const SizedBox(height: 8),
              LinearProgressIndicator(value: (r['progress'][widget.phase] as int) / 8),
              if (_err != null) Padding(padding: const EdgeInsets.all(8), child: Text(_err!, style: const TextStyle(color: Colors.red))),
              GridView.count(
                crossAxisCount: 2, shrinkWrap: true, physics: const NeverScrollableScrollPhysics(),
                childAspectRatio: 1.05, mainAxisSpacing: 8, crossAxisSpacing: 8,
                children: [for (final a in r['angles']) _tile(a, r['images'][widget.phase][a['code']])],
              ),
              const SizedBox(height: 12),
              TextField(controller: _mileage, keyboardType: TextInputType.number,
                  decoration: const InputDecoration(labelText: 'เลขไมล์ (กม.)', border: OutlineInputBorder())),
              Text('น้ำมัน/แบตเตอรี่คงเหลือ ${_fuel.round()}%'),
              Slider(value: _fuel, min: 0, max: 100, divisions: 20, onChanged: (v) => setState(() => _fuel = v)),
              FilledButton(
                onPressed: _busy != null || (r['progress'][widget.phase] as int) < 8 ? null : _submit,
                child: Text(_busy == 'submit' ? 'กำลังประมวลผล…' : widget.phase == 'pre' ? 'ยืนยันผลตรวจก่อนเช่า' : 'ประมวลผลและเปรียบเทียบด้วย AI'),
              ),
            ]),
    );
  }

  Widget _tile(Map a, Map? img) {
    final dets = (img?['detections'] as List?)?.where((d) => d['is_rejected'] != true).length ?? 0;
    return InkWell(
      onTap: _busy == null ? () => _capture(a) : null,
      child: Card(
        clipBehavior: Clip.antiAlias,
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Expanded(
            child: img == null
                ? const Center(child: Icon(Icons.photo_camera_outlined, size: 36))
                : Image.network(img['url'], fit: BoxFit.cover),
          ),
          Padding(
            padding: const EdgeInsets.all(6),
            child: Row(children: [
              Expanded(child: Text(a['label'], style: const TextStyle(fontWeight: FontWeight.w600))),
              if (_busy == a['code']) const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2))
              else if (img == null) const Text('จำเป็น', style: TextStyle(color: Colors.red, fontSize: 12))
              else if (dets > 0 && widget.phase == 'pre') Text('รอยเดิม $dets', style: const TextStyle(color: Colors.orange, fontSize: 12))
              else const Icon(Icons.check_circle, color: Colors.green, size: 16),
            ]),
          ),
        ]),
      ),
    );
  }
}
