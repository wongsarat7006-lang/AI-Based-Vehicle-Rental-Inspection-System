import 'package:flutter/material.dart';

import '../widgets/box_image.dart';

const damageTypes = {
  'scratch': 'รอยขีดข่วน',
  'dent': 'รอยบุบ',
  'crack': 'รอยแตกร้าว',
  'glass_shatter': 'กระจกแตก',
  'lamp_broken': 'ไฟแตก',
};

/// ลากนิ้วบนภาพเพื่อกำหนดกรอบความเสียหายที่ AI ตรวจไม่พบ
/// คืนค่า {'damage_type': ..., 'bbox': [x, y, w, h]} เป็นพิกเซลของภาพต้นฉบับ หรือ null ถ้ายกเลิก
class AddDamageScreen extends StatefulWidget {
  final String title;
  final Map image; // {url, width, height}
  const AddDamageScreen({super.key, required this.title, required this.image});

  @override
  State<AddDamageScreen> createState() => _AddDamageScreenState();
}

class _AddDamageScreenState extends State<AddDamageScreen> {
  Offset? _start;
  Rect? _rect; // พิกัดภาพจริง
  String _type = 'scratch';

  double get _w => (widget.image['width'] as num).toDouble();
  double get _h => (widget.image['height'] as num).toDouble();

  Offset _toImage(Offset p, double scale) =>
      Offset((p.dx / scale).clamp(0, _w), (p.dy / scale).clamp(0, _h));

  @override
  Widget build(BuildContext context) {
    final ok = _rect != null && _rect!.width >= 8 && _rect!.height >= 8;
    return Scaffold(
      appBar: AppBar(title: Text(widget.title)),
      body: ListView(padding: const EdgeInsets.all(12), children: [
        const Text('ลากนิ้วคลุมบริเวณที่เสียหาย ระบบจะวัดขนาด จัดระดับ และประเมินราคาให้อัตโนมัติ',
            style: TextStyle(fontSize: 12, color: Colors.black54)),
        const SizedBox(height: 8),
        LayoutBuilder(builder: (context, c) {
          final scale = c.maxWidth / _w;
          return GestureDetector(
            onPanStart: (d) => setState(() {
              _start = _toImage(d.localPosition, scale);
              _rect = Rect.fromPoints(_start!, _start!);
            }),
            onPanUpdate: (d) => setState(() => _rect = Rect.fromPoints(_start!, _toImage(d.localPosition, scale))),
            child: BoxImage(img: widget.image, boxes: [
              if (_rect != null)
                Box([_rect!.left, _rect!.top, _rect!.width, _rect!.height], color: Colors.red, label: damageTypes[_type]),
            ]),
          );
        }),
        const SizedBox(height: 12),
        DropdownButtonFormField<String>(
          value: _type,
          decoration: const InputDecoration(labelText: 'ประเภทความเสียหาย', border: OutlineInputBorder()),
          items: [for (final e in damageTypes.entries) DropdownMenuItem(value: e.key, child: Text(e.value))],
          onChanged: (v) => setState(() => _type = v!),
        ),
        if (!ok)
          const Padding(
            padding: EdgeInsets.only(top: 8),
            child: Text('ยังไม่ได้ลากกรอบ', style: TextStyle(color: Colors.orange, fontSize: 12)),
          ),
        const SizedBox(height: 12),
        FilledButton(
          onPressed: ok
              ? () => Navigator.of(context).pop({
                    'damage_type': _type,
                    'bbox': [_rect!.left, _rect!.top, _rect!.width, _rect!.height].map((v) => v.roundToDouble()).toList(),
                  })
              : null,
          child: const Text('เพิ่มความเสียหาย'),
        ),
      ]),
    );
  }
}
