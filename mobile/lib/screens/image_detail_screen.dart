import 'package:flutter/material.dart';

import '../api.dart';
import '../widgets/box_image.dart';

/// ดูภาพที่ถ่ายแล้วพร้อมกรอบที่ AI ตรวจพบ — พนักงานปฏิเสธผลที่ผิด (false positive) ได้
/// คืนค่า 'retake' เมื่อพนักงานต้องการถ่ายใหม่
class ImageDetailScreen extends StatefulWidget {
  final String title;
  final Map image;
  final bool editable;
  const ImageDetailScreen({super.key, required this.title, required this.image, this.editable = true});

  @override
  State<ImageDetailScreen> createState() => _ImageDetailScreenState();
}

class _ImageDetailScreenState extends State<ImageDetailScreen> {
  late final List<Map> _dets = [for (final d in widget.image['detections'] as List) Map.of(d as Map)];
  int? _busy;
  String? _err;

  Future<void> _toggle(Map d) async {
    setState(() { _busy = d['detection_id']; _err = null; });
    try {
      final res = await Api.patch('/api/detections/${d['detection_id']}', {'is_rejected': !(d['is_rejected'] == true)});
      setState(() => d['is_rejected'] = res['is_rejected']);
    } catch (e) {
      setState(() => _err = e.toString());
    } finally {
      setState(() => _busy = null);
    }
  }

  @override
  Widget build(BuildContext context) {
    final img = widget.image;
    final q = img['quality_note'];
    return Scaffold(
      appBar: AppBar(title: Text(widget.title)),
      body: ListView(padding: const EdgeInsets.all(12), children: [
        BoxImage(img: img, boxes: [
          for (final d in _dets.where((d) => d['is_rejected'] != true))
            Box(d['bbox'], label: '${d['damage_label']} ${((d['confidence'] as num) * 100).round()}%'),
        ]),
        if (q != null && '$q'.isNotEmpty)
          Padding(
            padding: const EdgeInsets.only(top: 8),
            child: Row(children: [
              const Icon(Icons.warning_amber_rounded, color: Colors.orange, size: 18),
              const SizedBox(width: 6),
              Expanded(child: Text('$q', style: const TextStyle(color: Colors.orange))),
            ]),
          ),
        if (_err != null) Padding(padding: const EdgeInsets.only(top: 8), child: Text(_err!, style: const TextStyle(color: Colors.red))),
        const SizedBox(height: 12),
        Text(_dets.isEmpty ? 'AI ไม่พบร่องรอยในมุมนี้' : 'ร่องรอยที่ AI ตรวจพบ (${_dets.length})',
            style: const TextStyle(fontWeight: FontWeight.bold)),
        if (_dets.isNotEmpty && widget.editable)
          const Text('ปิดสวิตช์รายการที่ AI ตรวจผิด เพื่อไม่ให้นับเป็นรอยเดิม', style: TextStyle(fontSize: 12, color: Colors.black54)),
        for (final d in _dets)
          SwitchListTile(
            contentPadding: EdgeInsets.zero,
            value: d['is_rejected'] != true,
            onChanged: widget.editable && _busy == null ? (_) => _toggle(d) : null,
            title: Text('${d['damage_label']}',
                style: TextStyle(decoration: d['is_rejected'] == true ? TextDecoration.lineThrough : null)),
            subtitle: Text('ความมั่นใจ ${((d['confidence'] as num) * 100).round()}%'
                '${d['width_mm'] != null ? ' · ${(d['width_mm'] as num).round()}×${(d['height_mm'] as num).round()} มม.' : ''}'
                '${d['source'] == 'staff' ? ' · พนักงานเพิ่ม' : ''}'),
            secondary: _busy == d['detection_id']
                ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2))
                : null,
          ),
        const SizedBox(height: 12),
        OutlinedButton.icon(
            icon: const Icon(Icons.camera_alt_outlined),
            label: const Text('ถ่ายมุมนี้ใหม่'),
            onPressed: () => Navigator.of(context).pop('retake'),
          ),
      ]),
    );
  }
}
