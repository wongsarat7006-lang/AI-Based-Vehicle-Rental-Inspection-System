import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:qr_flutter/qr_flutter.dart';

import '../api.dart';

/// QR + ลิงก์สำหรับลูกค้า (ไม่ต้องมีบัญชี) — ให้ลูกค้าสแกนจากหน้าจอพนักงาน
class CustomerLink extends StatelessWidget {
  final String url;
  const CustomerLink({super.key, required this.url});

  @override
  Widget build(BuildContext context) {
    final link = customerUrl(url);
    return Column(children: [
      Container(
        color: Colors.white,
        padding: const EdgeInsets.all(8),
        child: QrImageView(data: link, size: 200),
      ),
      const SizedBox(height: 6),
      const Text('ให้ลูกค้าสแกน QR ด้วยกล้องมือถือ', style: TextStyle(fontSize: 12)),
      TextButton.icon(
        icon: const Icon(Icons.copy, size: 16),
        label: Text(link, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 12)),
        onPressed: () {
          Clipboard.setData(ClipboardData(text: link));
          ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('คัดลอกลิงก์ลูกค้าแล้ว')));
        },
      ),
    ]);
  }
}
