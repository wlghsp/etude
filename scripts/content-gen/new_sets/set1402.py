import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1402: 리눅스 단원 54(텍스트·파일 도구 심화) 실습 — 받은 파일을 풀거나 합치기 전에 속을 확인하는 일. 실습 5개(퀴즈 없음).
# 근거: 2026-12-22 사용자 "여러 분야를 채워도 될듯"(코디네이터 전달). 번호 1402·1403 은 이번 회차 리눅스 단원 54 배정.
# 비교한 세트(로컬 DB 의 리눅스 terminal 문제 제목 1,037개와, 풀이·설명·보기에 diff3·merge-file·cmp -l·cmp -i·sort -c·tar -d·to-command·xxd -r·
#   gzip -l·numfmt·__ARCHIVE·tail -c1 를 grep):
#   단원 54 실습 480·648·659·676·691·699·719·734·797, 단원 56 의 658(tail -c 꼬리표·희소 이미지)·669(numfmt --to=iec, BOM·CRLF)·693(csplit·고정 길이 레코드)·
#   700(cmp -l 바이트 위치·dd 헤더 고치기)·724(split -C·거짓 확장자 gzip)·816(중복 파일), 단원 52 의 738(색 제어열), 단원 53 의 690(빈 줄 레코드),
#   Git 단원 50 의 697(merge-file 3-way) — 그래서 3-way 병합·cmp -l·sort -c·문단 레코드·중복 파일은 처음 안에서 뺐다.
#   겹치지 않게 고른 것:
#   1 자체 압축 풀림 설치 스크립트(마커 줄 뒤에 tar.gz)에서 실행하지 않고 묶음만 꺼내기. 658:6 은 끝 N 바이트(크기 기준)이고, 여기는 줄 마커 기준이며
#     스크립트 안에 마커 글자가 한 번 더 나와 고정하지 않은 패턴은 틀린다.
#   2 풀었을 때 크기로 위험한 gz 가리기(gzip -l 과 이어 붙인 gz). 724:5 는 형식이 거짓인 파일, 659:6 은 깨진 gz 다. 풀린 크기를 묻는 실습은 없다.
#   3 로그에 16진수로 조각나 찍힌 요청 본문을 순서대로 이어 xxd -r -p 로 되살리기. 734:3 은 바이너리 속 글자 꺼내기, 700:7 은 printf|dd 로 바이트 고치기다.
#   4 사람이 읽는 크기 표기(K·M·G·T)를 바이트로 바꿔 한도와 비교(numfmt --from=iec). 669:7 은 반대 방향(--to), 480:6 은 sort -h 정렬이다.
#   5 마지막 줄바꿈이 없는 조각을 합치면 줄이 붙는다: 가려내고 바르게 합치기. 219:5 퀴즈(wc -l 은 줄바꿈 개수)의 실습 짝이고, 643·797:6 의 조각 합치기는 바이트 조각이다.
# 샌드박스 linux(etude-linux: Ubuntu 22.04, dash, GNU tar 1.34·gzip 1.10·coreutils 8.32, xxd, python3 3.10, mawk). setup 은 python3 로 값을 매번 새로 만들고
# 기대값은 /var/tmp/.lab1402_N 에 둔다(학습자는 root 라 읽을 수 있지만 위협 모델 안). 체크는 dash 로 돌고 /srv/lab 의 입력이 그대로인지 함께 본다.


def py(code):
    """python3 setup 본문을 base64 로 넘겨 실행한다(따옴표·heredoc 걱정 없이)."""
    return f"umask 022; echo {base64.b64encode(code.encode()).decode()} | base64 -d | python3 -"


COMMON = r'''
import os, random, hashlib, shutil, gzip, io, tarfile, json, subprocess
R = random.SystemRandom()
def reset(*ds):
    for d in ds:
        shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
def wr(p, data, mode=0o644):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'wb') as f: f.write(data if isinstance(data, bytes) else data.encode())
    os.chmod(p, mode)
def sha(b): return hashlib.sha256(b).hexdigest()
def word(n, al='abcdefghjkmnpqrstuvwxyz23456789'): return ''.join(R.choice(al) for _ in range(n))
'''

b = SetBuilder(1402, '텍스트·파일 도구 심화 손연습: 설치 스크립트 속 묶음 꺼내기, 풀린 크기로 위험한 gz 가리기, 16진 조각 되살리기, 사람용 크기 표기 비교, 줄바꿈 없는 조각 합치기',
               '받은 파일을 풀거나 합치기 전에 속을 먼저 확인하는 일을 손으로 해 봅니다. 실행하지 않고 설치 스크립트 안의 묶음만 꺼내고, '
               '풀지 않고 풀린 크기를 재고, 로그에 16진수로 찍힌 본문을 되살리고, K·M·G 표기를 바이트로 바꿔 비교하고, 마지막 줄바꿈이 없는 조각을 바르게 합칩니다.',
               'linux', '리눅스', 54, 96, '🧰',
               [{"title": "GNU tar: Extracting files to standard output / --to-command", "url": "https://www.gnu.org/software/tar/manual/html_node/Writing-to-an-External-Program.html"},
                {"title": "GNU gzip manual: --list", "url": "https://www.gnu.org/software/gzip/manual/gzip.html#Invoking-gzip"},
                {"title": "xxd(1) — make a hexdump or do the reverse", "url": "https://manpages.ubuntu.com/manpages/jammy/man1/xxd.1.html"},
                {"title": "GNU coreutils: numfmt", "url": "https://www.gnu.org/software/coreutils/manual/html_node/numfmt-invocation.html"},
                {"title": "POSIX: 줄(line)의 정의 — 줄바꿈으로 끝나는 문자열", "url": "https://pubs.opengroup.org/onlinepubs/9699919799/basedefs/V1_chap03.html#tag_03_206"}], 1402)
b.use_case = '받은 설치 파일·압축 파일·로그 조각을 실행하거나 풀기 전에, 안에 든 것과 풀린 크기를 확인하고 깨지지 않게 꺼내 합칠 수 있어요.'

# ---------------------------------------------------------------- 1 설치 스크립트 끝에 붙은 묶음
D1, H1 = '/srv/lab/i1', '/var/tmp/.lab1402_1'
S1 = py(COMMON + r'''
D, H = '/srv/lab/i1', '/var/tmp/.lab1402_1'
reset(D, H); shutil.rmtree('/opt/agent', ignore_errors=True)
ver = f"{R.randint(2, 5)}.{R.randint(0, 19)}.{R.randint(0, 40)}"
files = {
    'agent/VERSION': (ver + '\n').encode(),
    'agent/bin/agentd': ('#!/bin/sh\necho "agentd ' + ver + ' running"\n').encode(),
    'agent/conf/agent.conf': (f"server = collector.example.com:8443\nenroll_token = {word(24)}\ninterval_sec = {R.choice([10, 15, 30, 60])}\n").encode(),
    'agent/lib/libcollect.so': os.urandom(R.randint(2500, 6000)),
    'agent/install.sh': b'#!/bin/sh\n# post-install: register service (runs as root)\ntouch /opt/agent/.installed\necho "agent installed"\n',
    'agent/share/README': ('Example Agent ' + ver + '\nSee https://example.com/agent\n').encode(),
}
bio = io.BytesIO()
with tarfile.open(fileobj=bio, mode='w:gz') as t:
    for p in ['agent', 'agent/bin', 'agent/conf', 'agent/lib', 'agent/share']:
        ti = tarfile.TarInfo(p); ti.type = tarfile.DIRTYPE; ti.mode = 0o755; ti.mtime = 1766361600; t.addfile(ti)
    for p, data in files.items():
        ti = tarfile.TarInfo(p); ti.size = len(data); ti.mtime = 1766361600
        ti.mode = 0o755 if p.endswith(('agentd', '.sh')) else 0o644
        t.addfile(ti, io.BytesIO(data))
head = ('#!/bin/sh\n'
        '# Example Agent ' + ver + ' installer (self-extracting). Run as root.\n'
        'set -e\n'
        'TARGET=/opt/agent\n'
        'echo "Installing Example Agent to $TARGET"\n'
        'ARCHIVE_LINE=$(awk \'/^__ARCHIVE_BELOW__$/ {print NR + 1; exit 0}\' "$0")\n'
        'mkdir -p "$TARGET"\n'
        'tail -n +"$ARCHIVE_LINE" "$0" | tar -xz -C "$TARGET" --strip-components=1\n'
        'sh "$TARGET/install.sh"\n'
        'exit 0\n'
        '__ARCHIVE_BELOW__\n').encode()
inst = head + bio.getvalue()
wr(D + '/agent-installer.sh', inst, 0o755)
with open(H + '/manifest', 'w') as f:
    for p, data in files.items(): f.write(f"{sha(data)}  {p}\n")
with open(H + '/inst.md5', 'w') as f: f.write(hashlib.md5(inst).hexdigest() + '  ' + D + '/agent-installer.sh\n')
''')
SOL1 = f'''cd {D1}
grep -an '__ARCHIVE_BELOW__' agent-installer.sh | cut -c1-80      # 두 줄에 나온다: 6번째 줄은 awk 명령 안, 11번째 줄이 진짜 마커
n=$(grep -an '^__ARCHIVE_BELOW__$' agent-installer.sh | cut -d: -f1)
mkdir -p payload
tail -n +$((n + 1)) agent-installer.sh | tar -tzvf -
tail -n +$((n + 1)) agent-installer.sh | tar -xzf - -C payload
find payload -type f | sort

# 마커를 ^…$ 로 고정해야 awk 명령 줄이 아니라 마커만 있는 줄을 찾는다. 고정하지 않은 패턴은 스크립트 중간부터 잘라 tar 가 gzip 형식이 아니라고 멈춘다
# tail -n +N 은 N번째 줄부터 끝까지 바이트를 그대로 낸다. 설치 스크립트를 실행하면 /opt/agent 에 풀고 묶음 안 install.sh 를 root 로 돌린다'''
b.nt('설치 스크립트를 실행하지 않고 끝에 붙은 묶음만 꺼내기',
     f'공급사가 보낸 `{D1}/agent-installer.sh` 는 **자체 압축 풀림 설치 스크립트**입니다. 앞부분은 셸 스크립트이고, `__ARCHIVE_BELOW__` 만 있는 줄 **다음 줄부터 끝까지**가 '
     'tar.gz 묶음입니다. 실행하면 묶음을 `/opt/agent` 에 풀고 묶음 안의 설치 스크립트를 root 로 돌립니다.\n\n'
     '보안 점검 전이라 **실행하지 말고**, 묶음만 꺼내 안에 든 파일을 확인하려 합니다.\n\n'
     f'- 묶음을 `{D1}/payload` 아래에 **묶음 안의 경로 그대로** 푸세요(예: `{D1}/payload/agent/VERSION`).\n'
     '- 설치 스크립트는 실행하지도, 고치지도 않습니다.\n\n'
     '먼저 `head -n 12` 로 스크립트 앞부분을 읽어 보세요. 바이너리가 섞인 파일이라 `grep` 에는 `-a` 가 필요합니다.',
     '마커 글자가 스크립트 안에서 몇 번 나오는지부터 세어 보세요. 마커만 있는 줄을 찾으려면 패턴의 처음과 끝을 고정합니다. '
     '그 줄 번호를 알면 `tail -n +번호` 로 그 뒤만 꺼내 `tar` 의 표준 입력(`-f -`)으로 넘길 수 있습니다.',
     SOL1, S1,
     [chk('설치 스크립트를 실행하지 않았고 그대로다',
          f'[ ! -e /opt/agent ] && md5sum -c --quiet {H1}/inst.md5'),
      chk('묶음 안의 파일이 payload 아래에 경로 그대로 모두 있다',
          f'cd {D1}/payload && while read h p; do [ -f "$p" ] || exit 1; done < {H1}/manifest'),
      chk('꺼낸 파일 내용이 묶음 안의 것과 같다',
          f'cd {D1}/payload && sha256sum -c --quiet {H1}/manifest')])

# ---------------------------------------------------------------- 2 풀린 크기로 위험한 gz 가리기
D2, H2 = '/srv/lab/g2', '/var/tmp/.lab1402_2'
S2 = py(COMMON + r'''
D, H = '/srv/lab/g2', '/var/tmp/.lab1402_2'
reset(D + '/uploads', H)
MiB = 1 << 20; LIM = 20 * MiB
names = R.sample(['orders', 'events', 'access', 'audit', 'billing', 'metrics', 'sessions', 'clicks', 'errors', 'shipments'], 7)
kinds = ['big', 'big_multi', 'small_multi', 'near', 'small', 'small', R.choice(['big', 'small'])]
R.shuffle(kinds)
def body(n):
    line = f"{R.randint(100000, 999999)},2026-12-21T{R.randint(0, 23):02d}:00:00Z,{word(6)},ok\n".encode()
    return (line * (n // len(line) + 1))[:n]
over = []
for name, k in zip(names, kinds):
    fn = name + '.csv.gz'
    if k == 'big':
        parts = [R.randint(24 * MiB, 44 * MiB)]
    elif k == 'big_multi':
        parts = [R.randint(22 * MiB, 36 * MiB), R.randint(2000, 60000)]
    elif k == 'small_multi':
        parts = [R.randint(1 * MiB, 6 * MiB), R.randint(2000, 60000), R.randint(2000, 60000)]
    elif k == 'near':
        parts = [R.randint(17 * MiB, 19 * MiB)]
    else:
        parts = [R.randint(200000, 4 * MiB)]
    data = b''.join(gzip.compress(body(n), 1) for n in parts)
    wr(f"{D}/uploads/{fn}", data)
    if sum(parts) > LIM: over.append(fn)
with open(H + '/over', 'w') as f: f.write(''.join(x + '\n' for x in sorted(over)))
subprocess.run(f"cd {D}/uploads && md5sum * > {H}/md5", shell=True, check=True)
''')
SOL2 = f'''cd {D2}/uploads
gzip -l *.gz                      # 이어 붙인 파일은 마지막 조각 크기만 나와 작게 보인다(비율이 음수로 나오기도 한다)
for f in *.gz; do printf '%s %s\\n' "$(gzip -dc "$f" | wc -c)" "$f"; done | sort -n
for f in *.gz; do [ "$(gzip -dc "$f" | wc -c)" -gt 20971520 ] && echo "$f"; done > {D2}/too_big.txt
cat {D2}/too_big.txt

# gzip -l 은 파일 끝 4바이트(마지막 조각의 원래 크기)만 읽어 빠르지만, gzip -c >> 로 이어 붙인 파일은 마지막 조각 크기만 보여 준다(4GiB 넘는 크기도 나머지만 남는다)
# 이 동작은 이 샌드박스의 gzip 1.10 기준이다. 새 버전의 gzip -l 은 다르게 셀 수 있으니 확실한 값은 끝까지 풀어 센 값이다
# gzip -dc | wc -c 는 디스크에 풀지 않고 흘려보내며 센다. 20MiB = 20 × 1048576 = 20971520 바이트'''
b.nt('압축을 풀기 전에, 풀었을 때 20MiB 가 넘는 업로드 가리기',
     f'업로드 폴더 `{D2}/uploads` 의 `.gz` 파일은 압축된 크기로는 모두 작아 보이지만, 풀면 아주 커지는 파일이 섞여 있다는 신고가 들어왔습니다. '
     '이 서버는 디스크 여유가 적어 **풀어서 디스크에 쓰지 않고** 크기만 재려 합니다. 수집기 중 일부는 조각을 이어 붙여(`gzip -c 조각 >> 파일.gz`) 만들기 때문에 '
     '한 파일 안에 gzip 조각이 여러 개 있을 수 있습니다.\n\n'
     f'- 풀었을 때 크기가 **20MiB(20 × 1048576 바이트)보다 큰** 파일의 이름(`orders.csv.gz` 꼴)을 한 줄에 하나씩 `{D2}/too_big.txt` 에 적으세요. 순서는 상관없습니다.\n'
     '- 업로드 파일은 지우거나 풀어 두지 않습니다.',
     '`gzip -l` 이 빠르게 원래 크기를 보여 줍니다. 그런데 그 값이 정말 전체 크기인지, 같은 파일을 끝까지 풀어 흘려보내며 센 값(`gzip -dc 파일 | wc -c`)과 '
     '한 번 비교해 보세요. 둘이 다른 파일이 있다면 어느 쪽을 믿어야 할지 생각해 봅니다.',
     SOL2, S2,
     [chk('업로드 파일이 그대로이고 풀어 둔 파일이 없다',
          f'cd {D2}/uploads && md5sum -c --quiet {H2}/md5 && [ "$(ls | wc -l)" = "$(wc -l < {H2}/md5)" ]'),
      chk('20MiB 가 넘는 파일 목록이 맞다',
          f'[ -s {D2}/too_big.txt ] && [ "$(sed "s/[[:space:]]*$//; /^$/d" {D2}/too_big.txt | sort)" = "$(cat {H2}/over)" ]')])

# ---------------------------------------------------------------- 3 16진 조각 되살리기
D3, H3 = '/srv/lab/h3', '/var/tmp/.lab1402_3'
S3 = py(COMMON + r'''
D, H = '/srv/lab/h3', '/var/tmp/.lab1402_3'
reset(D, H)
reqs = []
for i in range(5):
    rid = os.urandom(4).hex()
    oid = R.randint(10000000, 99999999)
    doc = {"order_id": oid, "customer": "c-" + word(8), "items": [{"sku": "SKU-" + word(6).upper(), "qty": R.randint(1, 9)} for _ in range(R.randint(3, 6))],
           "note": ' '.join(word(R.randint(3, 9)) for _ in range(R.randint(70, 90)))}
    gz = gzip.compress(json.dumps(doc).encode(), 6)
    while True:
        n = R.randint(10, 13); cs = -(-len(gz) // n)
        cs += cs % 2
        chunks = [gz[j:j + cs] for j in range(0, len(gz), cs)]
        if 10 <= len(chunks) <= 14: break
    reqs.append((rid, oid, gz, chunks))
bad = R.randrange(5)
lines = []
for k, (rid, oid, gz, chunks) in enumerate(reqs):
    for j, c in enumerate(chunks):
        lines.append(f"req={rid} part={j + 1}/{len(chunks)} hex={c.hex()}")
R.shuffle(lines)
for k, (rid, oid, gz, chunks) in enumerate(reqs):
    st = f'req={rid} status=500 error="body decode failed"' if k == bad else f"req={rid} status=200 bytes={len(gz)}"
    lines.insert(R.randint(len(lines) // 2, len(lines)), st)
t0 = 9 * 3600 + R.randint(0, 3000)
out = ''.join(f"2026-12-22T{(t0 + i // 3) // 3600:02d}:{(t0 + i // 3) % 3600 // 60:02d}:{(t0 + i // 3) % 60:02d}Z gateway {l}\n" for i, l in enumerate(lines))
wr(D + '/gateway.log', out)
rid, oid, gz, chunks = reqs[bad]
with open(H + '/body.sha', 'w') as f: f.write(sha(gz) + '  ' + D + '/body.gz\n')
with open(H + '/oid', 'w') as f: f.write(str(oid) + '\n')
subprocess.run(f"md5sum {D}/gateway.log > {H}/log.md5", shell=True, check=True)
''')
SOL3 = f'''cd {D3}
grep 'status=500' gateway.log
id=$(grep 'status=500' gateway.log | sed 's/.*req=\\([0-9a-f]*\\).*/\\1/')
grep "req=$id part=" gateway.log | sed 's/.* part=\\([0-9]*\\)\\/[0-9]* hex=\\([0-9a-f]*\\)$/\\1 \\2/' | sort -n | cut -d' ' -f2 | xxd -r -p > body.gz
gzip -t body.gz && zcat body.gz; echo
zcat body.gz | grep -o '"order_id": [0-9]*' | grep -o '[0-9]*$' > order_id.txt
cat order_id.txt

# 조각은 로그에 뒤섞여 찍히므로 part 번호로 숫자 정렬(sort -n)해야 한다. 글자 정렬이면 10 이 2 앞에 온다
# xxd -r -p 는 줄바꿈·공백을 건너뛰고 16진수 글자 두 개를 한 바이트로 되돌린다(-p: 주소·글자 칸이 없는 맨 16진수)'''
b.nt('로그에 16진수 조각으로 찍힌 요청 본문 되살리기',
     f'API 게이트웨이가 요청 본문을 풀지 못하면 그 본문(gzip 으로 압축된 JSON)을 **16진수 조각**으로 나눠 로그에 남깁니다. `{D3}/gateway.log` 에는 여러 요청의 조각이 '
     '뒤섞여 찍혀 있고, 한 조각은 `req=요청ID part=번호/전체 hex=16진수` 꼴입니다. 요청마다 결과 줄(`status=...`)도 한 줄씩 있습니다.\n\n'
     '`status=500` 으로 끝난 요청의 본문을 되살려 주문 번호를 확인하려 합니다.\n\n'
     f'1. 그 요청의 조각을 **part 번호 순서대로** 이어 원래 바이트로 되돌려 `{D3}/body.gz` 로 저장하세요(바이트가 원본과 똑같아야 합니다).\n'
     f'2. 풀어서 나온 JSON 의 `order_id` 값(숫자만)을 `{D3}/order_id.txt` 에 적으세요.\n\n'
     '로그 파일은 고치지 않습니다.',
     '16진수 글자를 바이트로 되돌리는 것은 `xxd -r`(되돌리기)이고, 주소 칸이 없는 맨 16진수를 다룰 때는 `xxd -p` 의 `-p` 를 함께 씁니다. '
     '조각이 로그에 찍힌 순서는 번호 순서가 아닙니다. 번호를 앞으로 빼서 정렬할 때 10 이 넘는 번호가 어디에 오는지 확인하세요. '
     '되살린 파일이 온전한지는 `gzip -t` 로 볼 수 있습니다.',
     SOL3, S3,
     [chk('로그 파일이 그대로다', f'md5sum -c --quiet {H3}/log.md5'),
      chk('되살린 body.gz 가 원래 본문과 바이트까지 같다', f'sha256sum -c --quiet {H3}/body.sha'),
      chk('order_id 값이 맞다', f'[ -s {D3}/order_id.txt ] && [ "$(tr -d " \\t\\r\\n" < {D3}/order_id.txt)" = "$(cat {H3}/oid)" ]')])

# ---------------------------------------------------------------- 4 사람용 크기 표기 비교
D4, H4 = '/srv/lab/n4', '/var/tmp/.lab1402_4'
S4 = py(COMMON + r'''
D, H = '/srv/lab/n4', '/var/tmp/.lab1402_4'
reset(D, H)
U = {'': 1, 'K': 1 << 10, 'M': 1 << 20, 'G': 1 << 30, 'T': 1 << 40}
LIM = 20 << 30
def val(s):
    u = s[-1] if s[-1] in 'KMGT' else ''
    return float(s[:-1] if u else s) * U[u]
fixed = ['300M', '9.5G', '2.0T', '19G', '21G', '1.2T', '512', '980K']
rand = []
for _ in range(6):
    u = R.choice(['M', 'G', 'G', 'T'])
    rand.append(f"{R.randint(1, 9)}.{R.randint(0, 9)}{u}" if u == 'T' or R.random() < .3 else f"{R.randint(10, 999)}{u}")
sizes = fixed + rand
R.shuffle(sizes)
teams = ['infra', 'data', 'ml', 'web', 'mobile', 'qa', 'sec', 'billing']
paths, seen = [], set()
for s in sizes:
    while True:
        p = f"/data/{R.choice(teams)}/{R.choice(['raw', 'cache', 'export', 'tmp', 'models', 'logs', 'backup'])}-{word(4)}"
        if p not in seen: seen.add(p); break
    paths.append(p)
wr(D + '/usage.txt', ''.join(f"{s}\t{p}\n" for s, p in zip(sizes, paths)))
over = sorted(p for s, p in zip(sizes, paths) if val(s) > LIM)
with open(H + '/over', 'w') as f: f.write(''.join(p + '\n' for p in over))
subprocess.run(f"md5sum {D}/usage.txt > {H}/md5", shell=True, check=True)
''')
SOL4 = f'''cd {D4}
cat usage.txt
numfmt --from=iec --field=1 < usage.txt | head -3
numfmt --from=iec --field=1 < usage.txt | awk -v lim=$(numfmt --from=iec 20G) '$1 > lim {{print $2}}' > over.txt
cat over.txt

# --from=iec 는 K·M·G·T 를 1024 단위로 읽는다(1.2T = 1.2 × 1024⁴). 숫자만 있는 칸은 바이트 그대로다
# 단위를 떼고 숫자만 비교하면 300M 이 20G 보다 크고 2.0T 가 작다고 잘못 판단한다'''
b.nt('du -h 로 받은 보고서에서 20G 가 넘는 폴더만 뽑기',
     f'스토리지 정리 회의 자료로 각 팀이 `du -sh` 결과를 모아 보냈습니다. `{D4}/usage.txt` 의 한 줄은 `크기<탭>경로` 이고, 크기는 사람이 읽는 표기'
     '(`512`, `980K`, `300M`, `9.5G`, `1.2T` 처럼 1024 단위)입니다.\n\n'
     f'- 크기가 **20G(20 × 1024³ 바이트)보다 큰** 줄의 경로만 한 줄에 하나씩 `{D4}/over.txt` 에 적으세요. 순서는 상관없습니다.\n'
     '- `usage.txt` 는 고치지 않습니다.',
     '단위를 떼고 앞의 숫자만 비교하면 `300M` 이 `20G` 보다 커 보입니다. 크기 칸을 먼저 바이트 수로 바꾼 뒤 비교하세요. '
     'coreutils 의 `numfmt` 는 `--to=iec` 로 바이트를 K·M·G 로 바꾸는데, 반대 방향인 `numfmt --from` 도 있고 `numfmt --field` 로 바꿀 칸을 고를 수 있습니다.',
     SOL4, S4,
     [chk('usage.txt 가 그대로다', f'md5sum -c --quiet {H4}/md5'),
      chk('20G 가 넘는 경로 목록이 맞다',
          f'[ -s {D4}/over.txt ] && [ "$(sed "s/[[:space:]]*$//; /^$/d" {D4}/over.txt | sort)" = "$(cat {H4}/over)" ]')])

# ---------------------------------------------------------------- 5 줄바꿈 없는 조각 합치기
D5, H5 = '/srv/lab/c5', '/var/tmp/.lab1402_5'
S5 = py(COMMON + r'''
D, H = '/srv/lab/c5', '/var/tmp/.lab1402_5'
reset(D + '/parts', H)
n = 8
noeol = set(R.sample(range(n - 1), R.randint(2, 3)))
if R.random() < .5: noeol.add(n - 1)
recs, idn = [], R.randint(1000, 5000)
for i in range(n):
    rows = []
    for _ in range(R.randint(5, 12)):
        idn += R.randint(1, 9)
        rows.append(f"{idn},web{R.randint(1, 40):02d}.example.com,{R.choice(['ok', 'ok', 'ok', 'warn', 'fail'])}")
    recs += rows
    data = '\n'.join(rows) + ('' if i in noeol else '\n')
    wr(f"{D}/parts/part-{i + 1:02d}.csv", data)
with open(H + '/noeol', 'w') as f: f.write(''.join(f"part-{i + 1:02d}.csv\n" for i in sorted(noeol)))
with open(H + '/all.sha', 'w') as f: f.write(sha(('\n'.join(recs) + '\n').encode()) + '  ' + D + '/all.csv\n')
subprocess.run(f"cd {D}/parts && md5sum * > {H}/md5", shell=True, check=True)
''')
SOL5 = f'''cd {D5}
cat parts/*.csv | wc -l; cat parts/*.csv | awk -F, 'NF != 3'     # 줄이 붙은 곳이 보인다
for f in parts/*.csv; do [ -n "$(tail -c 1 "$f")" ] && basename "$f"; done > no_eol.txt
cat no_eol.txt
for f in parts/*.csv; do cat "$f"; [ -n "$(tail -c 1 "$f")" ] && echo; done > all.csv
awk -F, 'NF != 3' all.csv; tail -c 1 all.csv | od -c

# $(...) 는 끝의 줄바꿈을 지우므로, 마지막 바이트가 줄바꿈이면 빈 문자열이 된다. 비어 있지 않으면 줄바꿈 없이 끝난 파일이다
# cat 은 바이트를 그대로 이을 뿐이라, 줄바꿈 없이 끝난 조각의 마지막 줄이 다음 조각의 첫 줄과 한 줄로 붙는다'''
b.nt('마지막 줄바꿈이 없는 조각을 가려내고 줄이 붙지 않게 합치기',
     f'여러 서버가 보낸 점검 결과 조각 `{D5}/parts/part-01.csv` … `part-08.csv` 를 `cat parts/*.csv > all.csv` 로 합쳤더니, 레코드 수가 모자라고 '
     '어떤 줄은 칸이 3개가 아니라 5개가 되었습니다. 일부 조각이 **마지막 줄바꿈 없이** 끝나서, 다음 조각의 첫 줄과 한 줄로 붙었기 때문입니다.\n\n'
     f'1. 마지막 바이트가 줄바꿈이 아닌 조각의 파일 이름(`part-03.csv` 꼴)을 한 줄에 하나씩 `{D5}/no_eol.txt` 에 적으세요.\n'
     f'2. 모든 조각의 레코드를 파일 이름 순서대로, 한 줄에 한 레코드씩 `{D5}/all.csv` 로 합치세요. `all.csv` 도 줄바꿈으로 끝나야 하고, 빈 줄을 넣지 않습니다.\n\n'
     '조각 파일은 고치지 않습니다.',
     '파일의 마지막 한 바이트는 `tail -c 1` 로 볼 수 있습니다(`od -c` 를 붙이면 `\\n` 인지 보입니다). 셸에서 명령 치환 `$(...)` 이 끝의 줄바꿈을 지운다는 점을 이용하면 '
     '"비어 있는가" 로 판정할 수 있습니다. 합칠 때는 조각마다 내용을 낸 뒤, 줄바꿈이 없던 조각에만 줄바꿈을 하나 더하세요.',
     SOL5, S5,
     [chk('조각 파일이 그대로다', f'cd {D5}/parts && md5sum -c --quiet {H5}/md5'),
      chk('줄바꿈 없이 끝난 조각 목록이 맞다',
          f'[ -s {D5}/no_eol.txt ] && [ "$(sed "s/[[:space:]]*$//; /^$/d" {D5}/no_eol.txt | sort)" = "$(cat {H5}/noeol)" ]'),
      chk('합친 all.csv 가 한 줄에 한 레코드씩 빠짐없이 들어 있다', f'sha256sum -c --quiet {H5}/all.sha')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''cd /srv/lab/i1

# 마커가 몇 번째 줄인지 본다. 두 줄이 나오는데, 마커만 적힌 줄이 진짜다
grep -an __ARCHIVE_BELOW__ agent-installer.sh | cut -c1-80

# 11번째 줄이 마커이므로 12번째 줄부터가 묶음이다. 먼저 목록만 본다
tail -n +12 agent-installer.sh | tar -tzvf -

# 폴더를 만들어 그 안에 푼다
mkdir -p payload
tail -n +12 agent-installer.sh | tar -xzf - -C payload
find payload -type f

# tail -n +N 은 N번째 줄부터 끝까지 그대로 내보낸다. 한 줄이라도 어긋나면 tar 가 gzip 형식이 아니라고 한다''',
    3: '''cd /srv/lab/h3

# 실패한 요청의 ID 를 본다
grep status=500 gateway.log

''' + EX + '''# 그 ID 의 조각만 골라, part= 뒤의 번호 순으로 놓는다 (-t= 로 나누면 셋째 칸이 번호로 시작한다)
grep 'req=379d6fe9 part=' gateway.log | sort -t= -k3,3n > parts.txt
cat parts.txt

# hex= 뒤만 남겨 16진수를 원래 바이트로 되돌린다
sed 's/.*hex=//' parts.txt | xxd -r -p > body.gz
zcat body.gz

# 화면에 나온 order_id 값을 적는다
echo 66019919 > order_id.txt

# 글자 순서로 정렬하면 10 이 2 앞에 온다. 숫자로 정렬(n)해야 조각이 제자리에 놓인다''',
})

if __name__ == '__main__':
    preview(b)
