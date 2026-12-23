import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from comm_lab import L, LOGD, put, setup, wait_ports
# 세트 1662: 서비스 간 통신 단원 180(HTTP/1.1 과 HTTP/2) 세 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, Jiho 승인(단원당 2세트 → 4세트 보강).
# 1650 은 ALPN·다중화·동시 스트림 한도·h2c, 1656 은 keep-alive·유휴 시간 제한·압축·머리글 크기였다. 여기서는 캐시 검증(ETag·304), Range 로 이어 받기(206),
#   프록시 캐시(Cache-Control public/private), chunked 전송을 다룬다.
# 샌드박스 linux-comm: comm-lab-start 의 서버에는 ETag·Range 가 없어, setup 이 작은 aiohttp 원본 서버(127.0.0.1:8090, /srv/origin/origin.py)를 PID 파일로 띄운다.
#   기록 /var/log/commlab/origin.log: "시각 메서드 경로 상태 보낸바이트 inm=If-None-Match range=Range port=클라이언트포트".
# 실제로 확인한 것(curl 7.81, aiohttp 3.8.1, HAProxy 2.4.30): curl --etag-compare 는 If-None-Match 를 보내고 304 면 -o 파일을 만들지 않는다.
#   curl -C - 는 있는 파일 크기부터 Range: bytes=K- 를 보내 206 을 이어 붙인다. aiohttp StreamResponse 의 write() 하나가 chunk 하나로 나간다(curl --raw 로 보면 16진 크기 줄).
#   HAProxy cache(cache-use/cache-store)는 Cache-Control: public, max-age 응답을 저장해 원본에 다시 가지 않고, private 응답은 저장하지 않는다.
#   캐시에서 나간 응답에는 srv_id 가 없어 `http-response set-header X-Cache HIT if !{ srv_id -m found }` 로 표시할 수 있다.

DOCS = [{"title": "MDN: HTTP 캐싱", "url": "https://developer.mozilla.org/ko/docs/Web/HTTP/Guides/Caching"},
        {"title": "MDN: HTTP 범위 요청", "url": "https://developer.mozilla.org/ko/docs/Web/HTTP/Guides/Range_requests"},
        {"title": "RFC 9111 HTTP Caching", "url": "https://www.rfc-editor.org/rfc/rfc9111"},
        {"title": "HAProxy 2.4 설정 문서: Cache", "url": "https://docs.haproxy.org/2.4/configuration.html#6"}]

ORIGIN = r'''#!/usr/bin/env python3
# 세트 1662 실습 원본 서버 (127.0.0.1:8090, HTTP/1.1). 파일 /srv/origin/files, 기록 /var/log/commlab/origin.log
import asyncio, hashlib, json, os, random, time
from aiohttp import web

FILES = '/srv/origin/files'
LOG = '/var/log/commlab/origin.log'
CONF = json.load(open('/srv/origin/conf.json')) if os.path.exists('/srv/origin/conf.json') else {}


def log(req, status, sent):
    peer = req.transport.get_extra_info('peername') if req.transport else None
    with open(LOG, 'a') as f:
        f.write('%.3f %s %s %d %d inm=%s range=%s port=%s\n' % (time.time(), req.method, req.path, status, sent,
                req.headers.get('If-None-Match', '-').replace(' ', ''), req.headers.get('Range', '-').replace(' ', ''), peer[1] if peer else '-'))


async def files(req):
    p = os.path.join(FILES, os.path.basename(req.match_info['name']))
    if not os.path.isfile(p):
        log(req, 404, 0)
        raise web.HTTPNotFound()
    data = open(p, 'rb').read()
    tag = '"%s"' % hashlib.sha1(data).hexdigest()[:16]
    h = {'ETag': tag, 'Cache-Control': 'no-cache', 'Accept-Ranges': 'bytes'}
    inm = req.headers.get('If-None-Match')
    if inm and tag in [t.strip() for t in inm.split(',')]:
        log(req, 304, 0)
        return web.Response(status=304, headers=h)
    rng = req.headers.get('Range')
    if rng and rng.startswith('bytes=') and ',' not in rng:
        a, _, b = rng[6:].partition('-')
        try:
            start = int(a); end = int(b) if b else len(data) - 1
        except ValueError:
            start = end = -1
        if 0 <= start < len(data) and start <= end:
            end = min(end, len(data) - 1)
            body = data[start:end + 1]
            h['Content-Range'] = 'bytes %d-%d/%d' % (start, end, len(data))
            log(req, 206, len(body))
            return web.Response(status=206, body=body, headers=h, content_type='application/octet-stream')
        h['Content-Range'] = 'bytes */%d' % len(data)
        log(req, 416, 0)
        return web.Response(status=416, headers=h)
    log(req, 200, len(data))
    return web.Response(body=data, headers=h, content_type='application/octet-stream')


async def export(req):
    resp = web.StreamResponse(headers={'Content-Type': 'text/csv'})
    resp.enable_chunked_encoding()
    await resp.prepare(req)
    for part in CONF.get('chunks', ['a,1\n']):
        await resp.write(part.encode())
        await resp.drain()
        await asyncio.sleep(0.05)
    await resp.write_eof()
    log(req, 200, sum(len(p) for p in CONF.get('chunks', [])))
    return resp


async def page(req):
    name = req.match_info['name']
    cc = CONF.get('pages', {}).get(name)
    if cc is None:
        log(req, 404, 0)
        raise web.HTTPNotFound()
    await asyncio.sleep(0.3)
    body = json.dumps({'page': name, 'ts': round(time.time(), 3)})
    log(req, 200, len(body))
    return web.Response(text=body, content_type='application/json', headers={'Cache-Control': cc})


app = web.Application()
app.router.add_get('/files/{name}', files)
app.router.add_get('/export', export)
app.router.add_get('/p/{name}', page)
web.run_app(app, host='127.0.0.1', port=8090, access_log=None, print=None)
'''

# 앞 문제의 원본 서버를 PID 파일로 끄고 새로 띄운다(명령줄 패턴으로 찾지 않는다)
ORIGIN_START = r'''mkdir -p /run/commlab
if [ -f /run/commlab/origin.pid ]; then p=$(cat /run/commlab/origin.pid); if kill -0 "$p" 2>/dev/null && grep -q origin /proc/$p/cmdline 2>/dev/null; then kill -9 "$p" 2>/dev/null || true; fi; rm -f /run/commlab/origin.pid; fi
i=0; while nc -z 127.0.0.1 8090 2>/dev/null; do i=$((i+1)); [ $i -lt 25 ] || exit 1; sleep 0.2; done
nohup python3 /srv/origin/origin.py >/var/log/commlab/origin.out 2>&1 &
echo $! > /run/commlab/origin.pid
''' + wait_ports([8090])


def lab(prep, after='', files=None):
    """prep: 원본 서버를 띄우기 전 셸(/srv/origin 을 채운다). after: 띄운 뒤 셸."""
    body = 'rm -rf /srv/origin; mkdir -p /srv/origin/files\n' + put('/srv/origin/origin.py', ORIGIN) + '\n' + prep
    return setup('http', body=body, files=files, after=ORIGIN_START + after)


NOTE = '이 터미널의 `http://localhost:8090` 은 실습 원본 서버입니다. 요청 기록은 `/var/log/commlab/origin.log` 에 남습니다(채점도 이 기록을 봅니다).'

b = SetBuilder(1662, 'HTTP/1.1 과 HTTP/2 3: ETag 와 304, Range 이어 받기, 프록시 캐시, chunked 전송',
               '같은 내용을 다시 받지 않는 HTTP 의 장치를 직접 다룹니다. ETag 로 바뀐 파일만 다시 받고, 끊긴 큰 파일을 Range 로 이어 받고, '
               '프록시에 캐시를 켜 Cache-Control 에 따라 원본 요청을 줄이고, 길이를 모르는 응답이 chunked 로 어떻게 오는지 날것 그대로 봅니다.',
               'linux-comm', '서비스 간 통신', 180, 16, '🗂️', DOCS, 1662)
b.use_case = '설정·파일을 주기적으로 받아 가는 서비스가 매번 전체를 내려받거나, 큰 다운로드가 끊길 때마다 처음부터 받는 낭비를 HTTP 캐시 검증과 Range 로 줄일 수 있어요.'

b.choice('no-cache 의 뜻',
         '응답에 `Cache-Control: no-cache` 가 붙어 있습니다. 브라우저·캐시가 이 응답을 다루는 방법으로 맞는 것은?',
         '이름과 달리 "저장하지 말라" 는 지시는 따로 있습니다.',
         ['저장은 하되 쓰기 전마다 원본에 다시 확인한다', '디스크와 메모리 어디에도 저장하지 않고 넘긴다', '정해진 시간 동안 원본에 묻지 않고 쓴다', '요청한 사용자의 브라우저에만 저장한다'], 0,
         '`no-cache` 는 저장은 해도 되지만 쓸 때마다 원본에 재검증(If-None-Match·If-Modified-Since)하라는 뜻입니다. 안 바뀌었으면 304 로 본문 없이 끝나 대역폭을 아낍니다. '
         '아예 저장하지 말라는 것은 `no-store`, 정해진 시간 동안 묻지 않고 쓰는 것은 `max-age`, 사용자 브라우저에만 저장하라는 것은 `private` 입니다.')
b.choice('Vary 머리글이 하는 일',
         '같은 주소 `/home` 이 `Accept-Language` 에 따라 한국어·영어로 다르게 나옵니다. 응답에 `Vary: Accept-Language` 를 붙이면 공유 캐시(CDN)는 어떻게 하나요?',
         '캐시가 "같은 요청" 이라고 보는 기준을 생각해 보세요.',
         ['그 머리글 값마다 따로 저장해 골라 준다', '그 머리글이 있는 요청은 캐시하지 않고 넘긴다', '머리글 값에 맞게 캐시가 본문을 번역해 준다', '첫 응답 하나를 저장해 모든 언어에 돌려준다'], 0,
         '`Vary` 에 적은 요청 머리글은 캐시 키에 더해집니다. 그래서 한국어 요청에는 한국어 사본, 영어 요청에는 영어 사본이 나갑니다. '
         'Vary 가 없으면 처음 저장된 언어가 모두에게 나가는 사고가 납니다. 반대로 `Vary: User-Agent` 처럼 값이 아주 많은 머리글을 걸면 사본이 쪼개져 캐시 적중률이 떨어집니다.')
b.choice('HTTP/2 에 chunked 가 없는 이유',
         'HTTP/1.1 에서 길이를 모르는 응답은 `Transfer-Encoding: chunked` 로 보냅니다. 같은 응답을 HTTP/2 로 받으면 이 머리글이 없습니다. 끝을 어떻게 알까요?',
         'HTTP/2 는 모든 내용을 프레임 단위로 주고받습니다.',
         ['DATA 프레임의 END_STREAM 표시로 안다', '응답이 끝나면 서버가 TCP 연결을 끊어 알린다', '보내기 전에 늘 전체를 모아 길이를 적는다', '마지막에 크기 0 인 chunk 를 따로 보낸다'], 0,
         'HTTP/2 는 본문을 DATA 프레임에 나눠 싣고, 마지막 프레임에 END_STREAM 플래그를 켜서 그 스트림이 끝났다고 알립니다. 그래서 chunked 가 필요 없고, HTTP/2 에서는 오히려 금지된 머리글입니다. '
         '연결을 끊어 끝을 알리는 방식은 HTTP/1.0 시절 방식이고, 크기 0 chunk 는 HTTP/1.1 chunked 의 끝 표시입니다.')
b.fill('이어 받기 요청과 응답',
       '4 MiB 파일 가운데 앞 1 MiB 를 이미 받았습니다. 나머지만 달라고 하는 요청과, 서버의 응답 상태 줄입니다. 빈칸을 채우세요.',
       '하나는 받고 싶은 바이트 범위를 적는 요청 머리글, 하나는 "일부만 보낸다" 는 상태 코드입니다.',
       'GET /files/big.iso HTTP/1.1\nHost: dl.example.com\n{0}: bytes=1048576-\n\nHTTP/1.1 {1}\nContent-Range: bytes 1048576-4194303/4194304\nContent-Length: 3145728',
       ['Range', '206 Partial Content', 'Content-Range', '200 OK', 'If-Range', '304 Not Modified'], [0, 1],
       '`Range: bytes=시작-` 은 시작 바이트부터 끝까지를 달라는 요청입니다. 서버가 범위를 지원하면 `206 Partial Content` 와 `Content-Range: bytes 시작-끝/전체` 로 답합니다. '
       '범위를 모르는 서버는 200 으로 전체를 보내므로, 이어 받는 쪽은 상태 코드를 꼭 확인해야 합니다(200 인데 이어 붙이면 파일이 깨짐). '
       '`If-Range` 는 "파일이 그대로일 때만 범위로 달라" 는 조건이고, 304 는 조건부 요청에서 바뀌지 않았다는 답입니다.')

# ---- 실습 1: 바뀐 파일만 다시 받기(ETag, If-None-Match, 304)
P1 = r'''mkdir -p /srv/lab/cache
python3 - <<'PY'
import hashlib, json, random
names = ['users', 'prices', 'regions', 'flags', 'limits']
changed = sorted(random.sample(names, random.randint(1, 3)))
for n in names:
    old = json.dumps({'name': n, 'rev': random.randint(100, 999), 'items': random.sample(range(1000), 20)}).encode()
    open('/srv/lab/cache/%s.json' % n, 'wb').write(old)
    open('/srv/lab/cache/%s.etag' % n, 'w').write('"%s"\n' % hashlib.sha1(old).hexdigest()[:16])
    new = old if n not in changed else json.dumps({'name': n, 'rev': random.randint(1000, 9999), 'items': random.sample(range(1000), 20)}).encode()
    open('/srv/origin/files/%s.json' % n, 'wb').write(new)
open('/var/tmp/.lab_changed', 'w').write('\n'.join(changed) + '\n')
open('/var/tmp/.lab_same', 'w').write('\n'.join(sorted(set(names) - set(changed))) + '\n')
for n in names:
    open('/var/tmp/.lab_old_%s' % n, 'w').write(open('/srv/lab/cache/%s.etag' % n).read().strip())
PY
'''
C1A = ('for n in users prices regions flags limits; do cmp -s /srv/lab/cache/$n.json /srv/origin/files/$n.json || exit 1; '
       'E="\\"$(sha1sum /srv/origin/files/$n.json | cut -c1-16)\\""; [ "$(tr -d "[:space:]" < /srv/lab/cache/$n.etag)" = "$E" ] || exit 1; done')
C1B = ('for n in $(cat /var/tmp/.lab_same); do ! grep -q " GET /files/$n.json 200 " ' + LOGD + '/origin.log || exit 1; done')
C1C = ('for n in users prices regions flags limits; do O=$(cat /var/tmp/.lab_old_$n); '
       'grep " GET /files/$n.json " ' + LOGD + '/origin.log | grep -qF "inm=$O " || exit 1; done')
b.nt('바뀐 설정 파일만 다시 받기',
     NOTE + '\n\n어떤 서비스가 설정 파일 5개(`users`, `prices`, `regions`, `flags`, `limits`)를 `http://localhost:8090/files/이름.json` 에서 받아 '
     '`/srv/lab/cache/이름.json` 에 두고, 그때 받은 ETag 를 `/srv/lab/cache/이름.etag` 에 적어 두었습니다. 그사이 서버에서 몇 개가 바뀌었습니다.\n\n'
     '캐시를 최신으로 맞추세요. 조건:\n'
     '- 파일마다 **저장해 둔 ETag 로 조건부 요청**을 보내 확인한다.\n'
     '- **바뀌지 않은 파일은 본문을 다시 받지 않는다**(서버 기록에 그 파일의 200 응답이 없어야 함).\n'
     '- 바뀐 파일은 새 본문으로 바꾸고 `.etag` 도 새 값으로 바꾼다.\n\n'
     '탐색하느라 바뀌지 않은 파일을 조건 없이 한 번이라도 받으면 채점에서 떨어집니다. 그랬다면 문제를 다시 열어 처음부터 하세요.',
     '안 바뀌었으면 304, 바뀌었으면 200 과 새 ETag 가 옵니다. curl 의 `-w "%{http_code}"` 와 `-D` (응답 머리글 저장)를 함께 쓰거나, curl 7.68 부터 있는 `--etag-compare`·`--etag-save` 를 써 보세요.',
     'cd /srv/lab/cache\nfor n in users prices regions flags limits; do\n'
     '  code=$(curl -s -H "If-None-Match: $(cat $n.etag)" -D /tmp/h -o /tmp/body -w "%{http_code}" http://localhost:8090/files/$n.json)\n'
     '  echo "$n $code"\n'
     '  if [ "$code" = 200 ]; then mv /tmp/body $n.json; tr -d "\\r" < /tmp/h | awk \'tolower($1) == "etag:" {print $2}\' > $n.etag; fi\n'
     'done\n\n'
     '# 304 Not Modified 는 본문 없이 "가진 것을 그대로 써라" 는 답이다. 서버는 바이트를 보내지 않고, 클라이언트는 바뀐 것만 새로 받는다',
     lab(P1),
     [chk('5개 파일과 ETag 가 서버의 최신 상태와 같다', C1A),
      chk('바뀌지 않은 파일은 본문을 다시 받지 않았다', C1B),
      chk('모든 파일을 저장해 둔 ETag 로 조건부 요청했다', C1C)])

# ---- 실습 2: Range 로 이어 받기
P2 = r'''S=$(( 2000000 + RANDOM * 50 )); K=$(( 300000 + RANDOM * 30 ))
head -c $S /dev/urandom > /srv/origin/files/backup.tar
sha256sum /srv/origin/files/backup.tar | cut -d' ' -f1 > /srv/origin/files/backup.tar.sha256
cp /srv/origin/files/backup.tar.sha256 /var/tmp/.lab_sum
head -c $K /srv/origin/files/backup.tar > /srv/lab/backup.tar.part
echo $K > /var/tmp/.lab_k; echo $S > /var/tmp/.lab_s
'''
C2A = '[ -s /var/tmp/.lab_sum ] && [ "$(sha256sum /srv/lab/backup.tar | cut -d" " -f1)" = "$(cat /var/tmp/.lab_sum)" ]'
C2B = ('K=$(cat /var/tmp/.lab_k); grep " GET /files/backup.tar 206 " ' + LOGD + '/origin.log | grep -Eq "range=bytes=$K-[0-9]* " && '
       '! grep -q " GET /files/backup.tar 200 " ' + LOGD + '/origin.log')
b.nt('끊긴 큰 다운로드를 이어 받기',
     NOTE + '\n\n백업 파일 `http://localhost:8090/files/backup.tar` 를 받다가 끊겨 앞부분만 `/srv/lab/backup.tar.part` 에 남았습니다. '
     '**이미 받은 부분은 다시 받지 말고** 나머지만 받아 파일을 완성한 뒤 `/srv/lab/backup.tar` 로 이름을 바꾸세요.\n\n'
     '서버에는 확인용 `http://localhost:8090/files/backup.tar.sha256` 이 있습니다. 완성한 파일의 sha256 이 같은지 확인하세요. '
     '(채점은 서버 기록에서 이 파일을 처음부터 다시 받은 200 응답이 없는지도 봅니다.)',
     '받은 크기 다음 바이트부터 달라고 `Range` 머리글을 보내면 됩니다. curl 에는 "있는 파일 크기를 보고 알아서 이어 받는" 옵션이 있습니다(`man curl` 에서 continue-at).',
     'ls -l /srv/lab/backup.tar.part                       # 이미 받은 크기\n'
     'curl -s -C - -o /srv/lab/backup.tar.part -w "%{http_code}\\n" http://localhost:8090/files/backup.tar   # 206\n'
     'mv /srv/lab/backup.tar.part /srv/lab/backup.tar\n'
     'sha256sum /srv/lab/backup.tar; curl -s http://localhost:8090/files/backup.tar.sha256\n\n'
     '# -C - 는 파일 크기 K 를 보고 Range: bytes=K- 를 보낸다. 서버가 206 과 Content-Range 로 나머지만 보내 이어 붙인다',
     lab(P2),
     [chk('backup.tar 가 서버 파일과 같다(sha256)', C2A),
      chk('받은 크기부터 Range 로 이어 받았고 처음부터 다시 받지 않았다', C2B)])

# ---- 실습 3: 프록시 캐시
RESTART = r'''#!/bin/sh
# /srv/lab/haproxy.cfg 로 실습 프록시(127.0.0.1:9480)를 다시 띄운다
haproxy -c -q -f /srv/lab/haproxy.cfg || { haproxy -c -f /srv/lab/haproxy.cfg; exit 1; }
if [ -f /run/commlab/lab-haproxy.pid ]; then p=$(cat /run/commlab/lab-haproxy.pid); kill -0 "$p" 2>/dev/null && grep -q haproxy /proc/$p/cmdline 2>/dev/null && kill "$p"; sleep 0.3; fi
nohup sh -c 'exec haproxy -db -f /srv/lab/haproxy.cfg' >>/var/log/commlab/lab-haproxy.log 2>&1 &
echo $! > /run/commlab/lab-haproxy.pid
i=0; until nc -z 127.0.0.1 9480 2>/dev/null; do i=$((i+1)); [ $i -lt 25 ] || { echo "proxy did not start" >&2; exit 1; }; sleep 0.2; done
echo "proxy restarted"
'''
CFG3 = ('global\n    log stdout format raw local0\ndefaults\n    mode http\n    log global\n    option httplog\n    timeout connect 5s\n    timeout client 60s\n    timeout server 60s\n'
        'frontend web\n    bind 127.0.0.1:9480\n    default_backend origin\nbackend origin\n    server o 127.0.0.1:8090\n')
P3 = r'''python3 - <<'PY'
import json, random
cc = {'catalog': 'public, max-age=120', 'banner': 'public, max-age=300', 'cart': 'private, max-age=60', 'profile': 'private, no-cache'}
open('/srv/origin/conf.json', 'w').write(json.dumps({'pages': cc}))
PY
'''
C3 = ('hits() { grep -c " GET /p/$1 200 " ' + LOGD + '/origin.log; }; xc() { curl -s -D - -o /dev/null http://localhost:9480/p/$1 | tr -d "\\r" | awk -F": " "tolower(\\$1) == \\"x-cache\\" {print \\$2}"; }; '
      'curl -s -o /dev/null http://localhost:9480/p/catalog; curl -s -o /dev/null http://localhost:9480/p/banner; '
      'a=$(hits catalog); b=$(hits banner); c=$(hits cart); '
      '[ "$(xc catalog)" = HIT ] && [ "$(xc banner)" = HIT ] && [ "$(xc catalog)" = HIT ] && [ "$(hits catalog)" = "$a" ] && [ "$(hits banner)" = "$b" ] && '
      '[ "$(xc cart)" = MISS ] && [ "$(xc cart)" = MISS ] && [ "$(hits cart)" = $((c + 2)) ]')
b.nt('프록시에 캐시를 켜고 HIT·MISS 표시하기',
     '이 터미널에는 원본 서버(`localhost:8090`, 응답마다 0.3초) 앞에 HAProxy 프록시 `http://localhost:9480` 가 있습니다. 프록시 설정은 `/srv/lab/haproxy.cfg`, '
     '고친 뒤 `sh /srv/lab/restart-proxy.sh` 로 다시 띄웁니다. 페이지 `/p/catalog`, `/p/banner`, `/p/cart`, `/p/profile` 은 응답마다 다른 `Cache-Control` 을 붙입니다.\n\n'
     '프록시에 **응답 캐시**를 켜서 원본 요청을 줄이세요. 조건:\n'
     '- 공유 캐시에 저장해도 되는 응답은 프록시가 저장해 두고, 다시 요청하면 원본에 가지 않고 돌려준다.\n'
     '- 사용자마다 다른 응답(`private`)은 저장하지 않는다.\n'
     '- 프록시 응답에 `X-Cache` 머리글을 붙여 캐시에서 나갔으면 `HIT`, 원본에서 받아 왔으면 `MISS` 로 표시한다.\n\n'
     '`curl -s -D - -o /dev/null http://localhost:9480/p/catalog` 를 두 번 해 보면 확인할 수 있습니다.',
     'HAProxy 2.4 는 `cache 이름` 구역과 `http-request cache-use 이름`, `http-response cache-store 이름` 으로 캐시를 켭니다. Cache-Control 은 HAProxy 가 알아서 따릅니다. '
     '캐시에서 나간 응답은 서버를 거치지 않았으니, 서버 이름(`srv_id`) 같은 값이 없습니다.',
     "cat >> /srv/lab/haproxy.cfg <<'EOF'\ncache pages\n    total-max-size 16\n    max-age 300\nEOF\n"
     "sed -i 's/^    default_backend origin$/    http-request cache-use pages\\n    http-response cache-store pages\\n"
     "    http-response set-header X-Cache HIT if !{ srv_id -m found }\\n    http-response set-header X-Cache MISS if { srv_id -m found }\\n    default_backend origin/' /srv/lab/haproxy.cfg\n"
     'sh /srv/lab/restart-proxy.sh\n'
     'for p in catalog catalog cart cart; do curl -s -D - -o /dev/null http://localhost:9480/p/$p | grep -iE "^(x-cache|age|cache-control)"; echo; done\n\n'
     '# public·max-age 응답은 공유 캐시가 저장해 원본에 다시 가지 않는다. private 는 공유 캐시가 저장하면 남의 장바구니가 보이니 저장하지 않는다',
     lab(P3, files={f'{L}/haproxy.cfg': CFG3, f'{L}/restart-proxy.sh': RESTART},
         after='chmod 755 /srv/lab/restart-proxy.sh\nsh /srv/lab/restart-proxy.sh >/dev/null\n'),
     [chk('public 응답은 캐시에서 HIT 로 나가고 private 응답은 매번 원본에서 MISS 로 받는다', C3)])

# ---- 실습 4: chunked 를 날것으로 보기
P4 = r'''python3 - <<'PY'
import json, random
rows = 0; chunks = []
for _ in range(random.randint(5, 9)):
    lines = []
    for _ in range(random.randint(2, 60)):
        rows += 1
        lines.append('%d,%s,%d\n' % (rows, ''.join(random.choice('ghijklmnopqrstuvwxyz') for _ in range(random.randint(8, 40))), random.randint(1, 99999)))
    chunks.append(''.join(lines))
open('/srv/origin/conf.json', 'w').write(json.dumps({'chunks': chunks}))
open('/var/tmp/.lab_chunks', 'w').write('%d %d\n' % (len(chunks), max(len(c) for c in chunks)))
PY
'''
b.nt('chunked 응답을 날것으로 읽기',
     NOTE + '\n\n`http://localhost:8090/export` 는 CSV 를 만드는 대로 흘려보내 전체 길이를 미리 모르는 응답입니다. '
     '그래서 `Content-Length` 대신 `Transfer-Encoding: chunked` 로, 본문을 크기가 앞에 붙은 조각(chunk)으로 나눠 보냅니다.\n\n'
     '이 응답이 **몇 개의 조각**으로 왔는지(끝을 알리는 크기 0 조각은 빼고), **가장 큰 조각이 몇 바이트**인지 찾아 `/srv/lab/chunks.txt` 에 `개수 최대바이트` 한 줄로 적으세요(10진수).',
     'curl 은 보통 chunk 를 풀어 본문만 보여 줍니다. 풀지 않고 받은 그대로 보여 주는 옵션이 있습니다(`man curl` 에서 raw). 조각 크기 줄은 16진수이고 줄 끝이 `\\r\\n` 입니다.',
     'curl -s -D - -o /dev/null http://localhost:8090/export | grep -i transfer-encoding\n'
     'curl -s --raw http://localhost:8090/export | head -c 300 | cat -A | head -5    # 첫 줄이 16진 크기\n'
     "python3 - <<'PY'\nimport subprocess\nraw = subprocess.run(['curl', '-s', '--raw', 'http://localhost:8090/export'], capture_output=True).stdout\n"
     "sizes = []; i = 0\nwhile True:\n    j = raw.index(b'\\r\\n', i); n = int(raw[i:j], 16)\n    if n == 0: break\n    sizes.append(n); i = j + 2 + n + 2\n"
     "open('/srv/lab/chunks.txt', 'w').write('%d %d\\n' % (len(sizes), max(sizes)))\nPY\ncat /srv/lab/chunks.txt\n\n"
     '# chunk 는 "16진 크기\\r\\n 데이터\\r\\n" 의 반복이고 "0\\r\\n\\r\\n" 으로 끝난다. 줄 수와 chunk 수는 다르다(한 조각에 여러 줄)',
     lab(P4),
     [chk('/export 를 받았다', f'grep -q " GET /export 200 " {LOGD}/origin.log'),
      chk('조각 수와 가장 큰 조각 크기가 맞다', f'[ -s /var/tmp/.lab_chunks ] && [ "$(awk \'NF {{print $1, $2}}\' {L}/chunks.txt)" = "$(cat /var/tmp/.lab_chunks)" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: '''cd /srv/lab/cache
# --etag-compare 는 파일에 적힌 ETag 를 If-None-Match 로 보내고, --etag-save 는 새 ETag 를 파일에 적는다
for n in users prices regions flags limits; do
  curl -s --etag-compare $n.etag --etag-save $n.etag -o $n.json -w "$n %{http_code}\\n" http://localhost:8090/files/$n.json
done

# 304 Not Modified 는 본문 없이 "가진 것을 그대로 써라" 는 답이다. 서버는 바이트를 보내지 않고, 클라이언트는 바뀐 것만 새로 받는다''',
    7: '''# 저장할 자리를 만들고, 요청 때 캐시를 먼저 보고(cache-use) 응답 때 저장한다(cache-store).
# 캐시에서 나간 응답은 원본 서버를 거치지 않아 srv_id 가 없다. 이것으로 HIT 와 MISS 를 가른다
```edit /srv/lab/haproxy.cfg
+cache pages
+    total-max-size 16
+    max-age 300
 frontend web
     bind 127.0.0.1:9480
+    http-request cache-use pages
+    http-response cache-store pages
+    http-response set-header X-Cache HIT if !{ srv_id -m found }
+    http-response set-header X-Cache MISS if { srv_id -m found }
     default_backend origin
```

sh /srv/lab/restart-proxy.sh
curl -s -D - -o /dev/null http://localhost:9480/p/catalog     # MISS
curl -s -D - -o /dev/null http://localhost:9480/p/catalog     # HIT
curl -s -D - -o /dev/null http://localhost:9480/p/cart
curl -s -D - -o /dev/null http://localhost:9480/p/cart        # private 이라 다시 MISS

# public·max-age 응답은 공유 캐시가 저장해 원본에 다시 가지 않는다. private 는 공유 캐시가 저장하면 남의 장바구니가 보이니 저장하지 않는다''',
    8: EX + '''curl -s -D - -o /dev/null http://localhost:8090/export     # Transfer-Encoding: chunked
curl -s --raw http://localhost:8090/export > /tmp/raw.txt
head -n 5 /tmp/raw.txt

# 조각마다 16진수로 된 크기 줄이 앞에 온다. 그 줄만 모아 세고(마지막 0 은 빼고) 가장 큰 것을 찾는다
tr -d '\\r' < /tmp/raw.txt | grep -E '^[0-9a-f]+$'
echo $((0x72d))      # 16진수를 10진수로

echo "8 1837" > /srv/lab/chunks.txt

# chunk 는 "16진 크기\\r\\n 데이터\\r\\n" 의 반복이고 "0\\r\\n\\r\\n" 으로 끝난다. 줄 수와 chunk 수는 다르다(한 조각에 여러 줄)''',
})

if __name__ == '__main__':
    preview(b)
