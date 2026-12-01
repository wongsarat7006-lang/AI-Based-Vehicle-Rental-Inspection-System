import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

const apiUrl = String.fromEnvironment('API_URL', defaultValue: 'http://10.0.2.2:8000');
const webUrl = String.fromEnvironment('WEB_URL', defaultValue: 'http://10.0.2.2:3000');

class ApiException implements Exception {
  final String message;
  ApiException(this.message);
  @override
  String toString() => message;
}

/// Backend สร้าง URL จาก PUBLIC_BASE_URL / WEB_BASE_URL ซึ่งค่าเริ่มต้นเป็น localhost
/// มือถือเปิด localhost ไม่ได้ จึงเปลี่ยน origin ให้ตรงกับ API_URL / WEB_URL ที่แอปใช้อยู่
String _rebase(String url, String base) {
  final u = Uri.tryParse(url);
  if (u == null || !(u.host == 'localhost' || u.host == '127.0.0.1')) return url;
  final b = Uri.parse(base);
  return u.replace(scheme: b.scheme, host: b.host, port: b.port).toString();
}

String fileUrl(String url) => _rebase(url, apiUrl);
String customerUrl(String url) => _rebase(url, webUrl);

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

  static Future<void> loadToken() async {
    final p = await SharedPreferences.getInstance();
    _token = p.getString('token');
  }

  static bool get loggedIn => _token != null;

  static Map<String, String> get _headers => {
        if (_token != null) 'Authorization': 'Bearer $_token',
        'Content-Type': 'application/json',
      };

  static dynamic _decode(http.Response r) {
    final body = utf8.decode(r.bodyBytes);
    if (r.statusCode >= 400) {
      try {
        throw ApiException(jsonDecode(body)['detail'].toString());
      } on FormatException {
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
