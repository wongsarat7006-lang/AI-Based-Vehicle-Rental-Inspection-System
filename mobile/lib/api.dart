import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

/// ที่อยู่เซิร์ฟเวอร์ = ลิงก์หน้าเว็บของระบบ (เช่น https://xxxx.trycloudflare.com)
/// เว็บ Next.js ส่งต่อ /api และ /files ไปที่ backend ให้ จึงใช้ลิงก์เดียวทั้ง API, ภาพ และลิงก์ลูกค้า
/// ตั้งค่าได้ในหน้าเข้าสู่ระบบ (บันทึกไว้ในเครื่อง) หรือกำหนดตอน build ด้วย --dart-define=SERVER_URL=...
const _defaultServer = String.fromEnvironment('SERVER_URL', defaultValue: 'http://10.0.2.2:3000');

String apiUrl = _defaultServer;
String get webUrl => apiUrl;

String normalizeServer(String s) {
  var v = s.trim();
  if (v.isEmpty) return _defaultServer;
  if (!v.startsWith('http://') && !v.startsWith('https://')) v = 'https://$v';
  return v.replaceAll(RegExp(r'/+$'), '');
}

class ApiException implements Exception {
  final String message;
  ApiException(this.message);
  @override
  String toString() => message;
}

/// Backend ส่ง URL แบบ relative (/files/..., /c/...) — ต่อด้วยที่อยู่เซิร์ฟเวอร์ที่แอปใช้อยู่
/// (รองรับ URL เก่าที่เป็น localhost ด้วย เพราะมือถือเปิด localhost ไม่ได้)
String _absolute(String url) {
  if (url.startsWith('/')) return '$apiUrl$url';
  final u = Uri.tryParse(url);
  if (u == null || !(u.host == 'localhost' || u.host == '127.0.0.1')) return url;
  return '$apiUrl${u.path}${u.hasQuery ? '?${u.query}' : ''}';
}

String fileUrl(String url) => _absolute(url);
String customerUrl(String url) => _absolute(url);

String baht(num? v) {
  if (v == null) return '-';
  final s = v.round().toString().replaceAllMapped(RegExp(r'\B(?=(\d{3})+(?!\d))'), (_) => ',');
  return '฿$s';
}

String fmtDate(dynamic iso) {
  final d = iso == null ? null : DateTime.tryParse(iso.toString());
  if (d == null) return '-';
  String p(int n) => n.toString().padLeft(2, '0');
  return '${p(d.day)}/${p(d.month)}/${d.year + 543} ${p(d.hour)}:${p(d.minute)}';
}

class Api {
  static String? _token;
  static void Function()? onUnauthorized;

  static Future<void> loadToken() async {
    final p = await SharedPreferences.getInstance();
    _token = p.getString('token');
    apiUrl = p.getString('server') ?? _defaultServer;
  }

  /// ตั้งที่อยู่เซิร์ฟเวอร์ใหม่ + ตรวจว่าเชื่อมต่อได้จริง (คืนโหมดของตัวตรวจจับ เช่น yolo / demo)
  static Future<String> setServer(String url) async {
    final v = normalizeServer(url);
    final r = await http.get(Uri.parse('$v/api/health')).timeout(const Duration(seconds: 10));
    if (r.statusCode != 200) throw ApiException('เชื่อมต่อเซิร์ฟเวอร์ไม่ได้ (HTTP ${r.statusCode}) — ตรวจลิงก์อีกครั้ง');
    final d = jsonDecode(utf8.decode(r.bodyBytes));
    apiUrl = v;
    final p = await SharedPreferences.getInstance();
    await p.setString('server', v);
    return '${d['detector']}';
  }

  static bool get loggedIn => _token != null;

  static Map<String, String> get _headers => {
        if (_token != null) 'Authorization': 'Bearer $_token',
        'Content-Type': 'application/json',
      };

  static dynamic _decode(http.Response r) {
    final body = utf8.decode(r.bodyBytes);
    if (r.statusCode == 401 && _token != null) {
      // token หมดอายุ / บัญชีถูกปิด -> กลับหน้าเข้าสู่ระบบ
      logout();
      onUnauthorized?.call();
    }
    if (r.statusCode >= 400) {
      try {
        throw ApiException(jsonDecode(body)['detail'].toString());
      } on FormatException {
        if (r.statusCode == 502 || r.statusCode == 530) throw ApiException('เซิร์ฟเวอร์ไม่ทำงาน — ตรวจว่าเปิดระบบไว้และลิงก์ยังถูกต้อง');
        if (r.statusCode == 524) throw ApiException('เซิร์ฟเวอร์ประมวลผลนานเกินไป — ลองใหม่อีกครั้ง');
        throw ApiException('HTTP ${r.statusCode}');
      }
    }
    return jsonDecode(body);
  }

  static Future<void> login(String email, String password) async {
    final r = await http.post(Uri.parse('$apiUrl/api/auth/login'),
        headers: {'Content-Type': 'application/json'}, body: jsonEncode({'email': email, 'password': password}));
    final d = _decode(r);
    _token = d['access_token'];
    final p = await SharedPreferences.getInstance();
    await p.setString('token', _token!);
  }

  static Future<void> logout() async {
    _token = null;
    (await SharedPreferences.getInstance()).remove('token');
  }

  static Future<dynamic> get(String path) async =>
      _decode(await http.get(Uri.parse('$apiUrl$path'), headers: _headers));

  static Future<dynamic> post(String path, [Map<String, dynamic>? body]) async =>
      _decode(await http.post(Uri.parse('$apiUrl$path'), headers: _headers, body: jsonEncode(body ?? {})));

  static Future<dynamic> patch(String path, Map<String, dynamic> body) async =>
      _decode(await http.patch(Uri.parse('$apiUrl$path'), headers: _headers, body: jsonEncode(body)));

  static Future<dynamic> delete(String path) async =>
      _decode(await http.delete(Uri.parse('$apiUrl$path'), headers: _headers));

  static Future<dynamic> uploadImage(int rentalId, String phase, String angle, File file) async {
    final req = http.MultipartRequest('POST', Uri.parse('$apiUrl/api/rentals/$rentalId/images'))
      ..headers['Authorization'] = 'Bearer $_token'
      ..fields['phase'] = phase
      ..fields['angle'] = angle
      ..files.add(await http.MultipartFile.fromPath('file', file.path));
    final res = await http.Response.fromStream(await req.send());
    return _decode(res);
  }
}
