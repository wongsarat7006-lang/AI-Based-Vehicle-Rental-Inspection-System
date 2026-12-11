import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

import '../api.dart';
import '../widgets/box_image.dart';
import '../widgets/customer_link.dart';
import 'add_damage_screen.dart';
import 'inspection_screen.dart';

const _sevLabel = {'minor': 'เล็กน้อย', 'moderate': 'ปานกลาง', 'severe': 'รุนแรง'};
const _sevColor = {'minor': Colors.amber, 'moderate': Colors.deepOrange, 'severe': Colors.red};
const _newColor = Color(0xFFEF4444);
const _oldColor = Color(0xFF94A3B8);

/// ตรวจสอบและยืนยันผลการคืนรถ (ภาพที่ 3.10–3.12) — ผล AI เป็นข้อเสนอแนะ พนักงานปรับแก้ได้ก่อนยืนยัน
class ReviewScreen extends StatefulWidget {
  final int rentalId;
  const ReviewScreen({super.key, required this.rentalId});

  @override
  State<ReviewScreen> createState() => _ReviewScreenState();
}

class _ReviewScreenState extends State<ReviewScreen> {
  Map<String, dynamic>? _r;
  String? _err;
  bool _busy = false;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final d = await Api.get('/api/rentals/${widget.rentalId}');
      if (mounted) setState(() { _r = d; _err = null; });
    } catch (e) {
      if (mounted) setState(() => _err = e.toString());
    }
  }

  /// เรียก API แล้วใช้ rental_detail ที่ได้กลับมา (หรือโหลดใหม่)
  Future<void> _act(Future<dynamic> Function() fn) async {
    setState(() { _busy = true; _err = null; });
    try {
      final d = await fn();
      if (d is Map && d['rental_id'] != null) {
        setState(() => _r = Map<String, dynamic>.from(d));
      } else {
        await _load();
      }
    } catch (e) {
      setState(() => _err = e.toString());
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _patchComp(int cid, Map<String, dynamic> body) => _act(() => Api.patch('/api/comparisons/$cid', body));
  Future<void> _deleteComp(int cid) => _act(() => Api.delete('/api/comparisons/$cid'));

  /// กันกดลบพลาด: รายการที่พนักงานเพิ่มเองลบแล้วกู้คืนไม่ได้
  Future<void> _confirmDelete(int cid) async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('ลบรายการนี้?'),
        content: const Text('รายการความเสียหายที่เพิ่มเองจะถูกลบและกู้คืนไม่ได้'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('ยกเลิก')),
          FilledButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('ลบ')),
        ],
      ),
    );
    if (ok == true) _deleteComp(cid);
  }

  /// เลือกมุม -> ลากกรอบบนภาพหลังคืนรถ -> บันทึกเป็นความเสียหายใหม่ (คิดราคาอัตโนมัติ)
  Future<void> _addDamage() async {
    final r = _r!;
    final aligned = r['images']['aligned'] as Map;
    final angles = (r['angles'] as List).cast<Map>().where((a) => aligned[a['code']] != null).toList();
    final angle = await showModalBottomSheet<Map>(
      context: context,
      builder: (ctx) => SafeArea(
        child: ListView(shrinkWrap: true, children: [
          const ListTile(title: Text('เลือกมุมที่พบความเสียหาย', style: TextStyle(fontWeight: FontWeight.bold))),
          for (final a in angles) ListTile(title: Text(a['label']), onTap: () => Navigator.pop(ctx, a)),
        ]),
      ),
    );
    if (angle == null || !mounted) return;
    final res = await Navigator.of(context).push<Map>(MaterialPageRoute(
        builder: (_) => AddDamageScreen(title: 'ความเสียหายใหม่ · ${angle['label']}', image: aligned[angle['code']])));
    if (res == null) return;
    await _act(() => Api.post('/api/rentals/${widget.rentalId}/comparisons', {'angle': angle['code'], ...res}));
  }
  Future<void> _patchAsm(int aid, Map<String, dynamic> body) => _act(() => Api.patch('/api/assessments/$aid', body));

  Future<void> _editCost(Map a) async {
    final ctrl = TextEditingController(text: '${((a['adjusted_cost'] ?? a['estimated_cost']) as num).round()}');
    final v = await showDialog<double>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('ปรับค่าเสียหาย'),
        content: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.start, children: [
          if (a['reference'] != null)
            Text('ราคาอ้างอิง ${baht(a['reference']['price_min'])} – ${baht(a['reference']['price_max'])}',
                style: const TextStyle(fontSize: 12)),
          Text('AI เสนอ ${baht(a['estimated_cost'])}', style: const TextStyle(fontSize: 12)),
          TextField(controller: ctrl, autofocus: true, keyboardType: TextInputType.number,
              decoration: const InputDecoration(suffixText: 'บาท')),
        ]),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('ยกเลิก')),
          FilledButton(onPressed: () => Navigator.pop(ctx, double.tryParse(ctrl.text)), child: const Text('บันทึก')),
        ],
      ),
    );
    if (v != null && v >= 0) _patchAsm(a['assessment_id'], {'adjusted_cost': v});
  }

  @override
  Widget build(BuildContext context) {
    final r = _r;
    return Scaffold(
      appBar: AppBar(title: const Text('ตรวจสอบผลการคืนรถ'), actions: [
        IconButton(icon: const Icon(Icons.refresh), onPressed: _busy ? null : _load),
      ]),
      body: r == null
          ? Center(child: _err != null ? Text(_err!) : const CircularProgressIndicator())
          : Stack(children: [
              RefreshIndicator(onRefresh: _load, child: _safeBody(r)),
              if (_busy) const LinearProgressIndicator(),
            ]),
    );
  }

  /// กัน API ส่งข้อมูลไม่ครบแล้วแครชทั้งหน้าจอ (map access ซ้อนหลายชั้นใน _body)
  Widget _safeBody(Map r) {
    try {
      return _body(r);
    } catch (_) {
      return Center(
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          const Text('เกิดข้อผิดพลาดในการแสดงผล'),
          const SizedBox(height: 8),
          TextButton(onPressed: _load, child: const Text('ลองใหม่')),
        ]),
      );
    }
  }

  Widget _body(Map r) {
    final comps = (r['comparisons'] as List).cast<Map>();
    final newCount = comps.where((c) => c['is_new_damage'] == true && c['assessment']?['status'] != 'rejected').length;
    final angles = (r['angles'] as List).cast<Map>();
    final aligned = r['images']['aligned'] as Map;
    final withFinds = angles.where((a) => aligned[a['code']] != null && comps.any((c) => c['angle'] == a['code'])).toList();
    final clean = angles.where((a) => aligned[a['code']] != null && !comps.any((c) => c['angle'] == a['code'])).toList();
    // แผนผังตัวรถ (diagram.new) คือเลขลำดับที่เป็นมาตรฐานของระบบ (ตรงกับรายงาน PDF) — ใช้เลขเดียวกันนี้แทนการนับตำแหน่งเอง
    final newNo = <int, int>{
      for (final m in ((r['diagram']?['new'] as List?) ?? const []))
        (m['comparison_id'] as num).toInt(): (m['no'] as num).toInt(),
    };

    return ListView(padding: const EdgeInsets.all(12), children: [
      Text('${r['vehicle']['brand']} ${r['vehicle']['model']} · ${r['vehicle']['license_plate']}',
          style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
      Text('${r['customer']['name']} · ความคุ้มครอง: ${r['coverage']?['name'] ?? 'ไม่มี'}',
          style: const TextStyle(color: Colors.black54)),
      if (_err != null) Padding(padding: const EdgeInsets.only(top: 8), child: Text(_err!, style: const TextStyle(color: Colors.red))),
      const SizedBox(height: 8),
      Container(
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: newCount > 0 ? Colors.red.shade50 : Colors.green.shade50,
          borderRadius: BorderRadius.circular(10),
        ),
        child: Text(newCount > 0 ? 'พบความเสียหายใหม่ $newCount จุด' : 'ไม่พบความเสียหายใหม่',
            style: TextStyle(fontWeight: FontWeight.bold, color: newCount > 0 ? Colors.red.shade800 : Colors.green.shade800)),
      ),
      if (r['status'] == 'post_inspected')
        Align(
          alignment: Alignment.centerLeft,
          child: TextButton.icon(
            icon: const Icon(Icons.add),
            label: const Text('เพิ่มความเสียหายที่ AI ไม่พบ'),
            onPressed: _busy ? null : _addDamage,
          ),
        ),

      // ส่วนที่ 1–2: ภาพเปรียบเทียบ + รายการความเสียหายของแต่ละมุม
      for (final a in withFinds) _angleCard(r, a, comps.where((c) => c['angle'] == a['code']).toList(), newNo),
      if (clean.isNotEmpty)
        Card(
          child: Padding(
            padding: const EdgeInsets.all(12),
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text('มุมที่ไม่พบความผิดปกติ (${clean.length})',
                  style: TextStyle(fontWeight: FontWeight.w600, color: Colors.green.shade700)),
              const SizedBox(height: 8),
              GridView.count(
                crossAxisCount: 3, shrinkWrap: true, physics: const NeverScrollableScrollPhysics(),
                mainAxisSpacing: 6, crossAxisSpacing: 6, childAspectRatio: 0.95,
                children: [
                  for (final a in clean)
                    Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                      BoxImage(img: aligned[a['code']], radius: BorderRadius.circular(6)),
                      Text(a['label'], style: const TextStyle(fontSize: 11), maxLines: 1, overflow: TextOverflow.ellipsis),
                    ]),
                ],
              ),
            ]),
          ),
        ),

      // ส่วนที่ 3: สรุปค่าเสียหายและความคุ้มครอง
      _summary(r),
      _actions(r),
      const SizedBox(height: 24),
    ]);
  }

  Widget _angleCard(Map r, Map a, List<Map> cs, Map<int, int> newNo) {
    final pre = r['images']['pre'][a['code']];
    final al = r['images']['aligned'][a['code']];
    final score = al['alignment_score'] as num?;
    return Card(
      margin: const EdgeInsets.only(top: 12),
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Row(children: [
            Expanded(child: Text(a['label'], style: const TextStyle(fontWeight: FontWeight.bold))),
            Text('Alignment ${score == null ? '-' : '${(score * 100).round()}%'}',
                style: TextStyle(fontSize: 12, color: score != null && score < 0.3 ? Colors.red : Colors.black54)),
          ]),
          if (score != null && score < 0.3)
            const Text('มุมต่างจากภาพก่อนเช่ามาก ควรตรวจด้วยตา', style: TextStyle(fontSize: 12, color: Colors.red)),
          const SizedBox(height: 8),
          const Text('ก่อนเช่า', style: TextStyle(fontSize: 12, color: Colors.black54)),
          if (pre != null)
            BoxImage(img: pre, boxes: [
              for (final d in (pre['detections'] as List).where((d) => d['is_rejected'] != true))
                Box(d['bbox'], color: _oldColor, dashed: true, label: 'เดิม'),
            ])
          else
            const Text('ไม่มีภาพก่อนเช่า'),
          const SizedBox(height: 8),
          const Text('หลังคืนรถ (จัดตำแหน่งแล้ว)', style: TextStyle(fontSize: 12, color: Colors.black54)),
          BoxImage(img: al, boxes: [
            for (final c in cs.where((c) => c['post_detection'] != null && c['assessment']?['status'] != 'rejected'))
              Box(c['post_detection']['bbox'],
                  color: c['is_new_damage'] == true ? _newColor : _oldColor,
                  label: '${c['is_new_damage'] == true ? '#${newNo[c['comparison_id']]} ใหม่' : 'เดิม'} ${c['damage_label']}'),
          ]),
          for (final c in cs) _compTile(c, newNo[c['comparison_id']]),
        ]),
      ),
    );
  }

  Widget _compTile(Map c, int? no) {
    final a = c['assessment'] as Map?;
    final isNew = c['is_new_damage'] == true;
    final rejected = a?['status'] == 'rejected';
    final det = c['post_detection'] as Map?;
    final cost = a == null ? null : (a['adjusted_cost'] ?? a['estimated_cost']) as num;
    return Opacity(
      opacity: rejected ? 0.45 : 1,
      child: Container(
        margin: const EdgeInsets.only(top: 10),
        padding: const EdgeInsets.all(10),
        decoration: BoxDecoration(
          border: Border.all(color: isNew ? _newColor.withOpacity(0.5) : Colors.black12),
          borderRadius: BorderRadius.circular(10),
        ),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Row(children: [
            Expanded(
              child: Text(no != null ? '#$no ${c['damage_label']}' : '${c['damage_label']}',
                  style: const TextStyle(fontWeight: FontWeight.w600)),
            ),
            if (det != null)
              Text('${det['source'] == 'staff' ? 'พนักงานเพิ่ม' : 'AI ${((det['confidence'] as num) * 100).round()}%'}'
                  '${det['width_mm'] != null ? ' · ${(det['width_mm'] as num).round()}×${(det['height_mm'] as num).round()} มม.' : ''}',
                  style: const TextStyle(fontSize: 12, color: Colors.black54)),
          ]),
          const SizedBox(height: 8),
          SegmentedButton<bool>(
            segments: const [
              ButtonSegment(value: true, label: Text('ความเสียหายใหม่')),
              ButtonSegment(value: false, label: Text('มีอยู่เดิม')),
            ],
            selected: {isNew},
            showSelectedIcon: false,
            onSelectionChanged: _busy || rejected ? null : (s) => _patchComp(c['comparison_id'], {'is_new_damage': s.first}),
          ),
          if (isNew) ...[
            const SizedBox(height: 8),
            Row(children: [
              const Text('ระดับ: '),
              for (final s in _sevLabel.keys)
                Padding(
                  padding: const EdgeInsets.only(right: 4),
                  child: ChoiceChip(
                    label: Text(_sevLabel[s]!, style: const TextStyle(fontSize: 12)),
                    selected: c['severity'] == s,
                    selectedColor: _sevColor[s]!.withOpacity(0.25),
                    visualDensity: VisualDensity.compact,
                    onSelected: _busy || rejected || c['severity'] == s
                        ? null
                        : (_) => _patchComp(c['comparison_id'], {'severity': s}),
                  ),
                ),
            ]),
          ],
          if (a != null) ...[
            const Divider(height: 16),
            if (a['reference'] != null)
              Text('ราคาอ้างอิง ${baht(a['reference']['price_min'])} – ${baht(a['reference']['price_max'])}',
                  style: const TextStyle(fontSize: 12, color: Colors.black54)),
            Row(children: [
              Expanded(
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Text('ค่าเสียหาย ${baht(cost)}', style: const TextStyle(fontWeight: FontWeight.w600)),
                  if (a['adjusted_cost'] != null)
                    Text('AI เสนอ ${baht(a['estimated_cost'])}', style: const TextStyle(fontSize: 11, color: Colors.black45)),
                  Text('ผู้เช่าจ่าย ${baht(a['customer_responsibility'])}', style: const TextStyle(fontSize: 12)),
                ]),
              ),
              IconButton(
                tooltip: 'ปรับราคา',
                icon: const Icon(Icons.edit_outlined),
                onPressed: _busy || rejected ? null : () => _editCost(a),
              ),
              if (det?['source'] == 'staff')
                TextButton(
                  onPressed: _busy ? null : () => _confirmDelete(c['comparison_id']),
                  child: const Text('ลบ', style: TextStyle(color: Colors.red)),
                )
              else
                TextButton(
                  onPressed: _busy ? null : () => _patchAsm(a['assessment_id'], {'status': rejected ? 'pending' : 'rejected'}),
                  child: Text(rejected ? 'คืนค่า' : 'ไม่คิดเงิน', style: TextStyle(color: rejected ? null : Colors.red)),
                ),
            ]),
          ],
        ]),
      ),
    );
  }

  Widget _summary(Map r) {
    final lia = r['liability'] as Map?;
    final cov = r['coverage'] as Map?;
    final pm = r['pickup_mileage'] as num?, rm = r['return_mileage'] as num?;
    return Card(
      margin: const EdgeInsets.only(top: 12),
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          const Text('สรุปค่าเสียหายและความคุ้มครอง', style: TextStyle(fontWeight: FontWeight.bold)),
          const SizedBox(height: 8),
          Wrap(spacing: 16, runSpacing: 8, children: [
            _kv('ความคุ้มครอง', cov?['name'] ?? 'ไม่มี'),
            _kv('Excess', cov != null && cov['type'] != 'none' ? baht(cov['excess']) : '-'),
            _kv('ระยะทาง', pm != null && rm != null ? '${rm - pm} กม.' : '-'),
            _kv('น้ำมัน รับ/คืน', '${r['pickup_fuel'] ?? '-'}% / ${r['return_fuel'] ?? '-'}%'),
          ]),
          const SizedBox(height: 10),
          if (lia == null)
            const Text('ไม่พบความเสียหายใหม่', style: TextStyle(color: Colors.black54))
          else ...[
            for (final (i, s) in (lia['steps'] as List).indexed)
              Text('${i + 1}. $s', style: const TextStyle(fontSize: 13)),
            const SizedBox(height: 10),
            Row(children: [
              Expanded(child: _kv('ค่าเสียหายรวม', baht(lia['total_damage']), big: true)),
              Expanded(child: _kv('ความคุ้มครองรับ', baht(lia['covered']), big: true, color: Colors.green.shade700)),
            ]),
            const SizedBox(height: 8),
            _kv('แนะนำให้ผู้เช่ารับผิดชอบ', baht(lia['customer_pays']), big: true, color: Colors.red.shade700),
          ],
        ]),
      ),
    );
  }

  Widget _actions(Map r) {
    final ret = r['reports']['return'] as Map?;
    final canEdit = r['status'] == 'post_inspected';
    return Card(
      margin: const EdgeInsets.only(top: 12),
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          const Text('ยืนยันผลและส่งให้ลูกค้า', style: TextStyle(fontWeight: FontWeight.bold)),
          const SizedBox(height: 8),
          FilledButton(
            onPressed: _busy || !canEdit ? null : () => _act(() => Api.post('/api/rentals/${widget.rentalId}/post/confirm')),
            child: Text(ret?['status'] == 'pending_signature' ? 'ยืนยันผลอีกครั้ง (อัปเดตรายงาน)' : 'ยืนยันผลการตรวจ'),
          ),
          OutlinedButton(
            onPressed: _busy || !canEdit
                ? null
                : () => _act(() async => (await Api.post('/api/rentals/${widget.rentalId}/post/process', {
                      'mileage': r['return_mileage'], 'fuel': r['return_fuel'], 'notes': r['return_notes'] ?? '',
                    }))['rental']),
            child: const Text('ประมวลผล AI ใหม่'),
          ),
          if (canEdit)
            TextButton(
              onPressed: _busy
                  ? null
                  : () async {
                      await Navigator.of(context).push(MaterialPageRoute(
                          builder: (_) => InspectionScreen(rentalId: widget.rentalId, phase: 'post')));
                      _load();
                    },
              child: const Text('ถ่ายภาพคืนรถใหม่'),
            ),
          if (ret != null) ...[
            const Divider(height: 24),
            OutlinedButton.icon(
              icon: const Icon(Icons.picture_as_pdf_outlined),
              label: const Text('รายงาน PDF'),
              onPressed: () => launchUrl(Uri.parse(fileUrl(ret['pdf_url'])), mode: LaunchMode.externalApplication),
            ),
            const SizedBox(height: 8),
            if (ret['status'] == 'signed')
              Container(
                padding: const EdgeInsets.all(10),
                decoration: BoxDecoration(color: Colors.green.shade50, borderRadius: BorderRadius.circular(8)),
                child: Text('ลูกค้าลงนามแล้ว ${fmtDate(ret['signature']?['signed_at'])} · ปิดงาน ✓',
                    style: TextStyle(color: Colors.green.shade800)),
              )
            else
              CustomerLink(url: r['customer_link']),
          ],
        ]),
      ),
    );
  }

  Widget _kv(String k, String v, {bool big = false, Color? color}) => Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(k, style: const TextStyle(fontSize: 11, color: Colors.black54)),
          Text(v, style: TextStyle(fontSize: big ? 18 : 14, fontWeight: big ? FontWeight.bold : FontWeight.w500, color: color)),
        ],
      );
}
