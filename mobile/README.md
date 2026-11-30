# แอปพนักงาน (Flutter)

แอปมือถือสำหรับพนักงานตรวจรถ: ดูคิวงาน ถ่ายภาพ 8 จุดพร้อม **Ghost Overlay** (ซ้อนภาพก่อนเช่ามุมเดียวกัน)
และ **ถ่ายอัตโนมัติเมื่อมือถือนิ่ง** แล้วส่งภาพไปให้ Backend วิเคราะห์ด้วย YOLOv8

> หน้าจอตรวจสอบผล/ปรับแก้ราคา/ลิงก์ลูกค้า ใช้ Web (Next.js) ที่ responsive บนมือถือได้ — แอปจะเปิดหน้าเว็บนั้นให้

## สร้างโปรเจกต์และรัน
```bash
cd mobile
flutter create . --platforms=android,ios --project-name vris_mobile   # สร้างไฟล์ android/ ios/ (ไม่ทับ lib/)
flutter pub get
flutter run --dart-define=API_URL=http://192.168.1.10:8000 --dart-define=WEB_URL=http://192.168.1.10:3000
```
- ใช้ IP ของเครื่องที่รัน Backend (มือถือกับคอมต้องอยู่ Wi-Fi เดียวกัน) และรัน backend ด้วย `--host 0.0.0.0`
- Android: เพิ่ม `<uses-permission android:name="android.permission.CAMERA"/>` และ `android:usesCleartextTraffic="true"` (ทดสอบผ่าน http) ใน `AndroidManifest.xml`
- iOS: เพิ่ม `NSCameraUsageDescription` ใน `Info.plist`
