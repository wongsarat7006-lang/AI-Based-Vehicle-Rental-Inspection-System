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

## รัน
```bash
cd mobile
flutter pub get
flutter run --dart-define=API_URL=http://192.168.1.10:8000 --dart-define=WEB_URL=http://192.168.1.10:3000
```
- ใช้ IP ของเครื่องที่รัน Backend (มือถือกับคอมต้องอยู่ Wi-Fi เดียวกัน) และรัน backend ด้วย `--host 0.0.0.0`
- ถ้าไม่ใส่ `--dart-define` จะใช้ `10.0.2.2` (Android Emulator มองเห็นเครื่องคอมด้วย IP นี้)
- แอปแปลง URL `localhost` ที่ Backend ส่งมา (ภาพ, PDF, ลิงก์ลูกค้า) เป็น `API_URL` / `WEB_URL` ให้เอง
  แต่ QR ที่ลูกค้าสแกนต้องเปิดได้จากมือถือลูกค้า — ตั้ง `WEB_URL` เป็น IP จริง หรือตั้ง `WEB_BASE_URL` ใน `backend/.env`
- สร้าง APK: `flutter build apk --release` → `build/app/outputs/flutter-apk/app-release.apk`

## หมายเหตุ
- ทดสอบ build กับ Flutter 3.22 — `pubspec.yaml` ล็อก `camera_android_camerax: 0.6.7+2` ไว้ เพราะเวอร์ชันใหม่กว่าต้องใช้ Flutter 3.24+
  ถ้าอัปเกรด Flutter แล้วลบ `dependency_overrides` ออกได้
- สิทธิ์ที่ตั้งไว้แล้ว: Android `CAMERA`, `INTERNET`, `usesCleartextTraffic` (ทดสอบผ่าน http) · iOS `NSCameraUsageDescription`, `NSAllowsArbitraryLoads`
  ก่อนใช้งานจริงควรใช้ HTTPS แล้วปิด cleartext / arbitrary loads
