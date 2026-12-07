import 'dart:async';
import 'dart:io';
import 'dart:math';

import 'package:camera/camera.dart';
import 'package:flutter/foundation.dart' show kDebugMode;
import 'package:flutter/material.dart';
import 'package:flutter_svg/flutter_svg.dart';
import 'package:image_picker/image_picker.dart';
import 'package:sensors_plus/sensors_plus.dart';

import '../angle_guide.dart';

/// หน้าถ่ายภาพแบบช่วยจัดตำแหน่ง (ภาพที่ 3.7)
/// - Ghost Overlay: ซ้อนภาพก่อนเช่ามุมเดียวกันแบบโปร่งใส ให้ถ่ายซ้ำในมุม/ระยะเดิม
/// - ถ่ายอัตโนมัติ: เมื่อมือถือนิ่ง (accelerometer) ต่อเนื่อง ~1 วินาที จะนับถอยหลังและถ่ายเอง ลดภาพเบลอจากมือสั่น
/// การจัดตำแหน่งละเอียด (Homography) ทำที่ Backend ด้วย OpenCV อีกชั้นหนึ่ง
class CaptureScreen extends StatefulWidget {
  final String title;
  final String angle;
  final String? ghostUrl;
  const CaptureScreen({super.key, required this.title, required this.angle, this.ghostUrl});

  @override
  State<CaptureScreen> createState() => _CaptureScreenState();
}

class _CaptureScreenState extends State<CaptureScreen> {
  CameraController? _cam;
  StreamSubscription? _accSub;
  double _opacity = 0.35;
  bool _auto = true;
  bool _showGuide = true;
  int _stableMs = 0;
  DateTime _last = DateTime.now();
  bool _taking = false;
  String? _err;
  File? _captured; // ภาพที่ถ่าย/เลือกแล้วแต่ยังไม่กดยืนยัน -- ให้ดูก่อนว่าจะใช้ภาพนี้หรือถ่ายใหม่

  static const _stableNeeded = 1200; // ms
  static const _shakeThreshold = 0.35; // m/s^2 (ไม่รวมแรงโน้มถ่วง)

  @override
  void initState() {
    super.initState();
    _init();
    _accSub = userAccelerometerEventStream().listen((e) {
      final now = DateTime.now();
      final dt = now.difference(_last).inMilliseconds;
      _last = now;
      final mag = sqrt(e.x * e.x + e.y * e.y + e.z * e.z);
      setState(() => _stableMs = mag < _shakeThreshold ? _stableMs + dt : 0);
      if (_auto && _captured == null && _stableMs >= _stableNeeded && !_taking) _take();
    });
  }

  Future<void> _init() async {
    try {
      final cams = await availableCameras();
      final back = cams.firstWhere((c) => c.lensDirection == CameraLensDirection.back, orElse: () => cams.first);
      // 1080p: ละเอียดพอเห็นรอยขีดข่วนเล็ก ๆ และไฟล์ยังเล็ก (~1MB) อัปโหลดผ่านเน็ตมือถือได้เร็ว
      final ctrl = CameraController(back, ResolutionPreset.veryHigh, enableAudio: false);
      await ctrl.initialize();
      if (!mounted) return;
      setState(() => _cam = ctrl);
    } catch (e) {
      setState(() => _err = 'เปิดกล้องไม่ได้: $e');
    }
  }

  Future<void> _take() async {
    final c = _cam;
    if (c == null || !c.value.isInitialized || _taking) return;
    _taking = true;
    try {
      final x = await c.takePicture();
      if (mounted) setState(() { _captured = File(x.path); _taking = false; });
    } catch (e) {
      setState(() => _err = e.toString());
      _taking = false;
    }
  }

  /// เลือกภาพจากคลังภาพแทนการถ่ายจริง — เฉพาะ debug build เพื่อทดสอบ flow โดยไม่ต้องมีรถจริง
  Future<void> _pickFromGallery() async {
    final x = await ImagePicker().pickImage(source: ImageSource.gallery);
    if (x != null && mounted) setState(() => _captured = File(x.path));
  }

  @override
  void dispose() {
    _accSub?.cancel();
    _cam?.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (_captured != null) return _reviewView();
    final progress = (_stableMs / _stableNeeded).clamp(0.0, 1.0);
    return Scaffold(
      backgroundColor: Colors.black,
      appBar: AppBar(title: Text('ถ่ายภาพ: ${widget.title}'), backgroundColor: Colors.black, foregroundColor: Colors.white),
      body: Column(children: [
        Expanded(
          child: Padding(
            padding: const EdgeInsets.all(10),
            child: ClipRRect(
              borderRadius: BorderRadius.circular(22),
              child: Stack(fit: StackFit.expand, children: [
                Container(color: const Color(0xFF0B1220)),
                if (_cam != null) Center(child: CameraPreview(_cam!)),
                if (widget.ghostUrl != null)
                  IgnorePointer(child: Opacity(opacity: _opacity, child: Image.network(widget.ghostUrl!, fit: BoxFit.contain))),
                // กรอบนำทางรูปทรงรถของมุมนี้ กันถ่ายผิดจุด
                if (_showGuide)
                  IgnorePointer(child: Center(child: AspectRatio(aspectRatio: 4 / 3,
                      child: SvgPicture.string(guideSvg(widget.angle), fit: BoxFit.contain)))),
                Positioned(
                  left: 12, right: 12, top: 12,
                  child: Container(
                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 9),
                    decoration: BoxDecoration(color: Colors.black.withOpacity(0.55), borderRadius: BorderRadius.circular(999)),
                    child: Text(guideTips[widget.angle] ?? 'จัดให้ตัวรถพอดีกับกรอบ',
                        textAlign: TextAlign.center, style: const TextStyle(color: Colors.white, fontSize: 12.5, fontWeight: FontWeight.w600)),
                  ),
                ),
                IgnorePointer(
                  child: AnimatedContainer(
                    duration: const Duration(milliseconds: 200),
                    margin: const EdgeInsets.all(16),
                    decoration: BoxDecoration(
                      border: Border.all(color: progress >= 1 ? const Color(0xFFA3E635) : Colors.white38, width: 2.5),
                      borderRadius: BorderRadius.circular(18)),
                  ),
                ),
                if (_err != null) Center(child: Padding(padding: const EdgeInsets.all(20),
                    child: Text(_err!, textAlign: TextAlign.center, style: const TextStyle(color: Colors.white)))),
                Positioned(
                  left: 0, right: 0, bottom: 14,
                  child: Center(child: Container(
                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                    decoration: BoxDecoration(color: Colors.black.withOpacity(0.5), borderRadius: BorderRadius.circular(999)),
                    child: Text(
                      _auto ? (progress >= 1 ? 'กำลังถ่าย…' : 'ถือให้นิ่งเพื่อถ่ายอัตโนมัติ ${(progress * 100).round()}%') : 'โหมดกดถ่ายเอง',
                      style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w700, fontSize: 12.5)),
                  )),
                ),
              ]),
            ),
          ),
        ),
        Padding(
          padding: const EdgeInsets.all(12),
          child: Column(children: [
            if (widget.ghostUrl != null)
              Row(children: [
                const Text('ภาพอ้างอิง', style: TextStyle(color: Colors.white70)),
                Expanded(child: Slider(value: _opacity, min: 0, max: 0.8, onChanged: (v) => setState(() => _opacity = v))),
              ]),
            Row(mainAxisAlignment: MainAxisAlignment.spaceEvenly, children: [
              TextButton(onPressed: () => setState(() => _showGuide = !_showGuide),
                  child: Text(_showGuide ? 'ซ่อนกรอบ' : 'แสดงกรอบ', style: const TextStyle(color: Colors.white))),
              TextButton(onPressed: () => setState(() => _auto = !_auto),
                  child: Text(_auto ? 'ปิดถ่ายอัตโนมัติ' : 'เปิดถ่ายอัตโนมัติ', style: const TextStyle(color: Colors.white))),
              if (kDebugMode)
                IconButton(onPressed: _pickFromGallery, tooltip: 'เลือกจากคลังภาพ (ทดสอบ)',
                    icon: const Icon(Icons.photo_library, color: Colors.white70)),
              GestureDetector(
                onTap: _take,
                child: AnimatedContainer(
                  duration: const Duration(milliseconds: 200),
                  width: 72, height: 72,
                  decoration: BoxDecoration(
                    shape: BoxShape.circle,
                    border: Border.all(color: progress >= 1 ? const Color(0xFFA3E635) : Colors.white, width: 4),
                    color: Colors.white24,
                  ),
                ),
              ),
            ]),
          ]),
        ),
      ]),
    );
  }

  /// ให้ดูภาพที่ถ่าย/เลือกมาก่อนยืนยัน -- กันใช้ภาพผิดตำแหน่ง/เบลอโดยไม่รู้ตัว
  Widget _reviewView() {
    return Scaffold(
      backgroundColor: Colors.black,
      appBar: AppBar(title: Text('ตรวจสอบภาพ: ${widget.title}'), backgroundColor: Colors.black, foregroundColor: Colors.white),
      body: Column(children: [
        Expanded(child: Center(child: InteractiveViewer(child: Image.file(_captured!, fit: BoxFit.contain)))),
        Padding(
          padding: const EdgeInsets.all(16),
          child: Row(mainAxisAlignment: MainAxisAlignment.spaceEvenly, children: [
            OutlinedButton.icon(
              icon: const Icon(Icons.replay),
              label: const Text('ถ่ายใหม่'),
              style: OutlinedButton.styleFrom(foregroundColor: Colors.white, side: const BorderSide(color: Colors.white)),
              onPressed: () => setState(() => _captured = null),
            ),
            FilledButton.icon(
              icon: const Icon(Icons.check),
              label: const Text('ใช้ภาพนี้'),
              onPressed: () => Navigator.of(context).pop(_captured),
            ),
          ]),
        ),
      ]),
    );
  }
}
