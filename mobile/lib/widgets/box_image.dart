import 'package:flutter/material.dart';

import '../api.dart';

class Box {
  final List bbox; // [x, y, w, h] เป็นพิกเซลของภาพต้นฉบับ
  final Color color;
  final String? label;
  final bool dashed;
  const Box(this.bbox, {this.color = Colors.amber, this.label, this.dashed = false});
}

/// ภาพจาก Backend พร้อมกรอบความเสียหาย (เทียบเท่า BoxImage ฝั่งเว็บ)
class BoxImage extends StatelessWidget {
  final Map img; // {url, width, height}
  final List<Box> boxes;
  final BorderRadius radius;
  const BoxImage({super.key, required this.img, this.boxes = const [], this.radius = const BorderRadius.all(Radius.circular(10))});

  @override
  Widget build(BuildContext context) {
    final w = (img['width'] as num?)?.toDouble() ?? 4;
    final h = (img['height'] as num?)?.toDouble() ?? 3;
    return ClipRRect(
      borderRadius: radius,
      child: AspectRatio(
        aspectRatio: w / h,
        child: LayoutBuilder(builder: (context, c) {
          final s = c.maxWidth / w;
          return Stack(fit: StackFit.expand, children: [
            Image.network(fileUrl(img['url']), fit: BoxFit.fill,
                loadingBuilder: (_, child, p) => p == null ? child : const ColoredBox(color: Color(0xFFE2E8F0)),
                errorBuilder: (_, __, ___) => const ColoredBox(color: Color(0xFFE2E8F0),
                    child: Center(child: Icon(Icons.broken_image_outlined)))),
            for (final b in boxes)
              Positioned(
                left: (b.bbox[0] as num) * s, top: (b.bbox[1] as num) * s,
                width: (b.bbox[2] as num) * s, height: (b.bbox[3] as num) * s,
                child: CustomPaint(
                  painter: _BoxPainter(b.color, b.dashed),
                  child: b.label == null ? null : Align(
                    alignment: Alignment.topLeft,
                    child: FractionalTranslation(
                      translation: const Offset(0, -1),
                      child: Container(
                        color: b.color,
                        padding: const EdgeInsets.symmetric(horizontal: 3, vertical: 1),
                        child: Text(b.label!, maxLines: 1, softWrap: false,
                            style: const TextStyle(color: Colors.white, fontSize: 10, fontWeight: FontWeight.w600)),
                      ),
                    ),
                  ),
                ),
              ),
          ]);
        }),
      ),
    );
  }
}

class _BoxPainter extends CustomPainter {
  final Color color;
  final bool dashed;
  _BoxPainter(this.color, this.dashed);

  @override
  void paint(Canvas canvas, Size size) {
    final p = Paint()
      ..color = color
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2;
    final r = Offset.zero & size;
    if (!dashed) {
      canvas.drawRect(r, p);
      return;
    }
    const dash = 5.0, gap = 4.0;
    void line(Offset a, Offset b) {
      final len = (b - a).distance;
      final dir = (b - a) / len;
      for (double t = 0; t < len; t += dash + gap) {
        canvas.drawLine(a + dir * t, a + dir * (t + dash).clamp(0, len), p);
      }
    }
    line(r.topLeft, r.topRight);
    line(r.topRight, r.bottomRight);
    line(r.bottomRight, r.bottomLeft);
    line(r.bottomLeft, r.topLeft);
  }

  @override
  bool shouldRepaint(_BoxPainter old) => old.color != color || old.dashed != dashed;
}
