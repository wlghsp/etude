#!/usr/bin/env python3
"""빈틈 보강 새 세트(502~541)를 단원 안에서 선행 관계에 맞는 자리로 옮긴다 (2026-11-19).

- UNIT_ORDER: 새 세트가 들어간 단원의 최종 세트 순서(옛 세트의 상대 순서는 그대로, 새 세트만 끼워 넣음).
- UNIT_MOVE: 선행 개념이 다른 단원에 있어서 단원을 옮기는 세트.
- 분야(category)별로 단원 순서 → 단원 안 순서대로 display_order 를 다시 매긴다.
  분야의 첫 display_order(최솟값)는 그대로라 분야 순서는 바뀌지 않는다 (category-access 가 MIN(display_order)로 분야를 정렬).
- 결과: 새 마이그레이션(기본 backend/db/migrations/<오늘>_gap_reorder.sql, --out=이름 으로 지정), 로컬 DB(etude-db) 반영.
  이미 적용된 마이그레이션은 다시 실행되지 않으므로 같은 이름의 파일이 있으면 덮어쓰지 않고 멈춘다. 시드 파일은 쓰지 않는다 (docs/specs/spec_seed_snapshot.md).
사용: python3 scripts/content-gen/reorder_gap_sets.py [--dry] [--out=YYYY-MM-DD_설명.sql]
"""
import datetime, re, subprocess, sys, os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
DRY = '--dry' in sys.argv
OUT = next((a.split('=', 1)[1] for a in sys.argv if a.startswith('--out=')), f'{datetime.date.today().isoformat()}_gap_reorder.sql')
def new_migration_path(name):
    """마이그레이션 디렉터리 바로 아래의 새 .sql 파일 경로만 허락한다 (경로 구분자·기존 파일·날짜 없는 이름 거부)."""
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}_[A-Za-z0-9_.-]+\.sql', name) or '..' in name:
        sys.exit(f'마이그레이션 이름은 YYYY-MM-DD_설명.sql 형식이어야 합니다 (경로 없이): {name}')
    path = os.path.join(ROOT, 'backend/db/migrations', name)
    if os.path.exists(path):
        sys.exit(f'{name} 가 이미 있습니다. 적용된 마이그레이션은 다시 실행되지 않으므로 새 이름을 쓰세요 (배포 전이면 그 파일을 지운 뒤 다시 만듭니다).')
    return path
OUT_PATH = None if DRY else new_migration_path(OUT)

UNIT_MOVE = {515: 58, 516: 58, 518: 58, 517: 59}   # 서비스·디스크·패키지 상황집은 systemd·df/du·패키지 세트 뒤로, 접근 거부는 sudo·ACL·방화벽 뒤로
UNIT_MOVE.update({i: 73 for i in (502, 557, 558, 637, 638, 503, 513, 87)})
UNIT_MOVE.update({i: 74 for i in (109, 508, 634, 59, 414, 415, 91, 562, 514)})   # 단원 20 분할
UNIT_MOVE.update({155: 14, 318: 14, 184: 14, 324: 14, 477: 14, 196: 42, 327: 42, 491: 42, 383: 11})   # Git·Helm 균형

UNIT_ORDER = {
    # Git·Helm 단원 균형 맞추기(2026-11-24, docs/specs/spec_unit_split_round5.md)
    14: [53, 155, 318, 184, 324, 477, 368, 373, 686],
    49: [161, 319, 172, 321, 176, 322, 476, 627, 663, 674],
    42: [365, 196, 327, 491, 685],
    50: [168, 320, 180, 323, 188, 325, 192, 326, 486, 655, 664, 684],
    11: [14, 383, 639],
    17: [56, 95, 626, 640],
    65: [223, 314, 12, 22, 236, 351, 375, 420, 421, 499],
    30: [125, 126, 139, 329, 140, 330, 509, 366, 657, 675],
    44: [141, 331, 510, 522, 372, 523, 374],
    46: [164, 334, 371, 560, 525, 526, 369, 505, 506],
    # 단원 20 을 셋으로 나눔(2026-11-24, docs/specs/spec_unit_split_round4_db.md)
    20: [158, 332, 507, 524, 559, 402, 403, 665],
    73: [502, 557, 558, 637, 638, 503, 513, 87],
    74: [109, 508, 634, 59, 414, 415, 91, 562, 514],
    31: [60, 99, 527, 83, 102, 563, 400, 564, 118, 401],
    15: [54, 94, 504, 635, 495, 625, 628],
    8: [108, 37, 25, 348, 422, 80, 489, 13, 122, 512, 26],
    66: [212, 255, 478, 215, 256, 225, 231, 554, 349, 160, 242, 340, 532, 343, 555],
    34: [142, 239, 533, 228, 551, 179, 246, 209, 254, 530, 352, 498, 556],
    35: [206, 253, 148, 240, 175, 245, 237, 552],
    67: [154, 241, 234, 346, 187, 248, 501, 553, 8, 337],
    4: [10, 24, 123, 16, 75, 124, 549, 27, 548, 32, 534, 535, 536, 537, 28],
    3: [106, 4, 18, 36, 235, 545, 81],
    47: [378, 379, 567, 590, 568, 573, 408, 409, 396, 405, 570, 397, 404, 571, 572, 588, 569, 566, 589, 591],
    68: [419, 434, 587, 565, 574, 435, 439, 438, 436, 437, 418, 615],
    21: [376, 593, 582, 377, 398, 399, 595, 410, 411, 440, 441, 580, 597, 596, 623, 393, 594, 61, 581, 598],
    70: [592, 443, 450, 446, 578, 447, 448, 444, 445, 449, 577, 442, 621, 622],
    58: [226, 229, 232, 544, 382, 430, 431, 547, 515, 516, 538, 539, 546, 518],
    59: [426, 542, 427, 543, 428, 429, 432, 433, 550, 540, 541, 517, 681],
}

# 실습 보강 세트(641~687)는 단원의 퀴즈 세트 뒤, 기존 실습 뒤에 만든 순서대로 (2026-11-25)
UNIT_ORDER.update({
    45: [159, 333, 367, 561, 687],
    52: [144, 264, 146, 265, 150, 266, 152, 267, 156, 268, 641, 651, 662, 679],
    53: [162, 269, 165, 270, 169, 271, 173, 272, 177, 273, 642, 652, 668, 680],
    61: [151, 294, 153, 295, 157, 296, 163, 297, 166, 298, 481, 497, 646, 670],
    63: [190, 304, 194, 305, 198, 306, 202, 307, 205, 308, 482, 494, 647, 667, 683],
})
# 6회차 실습 세트(688~697)도 같은 규칙으로 단원 끝에 (2026-11-25)
UNIT_ORDER.update({
    7: [132, 289, 134, 290, 136, 291, 145, 292, 147, 293, 487, 645, 666, 682, 694],
    12: [138, 315, 143, 316, 149, 317, 200, 328, 52, 96, 656, 673, 696],
    50: [168, 320, 180, 323, 188, 325, 192, 326, 486, 655, 664, 684, 697],
    51: [127, 259, 129, 260, 131, 261, 133, 262, 135, 263, 644, 650, 661, 678, 688],
    52: [144, 264, 146, 265, 150, 266, 152, 267, 156, 268, 641, 651, 662, 679, 689],
    53: [162, 269, 165, 270, 169, 271, 173, 272, 177, 273, 642, 652, 668, 680, 690],
    54: [181, 274, 185, 275, 189, 276, 193, 277, 197, 278, 480, 648, 659, 676, 691],
    55: [201, 279, 204, 280, 207, 281, 210, 282, 213, 283, 479, 649, 660, 677, 692],
    56: [216, 284, 219, 285, 222, 286, 643, 658, 669, 693],
    64: [208, 309, 211, 310, 214, 311, 217, 312, 220, 313, 483, 493, 496, 654, 672, 695],
})
# 8회차 실습 세트(708~717)도 같은 규칙으로 단원 끝에 (2026-11-25). 아래 7회차 블록 뒤에 적용된다.
_ROUND8 = {
    7: [132, 289, 134, 290, 136, 291, 145, 292, 147, 293, 487, 645, 666, 682, 694, 712],
    12: [138, 315, 143, 316, 149, 317, 200, 328, 52, 96, 656, 673, 696, 716],
    29: [119, 120, 121, 424, 511, 631, 632, 636, 714],
    45: [159, 333, 367, 561, 687, 717],
    50: [168, 320, 180, 323, 188, 325, 192, 326, 486, 655, 664, 684, 697, 715],
    51: [127, 259, 129, 260, 131, 261, 133, 262, 135, 263, 644, 650, 661, 678, 688, 708],
    53: [162, 269, 165, 270, 169, 271, 173, 272, 177, 273, 642, 652, 668, 680, 690, 709],
    55: [201, 279, 204, 280, 207, 281, 210, 282, 213, 283, 479, 649, 660, 677, 692, 710],
    59: [426, 542, 427, 543, 428, 429, 432, 433, 550, 540, 541, 517, 681, 711],
    64: [208, 309, 211, 310, 214, 311, 217, 312, 220, 313, 483, 493, 496, 654, 672, 695, 713],
}
# 7회차 실습 세트(698~707)도 같은 규칙으로 단원 끝에 (2026-11-25)
UNIT_ORDER.update({
    14: [53, 155, 318, 184, 324, 477, 368, 373, 686, 705],
    20: [158, 332, 507, 524, 559, 402, 403, 665, 707],
    30: [125, 126, 139, 329, 140, 330, 509, 366, 657, 675, 706],
    49: [161, 319, 172, 321, 176, 322, 476, 627, 663, 674, 704],
    52: [144, 264, 146, 265, 150, 266, 152, 267, 156, 268, 641, 651, 662, 679, 689, 698],
    54: [181, 274, 185, 275, 189, 276, 193, 277, 197, 278, 480, 648, 659, 676, 691, 699],
    56: [216, 284, 219, 285, 222, 286, 643, 658, 669, 693, 700],
    61: [151, 294, 153, 295, 157, 296, 163, 297, 166, 298, 481, 497, 646, 670, 701],
    62: [170, 299, 174, 300, 178, 301, 182, 302, 186, 303, 484, 492, 500, 653, 671, 702],
    63: [190, 304, 194, 305, 198, 306, 202, 307, 205, 308, 482, 494, 647, 667, 683, 703],
})
UNIT_ORDER.update(_ROUND8)


def q(sql):
    r = subprocess.run(['docker', 'exec', 'etude-db', 'mariadb', '-h127.0.0.1', '-uroot', '-proot', '-N', '--raw', '-e', sql, 'etude'],
                       capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr)
    return [l.split('\t') for l in r.stdout.strip().split('\n') if l]


rows = q("SELECT q.id, q.category, IFNULL(q.unit_id,0), IFNULL(u.display_order,999999), q.display_order FROM quest_set q LEFT JOIN unit u ON u.id=q.unit_id")
sets = {int(i): dict(cat=c, unit=int(un), uord=int(uo), order=int(o)) for i, c, un, uo, o in rows}
for sid, un in UNIT_MOVE.items():
    sets[sid]['unit'] = un
    sets[sid]['uord'] = int(q(f"SELECT display_order FROM unit WHERE id={un}")[0][0])

# 단원별 최종 순서: 지정한 단원은 그대로, 나머지는 현재 display_order 순
by_unit = {}
for sid, s in sets.items():
    by_unit.setdefault(s['unit'], []).append(sid)
final_unit = {}
for un, ids in by_unit.items():
    if un in UNIT_ORDER:
        want = UNIT_ORDER[un]
        missing = set(ids) - set(want)
        extra = set(want) - set(ids)
        if missing or extra:
            sys.exit(f'단원 {un}: 목록 불일치 missing={sorted(missing)} extra={sorted(extra)}')
        final_unit[un] = want
    else:
        final_unit[un] = sorted(ids, key=lambda i: (sets[i]['order'], i))

# 분야별로 단원 순서대로 이어 붙여 display_order 를 다시 매긴다 (시작은 그 분야의 현재 최솟값)
cats = {}
for un, ids in final_unit.items():
    for i in ids:
        cats.setdefault(sets[i]['cat'], []).append((sets[i]['uord'], un, ids.index(i), i))
new_order = {}
for cat, lst in cats.items():
    lst.sort()
    start = min(sets[i]['order'] for _, _, _, i in lst)
    for n, (_, _, _, i) in enumerate(lst):
        new_order[i] = start + n

changed_order = {i: o for i, o in new_order.items() if o != sets[i]['order']}
changed_unit = {i: u for i, u in UNIT_MOVE.items() if int(q(f"SELECT IFNULL(unit_id,0) FROM quest_set WHERE id={i}")[0][0]) != u}

lines = ['-- 빈틈 보강 새 세트(502~541)를 선행 관계에 맞는 자리로 재배치한다 (2026-11-19, scripts/content-gen/reorder_gap_sets.py).',
         '-- 분야별 display_order 를 단원 순서 → 단원 안 순서대로 다시 매기고, 선행 세트가 다른 단원에 있던 상황집 4개의 단원을 옮긴다.',
         '-- 세트 id 는 그대로라 완료 기록은 영향이 없다. 같은 SQL 을 다시 실행해도 결과가 같다.']
for i, u in sorted(changed_unit.items()):
    lines.append(f'UPDATE quest_set SET unit_id = {u} WHERE id = {i};')
for i, o in sorted(changed_order.items(), key=lambda x: x[1]):
    lines.append(f'UPDATE quest_set SET display_order = {o} WHERE id = {i};')
sql = '\n'.join(lines) + '\n'
print(f'display_order 변경 {len(changed_order)}개, 단원 이동 {len(changed_unit)}개')
if DRY:
    sys.exit(0)

open(OUT_PATH, 'w').write(sql)

# 로컬 DB 반영
r = subprocess.run(['docker', 'exec', '-i', 'etude-db', 'mariadb', '-h127.0.0.1', '-uroot', '-proot', 'etude'], input=sql, text=True, capture_output=True)
if r.returncode:
    sys.exit(r.stderr)
print('로컬 DB 반영 완료')
