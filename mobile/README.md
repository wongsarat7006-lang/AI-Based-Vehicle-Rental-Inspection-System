# แอปพนักงาน (Flutter)

แอปมือถือสำหรับพนักงานตรวจรถ ทำงานครบทั้ง flow โดยไม่ต้องเปิดหน้าเว็บ

| หน้าจอ | ไฟล์ | ทำอะไร |
|---|---|---|
| คิวงาน | `screens/jobs_screen.dart` | การ์ดสถิติ + รายการสัญญาเช่า ปุ่มเปลี่ยนตามสถานะ |
| ตรวจสภาพ 8 มุม | `screens/inspection_screen.dart` | ถ่ายภาพ 8 จุด, แจ้งเตือนภาพเบลอ/มืด, เลขไมล์/น้ำมัน |
| กล้อง | `screens/capture_screen.dart` | **Ghost Overlay** ภาพก่อนเช่า + กรอบนำทาง + **ถ่ายอัตโนมัติเมื่อมือถือนิ่ง** |
| ผล AI รายมุม | `screens/image_detail_screen.dart` | ดูกรอบที่ YOLOv8 ตรวจพบ, ปฏิเสธผลที่ผิด, ถ่ายใหม่ |
| ส่งมอบรถ | `screens/handover_screen.dart` | QR ลิงก์ลูกค้า, เลือกความคุ้มครองแทนลูกค้า, รอลายเซ็น (อัปเดตอัตโนมัติ), PDF |
| ตรวจสอบผลคืนรถ | `screens/review_screen.dart` | ภาพก่อน/หลัง (จัดตำแหน่งแล้ว) พร้อมกรอบ, เปลี่ยนใหม่/เดิม, ระดับความรุนแรง, ปรับราคา, ไม่คิดเงิน, สรุป MIN(ค่าเสียหาย, Excess), ยืนยันผล |

## ที่อยู่เซิร์ฟเวอร์
แอปใช้ **ลิงก์เดียวกับหน้าเว็บของระบบ** (Next.js ส่งต่อ `/api` และ `/files` ไปที่ backend ให้)
ตั้งได้ที่หน้าเข้าสู่ระบบ → "เซิร์ฟเวอร์" → ใส่ลิงก์ → "ทดสอบการเชื่อมต่อ" (บันทึกไว้ในเครื่อง)

| ใช้งานแบบ | ที่อยู่เซิร์ฟเวอร์ |
|---|---|
| ทดสอบผ่านอินเทอร์เน็ต (`start_test.bat`) | `https://xxxx.trycloudflare.com` |
| Wi-Fi เดียวกับคอม (`start_backend.bat` + `start_web.bat`) | `http://<IP คอม>:3000` |
| Android Emulator | `http://10.0.2.2:3000` (ค่าเริ่มต้น) |

## รัน / สร้าง APK
```bash
cd mobile
flutter pub get
flutter run                                   # หรือ --dart-define=SERVER_URL=https://... เพื่อตั้งค่าเริ่มต้น
flutter build apk --release                   # -> build/app/outputs/flutter-apk/app-release.apk
```
- token หมดอายุ / บัญชีถูกปิด → แอปพากลับหน้าเข้าสู่ระบบเอง

## หมายเหตุ
- ทดสอบ build กับ Flutter 3.22 — `pubspec.yaml` ล็อก `camera_android_camerax: 0.6.7+2` ไว้ เพราะเวอร์ชันใหม่กว่าต้องใช้ Flutter 3.24+
  ถ้าอัปเกรด Flutter แล้วลบ `dependency_overrides` ออกได้
- สิทธิ์ที่ตั้งไว้แล้ว: Android `CAMERA`, `INTERNET`, `usesCleartextTraffic` (ทดสอบผ่าน http) · iOS `NSCameraUsageDescription`, `NSAllowsArbitraryLoads`
  ก่อนใช้งานจริงควรใช้ HTTPS แล้วปิด cleartext / arbitrary loads
