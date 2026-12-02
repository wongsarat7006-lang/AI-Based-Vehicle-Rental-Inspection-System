import 'package:flutter_test/flutter_test.dart';
import 'package:vris_mobile/api.dart';

void main() {
  group('normalizeServer', () {
    test('empty string falls back to the default server', () {
      // ค่าเริ่มต้นตาม String.fromEnvironment('SERVER_URL', defaultValue: ...) ใน api.dart
      // เมื่อรัน `flutter test` โดยไม่ตั้ง --dart-define=SERVER_URL=...
      expect(normalizeServer(''), 'http://10.0.2.2:3000');
    });
    test('blank (whitespace-only) string also falls back to the default', () {
      expect(normalizeServer('   '), 'http://10.0.2.2:3000');
    });
    test('trims whitespace', () {
      expect(normalizeServer('  https://example.com  '), 'https://example.com');
    });
    test('adds https scheme when missing', () {
      expect(normalizeServer('example.com'), 'https://example.com');
    });
    test('keeps existing http scheme', () {
      expect(normalizeServer('http://example.com'), 'http://example.com');
    });
    test('strips trailing slashes', () {
      expect(normalizeServer('https://example.com///'), 'https://example.com');
    });
  });

  group('baht', () {
    test('formats with thousands separators', () {
      expect(baht(1234567), '฿1,234,567');
    });
    test('rounds to nearest baht', () {
      expect(baht(999.6), '฿1,000');
    });
    test('null shows a dash', () {
      expect(baht(null), '-');
    });
    test('zero formats as 0', () {
      expect(baht(0), '฿0');
    });
  });

  group('fmtDate', () {
    test('null shows a dash', () {
      expect(fmtDate(null), '-');
    });
    test('invalid string shows a dash', () {
      expect(fmtDate('not-a-date'), '-');
    });
    test('converts to Buddhist calendar year and pads components', () {
      expect(fmtDate('2024-01-05T09:03:00'), '05/01/2567 09:03');
    });
  });

  group('fileUrl / customerUrl', () {
    test('relative paths are prefixed with the configured server', () {
      apiUrl = 'https://example.trycloudflare.com';
      expect(fileUrl('/files/a.jpg'), 'https://example.trycloudflare.com/files/a.jpg');
      expect(customerUrl('/c/abc'), 'https://example.trycloudflare.com/c/abc');
    });
    test('absolute non-localhost URLs pass through unchanged', () {
      apiUrl = 'https://example.trycloudflare.com';
      expect(fileUrl('https://cdn.example.com/x.jpg'), 'https://cdn.example.com/x.jpg');
    });
    test('localhost URLs are rewritten against the configured server', () {
      apiUrl = 'https://example.trycloudflare.com';
      expect(fileUrl('http://localhost:8000/files/a.jpg?x=1'),
          'https://example.trycloudflare.com/files/a.jpg?x=1');
    });
  });
}
