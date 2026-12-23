import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1224: 배포 파이프라인 단원 156(레지스트리 운영) 실습 — 1125(멀티 아키텍처·빌드 캐시) 뒤에 둔다.
# 근거: gap_middleware.md D15(레지스트리·저장소)에 "받은 결과물이 진짜인지" 확인하는 실습이 없다. 체크섬은 리눅스·스토리지 분야에 많지만 서명 검증은 없다.
# 샌드박스 linux: 진짜 openssl 3.0(EC P-256 서명, dgst -sign/-verify)·sha256sum·tar 로 한다. 키와 결과물은 실행마다 새로 만들고, 정답·숨은 키는 /var/tmp/.lab_* 에 둔다(위협 모델 안).
# 비교한 세트: 181·274(해시 성질·sha256sum -c 퀴즈), 338:9·480:9·581·719:3·1026(체크섬 목록 만들기·바뀐 파일 찾기), 661:5(curl 받고 sha256 확인),
#   691:1(같은 바이트의 배포 묶음), 1092:1(OpenStack 이미지 지문), 731:1(git 커밋 SSH 서명), 1050:6(인증서와 키 짝), 1221:3(잠금 파일 해시 캐시 키),
#   1041·1109·1125(레지스트리 태그·digest). 겹치지 않게: 분리 서명(.sig) 검증으로 진짜 결과물 가리기, CI 에서 체크섬 목록에 서명하기,
#   "서명 확인 → 목록에 그 파일이 있는지 → 체크섬" 순서로만 설치하는 스크립트, 지문으로 새 서명 키 골라 신뢰 목록에 더하기,
#   서명은 맞지만 이름을 바꿔치기한 옛 릴리스 찾기만 다룬다.


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


def py(src, args=''):
    return 'python3 -c "$(echo ' + base64.b64encode(src.encode()).decode() + ' | base64 -d)"' + (' ' + args if args else '')


PREP = "rm -rf /srv/incoming /srv/mirror /srv/build /srv/ci /srv/deploy /srv/app /srv/keys /etc/deploy /root/*.txt /var/tmp/.lab*; mkdir -p /srv/deploy /etc/deploy"

# 공통 파이썬 조각: 키 만들기, 결과물(tar.gz) 만들기, 서명하기
LIB = r'''
import random, subprocess, os, tarfile, io, hashlib, time
r = random.SystemRandom()
def run(*a):
    return subprocess.run(a, check=True, capture_output=True).stdout
def key(path, pub=None):
    run('openssl', 'genpkey', '-algorithm', 'EC', '-pkeyopt', 'ec_paramgen_curve:P-256', '-out', path)
    if pub: run('openssl', 'pkey', '-in', path, '-pubout', '-out', pub)
def fp(pub):
    return hashlib.sha256(run('openssl', 'pkey', '-pubin', '-in', pub, '-outform', 'DER')).hexdigest()
def art(path, ver, extra=b''):
    bio = io.BytesIO()
    with tarfile.open(fileobj=bio, mode='w:gz') as t:
        for name, data in (('VERSION', (ver + '\n').encode()), ('app.bin', os.urandom(2048) + extra)):
            ti = tarfile.TarInfo(name); ti.size = len(data); ti.mtime = int(time.time()); t.addfile(ti, io.BytesIO(data))
    open(path, 'wb').write(bio.getvalue())
def sign(keyp, path, out=None):
    run('openssl', 'dgst', '-sha256', '-sign', keyp, '-out', out or path + '.sig', path)
def sums(d, names):
    open(d + '/SHA256SUMS', 'w').write(''.join('%s  %s\n' % (hashlib.sha256(open(d + '/' + n, 'rb').read()).hexdigest(), n) for n in names))
'''

VERIFY_INTRO = ('분리 서명(detached signature)은 결과물과 따로 있는 `.sig` 파일입니다. 공개키로 확인하는 명령은 '
                '`openssl dgst -sha256 -verify 공개키.pub -signature 파일.sig 파일` 이고, 맞으면 `Verified OK`(종료 코드 0), 아니면 `Verification failure`(종료 코드 1)를 냅니다.')

# ---------------------------------------------------------------- 1. 진짜 결과물 가리기
GEN1 = LIB + r'''
D = '/srv/incoming'; os.makedirs(D, exist_ok=True)
key('/var/tmp/.lab_rel.pem', '/etc/deploy/release.pub'); key('/var/tmp/.lab_x.pem')
n = r.randint(6, 7)
vers = ['1.%d.%d' % (r.randint(3, 9), i) for i in range(n)]
kinds = ['ok', 'ok', 'tampered', 'otherkey', 'swapped'] + [r.choice(['ok', 'tampered', 'otherkey']) for _ in range(n - 5)]
r.shuffle(kinds)
okv = [v for v, k in zip(vers, kinds) if k == 'ok']
good = []
for v, k in zip(vers, kinds):
    p = '%s/app-%s.tar.gz' % (D, v)
    art(p, v)
    if k == 'ok':
        sign('/var/tmp/.lab_rel.pem', p); good.append(os.path.basename(p))
    elif k == 'tampered':
        sign('/var/tmp/.lab_rel.pem', p); art(p, v)
    elif k == 'otherkey':
        sign('/var/tmp/.lab_x.pem', p)
for v, k in zip(vers, kinds):
    if k == 'swapped':
        src = '%s/app-%s.tar.gz' % (D, r.choice(okv))
        open('%s/app-%s.tar.gz.sig' % (D, v), 'wb').write(open(src + '.sig', 'rb').read())
open('/var/tmp/.lab_answer', 'w').write(''.join(x + '\n' for x in sorted(good)))
'''
S1 = PREP + "; " + py(GEN1)

# ---------------------------------------------------------------- 2. CI 에서 체크섬 목록에 서명하기
GEN2 = LIB + r'''
os.makedirs('/srv/build/dist', exist_ok=True); os.makedirs('/srv/ci', exist_ok=True)
key('/srv/ci/signing.pem', '/var/tmp/.lab_pub.pem')
os.chmod('/srv/ci/signing.pem', 0o600)
v = '3.%d.%d' % (r.randint(0, 9), r.randint(0, 9))
names = ['app-%s-linux-amd64.tar.gz' % v, 'app-%s-linux-arm64.tar.gz' % v]
names += r.sample(['app-%s-darwin-arm64.tar.gz' % v, 'app-%s.sbom.json' % v, 'app-%s-windows-amd64.zip' % v, 'app_%s_amd64.deb' % v], r.randint(1, 3))
for n in names:
    open('/srv/build/dist/' + n, 'wb').write(os.urandom(r.randint(1000, 4000)))
'''
S2 = PREP + "; " + py(GEN2)
DIST = "/srv/build/dist"
C2A = (f"cd {DIST} && [ -s SHA256SUMS ] && ! grep -q / SHA256SUMS && "
       "[ \"$(awk '{print $2}' SHA256SUMS | sed 's/^\\*//' | sort | tr '\\n' ' ')\" = \"$(ls | grep -vx -e SHA256SUMS -e SHA256SUMS.sig | sort | tr '\\n' ' ')\" ] && "
       "sha256sum -c --quiet SHA256SUMS >/dev/null 2>&1")
C2B = f"[ -s {DIST}/SHA256SUMS.sig ] && openssl dgst -sha256 -verify /var/tmp/.lab_pub.pem -signature {DIST}/SHA256SUMS.sig {DIST}/SHA256SUMS >/dev/null 2>&1"

# ---------------------------------------------------------------- 3. 확인한 것만 설치하는 스크립트
S3 = PREP + "; " + py(LIB + r'''
key('/var/tmp/.lab_rel.pem', '/etc/deploy/release.pub'); key('/var/tmp/.lab_x.pem')
D = '/srv/incoming'; os.makedirs(D, exist_ok=True)
names = []
for v in ('2.3.0', '2.3.1'):
    art('%s/app-%s.tar.gz' % (D, v), v); names.append('app-%s.tar.gz' % v)
sums(D, names); sign('/var/tmp/.lab_rel.pem', D + '/SHA256SUMS')
''') + "; mkdir -p /srv/app/releases"

MK3 = LIB + r'''
import sys, shutil
mode, v = sys.argv[1], sys.argv[2]
D = '/srv/incoming'; shutil.rmtree(D, ignore_errors=True); os.makedirs(D)
shutil.rmtree('/srv/app/releases', ignore_errors=True); os.makedirs('/srv/app/releases')
me = 'app-%s.tar.gz' % v
others = ['app-1.%d.0.tar.gz' % i for i in (7, 8)]
for n in others: art(D + '/' + n, n[4:-7])
art(D + '/' + me, v)
listed = others if mode == 'unlisted' else others + [me]
if mode == 'lookalike':
    # 이 파일은 목록에 없고, 이름이 비슷한 다른 파일(점 자리가 다른 이름, 뒤쪽만 같은 이름)만 목록에 있다. 그 파일들은 내용이 같다
    look = [me[:-7] + '-tar.gz', 'my' + me]
    for n in look: shutil.copyfile(D + '/' + me, D + '/' + n)
    listed = others + look
sums(D, sorted(listed))
sign('/var/tmp/.lab_x.pem' if mode == 'otherkey' else '/var/tmp/.lab_rel.pem', D + '/SHA256SUMS')
if mode in ('tampered', 'resummed'):
    art(D + '/' + me, v, b'evil')
if mode == 'resummed':
    sums(D, sorted(listed))
'''


def c3(mode):
    return ("v=9.$(od -An -tu2 -N2 /dev/urandom | tr -d ' ').0; " + py(MK3, mode + " $v") + " || exit 1; "
            "(cd / && sh /srv/deploy/install.sh /srv/incoming/app-$v.tar.gz >/dev/null 2>&1); rc=$?; ")


OK3 = "[ $rc = 0 ] && [ \"$(cat /srv/app/releases/app-$v/VERSION 2>/dev/null)\" = \"$v\" ]"
NO3 = "[ $rc != 0 ] && [ ! -e /srv/app/releases/app-$v ]"

# ---------------------------------------------------------------- 4. 새 서명 키를 지문으로 골라 더하기
GEN4 = LIB + r'''
os.makedirs('/etc/deploy/trusted.d', exist_ok=True); os.makedirs('/srv/keys', exist_ok=True); os.makedirs('/srv/incoming', exist_ok=True)
key('/var/tmp/.lab_old.pem', '/etc/deploy/trusted.d/release-2026.pub')
labels = ['a', 'b', 'c']; r.shuffle(labels)
key('/var/tmp/.lab_new.pem', '/srv/keys/release-2027-%s.pub' % labels[0])
for l in labels[1:]:
    key('/var/tmp/.lab_tmp.pem', '/srv/keys/release-2027-%s.pub' % l)
os.remove('/var/tmp/.lab_tmp.pem')
newfp = fp('/srv/keys/release-2027-%s.pub' % labels[0])
open('/srv/keys/ANNOUNCE.txt', 'w').write(
    '[릴리스팀 공지] 2027년부터 릴리스 서명 키를 바꿉니다.\n'
    '- 2026 키(release-2026)는 바뀌는 동안 함께 씁니다. 아직 지우지 마세요.\n'
    '- 새 키 공개키 파일은 공유 폴더에 올렸습니다. 공유 폴더에는 시험용 키도 섞여 있으니 반드시 아래 지문과 맞는 것만 쓰세요.\n'
    '- 새 키 지문(공개키 DER 의 SHA-256): %s\n' % newfp)
art('/srv/incoming/app-5.0.0.tar.gz', '5.0.0'); sign('/var/tmp/.lab_new.pem', '/srv/incoming/app-5.0.0.tar.gz')
art('/srv/incoming/app-4.9.3.tar.gz', '4.9.3'); sign('/var/tmp/.lab_old.pem', '/srv/incoming/app-4.9.3.tar.gz')
open('/var/tmp/.lab_fp', 'w').write('%s\n%s\n' % (fp('/etc/deploy/trusted.d/release-2026.pub'), newfp))
open('/var/tmp/.lab_oldsum', 'w').write(hashlib.sha256(open('/etc/deploy/trusted.d/release-2026.pub', 'rb').read()).hexdigest() + '\n')
'''
VERIFY4 = '''#!/bin/sh
# 사용: verify.sh 파일 — 파일.sig 를 /etc/deploy/trusted.d 의 공개키 가운데 하나로 확인한다
for k in /etc/deploy/trusted.d/*.pub; do
  [ -f "$k" ] || continue
  if openssl dgst -sha256 -verify "$k" -signature "$1.sig" "$1" >/dev/null 2>&1; then echo "OK $(basename "$k")"; exit 0; fi
done
echo "FAIL $1"; exit 1
'''
S4 = PREP + "; " + py(GEN4) + "; " + put('/srv/deploy/verify.sh', VERIFY4) + "; cp /srv/deploy/verify.sh /var/tmp/.lab_verify.sh"
FPS4 = ("for k in /etc/deploy/trusted.d/*; do openssl pkey -pubin -in \"$k\" -outform DER 2>/dev/null | sha256sum | cut -d' ' -f1; done | sort")
C4A = f"[ -s /var/tmp/.lab_fp ] && [ \"$({FPS4} | tr '\\n' ' ')\" = \"$(sort /var/tmp/.lab_fp | tr '\\n' ' ')\" ]"
C4B = ("[ \"$(sha256sum < /etc/deploy/trusted.d/release-2026.pub 2>/dev/null | cut -d' ' -f1)\" = \"$(cat /var/tmp/.lab_oldsum)\" ] && "
       "sh /var/tmp/.lab_verify.sh /srv/incoming/app-4.9.3.tar.gz >/dev/null && sh /var/tmp/.lab_verify.sh /srv/incoming/app-5.0.0.tar.gz >/dev/null")

# ---------------------------------------------------------------- 5. 이름을 바꿔치기한 옛 릴리스
GEN5 = LIB + r'''
D = '/srv/mirror'; os.makedirs(D, exist_ok=True)
key('/var/tmp/.lab_rel.pem', '/etc/deploy/release.pub')
minor = list(range(r.randint(1, 3), 12)); vers = ['2.%d.0' % m for m in minor]
show = vers[-6:]                 # 미러에 보이는 이름
k = r.randint(1, 2)
fake = r.sample(show[1:], k)     # 이름은 새 버전인데 속은 옛 릴리스
bad = []
for v in show:
    p = '%s/app-%s.tar.gz' % (D, v)
    if v in fake:
        older = r.choice(vers[:vers.index(v) - 1])   # 두 단계 이상 옛 릴리스
        art(p, older); bad.append(os.path.basename(p))
    else:
        art(p, v)
    sign('/var/tmp/.lab_rel.pem', p)
open('/var/tmp/.lab_answer', 'w').write(''.join(x + '\n' for x in sorted(bad)))
'''
S5 = PREP + "; " + py(GEN5)


def same_list(path):
    return (f"[ -s /var/tmp/.lab_answer ] && [ -s {path} ] && "
            f"[ \"$(sed 's/[[:space:]]*$//; s|.*/||' {path} | grep -v '^$' | sort -u | tr '\\n' ' ')\" = \"$(sort /var/tmp/.lab_answer | tr '\\n' ' ')\" ]")


b = SetBuilder(1224, '받은 결과물이 진짜인지: 서명으로 진짜 고르기, 체크섬 목록에 서명하기, 확인한 것만 설치하기, 새 서명 키 들이기, 이름만 바꾼 옛 릴리스',
               '진짜 openssl 서명과 sha256sum 으로 배포 결과물의 출처를 확인합니다. 서명이 맞는 결과물만 골라내고, CI 에서 체크섬 목록을 만들어 서명하고, '
               '서명·목록·체크섬을 차례로 확인한 것만 설치하는 스크립트를 쓰고, 지문을 맞춰 새 서명 키를 들이고, 서명은 맞지만 이름만 바꾼 옛 릴리스를 찾아냅니다.',
               'linux', '배포 파이프라인', 156, 136, '🔏',
               [{"title": "OpenSSL 3.0: openssl-dgst (서명과 확인)", "url": "https://www.openssl.org/docs/man3.0/man1/openssl-dgst.html"},
                {"title": "GNU coreutils: sha256sum", "url": "https://www.gnu.org/software/coreutils/manual/html_node/sha2-utilities.html"},
                {"title": "SLSA: 공급망 위협 모델", "url": "https://slsa.dev/spec/v1.0/threats"},
                {"title": "The Update Framework(TUF): 되돌리기·바꿔치기 공격", "url": "https://theupdateframework.io/security/"}], 1224)
b.use_case = '내려받거나 레지스트리에서 받은 결과물이 우리 빌드가 만든 그대로인지 서명과 체크섬으로 확인하고, 확인한 것만 배포할 수 있어요.'

# 1
b.nt('서명으로 진짜 결과물만 골라내기',
     '`/srv/incoming` 에 외부 미러에서 받은 결과물 `app-*.tar.gz` 와 각각의 서명 `app-*.tar.gz.sig` 가 있습니다. 릴리스팀의 공개키는 `/etc/deploy/release.pub` 입니다. '
     '이 가운데 일부는 받은 뒤 내용이 바뀌었거나, 다른 키로 서명됐거나, 다른 파일의 서명이 붙어 있습니다.\n\n'
     '**릴리스팀 키로 서명이 맞는** 결과물의 파일 이름(`app-1.2.3.tar.gz` 꼴)만 한 줄에 하나씩 `/root/verified.txt` 에 적으세요.\n\n' + VERIFY_INTRO,
     '결과물마다 그 짝 서명으로 하나씩 확인해야 합니다. 확인 결과는 출력 글자 말고 무엇으로도 알 수 있을까요?',
     "cd /srv/incoming; ls\n"
     "for f in *.tar.gz; do\n  if openssl dgst -sha256 -verify /etc/deploy/release.pub -signature \"$f.sig\" \"$f\" >/dev/null; then echo \"$f\"; fi\ndone > /root/verified.txt\ncat /root/verified.txt\n\n"
     "# 체크섬은 '바뀌지 않았다' 만 알려 준다. 서명은 '누가 만들었는가' 까지 알려 준다(개인키를 가진 사람만 만들 수 있다)\n"
     "# 다른 파일의 서명을 붙이면 서명 자체는 진짜여도 이 파일과는 맞지 않는다. 서명은 언제나 '이 파일 + 이 키' 의 짝으로 확인한다",
     S1,
     [chk('적은 목록이 맞다', same_list('/root/verified.txt'))])

# 2
b.nt('CI 에서 체크섬 목록을 만들고 서명하기',
     f'빌드가 끝나 `{DIST}` 에 내보낼 파일들이 모였습니다. 받는 쪽이 파일 하나하나에 서명을 확인하지 않아도 되게, 체크섬 목록 하나에 서명하려 합니다. 서명 키(개인키)는 `/srv/ci/signing.pem` 입니다.\n\n'
     f'- `{DIST}/SHA256SUMS`: `{DIST}` 의 **모든 파일**의 SHA-256 체크섬 목록(`sha256sum` 형식). 파일 이름은 폴더 없이 이름만 적는다(받는 쪽이 같은 폴더에서 `sha256sum -c SHA256SUMS` 로 확인합니다)\n'
     f'- `{DIST}/SHA256SUMS.sig`: `SHA256SUMS` 의 분리 서명(SHA-256, 바이너리)\n\n'
     '두 파일 자신은 목록에 넣지 않습니다. 서명은 `openssl dgst -sha256 -sign 개인키 -out 서명파일 대상파일` 로 만듭니다.',
     '폴더 안에서 `sha256sum` 을 돌려야 이름만 적힙니다. 목록을 만든 뒤에 서명해야 합니다(서명한 뒤 목록을 고치면 서명이 맞지 않습니다).',
     f"cd {DIST}\nrm -f SHA256SUMS SHA256SUMS.sig\nsha256sum * > /tmp/SHA256SUMS && mv /tmp/SHA256SUMS SHA256SUMS\ncat SHA256SUMS\n"
     "openssl dgst -sha256 -sign /srv/ci/signing.pem -out SHA256SUMS.sig SHA256SUMS\n"
     "openssl pkey -in /srv/ci/signing.pem -pubout | openssl dgst -sha256 -verify /dev/stdin -signature SHA256SUMS.sig SHA256SUMS\n\n"
     "# Ubuntu·HashiCorp 같은 많은 배포처가 이 방식(SHA256SUMS + 서명)을 쓴다. 파일이 많아도 서명 확인은 한 번이다\n"
     "# 'sha256sum * > SHA256SUMS' 를 두 번째 돌리면 이미 있는 SHA256SUMS 가 * 에 들어가 자기 자신을 목록에 넣는다. 다른 곳에 만들어 옮기거나 미리 지운다\n"
     "# 개인키는 CI 의 비밀(시크릿)로만 두고, 실제로는 키를 밖으로 꺼내지 않는 HSM·KMS 나 cosign 의 키 없는 서명을 쓰기도 한다",
     S2,
     [chk('체크섬 목록이 모든 파일을 이름만으로 담고 맞는다', C2A),
      chk('목록의 서명이 서명 키와 맞는다', C2B)])

# 3
b.nt('서명·목록·체크섬을 확인한 것만 설치하는 스크립트',
     '`/srv/incoming` 에는 결과물 `app-버전.tar.gz` 들과, 릴리스팀이 만든 체크섬 목록 `SHA256SUMS` 와 그 서명 `SHA256SUMS.sig` 가 함께 옵니다. 릴리스팀 공개키는 `/etc/deploy/release.pub` 입니다.\n\n'
     '`/srv/deploy/install.sh` 를 만드세요. `sh /srv/deploy/install.sh /srv/incoming/app-버전.tar.gz` 로 실행하면:\n\n'
     '1. 같은 폴더의 `SHA256SUMS.sig` 로 `SHA256SUMS` 가 릴리스팀 키로 서명됐는지 확인한다\n'
     '2. 그 목록에 **이 파일 이름의 줄이 있고**, 그 체크섬이 파일과 맞는지 확인한다\n'
     '3. 모두 맞을 때만 `/srv/app/releases/app-버전/` 폴더를 만들어 그 안에 풀고 종료 코드 0 으로 끝낸다\n\n'
     '하나라도 맞지 않으면 아무것도 설치하지 않고(폴더도 만들지 않고) 0 이 아닌 종료 코드로 끝냅니다. '
     '채점은 진짜 릴리스, 내용이 바뀐 파일, 목록까지 다시 만든 파일, 목록에 없는 파일, 이름이 비슷한 다른 파일만 목록에 있는 경우, 다른 키로 서명한 목록을 차례로 만들어 돌립니다.\n\n' + VERIFY_INTRO,
     '목록 전체를 확인하는 것과 "이 파일" 을 확인하는 것은 다릅니다. 목록에서 이 파일의 줄을 고를 때 이름이 비슷한 다른 줄이 걸리지 않는지도 생각해 보세요.',
     "cat > /srv/deploy/install.sh <<'EOF'\n#!/bin/sh\nf=$1; d=$(dirname \"$f\"); n=$(basename \"$f\"); dest=/srv/app/releases/${n%.tar.gz}\n"
     "openssl dgst -sha256 -verify /etc/deploy/release.pub -signature \"$d/SHA256SUMS.sig\" \"$d/SHA256SUMS\" >/dev/null || { echo 'bad signature' >&2; exit 1; }\n"
     "line=$(awk -v n=\"$n\" '$2 == n || $2 == \"*\" n' \"$d/SHA256SUMS\"); [ -n \"$line\" ] || { echo \"$n not listed\" >&2; exit 1; }\n"
     "(cd \"$d\" && echo \"$line\" | sha256sum -c --quiet -) || { echo 'checksum mismatch' >&2; exit 1; }\n"
     "mkdir -p \"$dest\" && tar -xzf \"$f\" -C \"$dest\"\nEOF\n"
     "sh /srv/deploy/install.sh /srv/incoming/app-2.3.1.tar.gz; echo $?; cat /srv/app/releases/app-2.3.1/VERSION\n\n"
     "# 순서가 중요하다: 먼저 목록의 서명을 믿을 수 있어야 그 목록의 체크섬을 믿을 수 있다\n"
     "# 목록에 없는 파일을 '확인할 게 없으니 통과' 로 처리하면, 아무 파일이나 같은 폴더에 넣어 설치시킬 수 있다\n"
     "# 줄은 이름 칸을 통째로 비교해 고른다. grep 의 . 은 아무 글자나 맞아 app-9.1.0-tar.gz 에도 걸리고, 앞을 묶지 않으면 myapp-9.1.0.tar.gz 에도 걸린다\n"
     "# sha256sum -c --ignore-missing SHA256SUMS 는 목록의 다른 파일만 확인하고 성공할 수 있다. 확인할 줄은 이 파일 하나로 좁힌다",
     S3,
     [chk('진짜 릴리스는 설치한다', c3('ok') + OK3),
      chk('내용이 바뀐 파일은 설치하지 않는다', c3('tampered') + NO3),
      chk('체크섬 목록을 다시 만들어도 서명이 안 맞으면 설치하지 않는다', c3('resummed') + NO3),
      chk('목록에 없는 파일은 설치하지 않는다', c3('unlisted') + NO3),
      chk('이름이 비슷한 다른 파일의 줄로는 설치하지 않는다', c3('lookalike') + NO3),
      chk('다른 키로 서명한 목록은 믿지 않는다', c3('otherkey') + NO3)])

# 4
b.nt('지문을 맞춰 새 서명 키를 신뢰 목록에 더하기',
     '배포 서버는 `/etc/deploy/trusted.d/` 의 공개키 가운데 하나로 서명이 맞으면 결과물을 믿습니다(`sh /srv/deploy/verify.sh 파일` 로 확인해 볼 수 있습니다). '
     '릴리스팀이 서명 키를 바꾼다는 공지 `/srv/keys/ANNOUNCE.txt` 를 보냈고, 새 공개키 후보가 공유 폴더 `/srv/keys/` 에 있습니다.\n\n'
     '공지에 적힌 지문과 맞는 **새 키 하나만** `/etc/deploy/trusted.d/` 에 더하세요. 2026 키는 그대로 두고, 지문이 맞지 않는 키는 넣지 않습니다. '
     '끝나면 새 키로 서명한 `/srv/incoming/app-5.0.0.tar.gz` 와 옛 키로 서명한 `app-4.9.3.tar.gz` 가 모두 확인돼야 합니다.\n\n'
     '공개키의 지문은 공개키를 DER(바이너리)로 바꿔 해시한 값입니다: `openssl pkey -pubin -in 공개키.pub -outform DER | sha256sum`.',
     '후보마다 지문을 뽑아 공지의 값과 **끝까지** 비교하세요. 앞 몇 글자만 같은 가짜는 쉽게 만들 수 있습니다.',
     "cat /srv/keys/ANNOUNCE.txt\nfor k in /srv/keys/*.pub; do echo \"$(openssl pkey -pubin -in $k -outform DER | sha256sum | cut -d' ' -f1) $k\"; done\n"
     "want=$(sed -n 's/.*SHA-256): //p' /srv/keys/ANNOUNCE.txt)\n"
     "for k in /srv/keys/*.pub; do [ \"$(openssl pkey -pubin -in $k -outform DER | sha256sum | cut -d' ' -f1)\" = \"$want\" ] && cp $k /etc/deploy/trusted.d/; done\n"
     "ls /etc/deploy/trusted.d\nsh /srv/deploy/verify.sh /srv/incoming/app-5.0.0.tar.gz; sh /srv/deploy/verify.sh /srv/incoming/app-4.9.3.tar.gz\n\n"
     "# 키 파일을 '어디서 받았는가' 가 아니라 '지문이 따로 받은 값과 같은가' 로 믿는다. 지문은 키와 다른 경로(공지, 전화, 서명된 문서)로 받는다\n"
     "# 바꾸는 동안은 옛 키와 새 키를 함께 믿고, 옛 키로 서명한 릴리스가 더 쓰이지 않을 때 옛 키를 뺀다",
     S4,
     [chk('신뢰 목록에 2026 키와 지문이 맞는 새 키만 있다', C4A),
      chk('2026 키는 그대로이고 옛 릴리스와 새 릴리스가 모두 확인된다', C4B)])

# 5
b.nt('서명은 맞지만 이름만 바꾼 옛 릴리스 찾기',
     '`/srv/mirror` 의 결과물은 모두 릴리스팀 키(`/etc/deploy/release.pub`)로 서명이 맞습니다. 그런데 미러를 손에 넣은 누군가가 **취약점이 있는 옛 릴리스를 새 버전 이름으로 바꿔** 올려 두었다는 신고가 들어왔습니다. '
     '서명은 파일 내용에만 걸려 있어서, 진짜 옛 파일과 그 서명을 이름만 바꿔 올리면 서명 확인을 통과합니다.\n\n'
     '결과물마다 안에 든 `VERSION` 파일이 버전을 적고 있습니다. **파일 이름의 버전과 안의 `VERSION` 이 다른** 결과물의 파일 이름을 한 줄에 하나씩 `/root/renamed.txt` 에 적으세요.\n\n'
     '풀지 않고 묶음 안의 파일 하나를 화면으로 꺼내려면 `tar -xzOf app-2.5.0.tar.gz VERSION` 처럼 씁니다(`-O` 는 풀어서 파일로 쓰지 않고 표준 출력으로 보냅니다). '
     '변수에서 앞뒤 글자를 떼는 것은 `f=app-2.5.0.tar.gz; v=${f#app-}; echo ${v%.tar.gz}` 처럼 합니다(`#` 는 앞에서, `%` 는 뒤에서 뗍니다).',
     '이름에서 읽은 버전과 묶음 안에서 읽은 버전을 결과물마다 견주면 됩니다.',
     "cd /srv/mirror\nfor f in *.tar.gz; do v=${f#app-}; v=${v%.tar.gz}; echo \"$f name=$v inside=$(tar -xzOf $f VERSION)\"; done\n"
     "for f in *.tar.gz; do v=${f#app-}; v=${v%.tar.gz}; [ \"$(tar -xzOf $f VERSION)\" = \"$v\" ] || echo $f; done > /root/renamed.txt\ncat /root/renamed.txt\n\n"
     "# 서명은 '이 내용을 릴리스팀이 만들었다' 만 말한다. '이것이 최신이다', '이 이름이 맞다' 는 말하지 않는다\n"
     "# 그래서 이름·버전·만료 시각까지 담은 목록(메타데이터)에 서명하고, 받는 쪽은 지금 버전보다 낮은 것을 거부한다(TUF 의 되돌리기 공격 방어)",
     S5,
     [chk('적은 목록이 맞다', same_list('/root/renamed.txt'))])

b.choice('같은 서버의 체크섬만으로는 막지 못하는 것',
         '결과물 `app.tar.gz` 와 체크섬 목록 `SHA256SUMS` 를 **같은 다운로드 서버**에서 받아 `sha256sum -c` 로 확인합니다. 서명은 확인하지 않습니다. 이 방식으로 **막지 못하는** 경우는?',
         '체크섬 목록을 바꿀 수 있는 사람이 누구인지 생각해 보세요.',
         ['서버를 장악한 사람이 파일과 목록을 함께 바꾼 경우',
          '내려받는 도중에 네트워크 오류로 파일 일부가 깨진 경우',
          '내려받기가 중간에 끊겨 파일 끝부분이 잘린 경우',
          '저장하는 디스크의 오류로 몇 바이트가 바뀐 경우'], 0,
         '체크섬은 "받은 파일이 목록의 값과 같은가" 만 봅니다. 깨짐·잘림·디스크 오류는 목록과 값이 달라져 잡힙니다. 하지만 목록과 파일을 같은 곳에서 받으면, 그곳을 바꿀 수 있는 사람은 둘 다 함께 바꿀 수 있습니다. '
         '그래서 목록에 개인키로 서명하고, 받는 쪽은 다른 경로로 미리 받아 둔 공개키로 서명을 확인합니다.')

b.order('받은 릴리스를 믿고 설치하기까지의 순서',
        '새 릴리스를 설치하려 합니다. 릴리스팀은 결과물과 `SHA256SUMS`, `SHA256SUMS.sig` 를 함께 올립니다. 공개키는 이번에 처음 받았습니다. 각 단계가 앞 단계의 결과를 믿고 하는 일이 되게, 일어나는 순서대로 놓으세요.',
        '무엇을 믿어야 다음 것을 믿을 수 있는지 거꾸로 따라가 보세요.',
        ['결과물의 체크섬이 목록의 값과 맞는지 확인한다',
         '공개키의 지문을 다른 경로로 받은 값과 비교한다',
         '확인한 결과물만 풀어 설치한다',
         'SHA256SUMS 의 서명을 그 공개키로 확인한다'],
        [1, 3, 0, 2],
        '공개키를 믿을 근거는 다른 경로로 받은 지문뿐이라 가장 먼저 봅니다. 믿을 수 있는 키로 목록의 서명을 확인해야 목록을 믿을 수 있고, 믿을 수 있는 목록이 있어야 결과물의 체크섬 비교가 의미가 있습니다. '
        '설치는 모든 확인이 끝난 뒤에만 합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    4: EX + '''# 공지의 지문과, 후보 키마다의 지문을 견준다
cat /srv/keys/ANNOUNCE.txt
for f in /srv/keys/*.pub; do echo $f; openssl pkey -pubin -in $f -outform DER | sha256sum; done

# 지문이 같은 키 하나만 넣는다
cp /srv/keys/release-2027-c.pub /etc/deploy/trusted.d/
sh /srv/deploy/verify.sh /srv/incoming/app-5.0.0.tar.gz
sh /srv/deploy/verify.sh /srv/incoming/app-4.9.3.tar.gz

# 키 파일을 '어디서 받았는가' 가 아니라 '지문이 따로 받은 값과 같은가' 로 믿는다. 지문은 키와 다른 경로(공지, 전화, 서명된 문서)로 받는다
# 바꾸는 동안은 옛 키와 새 키를 함께 믿고, 옛 키로 서명한 릴리스가 더 쓰이지 않을 때 옛 키를 뺀다''',
    5: EX + '''cd /srv/mirror
# 파일 이름의 버전과 안에 든 버전을 나란히 본다
for f in *.tar.gz; do echo "$f $(tar -xzOf $f VERSION)"; done

# 둘이 다른 파일만 적는다
cat > /root/renamed.txt <<'EOF'
app-2.7.0.tar.gz
EOF

# 서명은 '이 내용을 릴리스팀이 만들었다' 만 말한다. '이것이 최신이다', '이 이름이 맞다' 는 말하지 않는다
# 그래서 이름·버전·만료 시각까지 담은 목록(메타데이터)에 서명하고, 받는 쪽은 지금 버전보다 낮은 것을 거부한다(TUF 의 되돌리기 공격 방어)'''
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    3: dict(file='/srv/deploy/install.sh', runs=['ls /srv/incoming; cat /srv/incoming/SHA256SUMS', 'for f in /srv/incoming/*.tar.gz; do sh /srv/deploy/install.sh $f; echo "$f rc=$?"; done; ls /srv/app/releases'], end='순서가 중요하다: 서명, 목록, 체크섬을 모두 통과한 다음에야 폴더를 만들고 푼다', desc=[('`/srv/deploy/install.sh` 를 만드세요.', '`/srv/deploy/install.sh` 를 마저 채우세요.')], code=r'''
#!/bin/sh
# 사용: install.sh /srv/incoming/app-버전.tar.gz
f=$1
d=$(dirname "$f")                              # 폴더: /srv/incoming
n=$(basename "$f")                             # 파일 이름: app-버전.tar.gz
dest=/srv/app/releases/${n%.tar.gz}            # 풀 곳: /srv/app/releases/app-버전

# 1. 목록을 릴리스팀이 서명했는가
#[ /etc/deploy/release.pub 로 "$d/SHA256SUMS" 의 서명을 확인하고, 틀리면 exit 1 로 끝낸다 (문제에 있는 openssl 명령)
#> 목록의 서명을 먼저 믿을 수 있어야 그 안의 체크섬도 믿을 수 있다
openssl dgst -sha256 -verify /etc/deploy/release.pub -signature "$d/SHA256SUMS.sig" "$d/SHA256SUMS" || exit 1
#]

# 2. 목록에 이 파일의 줄이 있는가. 이름 칸을 통째로 견줘, 이름이 비슷한 다른 파일은 고르지 않는다
line=$(awk -v n="$n" '$2 == n || $2 == "*" n' "$d/SHA256SUMS")
#[ line 이 비었으면 exit 1 로 끝낸다
#> 확인할 것이 없으니 통과라고 보면, 아무 파일이나 폴더에 넣어 설치시킬 수 있다
if [ -z "$line" ]; then
  echo "목록에 없음: $n" >&2
  exit 1
fi
#]

# 3. 체크섬이 맞는가
cd "$d" || exit 1
#[ line 을 sha256sum -c - 에 넘겨 확인하고(- 는 파일 대신 파이프로 받는다는 뜻), 틀리면 exit 1 로 끝낸다
#> 목록 전체가 아니라 이 파일의 한 줄만 넘긴다. 목록의 다른 파일은 여기 없을 수도 있다
echo "$line" | sha256sum -c - || exit 1
#]

mkdir -p "$dest" && tar -xzf "$n" -C "$dest"
'''),
})

if __name__ == '__main__':
    preview(b)
