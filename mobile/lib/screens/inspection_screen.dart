import 'dart:io';

import 'package:flutter/material.dart';

import '../api.dart';
import '../main.dart' show brand50, brand600, brand700, lineColor;
import 'capture_screen.dart';
import 'handover_screen.dart';
import 'image_detail_screen.dart';
import 'review_screen.dart';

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
  final _notes = TextEditingController();
  double _fuel = 100;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final d = await Api.get('/api/rentals/${widget.rentalId}');
      if (!mounted) return;
      setState(() => _r = d);
      // เติมค่าที่บันทึกไว้แล้ว (กรณีกลับมาแก้ภาพ)
      final m = d[widget.phase == 'pre' ? 'pickup_mileage' : 'return_mileage'];
      final f = d[widget.phase == 'pre' ? 'pickup_fuel' : 'return_fuel'];
      if (_mileage.text.isEmpty && m != null) _mileage.text = '$m';
      final n = d[widget.phase == 'pre' ? 'pickup_notes' : 'return_notes'];
      if (_notes.text.isEmpty && n != null) _notes.text = '$n';
      if (f != null && _fuel == 100) _fuel = (f as num).toDouble();
    } catch (e) {
      if (mounted) setState(() => _err = e.toString());
    }
  }

  @override
  void dispose() {
    _mileage.dispose();
    _notes.dispose();
    super.dispose();
  }

  /// แตะมุมที่ถ่ายแล้ว: ดูผล AI / ปฏิเสธผลที่ผิด / ถ่ายใหม่ — มุมที่ยังไม่ถ่าย: เปิดกล้อง
  Future<void> _open(Map angle, Map? img) async {
    if (img == null) return _capture(angle);
    final res = await Navigator.of(context).push(MaterialPageRoute(
        builder: (_) => ImageDetailScreen(title: angle['label'], image: img, editable: widget.phase == 'pre')));
    if (res == 'retake') return _capture(angle);
    _load();
  }

  Future<void> _capture(Map angle) async {
    final Map? preImg = _r!['images']['pre'][angle['code']];
    final String? ghost = widget.phase == 'post' && preImg != null ? preImg['url'] : null;
    final File? f = await Navigator.of(context).push(MaterialPageRoute(
        builder: (_) => CaptureScreen(title: angle['label'], angle: angle['code'], ghostUrl: ghost == null ? null : fileUrl(ghost))));
    if (f == null) return;
    setState(() { _busy = angle['code']; _err = null; });
    try {
      final img = await Api.uploadImage(widget.rentalId, widget.phase, angle['code'], f);
      await _load();
      final q = img['quality_note'];
      if (mounted && q != null && '$q'.isNotEmpty) {
        // แจ้งด้วย dialog (ไม่ใช่ snackbar ที่ปัดทิ้งได้) เพื่อให้พนักงานต้องตัดสินใจชัดเจนว่าจะถ่ายใหม่หรือไม่
        // กรณีถ่ายผิดตำแหน่ง/มุมไม่ตรงกับที่ระบบกำหนด
        final retake = await showDialog<bool>(
          context: context,
          barrierDismissible: false,
          builder: (_) => AlertDialog(
            title: Text('ภาพ${angle['label']}อาจไม่ตรงตำแหน่งที่กำหนด'),
            content: Text('$q'),
            actions: [
              TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('ใช้ภาพนี้')),
              FilledButton(onPressed: () => Navigator.pop(context, true), child: const Text('ถ่ายใหม่')),
            ],
          ),
        );
        if (retake == true) return _capture(angle);
      }
    } catch (e) {
      if (mounted) setState(() => _err = e.toString());
    } finally {
      if (mounted) setState(() => _busy = null);
    }
  }

  Future<void> _submit() async {
    if (int.tryParse(_mileage.text) == null) {
      setState(() => _err = 'กรุณากรอกเลขไมล์');
      return;
    }
    setState(() { _busy = 'submit'; _err = null; });
    final body = {'mileage': int.tryParse(_mileage.text), 'fuel': _fuel.round(), 'notes': _notes.text.trim()};
    try {
      final Widget next;
      if (widget.phase == 'pre') {
        await Api.post('/api/rentals/${widget.rentalId}/pre/complete', body);
        next = HandoverScreen(rentalId: widget.rentalId);
      } else {
        await Api.post('/api/rentals/${widget.rentalId}/post/process', body);
        next = ReviewScreen(rentalId: widget.rentalId);
      }
      if (mounted) Navigator.of(context).pushReplacement(MaterialPageRoute(builder: (_) => next));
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
              Card(
                margin: const EdgeInsets.only(bottom: 12),
                child: Padding(
                  padding: const EdgeInsets.all(14),
                  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    Row(children: [
                      Expanded(child: Text('${r['vehicle']['brand']} ${r['vehicle']['model']} · ${r['vehicle']['license_plate']}',
                          style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 15))),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                        decoration: BoxDecoration(color: brand50, borderRadius: BorderRadius.circular(999)),
                        child: Text('${r['progress'][widget.phase]}/8 จุด', style: const TextStyle(color: brand700, fontWeight: FontWeight.w700, fontSize: 11)),
                      ),
                    ]),
                    const SizedBox(height: 10),
                    Row(children: [
                      for (final a in r['angles'])
                        Expanded(
                          child: Container(
                            height: 6, margin: const EdgeInsets.symmetric(horizontal: 2),
                            decoration: BoxDecoration(
                              color: r['images'][widget.phase][a['code']] != null ? brand600 : lineColor,
                              borderRadius: BorderRadius.circular(999),
                            ),
                          ),
                        ),
                    ]),
                  ]),
                ),
              ),
              if (_err != null) Padding(padding: const EdgeInsets.only(bottom: 8), child: Text(_err!, style: const TextStyle(color: Colors.red))),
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
              TextField(controller: _notes,
                  decoration: const InputDecoration(labelText: 'หมายเหตุสภาพทั่วไป', hintText: 'เช่น ภายในสะอาด อุปกรณ์ครบ',
                      border: OutlineInputBorder())),
              const SizedBox(height: 12),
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
      onTap: _busy == null ? () => _open(a, img) : null,
      child: Card(
        clipBehavior: Clip.antiAlias,
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Expanded(
            child: img == null
                ? const Center(child: Icon(Icons.photo_camera_outlined, size: 36))
                : Image.network(fileUrl(img['url']), fit: BoxFit.cover),
          ),
          Padding(
            padding: const EdgeInsets.all(6),
            child: Row(children: [
              Expanded(child: Text(a['label'], style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13))),
              if (_busy == a['code']) const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2))
              else if (img == null) _pill('จำเป็น', Colors.red.shade700, Colors.red.shade50)
              else if (dets > 0 && widget.phase == 'pre') _pill('รอยเดิม $dets', Colors.orange.shade800, Colors.orange.shade50)
              else const Icon(Icons.check_circle, color: Colors.green, size: 18),
            ]),
          ),
        ]),
      ),
    );
  }

  Widget _pill(String text, Color fg, Color bg) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
        decoration: BoxDecoration(color: bg, borderRadius: BorderRadius.circular(999)),
        child: Text(text, style: TextStyle(color: fg, fontSize: 11, fontWeight: FontWeight.w700)),
      );
}
