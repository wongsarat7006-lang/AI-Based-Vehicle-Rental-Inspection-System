import 'package:flutter/material.dart';

import '../api.dart';
import '../widgets/box_image.dart';
import 'add_damage_screen.dart';

/// ดูภาพที่ถ่ายแล้วพร้อมกรอบที่ AI ตรวจพบ — พนักงานปฏิเสธผลที่ผิด (false positive)
/// และเพิ่มรอยเดิมที่ AI ตรวจไม่พบได้ (เฉพาะภาพก่อนเช่า)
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

  Future<void> _run(int id, Future<void> Function() fn) async {
    setState(() { _busy = id; _err = null; });
    try {
      await fn();
    } catch (e) {
      setState(() => _err = e.toString());
    } finally {
      if (mounted) setState(() => _busy = null);
    }
  }

  Future<void> _toggle(Map d) => _run(d['detection_id'], () async {
        final res = await Api.patch('/api/detections/${d['detection_id']}', {'is_rejected': !(d['is_rejected'] == true)});
        setState(() => d['is_rejected'] = res['is_rejected']);
      });

  Future<void> _delete(Map d) => _run(d['detection_id'], () async {
        await Api.delete('/api/detections/${d['detection_id']}');
        setState(() => _dets.remove(d));
      });

  Future<void> _add() async {
    final res = await Navigator.of(context).push<Map>(MaterialPageRoute(
        builder: (_) => AddDamageScreen(title: 'เพิ่มรอยเดิม · ${widget.title}', image: widget.image)));
    if (res == null) return;
    await _run(-1, () async {
      final d = await Api.post('/api/images/${widget.image['image_id']}/detections', Map<String, dynamic>.from(res));
      setState(() => _dets.add(Map.of(d as Map)));
    });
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
            Box(d['bbox'], label: d['source'] == 'staff'
                ? '${d['damage_label']} (เพิ่มเอง)'
                : '${d['damage_label']} ${((d['confidence'] as num) * 100).round()}%'),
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
        Text(_dets.isEmpty ? 'AI ไม่พบร่องรอยในมุมนี้' : 'ร่องรอยเดิม (${_dets.length})',
            style: const TextStyle(fontWeight: FontWeight.bold)),
        if (_dets.isNotEmpty && widget.editable)
          const Text('ปิดสวิตช์รายการที่ AI ตรวจผิด เพื่อไม่ให้นับเป็นรอยเดิม', style: TextStyle(fontSize: 12, color: Colors.black54)),
        for (final d in _dets)
          d['source'] == 'staff'
              ? ListTile(
                  contentPadding: EdgeInsets.zero,
                  title: Text('${d['damage_label']}'),
                  subtitle: Text('พนักงานเพิ่ม${_size(d)}'),
                  trailing: _busy == d['detection_id']
                      ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2))
                      : widget.editable
                          ? IconButton(icon: const Icon(Icons.delete_outline, color: Colors.red),
                              onPressed: _busy == null ? () => _delete(d) : null)
                          : null,
                )
              : SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  value: d['is_rejected'] != true,
                  onChanged: widget.editable && _busy == null ? (_) => _toggle(d) : null,
                  title: Text('${d['damage_label']}',
                      style: TextStyle(decoration: d['is_rejected'] == true ? TextDecoration.lineThrough : null)),
                  subtitle: Text('ความมั่นใจ ${((d['confidence'] as num) * 100).round()}%${_size(d)}'),
                  secondary: _busy == d['detection_id']
                      ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2))
                      : null,
                ),
        if (widget.editable)
          TextButton.icon(
            icon: _busy == -1
                ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                : const Icon(Icons.add),
            label: const Text('เพิ่มรอยเดิมที่ AI ไม่พบ'),
            onPressed: _busy == null ? _add : null,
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

  String _size(Map d) =>
      d['width_mm'] != null ? ' · ${(d['width_mm'] as num).round()}×${(d['height_mm'] as num).round()} มม.' : '';
}
