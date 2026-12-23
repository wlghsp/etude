import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1403: 리눅스 단원 54(텍스트·파일 도구 심화) 실습 — 백업 묶음과 지금 파일을 맞대어 보는 일. 실습 5개(퀴즈 없음).
# 근거: 2026-12-22 사용자 "여러 분야를 채워도 될듯"(코디네이터 전달). 번호 1402·1403 은 이번 회차 리눅스 단원 54 배정(형제 세트 1402 와 함께 겹침 대조).
# 비교한 세트(로컬 DB 의 리눅스 terminal 문제 제목 1,037개와, 풀이·설명·보기에 tar -d·--compare·to-command·xOf·cmp -i·cmp -l·tac 를 grep):
#   tar: 7·10·338(묶기·풀기 기초), 648:4(증분 tar), 650:2(묶음에서 파일 하나 꺼내 복구), 659:5·699:7(zip), 676(이름 바꿔 묶기·-tv 로 권한 읽기·일부만 풀기),
#   691:1(같은 체크섬 묶음)·691:5(폴더 패치), 699:1(링크 풀어 묶기), 719:7(최근 수정 지키며 복원), 734:7(install -C). 비교: 210·370(diff·patch 기초),
#   659·664(패치 적용·되돌리기·.rej), 699:3(서식만 다른 파일), 688:1(권한만 바뀐 파일), 700:6(cmp -l 위치), 816:4(중복 파일). 설정 겹침: 711:3(sysctl 마지막 파일이 이김).
#   겹치지 않게 고른 것:
#   1 tar -d(--compare)로 백업 뒤 "내용" 이 바뀐 파일만 가리기. 수정 시각만·권한만 바뀐 파일은 빼고, 시각을 되돌린 내용 변경과 사라진 파일은 넣는다.
#     648:4 는 시각 기준으로 묶기, 688:1 은 권한만 바뀐 파일 찾기(체크섬)라 tar 가 기록과 디스크를 대조하는 각도는 없다.
#   2 묶음 속 파일을 디스크에 풀지 않고(tar -xO) 지금 파일과 diff 해 패치로 남기기. 650:2 는 풀어서 복구, 719:7 은 복원이다. 여기서는 풀면 지금 설정을 덮는다.
#   3 묶음 속 파일마다 체크섬 목록을 풀지 않고 만들기(--to-command). 691:1 은 묶음 자체 체크섬, 719:3·480:9 는 이미 있는 목록 검사다.
#   4 같은 키가 여러 번 적힌 env 파일을 "마지막 값이 이긴다" 로 정리. 711:3 은 sysctl 파일 사이 우선순위(읽기)이고, 여기서는 한 파일 안 텍스트 정리(값에 = 가 든 경우 포함)다.
#   5 머리말(시각 도장)만 늘 다른 덤프 쌍에서 본문이 바뀐 것만 가리기(cmp -i). 700:6 은 cmp -l 로 다른 바이트 위치를 적는 문제라 "앞부분을 건너뛰고 비교" 는 없다.
# 샌드박스 linux(etude-linux: Ubuntu 22.04, dash, GNU tar 1.34, diffutils 3.8, patch 2.7.6, python3 3.10, mawk). setup 은 python3 로 값을 매번 새로 만들고
# 기대값은 /var/tmp/.lab1403_N 에 둔다(학습자는 root 라 읽을 수 있지만 위협 모델 안). 체크는 dash 로 돌고 입력이 그대로인지 함께 본다.


def py(code):
    """python3 setup 본문을 base64 로 넘겨 실행한다(따옴표·heredoc 걱정 없이)."""
    return f"umask 022; echo {base64.b64encode(code.encode()).decode()} | base64 -d | python3 -"


COMMON = r'''
import os, random, hashlib, shutil, gzip, io, tarfile, json, subprocess, time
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
def sh(c): subprocess.run(c, shell=True, check=True)
'''

b = SetBuilder(1403, '텍스트·파일 도구 심화 손연습: 백업 뒤 내용이 바뀐 파일(tar -d), 풀지 않고 묶음 속 설정과 비교, 묶음 속 체크섬 목록, 마지막 값이 이기는 env 정리, 머리말 빼고 덤프 비교',
               '백업 묶음과 지금 파일을 맞대어 보는 일을 손으로 해 봅니다. tar 가 기록과 디스크를 대조하게 하고, 풀지 않고 묶음 속 파일을 diff·체크섬으로 읽고, '
               '같은 키가 여러 번 적힌 설정을 정리하고, 앞부분의 시각 도장만 늘 다른 덤프를 그 부분을 건너뛰고 비교합니다.',
               'linux', '리눅스', 54, 96, '🧰',
               [{"title": "GNU tar: Comparing Archive Members with the File System (--compare)", "url": "https://www.gnu.org/software/tar/manual/html_node/compare.html"},
                {"title": "GNU tar: Writing to Standard Output / Running External Commands (-O, --to-command)", "url": "https://www.gnu.org/software/tar/manual/html_node/Writing-to-an-External-Program.html"},
                {"title": "GNU diffutils: Invoking cmp (--ignore-initial)", "url": "https://www.gnu.org/software/diffutils/manual/html_node/Invoking-cmp.html"},
                {"title": "GNU diffutils: Invoking patch", "url": "https://www.gnu.org/software/diffutils/manual/html_node/Invoking-patch.html"}], 1403)
b.use_case = '백업 뒤 무엇이 바뀌었는지, 묶음 속 설정이 지금과 어떻게 다른지를 풀어서 덮어쓰지 않고 확인하고, 중복 키가 쌓인 설정을 정리할 수 있어요.'

# ---------------------------------------------------------------- 1 tar -d
D1, H1 = '/srv/lab/t1', '/var/tmp/.lab1403_1'
S1 = py(COMMON + r'''
D, H = '/srv/lab/t1', '/var/tmp/.lab1403_1'
reset(D, H)
paths = ['app/VERSION', 'app/bin/start.sh', 'app/bin/stop.sh', 'app/conf/app.conf', 'app/conf/db.conf', 'app/conf/cache.conf',
         'app/conf/mail.conf', 'app/conf/log.conf', 'app/static/index.html', 'app/static/app.js', 'app/static/logo.svg']
def content(p):
    if p.endswith('.conf'):
        return ''.join(f"{k} = {R.randint(1000, 9999)}\n" for k in R.sample(['port', 'timeout_ms', 'pool', 'retries', 'ttl', 'max_conn', 'buffer_kb', 'interval'], 4))
    if p.endswith('.sh'):
        return f"#!/bin/sh\n# build {R.randint(1000, 9999)}\nexec /opt/app/bin/app --{p.split('/')[-1][:-3]}\n"
    if p.endswith('VERSION'):
        return f"{R.randint(1, 9)}.{R.randint(10, 99)}.{R.randint(100, 999)}\n"
    return f"/* {word(12)} */\n" + ''.join(f"line {i} {R.randint(1000, 9999)}\n" for i in range(R.randint(5, 15)))
old = time.time() - 3 * 86400
for p in paths:
    wr(f"{D}/{p}", content(p), 0o755 if p.endswith('.sh') else 0o644)
for root, ds, fs in os.walk(D + '/app'):
    for n in ds + fs: os.utime(os.path.join(root, n), (old, old))
os.utime(D + '/app', (old, old))
sh(f"tar -C {D} -cf {D}/backup.tar app")
kinds = ['same', 'same', 'touch', 'touch', 'mode', 'edit', 'edit_keep_time', 'grow', 'grow', 'gone']
R.shuffle(kinds)
changed = []
def bump_digit(s):
    idx = [i for i, ch in enumerate(s) if ch.isdigit()]
    i = R.choice(idx); return s[:i] + str((int(s[i]) + R.randint(1, 9)) % 10) + s[i + 1:]
for p, k in zip(R.sample(paths, len(kinds)), kinds):
    f = f"{D}/{p}"
    if k == 'touch':
        os.utime(f, None)
    elif k == 'mode':
        os.chmod(f, 0o600 if not p.endswith('.sh') else 0o700)
    elif k in ('edit', 'edit_keep_time'):
        s = open(f).read(); st = os.stat(f)
        with open(f, 'w') as fh: fh.write(bump_digit(s))
        if k == 'edit_keep_time': os.utime(f, (st.st_atime, st.st_mtime))
        changed.append(p)
    elif k == 'grow':
        with open(f, 'a') as fh: fh.write(f"# changed {word(5)}\n")
        changed.append(p)
    elif k == 'gone':
        os.remove(f); changed.append(p)
wr(f"{D}/app/conf/new-{word(4)}.conf", "enabled = 1\n")
with open(H + '/changed', 'w') as fh: fh.write(''.join(x + '\n' for x in sorted(changed)))
sh(f"md5sum {D}/backup.tar > {H}/md5")
''')
SOL1 = f'''cd {D1}
tar -df backup.tar 2>&1                     # 디스크와 다른 점을 줄마다 알려 준다. 사라진 파일은 경고(Cannot stat)로 나온다
tar -df backup.tar 2>&1 | sed -n 's/^\\([^:]*\\): \\(Contents differ\\|Size differs\\)$/\\1/p; s/^tar: \\([^:]*\\): Warning: Cannot stat: No such file or directory$/\\1/p' | sort -u > changed.txt
cat changed.txt

# Mod time differs·Mode differs 만 나온 파일은 내용이 같다. 크기가 다르면 (Contents differ 없이) Size differs 가, 크기가 같고 바이트가 다르면 Contents differ 가 나온다
# 수정 시각을 예전 값으로 되돌린 파일도 tar 는 바이트를 비교해 잡는다(find -newer 로는 못 잡는다). 묶음에 없는 새 파일은 tar -d 가 보지 않는다'''
b.nt('백업 뒤에 내용이 바뀌었거나 사라진 파일만 가리기',
     f'`{D1}/backup.tar` 는 `{D1}` 에서 `tar -cf backup.tar app` 으로 만든 사흘 전 백업이고, `{D1}/app` 은 지금 운영 중인 폴더입니다. '
     '배포 도구가 파일을 다시 써서 수정 시각만 바뀐 파일, 권한만 바뀐 파일도 많아 수정 시각으로는 무엇이 정말 바뀌었는지 알 수 없습니다.\n\n'
     f'- 백업에 든 파일 가운데 **지금 내용이 백업과 다른 파일**(크기나 바이트가 다름)과 **지금은 사라진 파일**의 경로를, 묶음에 적힌 꼴(`app/conf/db.conf` 처럼) 그대로 '
     f'한 줄에 하나씩 `{D1}/changed.txt` 에 적으세요. 순서는 상관없습니다.\n'
     '- 수정 시각·권한만 바뀐 파일, 백업 뒤에 새로 생긴 파일은 넣지 않습니다.\n'
     '- `backup.tar` 와 `app` 폴더는 고치지 않습니다.',
     'GNU tar 에는 묶음의 기록과 디스크의 파일을 맞대어 다른 점을 알려 주는 `tar -d`(`--compare`)가 있습니다. 묶을 때와 같은 폴더에서 실행하고, '
     '나오는 줄의 끝말(무엇이 다른지)을 보고 내용과 관계없는 줄을 거르세요. 사라진 파일은 표준 오류로 나옵니다.',
     SOL1, S1,
     [chk('backup.tar 가 그대로다', f'md5sum -c --quiet {H1}/md5'),
      chk('내용이 바뀌었거나 사라진 파일 목록이 맞다',
          f'[ -s {D1}/changed.txt ] && [ "$(sed "s/[[:space:]]*$//; s#^\\./##; /^$/d" {D1}/changed.txt | sort -u)" = "$(cat {H1}/changed)" ]')])

# ---------------------------------------------------------------- 2 풀지 않고 묶음 속 설정과 비교
D2, H2 = '/srv/lab/t2', '/var/tmp/.lab1403_2'
S2 = py(COMMON + r'''
D, H = '/srv/lab/t2', '/var/tmp/.lab1403_2'
reset(D, H)
wc = R.choice([512, 768, 1024, 2048]); ka = R.randint(30, 90); cmb = R.randint(8, 64)
conf = f"""user www-data;
worker_processes auto;
pid /run/nginx.pid;

events {{
    worker_connections {wc};
}}

http {{
    sendfile on;
    tcp_nopush on;
    keepalive_timeout {ka};
    types_hash_max_size 2048;
    client_max_body_size {cmb}m;
    server_tokens off;

    include /etc/nginx/mime.types;
    default_type application/octet-stream;

    access_log /var/log/nginx/access.log;
    error_log /var/log/nginx/error.log warn;

    gzip on;
    gzip_types text/plain application/json;

    include /etc/nginx/conf.d/*.conf;
}}
"""
site = f"server {{\n    listen 80;\n    server_name {word(6)}.example.com;\n    root /srv/www;\n}}\n"
wr(D + '/etc/nginx/nginx.conf', conf); wr(D + '/etc/nginx/conf.d/site.conf', site); wr(D + '/etc/nginx/mime.types', "types {\n    text/html html;\n}\n")
for root, ds, fs in os.walk(D + '/etc'):
    for n in ds + fs: os.utime(os.path.join(root, n), (time.time() - 7 * 86400,) * 2)
sh(f"tar -C {D} -czf {D}/etc-backup.tar.gz etc")
shutil.copy(D + '/etc/nginx/nginx.conf', H + '/orig.conf')
live = conf.replace(f"worker_connections {wc};", f"worker_connections {wc * 4};")
live = live.replace(f"keepalive_timeout {ka};", f"keepalive_timeout {R.choice([5, 10, 15])};")
live = live.replace("    gzip on;\n", "    gzip on;\n    gzip_min_length " + str(R.randint(2, 9) * 256) + ";\n")
if R.random() < .5: live = live.replace("server_tokens off;", "server_tokens on;")
wr(D + '/etc/nginx/nginx.conf', live)
sh(f"cd {D} && find etc -type f -exec md5sum {{}} + > {H}/live.md5")
''')
SOL2 = f'''cd {D2}
tar -tzf etc-backup.tar.gz
tar -xzOf etc-backup.tar.gz etc/nginx/nginx.conf | diff -u - etc/nginx/nginx.conf > nginx.diff
cat nginx.diff

# -O(--to-stdout)는 디스크에 쓰지 않고 내용을 표준 출력으로 낸다. diff 의 - 는 표준 입력이라, 묶음 속 옛 파일 → 지금 파일 방향의 차이가 된다
# 여기서 그냥 tar -xzf 를 하면 같은 경로의 지금 설정(etc/nginx/...)을 일주일 전 것으로 덮어쓴다
# diff 는 다를 때 종료 코드 1 이다(오류가 아님)'''
b.nt('묶음을 풀지 않고 백업 속 nginx.conf 와 지금 파일의 차이를 패치로 남기기',
     f'`{D2}/etc-backup.tar.gz` 는 `{D2}` 에서 `tar -czf etc-backup.tar.gz etc` 로 만든 일주일 전 설정 백업이고, 지금 설정은 `{D2}/etc/nginx/` 에 있습니다. '
     '그 사이 누군가 `nginx.conf` 를 고쳤는데 기록이 없습니다.\n\n'
     f'- 백업 속 `etc/nginx/nginx.conf`(옛 것)에서 지금 `{D2}/etc/nginx/nginx.conf`(새 것)로 가는 차이를 **통합 diff**(`diff -u`) 꼴로 `{D2}/nginx.diff` 에 저장하세요. '
     '옛 파일에 이 패치를 적용하면 지금 파일이 되어야 합니다.\n'
     f'- 묶음을 `{D2}` 에 풀면 같은 경로의 지금 설정을 덮어씁니다. **지금 설정 파일은 하나도 바뀌면 안 됩니다.**',
     '묶음 속 파일 하나를 디스크에 쓰지 않고 표준 출력으로 받는 tar 옵션이 있습니다(`tar --help` 에서 stdout 을 찾아보세요). '
     '`diff` 는 파일 이름 자리에 `-` 를 주면 표준 입력을 읽습니다. 어느 쪽이 옛 것(왼쪽)인지 순서에 주의하세요.',
     SOL2, S2,
     [chk('지금 설정 파일이 하나도 바뀌지 않았다', f'cd {D2} && md5sum -c --quiet {H2}/live.md5'),
      chk('nginx.diff 가 통합 diff 꼴이다', f'grep -q "^@@ -[0-9]" {D2}/nginx.diff && grep -q "^--- " {D2}/nginx.diff && grep -q "^+++ " {D2}/nginx.diff'),
      chk('옛 nginx.conf 에 패치를 적용하면 지금 파일과 같아진다',
          f'rm -f /tmp/.p1403; patch -s --forward -o /tmp/.p1403 -i {D2}/nginx.diff {H2}/orig.conf >/dev/null 2>&1 </dev/null || exit 1; '
          f'cmp -s /tmp/.p1403 {D2}/etc/nginx/nginx.conf; r=$?; rm -f /tmp/.p1403 /tmp/.p1403.rej; exit $r')])

# ---------------------------------------------------------------- 3 묶음 속 체크섬 목록
D3, H3 = '/srv/lab/t3', '/var/tmp/.lab1403_3'
S3 = py(COMMON + r'''
D, H = '/srv/lab/t3', '/var/tmp/.lab1403_3'
reset(D + '/src', H)
v = f"{R.randint(1, 4)}.{R.randint(0, 20)}.{R.randint(0, 9)}"
top = 'release-' + v
files = {
    f'{top}/bin/app': os.urandom(R.randint(3000, 9000)),
    f'{top}/lib/libcore.so': os.urandom(R.randint(3000, 9000)),
    f'{top}/lib/libnet.so': os.urandom(R.randint(3000, 9000)),
    f'{top}/conf/default.yaml': f"port: {R.randint(8000, 8999)}\nworkers: {R.randint(2, 16)}\n".encode(),
    f'{top}/share/doc/README.md': f"# app {v}\n".encode(),
    f'{top}/share/doc/CHANGELOG.md': ''.join(f"- {word(8)}\n" for _ in range(R.randint(3, 8))).encode(),
    f'{top}/share/locale/ko KR.txt': "안녕하세요\n".encode(),
    f'{top}/run/app.lock': b'',
}
for p, data in files.items(): wr(f"{D}/src/{p}", data, 0o755 if p.endswith('/app') else 0o644)
os.makedirs(f"{D}/src/{top}/var/cache", exist_ok=True)
sh(f"tar -C {D}/src -czf {D}/release.tar.gz {top} && rm -rf {D}/src")
with open(H + '/manifest', 'w') as f: f.write(''.join(f"{sha(d)}  {p}\n" for p, d in sorted(files.items())))
sh(f"md5sum {D}/release.tar.gz > {H}/md5")
''')
SOL3 = f'''cd {D3}
tar -tvzf release.tar.gz
tar -xzf release.tar.gz --to-command='sha256sum | sed "s|-\\$|$TAR_FILENAME|"' > release.sha256
cat release.sha256

# --to-command 는 묶음 속 일반 파일마다 명령을 따로 띄워 그 내용을 표준 입력으로 준다. 폴더는 건너뛴다
# 명령은 TAR_FILENAME 같은 환경 변수로 지금 파일의 이름을 받는다. sha256sum 은 표준 입력이면 이름 자리에 - 를 찍으므로 그 자리를 이름으로 바꾼다
# 디스크 여유가 있다면 임시 폴더에 풀고 (cd 폴더 && find . -type f ...) 로 만들어도 결과는 같다. 이름에 공백이 든 파일이 있다'''
b.nt('묶음을 풀지 않고 안에 든 파일마다 체크섬 목록 만들기',
     f'배포팀이 받은 `{D3}/release.tar.gz` 의 파일들이 빌드 서버의 것과 같은지 대조하려 합니다. 빌드 서버는 `sha256sum` 과 같은 꼴의 목록을 줍니다. '
     '이 서버는 디스크 여유가 거의 없어 묶음을 풀어 둘 자리가 없다고 생각하고, **풀지 않은 채로** 같은 꼴의 목록을 만들어 보세요.\n\n'
     f'- `{D3}/release.sha256` 에 묶음 속 **일반 파일마다** 한 줄씩 `SHA256값<공백 두 칸>묶음 속 경로` 를 적으세요(예: `9f86…08  release-1.2.3/bin/app`). '
     '폴더는 넣지 않고, 빈 파일도 넣습니다. 순서는 상관없습니다.\n'
     '- `release.tar.gz` 는 고치지 않습니다. 채점은 목록 파일만 봅니다.',
     'GNU tar 에는 풀어서 디스크에 쓰는 대신, 파일마다 명령을 하나씩 실행해 그 내용을 표준 입력으로 넘기는 `tar --to-command` 옵션이 있습니다. '
     '그 명령은 지금 넘겨받는 파일의 이름을 환경 변수로 받습니다(매뉴얼의 TAR_FILENAME). `sha256sum` 이 표준 입력을 읽으면 이름 자리에 무엇을 찍는지 먼저 보세요.',
     SOL3, S3,
     [chk('release.tar.gz 가 그대로다', f'md5sum -c --quiet {H3}/md5'),
      chk('묶음 속 파일마다 체크섬과 경로가 맞다',
          f'[ -s {D3}/release.sha256 ] && [ "$(sed "s/[[:space:]]*$//; s#  \\./#  #; /^$/d" {D3}/release.sha256 | sort)" = "$(sort {H3}/manifest)" ]')])

# ---------------------------------------------------------------- 4 마지막 값이 이기는 env 정리
D4, H4 = '/srv/lab/e4', '/var/tmp/.lab1403_4'
S4 = py(COMMON + r'''
D, H = '/srv/lab/e4', '/var/tmp/.lab1403_4'
reset(D, H)
import base64
def b64(n): return base64.b64encode(os.urandom(n)).decode()
gen = {
    'APP_ENV': lambda: R.choice(['prod', 'staging', 'canary']),
    'APP_PORT': lambda: str(R.randint(8000, 8999)),
    'DB_HOST': lambda: f"db{R.randint(1, 9)}.internal.example.com",
    'DB_PORT': lambda: str(R.choice([3306, 3307, 5432])),
    'DB_USER': lambda: 'app_' + word(4),
    'REDIS_URL': lambda: f"redis://cache{R.randint(1, 4)}:6379/0?timeout={R.randint(1, 9)}",
    'LOG_LEVEL': lambda: R.choice(['info', 'warn', 'debug', 'error']),
    'JWT_SECRET': lambda: b64(R.choice([16, 31, 46])),
    'S3_BUCKET': lambda: 'assets-' + word(6),
    'CACHE_TTL': lambda: str(R.randint(30, 900)),
    'MAX_UPLOAD_MB': lambda: str(R.randint(5, 200)),
    'FEATURE_FLAGS': lambda: 'checkout=' + R.choice(['on', 'off']) + ',search=v' + str(R.randint(1, 3)),
}
keys = list(gen)
lines = ['# app.env — base', '']
for k in keys: lines.append(f"{k}={gen[k]()}")
dups = ['JWT_SECRET', 'REDIS_URL'] + R.sample([k for k in keys if k not in ('JWT_SECRET', 'REDIS_URL')], 4)
for blk in range(3):
    lines += ['', f"# --- added by deploy tool, run {blk + 1}"]
    for k in R.sample(dups, R.randint(3, len(dups))):
        if R.random() < .25: lines.append(f"#{k}={gen[k]()}")
        lines.append(f"{k}={gen[k]()}")
lines += ['', f"# {keys[0]}=old-value-do-not-use"]
text = '\n'.join(lines) + '\n'
order, val = [], {}
for l in text.splitlines():
    if not l or l.startswith('#'): continue
    k, v = l.split('=', 1)
    if k not in val: order.append(k)
    val[k] = v
wr(D + '/app.env', text)
with open(H + '/clean', 'w') as f: f.write(''.join(f"{k}={val[k]}\n" for k in order))
sh(f"md5sum {D}/app.env > {H}/md5")
''')
SOL4 = f'''cd {D4}
grep -v '^#' app.env | grep . | cut -d= -f1 | sort | uniq -c | awk '$1 > 1'      # 여러 번 나온 키
awk '/^[[:space:]]*(#|$)/ {{ next }}
     {{ i = index($0, "="); k = substr($0, 1, i - 1)
       if (!(k in v)) o[++n] = k
       v[k] = $0 }}
     END {{ for (j = 1; j <= n; j++) print v[o[j]] }}' app.env > app.clean.env
cat app.clean.env

# 값에 = 가 들어갈 수 있으므로(base64 의 ==, URL 의 ?a=b) 첫 = 앞만 키로 자른다. -F= 로 $2 를 쓰면 값이 잘린다
# 키의 자리(o)는 처음 나올 때만 정하고, 값(v)은 나올 때마다 덮어써 마지막 것이 남는다'''
b.nt('같은 키가 여러 번 적힌 env 파일을 마지막 값으로 정리하기',
     f'배포 도구가 실행될 때마다 `{D4}/app.env` 끝에 설정을 덧붙여서, 같은 키가 여러 번 적혀 있습니다. 이 파일을 읽는 프로그램은 **같은 키가 여러 번 나오면 마지막 값**을 씁니다. '
     '사람이 읽기 좋게, 지금 프로그램이 보는 것과 똑같은 정리본을 만들려 합니다.\n\n'
     f'- `{D4}/app.clean.env` 에 키마다 한 줄 `KEY=값` 만 적으세요. 값은 그 키의 **마지막** 값이고, 줄의 순서는 그 키가 **처음 나온 순서**입니다.\n'
     '- `#` 으로 시작하는 줄(주석, 꺼 둔 설정)과 빈 줄은 무시하고 정리본에도 넣지 않습니다. 값 안에 `=` 가 들어 있을 수 있고, 그대로 살려야 합니다.\n'
     '- `app.env` 는 고치지 않습니다.\n\n'
     '예: `A=1`, `B=2`, `A=3` 이면 정리본은 `A=3`, `B=2` 두 줄입니다.',
     '키가 **처음 나온 순서**와 키마다 **마지막 값**을 따로 기억해 두었다가, 끝에서 순서대로 내보내면 됩니다. '
     '값 안에도 `=` 가 있을 수 있으니, 한 줄을 어느 `=` 에서 잘라야 키와 값이 바르게 나뉘는지 먼저 생각해 보세요.',
     SOL4, S4,
     [chk('app.env 가 그대로다', f'md5sum -c --quiet {H4}/md5'),
      chk('키마다 한 줄씩, 처음 나온 순서대로 마지막 값이 적혀 있다',
          f'[ -s {D4}/app.clean.env ] && [ "$(sed "s/[[:space:]]*$//; /^$/d" {D4}/app.clean.env)" = "$(cat {H4}/clean)" ]')])

# ---------------------------------------------------------------- 5 머리말 빼고 덤프 비교
D5, H5 = '/srv/lab/d5', '/var/tmp/.lab1403_5'
S5 = py(COMMON + r'''
D, H = '/srv/lab/d5', '/var/tmp/.lab1403_5'
reset(D + '/yesterday', D + '/today', H)
names = R.sample(['db01', 'db02', 'cache01', 'queue01', 'auth01', 'search01', 'billing01', 'files01'], 6)
kinds = ['same', 'same', 'flip_last', 'flip_mid', 'short', R.choice(['same', 'flip_mid', 'long'])]
R.shuffle(kinds)
t0 = 1766361600 + R.randint(0, 80000)
def hdr(host, ts):
    h = f"DUMPv2 host={host} taken={ts} seq={R.randint(1, 99999)}\n".encode()
    return h + b'\0' * (64 - len(h))
changed = []
for n, k in zip(names, kinds):
    body = os.urandom(R.randint(2000, 6000))
    new = bytearray(body)
    if k == 'flip_last': new[-1] ^= R.randint(1, 255)
    elif k == 'flip_mid': new[R.randrange(len(new) - 1)] ^= R.randint(1, 255)
    elif k == 'short': new = new[:-R.randint(1, 40)]
    elif k == 'long': new += os.urandom(R.randint(1, 40))
    wr(f"{D}/yesterday/{n}.dump", hdr(n, t0) + body)
    wr(f"{D}/today/{n}.dump", hdr(n, t0 + 86400 + R.randint(0, 600)) + bytes(new))
    if k != 'same': changed.append(n + '.dump')
with open(H + '/changed', 'w') as f: f.write(''.join(x + '\n' for x in sorted(changed)))
sh(f"cd {D} && md5sum yesterday/* today/* > {H}/md5")
''')
SOL5 = f'''cd {D5}
head -c 64 today/*.dump | cat -v | head -3      # 앞 64바이트는 시각 도장이 든 머리말
for f in today/*.dump; do n=${{f##*/}}; cmp -s -i 64 "yesterday/$n" "$f" || echo "$n"; done > changed.txt
cat changed.txt

# cmp -i N(--ignore-initial)은 두 파일의 앞 N바이트를 건너뛰고 비교한다. -s 는 출력 없이 종료 코드만(같으면 0)
# 길이만 다른 경우에도 cmp 는 EOF 를 알리며 1 로 끝난다. 머리말을 빼지 않으면 모든 쌍이 다르다고 나온다'''
b.nt('시각 도장이 든 머리말은 빼고, 본문이 바뀐 덤프만 가리기',
     f'매일 받는 덤프 파일을 `{D5}/yesterday/` 와 `{D5}/today/` 에 같은 이름으로 두었습니다. 각 파일의 **앞 64바이트**는 호스트 이름과 덤프 시각이 든 머리말이라 '
     '날마다 반드시 다르고, 그 뒤가 본문입니다. 그래서 `cmp` 나 체크섬으로 통째로 비교하면 모든 파일이 바뀐 것으로 나옵니다.\n\n'
     f'- **머리말(앞 64바이트)을 뺀 본문**이 어제와 다른 파일의 이름(`db01.dump` 꼴)을 한 줄에 하나씩 `{D5}/changed.txt` 에 적으세요. 본문 길이가 달라진 것도 바뀐 것입니다. 순서는 상관없습니다.\n'
     '- 덤프 파일은 고치지 않습니다.',
     '`cmp` 의 도움말(`cmp --help`)에서 두 파일의 앞부분을 정해진 바이트만큼 건너뛰고 비교하는 옵션을 찾아보세요. '
     '조용히 종료 코드만 보는 옵션과 함께 쓰면 반복문에서 판정하기 쉽습니다.',
     SOL5, S5,
     [chk('덤프 파일이 그대로다', f'cd {D5} && md5sum -c --quiet {H5}/md5'),
      chk('본문이 바뀐 파일 목록이 맞다',
          f'[ -s {D5}/changed.txt ] && [ "$(sed "s/[[:space:]]*$//; s#.*/##; /^$/d" {D5}/changed.txt | sort -u)" = "$(cat {H5}/changed)" ]')])

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    4: dict(file='/srv/lab/e4/clean.sh', runs=['bash /srv/lab/e4/clean.sh', 'cat /srv/lab/e4/app.clean.env'], end='정리본으로 바꾸기 전에 diff 로 지워지는 줄을 한 번 훑어보는 것이 안전하다', run=True, code=r'''
#!/bin/bash
cd /srv/lab/e4
awk '
/^[ \t]*(#|$)/ { next }              # 주석과 빈 줄
{
  #[ 첫 = 앞까지를 key 에 담는다. 위치는 index($0, "="), 자르기는 substr($0, 1, 길이)
  #> 값 안에도 = 가 있을 수 있어 = 로 나누면 값이 잘린다. 첫 번째 = 만 찾아야 한다
  #| key = $0
  key = substr($0, 1, index($0, "=") - 1)
  #]
  if (!(key in line)) order[++n] = key    # 처음 나온 순서
  #[ line[key] 에 지금 줄 전체($0)를 적는다
  #> 나올 때마다 덮어쓰면 마지막 값이 남는다
  line[key] = $0
  #]
}
END { for (i = 1; i <= n; i++) print line[order[i]] }' app.env > app.clean.env
'''),
})

if __name__ == '__main__':
    preview(b)
