import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1265: 시스템 설계 단원 88(파일·이미지 저장과 전송) 실습 3 — 1073 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘". 단원 88 은 실습 29%(866·867 퀴즈, 868·1073 실습).
# 비교한 세트: 866(업로드 분리·서명된 주소·나눠 올리기·크기별 이미지 퀴즈), 867(믿을 수 없는 업로드·지운 글의 파일·이어받기·오래된 파일 퀴즈),
#   868(큰 첨부 413·같은 이름 덮어쓰기·내용 해시를 넣은 CDN 주소), 1073(HMAC 서명 주소·첫 바이트로 가짜 이미지·안 쓰는 첨부·콜드 보관),
#   1085:4(같은 내용 파일을 하드 링크로 — 그래서 내용 주소 중복 제거는 다루지 않는다), 985(HTTP 캐시의 ETag·304), 661(내려받은 파일 체크섬),
#   1027(RAID chunk), 1255(docker ADD --checksum). new_sets·마이그레이션·스냅숏에서 curl -C/-r, Content-Range, xxd -r -p, 멀티파트 ETag,
#   썸네일 캐시 키를 다룬 실습은 없었다(867 은 이어받기를 퀴즈로만 다룬다).
#   겹치지 않게: 끝이 망가진 내려받기를 조각 해시로 잘라 내고 Range 로 나머지만 받기, 나눠 올린 조각을 검사해 다시 받을 번호를 고르고 번호 순으로 합치기,
#   멀티파트 ETag(조각 MD5 들의 MD5-조각 수)를 계산해 망가진 사본 찾기, 썸네일 캐시 키에 너비·원본 버전을 넣고 허용 너비만 받기를 다룬다.
# 샌드박스 linux(etude-linux: python3 3.10, curl, dd, truncate, split, xxd, md5sum, sha256sum, shuf, setsid). 학습자는 root. 셸은 dash.
#   1번은 setup 이 127.0.0.1:8099 에 Range 를 지원하는 작은 python 서버를 띄우고, 보낸 바이트 수를 /var/tmp/.lab_sent 에 남긴다.
#   값은 실행마다 무작위이고 기대값은 /var/tmp/.lab_* 에 남긴다(위협 모델 안).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def setup(sub, py, post='', pre=''):
    return (pre + f"rm -rf /srv/lab/{sub} /var/tmp/.lab_{sub}*; mkdir -p /srv/lab/{sub} && " + put('/var/tmp/.lab_g.py', py)
            + " && python3 /var/tmp/.lab_g.py; rc=$?; rm -f /var/tmp/.lab_g.py; " + (post + "; " if post else "") + "[ $rc = 0 ]")

b = SetBuilder(1265, '파일 저장소 실습 3: 끊긴 내려받기 이어받기, 나눠 올린 조각 합치기, 멀티파트 ETag, 썸네일 캐시 키',
               '큰 파일을 주고받을 때 생기는 일을 `curl`·`dd`·`md5sum`·`xxd` 로 직접 처리합니다. 끝이 망가진 내려받기를 조각 해시로 잘라 내고 나머지만 Range 로 받고, '
               '나눠 올린 조각을 검사해 다시 받을 조각을 고르고 번호 순으로 합치고, 멀티파트 업로드의 ETag 를 계산해 망가진 사본을 찾고, 썸네일 캐시 키에 너비와 원본 버전을 넣습니다.',
               'linux', '시스템 설계', 88, 0, '🗂️',
               [{"title": "MDN: HTTP range requests", "url": "https://developer.mozilla.org/en-US/docs/Web/HTTP/Range_requests"},
                {"title": "curl(1): -C, --continue-at", "url": "https://curl.se/docs/manpage.html#-C"},
                {"title": "Amazon S3: Checking object integrity (multipart ETag)", "url": "https://docs.aws.amazon.com/AmazonS3/latest/userguide/checking-object-integrity.html"},
                {"title": "Amazon S3: Uploading and copying objects using multipart upload", "url": "https://docs.aws.amazon.com/AmazonS3/latest/userguide/mpuoverview.html"}], 1265)
b.use_case = '큰 파일 내려받기·올리기가 끊기거나 망가졌을 때 받은 부분을 살려 이어 가고, 저장소의 ETag 로 사본을 검증하고, 썸네일이 엉뚱하게 나오는 캐시를 고칠 수 있어요.'

# ---------------------------------------------------------------- 1 끝이 망가진 내려받기 이어받기
SRV = r'''import http.server, os
ROOT = '/srv/lab/dl/www'; LOG = '/var/tmp/.lab_sent'
class H(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, *a): pass
    def do_HEAD(self): self.serve(False)
    def do_GET(self): self.serve(True)
    def serve(self, body):
        name = os.path.basename(self.path.split('?')[0])
        p = os.path.join(ROOT, name)
        if not name or not os.path.isfile(p):
            self.send_response(404); self.send_header('Content-Length', '0'); self.end_headers(); return
        size = os.path.getsize(p); start, end, code = 0, size - 1, 200
        r = self.headers.get('Range', '')
        if r.startswith('bytes=') and ',' not in r:
            a, _, z = r[6:].strip().partition('-')
            try:
                if a == '': start = max(0, size - int(z))
                else: start = int(a); end = min(int(z), size - 1) if z else size - 1
                code = 206
            except ValueError:
                start, end = 0, size - 1
            if code == 206 and (start >= size or start > end):
                self.send_response(416); self.send_header('Content-Range', 'bytes */%d' % size)
                self.send_header('Content-Length', '0'); self.end_headers(); return
        n = end - start + 1
        self.send_response(code)
        self.send_header('Accept-Ranges', 'bytes'); self.send_header('Content-Type', 'application/octet-stream')
        self.send_header('Content-Length', str(n))
        if code == 206: self.send_header('Content-Range', 'bytes %d-%d/%d' % (start, end, size))
        self.end_headers()
        if not body: return
        sent = 0
        try:
            with open(p, 'rb') as f:
                f.seek(start)
                while sent < n:
                    c = f.read(min(65536, n - sent))
                    if not c: break
                    self.wfile.write(c); sent += len(c)
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            with open(LOG, 'a') as g: g.write('%s /%s %s %d\n' % (self.command, name, r or '-', sent))
http.server.ThreadingHTTPServer(('127.0.0.1', 8099), H).serve_forever()
'''
GEN1 = r'''import os, random, hashlib
CH = 1048576
D = '/srv/lab/dl'; os.makedirs(D + '/www', exist_ok=True)
n = random.randint(5, 7); size = n * CH + random.randint(1000, CH - 1000)
data = os.urandom(size)
open(D + '/www/backup.tar', 'wb').write(data)
open(D + '/www/SHA256SUMS', 'w').write('%s  backup.tar\n' % hashlib.sha256(data).hexdigest())
with open(D + '/www/backup.tar.chunks', 'w') as f:
    for i in range(0, size, CH):
        f.write('%d %d %s\n' % (i // CH, i, hashlib.sha256(data[i:i + CH]).hexdigest()))
m = random.randint(2, 4); L = m * CH + random.randint(1000, 50000)
part = bytearray(data[:L]); part[L - 65536:] = bytes(65536)
open(D + '/backup.tar', 'wb').write(bytes(part))
open('/var/tmp/.lab_dl_sha', 'w').write(hashlib.sha256(data).hexdigest() + '\n')
open('/var/tmp/.lab_dl_max', 'w').write('%d\n' % (size - (m - 1) * CH))
'''
KILL1 = ("[ -f /var/tmp/.lab_dlsrv.pid ] && kill $(cat /var/tmp/.lab_dlsrv.pid) 2>/dev/null; "
         "for i in $(seq 1 30); do curl -s -o /dev/null http://127.0.0.1:8099/ || break; sleep 0.1; done; ")
START1 = ("mkdir -p /usr/local/lib/lab; " + put('/usr/local/lib/lab/dlsrv.py', SRV)
          + "; setsid python3 /usr/local/lib/lab/dlsrv.py </dev/null >/dev/null 2>&1 & echo $! > /var/tmp/.lab_dlsrv.pid; "
          "for i in $(seq 1 50); do curl -s -o /dev/null http://127.0.0.1:8099/SHA256SUMS && break; sleep 0.1; done; : > /var/tmp/.lab_sent")
S1 = setup('dl', GEN1, START1, KILL1)
SENT = "$(awk '$2==\"/backup.tar\" {s+=$4} END {print s+0}' /var/tmp/.lab_sent)"
b.nt('끝이 망가진 내려받기: 망가진 곳부터 Range 로 나머지만 받기',
     '`http://127.0.0.1:8099/backup.tar` (수 MB)를 `/srv/lab/dl/backup.tar` 로 내려받다가 서버가 꺼졌습니다. 받은 부분이 남아 있지만, 꺼질 때 **파일 끝부분 64KiB 가 0 으로 채워져** 망가졌습니다. '
     '서버는 다시 켜졌고 Range 요청을 지원합니다. 서버에는 이렇게 있습니다.\n\n'
     '- `SHA256SUMS`: 전체 파일의 sha256\n'
     '- `backup.tar.chunks`: 1MiB(1,048,576바이트) 조각마다 `번호 시작바이트 sha256`\n\n'
     '`/srv/lab/dl/backup.tar` 를 **완전한 파일**로 만드세요. 단, 처음부터 다시 받지 말고 받은 부분 중 **맞는 조각은 살려서**, 그 뒤만 받아야 합니다. '
     '서버는 `backup.tar` 로 보낸 바이트 수를 기록하고, 채점은 그 합이 "맞는 조각을 모두 살렸을 때 받아야 하는 양" 이하인지 봅니다.\n\n'
     '- 그냥 `curl -C -` 로 이어 받으면 0 으로 망가진 부분 뒤에 이어 붙어 전체 sha256 이 맞지 않습니다.',
     '조각 목록을 받아(`curl -s http://127.0.0.1:8099/backup.tar.chunks`) 앞에서부터 `dd if=backup.tar bs=1048576 skip=번호 count=1 2>/dev/null | sha256sum` 으로 비교해, '
     '처음 틀린 조각 번호 i 를 찾습니다. `truncate -s $((i*1048576)) backup.tar` 로 맞는 데까지만 남기고 `curl -C - -o backup.tar 주소` 로 이어 받은 뒤 `sha256sum -c` 로 확인하세요.',
     "cd /srv/lab/dl\ncurl -s http://127.0.0.1:8099/backup.tar.chunks > chunks.txt\ncurl -s http://127.0.0.1:8099/SHA256SUMS > SHA256SUMS\n"
     "i=0\nwhile read n off h; do\n  got=$(dd if=backup.tar bs=1048576 skip=$n count=1 2>/dev/null | sha256sum | cut -c1-64)\n  [ \"$got\" = \"$h\" ] || break\n  i=$((n + 1))\ndone < chunks.txt\n"
     "echo \"맞는 조각: 0..$((i - 1))\"\ntruncate -s $((i * 1048576)) backup.tar\n"
     "curl -s -C - -o backup.tar http://127.0.0.1:8099/backup.tar\nsha256sum -c SHA256SUMS\n\n"
     "# curl -C - 는 파일 크기를 시작 위치로 Range: bytes=크기- 를 보낸다. 서버는 206 과 Content-Range 로 그 뒤만 준다.\n"
     "# 이어 받기 전에 받은 부분이 맞는지 먼저 확인해야 한다. 조각 해시(또는 멀티파트 조각)가 있으면 맞는 데까지만 남기고 이어 받을 수 있다",
     S1,
     [chk('backup.tar 가 서버의 파일과 똑같다(sha256)', '[ "$(sha256sum < /srv/lab/dl/backup.tar 2>/dev/null | cut -c1-64)" = "$(cat /var/tmp/.lab_dl_sha)" ]'),
      chk('처음부터 다시 받지 않고 맞는 조각 뒤만 받았다', f's={SENT}; [ "$s" -gt 0 ] && [ "$s" -le "$(cat /var/tmp/.lab_dl_max)" ]')])

# ---------------------------------------------------------------- 2 나눠 올린 조각 합치기
GEN2 = r'''import os, random, hashlib
D = '/srv/lab/up'; S = D + '/sess-' + '%06x' % random.randint(0, 0xffffff)
os.makedirs(S); os.makedirs(D + '/resend')
PS = 262144; n = random.randint(12, 15)
data = os.urandom((n - 1) * PS + random.randint(1000, PS - 1000))
parts = [data[i:i + PS] for i in range(0, len(data), PS)]
assert len(parts) == n
with open(D + '/manifest.txt', 'w') as f:
    f.write('# 조각번호 크기 sha256  (마지막 줄 TOTAL 은 합친 파일)\n')
    for i, p in enumerate(parts, 1):
        f.write('%d %d %s\n' % (i, len(p), hashlib.sha256(p).hexdigest()))
    f.write('TOTAL %d %s\n' % (len(data), hashlib.sha256(data).hexdigest()))
bad = random.sample(range(1, n + 1), 3)
for i, p in enumerate(parts, 1):
    if i == bad[0]: continue
    if i == bad[1]: p = p[:random.randint(1000, len(p) - 1000)]
    if i == bad[2]:
        b = bytearray(p); k = random.randint(0, len(b) - 1); b[k] ^= 0x5a; p = bytes(b)
    open('%s/part.%d' % (S, i), 'wb').write(p)
for i in bad: open('%s/resend/part.%d' % (D, i), 'wb').write(parts[i - 1])
g = random.choice([i for i in range(1, n + 1) if i not in bad])
open('%s/resend/part.%d' % (D, g), 'wb').write(parts[g - 1])
open('/var/tmp/.lab_up_need', 'w').write(''.join('%d\n' % i for i in sorted(bad)))
open('/var/tmp/.lab_up_sha', 'w').write(hashlib.sha256(data).hexdigest() + '\n')
'''
S2 = setup('up', GEN2)
b.nt('나눠 올린 조각: 다시 받을 조각을 고르고 번호 순으로 합치기',
     '큰 파일을 256KiB 조각으로 나눠 올리는 업로드가 끝났다고 합니다. 받은 조각은 `/srv/lab/up/sess-*/part.번호` 에 있고, 클라이언트가 처음에 보낸 목록은 `/srv/lab/up/manifest.txt` 입니다'
     '(`번호 크기 sha256`, 마지막 `TOTAL` 줄은 합친 파일의 크기와 sha256). 그런데 조각 몇 개가 빠졌거나 덜 왔거나 내용이 망가졌습니다.\n\n'
     '1. 다시 받아야 하는 조각 번호를 `/srv/lab/up/need.txt` 에 **한 줄에 하나, 작은 번호부터** 쓰세요.\n'
     '2. 클라이언트가 다시 보낸 조각이 `/srv/lab/up/resend/` 에 있습니다(필요 없는 조각도 하나 섞여 있습니다). 맞는 조각들로 **번호 순서대로** 합쳐 `/srv/lab/up/final.bin` 을 만드세요. '
     '크기와 sha256 이 `TOTAL` 줄과 같아야 합니다.\n\n'
     '- `cat part.*` 는 이름의 글자 순서로 펼쳐져 `part.10` 이 `part.2` 보다 먼저 옵니다.',
     '`while read n size h` 로 manifest 를 읽으며 `part.$n` 이 없거나 `sha256sum < part.$n` 이 다르면 번호를 적으세요(크기가 달라도 해시가 다릅니다). '
     '합칠 때는 `seq 1 조각수` 로 번호 순서를 만들고, 번호가 need.txt 에 있으면 `resend/part.$n`, 아니면 세션 폴더의 조각을 `cat` 해서 `>>` 로 붙입니다.',
     "cd /srv/lab/up; S=$(ls -d sess-*)\n"
     "grep -v '^#' manifest.txt | grep -v '^TOTAL' | while read n size h; do\n"
     "  [ -f $S/part.$n ] && [ \"$(sha256sum < $S/part.$n | cut -c1-64)\" = \"$h\" ] || echo $n\ndone > need.txt\ncat need.txt\n"
     "N=$(grep -c '^[0-9]' manifest.txt); : > final.bin\n"
     "for n in $(seq 1 $N); do\n  if grep -qx $n need.txt; then cat resend/part.$n; else cat $S/part.$n; fi >> final.bin\ndone\n"
     "grep ^TOTAL manifest.txt; wc -c < final.bin; sha256sum final.bin\n\n"
     "# 나눠 올리기(멀티파트·tus 등)는 조각마다 크기·해시를 확인해 틀린 조각만 다시 받고, 다 모이면 번호 순으로 합쳐 전체 해시를 한 번 더 본다",
     S2,
     [chk('need.txt 에 다시 받을 조각 번호만 작은 것부터 있다', 'cmp -s /srv/lab/up/need.txt /var/tmp/.lab_up_need || [ "$(grep -v "^ *$" /srv/lab/up/need.txt 2>/dev/null | tr -d " \\r")" = "$(cat /var/tmp/.lab_up_need)" ]'),
      chk('final.bin 이 번호 순서로 맞게 합쳐졌다(sha256)', '[ "$(sha256sum < /srv/lab/up/final.bin 2>/dev/null | cut -c1-64)" = "$(cat /var/tmp/.lab_up_sha)" ]')])

# ---------------------------------------------------------------- 3 멀티파트 ETag
GEN3 = r'''import os, random, hashlib
D = '/srv/lab/s3'; os.makedirs(D + '/dl')
MiB = 1048576
keys = random.sample(['logs/app-%02d.gz' % i for i in range(1, 30)], 4) + random.sample(['img/p%03d.jpg' % i for i in range(1, 300)], 2) + random.sample(['backup/db-%02d.tar' % i for i in range(1, 30)], 3)
rows = []; multi = []; single = []
for j, k in enumerate(keys):
    ps = random.choice([0, 1, 1, 2]) if j >= 2 else random.choice([1, 2])
    if ps == 0:
        size = random.randint(20000, 900000)
    else:
        size = random.choice([ps * MiB * random.randint(2, 4), ps * MiB * random.randint(1, 3) + random.randint(1000, ps * MiB - 1000)])
    data = os.urandom(size)
    if ps == 0:
        etag = hashlib.md5(data).hexdigest(); single.append(k)
    else:
        P = ps * MiB; ds = [hashlib.md5(data[i:i + P]).digest() for i in range(0, size, P)]
        etag = '%s-%d' % (hashlib.md5(b''.join(ds)).hexdigest(), len(ds)); multi.append(k)
    rows.append((k, size, etag, ps * MiB if ps else '-'))
    os.makedirs(os.path.dirname(D + '/dl/' + k), exist_ok=True)
    open(D + '/dl/' + k, 'wb').write(data)
if not single:
    k = random.choice(multi); multi.remove(k); single.append(k)
    data = open(D + '/dl/' + k, 'rb').read()
    rows = [(r[0], r[1], hashlib.md5(data).hexdigest(), '-') if r[0] == k else r for r in rows]
bad = random.sample(multi, random.randint(1, 2)) + random.sample(single, 1)
for k in bad:
    b = bytearray(open(D + '/dl/' + k, 'rb').read()); i = random.randint(0, len(b) - 1); b[i] ^= 0x01
    open(D + '/dl/' + k, 'wb').write(bytes(b))
with open(D + '/objects.tsv', 'w') as f:
    f.write('key\tsize\tetag\tpart_size\n')
    for r in rows: f.write('%s\t%d\t%s\t%s\n' % r)
open('/var/tmp/.lab_s3_bad', 'w').write(''.join(k + '\n' for k in sorted(bad)))
'''
S3 = setup('s3', GEN3, "[ -s /var/tmp/.lab_s3_bad ] || python3 -c 'raise SystemExit(1)'")
b.nt('멀티파트 ETag 로 망가진 사본 찾기',
     '오브젝트 저장소에서 파일 몇 개를 `/srv/lab/s3/dl/` 아래로 내려받았습니다(키 경로 그대로). 저장소의 목록은 `/srv/lab/s3/objects.tsv` 입니다(`key size etag part_size`). '
     '크기는 모두 맞는데, 몇 개는 전송 중에 내용이 바뀌었다는 의심이 있습니다.\n\n'
     '- 한 번에 올린 객체의 ETag 는 내용의 MD5 입니다(`part_size` 가 `-`).\n'
     '- 나눠 올린(멀티파트) 객체의 ETag 는 MD5 가 아닙니다. **조각마다 MD5 를 구해 그 16바이트 값들을 이어 붙인 것의 MD5** 뒤에 `-조각수` 를 붙인 값입니다. 조각 크기는 `part_size` 바이트입니다'
     '(실습이라 1~2MiB 로 작게 했습니다).\n\n'
     '내려받은 사본 중 ETag 가 맞지 않는 객체의 key 를 `/srv/lab/s3/bad.txt` 에 한 줄에 하나씩 쓰세요(순서는 상관없습니다).',
     '멀티파트는 `split -b 조각크기 파일 /tmp/p.` 로 나눈 뒤 조각마다 `md5sum | cut -c1-32` 한 16진수를 이어 붙이고, `xxd -r -p` 로 바이트로 되돌려 다시 `md5sum` 합니다. '
     '16진수 글자를 그대로 md5sum 하면 값이 다릅니다. 조각 수는 `ls /tmp/p.* | wc -l` 입니다.',
     "cd /srv/lab/s3; : > bad.txt\n"
     "tail -n +2 objects.tsv | while IFS=\"$(printf '\\t')\" read key size etag ps; do\n"
     "  f=dl/$key\n  if [ \"$ps\" = - ]; then\n    got=$(md5sum < $f | cut -c1-32)\n  else\n"
     "    rm -rf /tmp/mp; mkdir /tmp/mp; split -b $ps $f /tmp/mp/p.\n"
     "    got=\"$(for p in /tmp/mp/p.*; do md5sum < $p | cut -c1-32; done | tr -d '\\n' | xxd -r -p | md5sum | cut -c1-32)-$(ls /tmp/mp | wc -l)\"\n  fi\n"
     "  [ \"$got\" = \"$etag\" ] || echo \"$key\" >> bad.txt\ndone\nrm -rf /tmp/mp; cat bad.txt\n\n"
     "# 멀티파트 ETag 는 조각 크기를 알아야 다시 계산할 수 있다(같은 파일이라도 조각 크기가 다르면 값이 다르다). '-숫자' 가 붙은 ETag 를 파일의 MD5 와 비교하면 멀쩡한 파일도 다 틀려 보인다.\n"
     "# 실제 S3 는 마지막 조각을 빼고 조각이 5MiB 이상이어야 한다. 요즘은 조각마다 SHA-256 같은 체크섬을 따로 저장하게 할 수도 있다",
     S3,
     [chk('bad.txt 에 망가진 객체가 모두 있고 멀쩡한 객체는 없다',
          '[ -f /srv/lab/s3/bad.txt ] && [ "$(grep -v "^ *$" /srv/lab/s3/bad.txt | sed "s#^dl/##; s/[ \\r]*$//" | sort -u)" = "$(cat /var/tmp/.lab_s3_bad)" ]')])

# ---------------------------------------------------------------- 4 썸네일 캐시 키
RESIZE = ("#!/bin/sh\n# 썸네일 만들기(흉내). 사용: resize.sh 원본파일 너비  → 'thumb w=너비 원본해시앞12' 를 출력. 부를 때마다 resize.log 에 남는다\n"
          "echo \"$(basename \"$1\" .jpg) $2\" >> /srv/lab/img/resize.log\n"
          "echo \"thumb w=$2 $(sha256sum < \"$1\" | cut -c1-12)\"\n")
THUMB = ("#!/bin/sh\n# 썸네일 내주기. 사용: thumb.sh 사진번호 너비\n"
         "D=/srv/lab/img\n"
         "id=$1; w=$2\n"
         "k=$D/cache/$id\n"
         "[ -f \"$k\" ] || $D/resize.sh $D/originals/$id.jpg $w > \"$k\"\n"
         "cat \"$k\"\n")
GEN4 = r'''import os, random
D = '/srv/lab/img'; os.makedirs(D + '/originals'); os.makedirs(D + '/cache')
for i in random.sample(range(100, 999), 5):
    open('%s/originals/%d.jpg' % (D, i), 'w').write('photo %d %s\n' % (i, os.urandom(8).hex()))
open(D + '/resize.log', 'w').close()
'''
S4 = setup('img', GEN4, put('/srv/lab/img/resize.sh', RESIZE) + "; " + put('/srv/lab/img/thumb.sh', THUMB) + "; chmod +x /srv/lab/img/resize.sh /srv/lab/img/thumb.sh")
RESET4 = put('/srv/lab/img/resize.sh', RESIZE) + '; chmod +x /srv/lab/img/resize.sh; mkdir -p /srv/lab/img/cache; '
NEWID = 'u=$(od -An -N4 -tu4 /dev/urandom | tr -d " "); O=/srv/lab/img/originals/$u.jpg; echo "photo $u one" > $O; T=/srv/lab/img/thumb.sh; '
H12 = '$(sha256sum < $O | cut -c1-12)'
b.nt('썸네일이 엉뚱한 크기로 나오고, 사진을 바꿔도 옛 썸네일이 나온다',
     '`/srv/lab/img/thumb.sh 사진번호 너비` 는 `originals/번호.jpg` 의 썸네일을 `resize.sh` 로 만들어 `cache/` 에 두고, 다음부터는 캐시에서 내줍니다. 그런데 문제가 셋 있습니다.\n\n'
     '- 160 너비를 한 번 받으면 같은 사진의 640 너비를 요청해도 160 썸네일이 나옵니다.\n'
     '- 원본 사진을 바꿔도(`originals/번호.jpg` 를 덮어써도) 옛 썸네일이 나옵니다.\n'
     '- 아무 너비나 받아서, 누가 너비를 1, 2, 3, ... 으로 바꿔 가며 부르면 썸네일 만들기가 계속 돌고 캐시가 끝없이 늘어납니다.\n\n'
     '`thumb.sh` 를 고쳐서 **너비마다, 원본 내용이 바뀌면 새로** 썸네일을 만들고, 같은 요청은 캐시를 써서 `resize.sh` 를 다시 부르지 않게 하세요. '
     '너비는 **160, 320, 640 만** 받고, 나머지는 `400` 으로 시작하는 줄을 출력하고 실패(0 이 아닌 종료 코드)로 끝내며 `resize.sh` 를 부르지도, 캐시에 파일을 만들지도 않아야 합니다.\n\n'
     '- `resize.sh` 는 고칠 수 없습니다(채점이 다시 놓습니다). 캐시를 지우는 것으로는 풀리지 않습니다.',
     '캐시 파일 이름(키)에 번호뿐 아니라 너비와 원본의 버전을 넣으면 됩니다. 원본 버전은 `sha256sum < 원본 | cut -c1-12` 처럼 내용 해시로 만들 수 있습니다. '
     '너비 검사는 `case "$w" in 160|320|640) ;; *) echo "400 허용되지 않는 너비"; exit 1;; esac` 를 캐시를 보기 전에 넣으세요.',
     "cat > /srv/lab/img/thumb.sh <<'EOF'\n#!/bin/sh\nD=/srv/lab/img\nid=$1; w=$2\n"
     "case \"$w\" in 160|320|640) ;; *) echo \"400 허용되지 않는 너비: $w\"; exit 1;; esac\n"
     "[ -f \"$D/originals/$id.jpg\" ] || { echo \"404 없는 사진: $id\"; exit 1; }\n"
     "v=$(sha256sum < \"$D/originals/$id.jpg\" | cut -c1-12)\n"
     "k=$D/cache/$id-w$w-$v\n"
     "[ -f \"$k\" ] || $D/resize.sh \"$D/originals/$id.jpg\" \"$w\" > \"$k\"\n"
     "cat \"$k\"\nEOF\n"
     "id=$(ls /srv/lab/img/originals | head -1 | cut -d. -f1)\n/srv/lab/img/thumb.sh $id 160; /srv/lab/img/thumb.sh $id 640; /srv/lab/img/thumb.sh $id 161; echo rc=$?\n\n"
     "# 파생 파일(썸네일)의 캐시 키에는 결과를 바꾸는 모든 입력(원본 버전·너비·형식)을 넣는다. 실제로는 원본 해시를 매번 계산하지 않고 DB 에 둔 버전이나 ETag 를 쓴다.\n"
     "# 크기를 정해 둔 몇 가지만 받으면 아무 크기나 요청해 서버와 캐시를 괴롭히는 일을 막을 수 있다",
     S4,
     [chk('같은 사진의 너비마다 그 너비의 썸네일이 나온다',
          RESET4 + NEWID + f'h={H12}; a=$($T $u 160); c=$($T $u 640); d=$($T $u 160); rm -f $O; [ "$a" = "thumb w=160 $h" ] && [ "$c" = "thumb w=640 $h" ] && [ "$d" = "$a" ]'),
      chk('원본을 바꾸면 새 썸네일이 나온다',
          RESET4 + NEWID + f'$T $u 320 >/dev/null; echo "photo $u two" > $O; h={H12}; a=$($T $u 320); rm -f $O; [ "$a" = "thumb w=320 $h" ]'),
      chk('같은 요청은 캐시를 써서 resize.sh 를 한 번만 부른다',
          RESET4 + NEWID + f'h={H12}; for i in 1 2 3; do [ "$($T $u 320)" = "thumb w=320 $h" ] || {{ rm -f $O; exit 1; }}; done; rm -f $O; [ "$(grep -c "^$u 320$" /srv/lab/img/resize.log)" -eq 1 ]'),
      chk('허용하지 않는 너비는 400 으로 거절하고 썸네일을 만들지 않는다',
          RESET4 + NEWID + 'n0=$(ls /srv/lab/img/cache | wc -l); ok=1; for w in 161 1 1000 abc ""; do out=$($T $u "$w"); rc=$?; [ $rc -ne 0 ] && echo "$out" | head -1 | grep -q "^400" || ok=0; done; '
          'rm -f $O; [ $ok = 1 ] && [ "$(grep -c "^$u " /srv/lab/img/resize.log)" -eq 0 ] && [ "$(ls /srv/lab/img/cache | wc -l)" -eq "$n0" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    4: '''# 허용한 너비만 받고, 캐시 이름에 너비(w)와 원본 내용의 해시(v)를 넣는다
```edit /srv/lab/img/thumb.sh
 id=$1; w=$2
-k=$D/cache/$id
-[ -f "$k" ] || $D/resize.sh $D/originals/$id.jpg $w > "$k"
+case "$w" in 160|320|640) ;; *) echo "400 허용되지 않는 너비: $w"; exit 1;; esac
+[ -f "$D/originals/$id.jpg" ] || { echo "404 없는 사진: $id"; exit 1; }
+v=$(sha256sum < "$D/originals/$id.jpg" | cut -c1-12)
+k=$D/cache/$id-w$w-$v
+[ -f "$k" ] || $D/resize.sh "$D/originals/$id.jpg" "$w" > "$k"
 cat "$k"
```

id=$(ls /srv/lab/img/originals | head -1 | cut -d. -f1); /srv/lab/img/thumb.sh $id 160; /srv/lab/img/thumb.sh $id 640; /srv/lab/img/thumb.sh $id 161; echo rc=$?

# 파생 파일(썸네일)의 캐시 키에는 결과를 바꾸는 모든 입력(원본 버전·너비·형식)을 넣는다. 실제로는 원본 해시를 매번 계산하지 않고 DB 에 둔 버전이나 ETag 를 쓴다.
# 크기를 정해 둔 몇 가지만 받으면 아무 크기나 요청해 서버와 캐시를 괴롭히는 일을 막을 수 있다'''
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    1: dict(file='/srv/lab/dl/firstbad.sh', runs=['i=$(sh /srv/lab/dl/firstbad.sh); cd /srv/lab/dl; truncate -s $((i * 1048576)) backup.tar; curl -s -C - -o backup.tar http://127.0.0.1:8099/backup.tar; curl -s http://127.0.0.1:8099/SHA256SUMS | sha256sum -c'], show='sh /srv/lab/dl/firstbad.sh\n# 처음 틀린 조각의 번호가 나온다. 3 은 예시다. 내 화면에 나온 번호로 바꿔 친다\n# 조각 번호는 0 부터라, 3 이면 앞의 세 조각(0·1·2)이 맞다. 거기까지만 남기고 자른다\ncd /srv/lab/dl; truncate -s $((3 * 1048576)) backup.tar\n# -C - 는 지금 파일 크기부터 이어 받는다\ncurl -C - -o backup.tar http://127.0.0.1:8099/backup.tar\ncurl -s http://127.0.0.1:8099/SHA256SUMS | sha256sum -c', buttons=['sh /srv/lab/dl/firstbad.sh'], hint='뼈대 `sh /srv/lab/dl/firstbad.sh` 는 처음 틀린 조각의 번호 i 를 찾아 줍니다. 조각 하나는 `dd if=backup.tar bs=1048576 skip=번호 count=1 2>/dev/null | sha256sum` 으로 봅니다. 그다음 `truncate -s $((i*1048576)) backup.tar` 로 맞는 데까지만 남기고 `curl -C - -o backup.tar 주소` 로 이어 받은 뒤 `sha256sum -c` 로 확인하세요. 자르기 전에 이어 받으면 받은 양이 넘쳐 통과할 수 없으니, 그랬다면 문제를 다시 여세요.', code=r'''
#!/bin/sh
# backup.tar 를 1MiB 조각마다 서버의 목록과 비교해, 처음으로 틀린 조각의 번호를 찍는다
cd /srv/lab/dl
curl -s http://127.0.0.1:8099/backup.tar.chunks > chunks.txt      # 한 줄: 번호 시작바이트 sha256
while read n off h; do
  #[ backup.tar 의 n 번째 1MiB 조각의 sha256 을 got 에 담는다(dd 의 bs=1048576 skip=번호 count=1)
  #> skip 은 bs 크기의 조각을 몇 개 건너뛸지다. sha256sum 의 출력에서 앞 64글자가 해시다
  #| got=$h
  got=$(dd if=backup.tar bs=1048576 skip=$n count=1 2>/dev/null | sha256sum | cut -c1-64)
  #]
  if [ "$got" != "$h" ]; then echo $n; exit 0; fi
done < chunks.txt
echo "모두 맞습니다"
'''),
    2: dict(file='/srv/lab/up/join.sh', runs=['sh /srv/lab/up/join.sh', 'cd /srv/lab/up; cat need.txt; grep ^TOTAL manifest.txt; wc -c < final.bin; sha256sum final.bin'], run=True, hint='`[ "$a" = "$b" ] || echo 글` 은 두 값이 다를 때만 글을 찍습니다. 파일 뒤에 붙이기는 `cat 조각 >> final.bin` 입니다(`>` 하나면 앞의 내용이 지워집니다).', code=r'''
#!/bin/sh
# 다시 받을 조각을 need.txt 에 적고, 맞는 조각을 번호 순서대로 합쳐 final.bin 을 만든다
cd /srv/lab/up; S=$(ls -d sess-*)              # 세션 폴더. 조각은 $S/part.번호
# 1) 다시 받아야 하는 조각
grep '^[0-9]' manifest.txt | while read n size h; do      # 한 줄: 번호 크기 sha256
  got=$(cat $S/part.$n 2>/dev/null | sha256sum | cut -c1-64)
  #[ got 이 목록의 해시(h)와 다르면 번호 n 을 찍는다
  #> 빠졌거나 덜 왔거나 내용이 망가진 조각은 모두 해시가 다르다
  #| :
  [ "$got" = "$h" ] || echo $n
  #]
done > need.txt
# 2) 합치기
N=$(grep -c '^[0-9]' manifest.txt); : > final.bin
for n in $(seq 1 $N); do                       # seq 는 1, 2, ..., 10 처럼 번호 순서로 준다
  if grep -qx $n need.txt; then
    #[ 다시 받은 조각 resend/part.$n 을 final.bin 뒤에 붙인다
    #| :
    cat resend/part.$n >> final.bin
    #]
  else
    #[ 세션 폴더의 조각 $S/part.$n 을 final.bin 뒤에 붙인다
    #| :
    cat $S/part.$n >> final.bin
    #]
  fi
done
'''),
    3: dict(file='/srv/lab/s3/check.sh', runs=['sh /srv/lab/s3/check.sh', 'cat /srv/lab/s3/bad.txt'], run=True, hint='파일의 MD5 는 `md5sum < 파일 | cut -c1-32` 입니다. `split -b 크기 파일 /tmp/mp/p.` 는 `p.aa`, `p.ab` 처럼 나눕니다. 16진수를 바이트로 되돌리기는 `printf %s "$hex" | xxd -r -p` 입니다.', code=r'''
#!/bin/sh
# 내려받은 사본의 ETag 를 다시 계산해, 목록과 다른 객체의 key 를 bad.txt 에 적는다
cd /srv/lab/s3
tail -n +2 objects.tsv | while IFS="$(printf '\t')" read key size etag ps; do
  f=dl/$key
  if [ "$ps" = - ]; then
    #[ 한 번에 올린 객체다. 파일의 MD5(md5sum 출력의 앞 32글자)를 got 에 담는다
    #| got=$etag
    got=$(md5sum < $f | cut -c1-32)
    #]
  else
    rm -rf /tmp/mp; mkdir /tmp/mp
    #[ 파일을 ps 바이트씩 나눠 /tmp/mp/p. 로 시작하는 조각 파일로 만든다(split -b 크기 파일 앞이름)
    #| cp $f /tmp/mp/p.aa
    split -b $ps $f /tmp/mp/p.
    #]
    hex=$(for p in /tmp/mp/p.*; do md5sum < $p | cut -c1-32; done | tr -d '\n')      # 조각 MD5 를 이어 붙인 16진수
    #[ hex 를 xxd -r -p 로 바이트로 되돌려 MD5 를 구하고, 뒤에 "-조각수"(ls /tmp/mp | wc -l)를 붙여 got 에 담는다
    #> 16진수 글자 그대로 md5sum 하면 다른 값이 나온다. ETag 는 MD5 의 16바이트를 이어 붙인 것의 MD5 다
    #| got=$etag
    got=$(printf %s "$hex" | xxd -r -p | md5sum | cut -c1-32)-$(ls /tmp/mp | wc -l)
    #]
  fi
  [ "$got" = "$etag" ] || echo "$key"
done > bad.txt
'''),
})

if __name__ == '__main__':
    preview(b)
