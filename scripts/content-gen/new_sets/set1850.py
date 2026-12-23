import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from capture_kit import setup, check, same_lines
# 세트 1850: 스토리지 단원 21. 582·1029(iostat) 뒤, NFS 앞. 쓰기가 페이지 캐시를 거쳐 디스크에 닿기까지.
# 까닭: 2026-12-22 학습자처럼 읽어 보니 iostat·저널·xfs 로그는 있는데 페이지 캐시·fsync·write-back 한도를 가르치는 곳이 없었다.
# 겹침: 1372·582 는 디스크 성능 숫자, 1261 은 저널 크기, 463·1009 는 VM 디스크의 cache= 옵션. 여기는 응용이 쓴 데이터가 언제 안전한가.
# 근거: write(2)·fsync(2)·rename(2), 커널 Documentation/admin-guide/sysctl/vm.rst(dirty_background_bytes·dirty_bytes), GNU dd 문서(conv=fsync·fdatasync, oflag=direct·dsync).
b = SetBuilder(1850, '쓴 데이터는 언제 디스크에 닿나: 페이지 캐시, fsync, 파일을 안전하게 바꿔 쓰기',
               '프로그램이 파일에 썼다고 바로 디스크에 닿는 것은 아닙니다. 먼저 메모리(페이지 캐시)에 쌓이고, 커널이 나중에 내려보냅니다. 전원이 나가면 무엇을 잃는지, fsync 는 무엇을 약속하는지, 설정 파일을 깨지지 않게 바꾸는 순서, 쌓인 쓰기의 한도, 믿을 수 있는 dd 측정을 익힙니다.',
               'linux', '스토리지', 21, 21, '💾',
               [{"title": "fsync(2)", "url": "https://man7.org/linux/man-pages/man2/fsync.2.html"},
                {"title": "커널 문서: /proc/sys/vm (dirty_*)", "url": "https://docs.kernel.org/admin-guide/sysctl/vm.html"},
                {"title": "GNU coreutils: dd", "url": "https://www.gnu.org/software/coreutils/manual/html_node/dd-invocation.html"}], 1850)
b.use_case = '정전 뒤 설정 파일이 0바이트가 되는 사고를 막고, "디스크가 초당 2GB 나온다" 는 잘못된 측정을 알아챌 수 있어요.'

b.choice('write 가 끝났다는 말',
         '프로그램이 `write()` 로 100MB 를 파일에 썼고 성공을 돌려받았습니다. 따로 옵션은 주지 않았습니다. 이 순간 데이터는 어디까지 갔다고 말할 수 있나요?',
         '디스크보다 메모리가 훨씬 빠릅니다. 커널은 쓰기를 모아서 내려보냅니다.',
         ['커널 메모리의 페이지 캐시까지', '디스크의 기록면이나 플래시까지', '디스크 안의 캐시 메모리까지', '프로그램이 쓰던 버퍼에 그대로'], 0,
         '보통의 `write()` 는 **페이지 캐시**에 복사하면 끝납니다. 아직 디스크에 없는 이 부분을 **더티(dirty) 페이지**라 하고, 커널이 몇 초에서 몇십 초 뒤에 내려보냅니다(write-back). 덕분에 쓰기가 빠르고, 방금 쓴 파일을 읽을 때도 메모리에서 바로 나옵니다.')
b.choice('프로세스가 죽을 때와 전원이 나갈 때',
         '로그 한 줄을 `write()` 한 직후에 일이 생겼습니다. `fsync` 는 부르지 않았습니다. 그 한 줄은 어떻게 되나요?',
         '페이지 캐시는 프로세스의 것이 아니라 커널의 것입니다.',
         ['kill -9 로 죽으면 남고, 정전이면 잃을 수 있다', 'kill -9 로 죽으면 잃고, 정전이면 남는다', '두 경우 모두 반드시 남는다', '두 경우 모두 반드시 잃는다'], 0,
         '프로세스가 죽어도 커널이 살아 있으면 페이지 캐시의 내용은 나중에 디스크로 갑니다. 정전이나 커널 패닉은 메모리가 통째로 사라지는 일이라 아직 내려가지 않은 것을 잃습니다. 다만 프로그램 **안의** 버퍼(파이썬 파일 객체처럼)에 있던 것은 `write()` 도 안 된 것이라 `kill -9` 에도 사라집니다.')
b.fill('버퍼에서 디스크까지',
       '파이썬 파일 객체에 쓴 내용을 디스크까지 내려보내는 코드입니다. 빈칸을 채우세요.',
       '첫 줄은 프로그램 안의 버퍼를 커널로, 둘째 줄은 커널의 페이지 캐시를 디스크로 보냅니다.',
       'f.write(data)\nf.{0}()\nos.{1}(f.fileno())',
       ['flush', 'fsync', 'close', 'replace', 'seek'], [0, 1],
       '버퍼가 두 겹입니다. `flush()` 는 파이썬의 버퍼를 `write()` 로 커널에 넘기고, `os.fsync()` 는 그 파일의 더티 페이지와 메타데이터를 저장 장치에 내려 끝날 때까지 기다립니다. `flush` 없이 `fsync` 만 부르면 아직 커널에 가지 않은 부분이 빠집니다. `close()` 는 커널에 넘기기만 하고 디스크까지 기다리지 않습니다.')

START = r'''import os


def save(path, text):
    with open(path, 'w') as f:      # 여는 순간 원래 내용이 사라진다
        f.write(text)


if __name__ == '__main__':
    save('/srv/app/config.json', '{"port": 9090}\n')
    print(open('/srv/app/config.json').read(), end='')
'''
HARN = r'''
import subprocess, tempfile, shutil
H = """
import os, sys, builtins, json
ev, cfg = [], sys.argv[1]
def ino(p):
    try: return os.stat(p).st_ino
    except OSError: return None
o_fsync, o_fd, o_rep, o_ren, o_open, o_osopen = os.fsync, os.fdatasync, os.replace, os.rename, builtins.open, os.open
full = lambda p: os.path.abspath(os.fspath(p)) if isinstance(p, (str, bytes, os.PathLike)) else p
def fs(fd, f=o_fsync):
    n = fd if isinstance(fd, int) else fd.fileno()
    st = os.fstat(n); f(n); ev.append(['fsync', st.st_ino, st.st_size, os.path.isdir('/proc/self/fd/%d' % n)])
os.fsync = fs; os.fdatasync = lambda fd: fs(fd, o_fd)
def rep(a, b, **k):
    st = os.stat(a); same = full(b) == cfg; o_rep(a, b, **k); ev.append(['replace', st.st_ino, st.st_size, same])
os.replace = os.rename = rep
def op(p, mode='r', *a, **k):
    if full(p) == cfg and set(mode) & set('wax+'): ev.append(['direct'])
    return o_open(p, mode, *a, **k)
builtins.open = op
def oo(p, flags, *a, **k):
    if full(p) == cfg and flags & (os.O_WRONLY | os.O_RDWR | os.O_TRUNC): ev.append(['direct'])
    return o_osopen(p, flags, *a, **k)
os.open = oo
sys.path.insert(0, os.path.dirname(sys.argv[2]))
ns = {'__name__': 'save'}
exec(compile(o_open(sys.argv[2]).read(), 'save.py', 'exec'), ns)
ns['save'](cfg, sys.argv[3])
print(json.dumps(dict(ev=ev, dir=os.stat(os.path.dirname(cfg)).st_ino, text=o_open(cfg).read(), left=sorted(os.listdir(os.path.dirname(cfg))))))
"""
d = tempfile.mkdtemp()
try:
    c = d + '/config.json'; open(c, 'w').write('{"old": 1}'); new = '{"port": 8080, "name": "' + 'x' * 40 + '"}'  # 버퍼(4096·8192)보다 작아야 flush 를 빠뜨린 코드가 드러난다
    p = subprocess.run([sys.executable, '-c', H, c, '/srv/app/save.py', new], capture_output=True, text=True, timeout=10)
    if p.returncode: ok(False)
    o = json.loads(p.stdout.strip().split('\n')[-1]); ev = o['ev']; n = len(new)
    rep = [i for i, e in enumerate(ev) if e[0] == 'replace' and e[3]]
finally:
    shutil.rmtree(d)
'''
b.nt('설정 파일을 깨지지 않게 바꿔 쓰기',
     '`/srv/app/save.py` 의 `save(path, text)` 는 설정 파일을 새 내용으로 바꿉니다. 지금은 원래 파일을 바로 열어 씁니다. 여는 순간 파일이 비워지므로, 쓰는 도중 전원이 나가면 설정이 **0바이트나 반 토막**이 됩니다.\n\n'
     '언제 전원이 나가도 옛 내용 아니면 새 내용이 온전히 남도록 `save` 를 고치세요.\n\n'
     '1. 같은 디렉터리에 임시 파일을 만들어 새 내용을 쓴다\n2. 임시 파일을 디스크까지 내린다\n3. 임시 파일의 이름을 원래 이름으로 바꾼다\n4. **디렉터리**도 디스크까지 내린다(이름이 바뀐 사실은 디렉터리에 적히므로)\n\n'
     '`python3 /srv/app/save.py` 로 실행해 볼 수 있습니다.',
     '`f.flush()` 와 `os.fsync(f.fileno())` 를 `with` 블록 **안에서** 부르고, 블록을 나온 뒤 `os.replace(임시, 원래)` 를 부릅니다. 디렉터리는 `os.open(디렉터리, os.O_RDONLY)` 로 열어 `os.fsync` 하고 닫습니다. 임시 파일을 `/tmp` 에 두면 다른 파일시스템일 수 있어 이름 바꾸기가 실패합니다.',
     "cat > /srv/app/save.py <<'EOF'\nimport os\n\n\ndef save(path, text):\n    folder = os.path.dirname(os.path.abspath(path))\n    tmp = path + '.tmp'\n    with open(tmp, 'w') as f:\n        f.write(text)\n        f.flush()\n        os.fsync(f.fileno())        # 새 내용이 디스크에 닿을 때까지 기다린다\n    os.replace(tmp, path)           # 옛 이름을 한 번에 새 파일로\n    d = os.open(folder, os.O_RDONLY)\n    try:\n        os.fsync(d)                 # 이름이 바뀐 사실도 내린다\n    finally:\n        os.close(d)\n\n\nif __name__ == '__main__':\n    save('/srv/app/config.json', '{\"port\": 9090}\\n')\n    print(open('/srv/app/config.json').read(), end='')\nEOF\npython3 /srv/app/save.py\n\n"
     "# rename 은 한 번에 일어나서, 다른 프로그램은 옛 파일 아니면 새 파일만 본다\n# 임시 파일을 fsync 하지 않고 이름부터 바꾸면, 정전 뒤 이름은 새것인데 내용이 빈 파일이 될 수 있다\n# 편집기와 패키지 관리자, 데이터베이스가 설정을 저장할 때 쓰는 방법이다",
     setup(r'''
         fresh('/srv/app')
         put('/srv/app/config.json', '{"port": 8080}\n')
         put('/srv/app/save.py', @START@)
     '''.replace('@START@', repr(START))),
     [chk('save 를 부르면 새 내용으로 바뀌고 임시 파일이 남지 않는다', check(HARN + "ok(o['text'] == new and o['left'] == ['config.json'] and not any(e[0] == 'direct' for e in ev))")),
      chk('이름을 바꾸기 전에 새 내용 전체가 디스크에 내려가 있다', check(HARN + "ok(len(rep) == 1 and any(e[0] == 'fsync' and e[1] == ev[rep[0]][1] and e[2] == n for e in ev[:rep[0]]))")),
      chk('이름을 바꾼 뒤 디렉터리도 내린다', check(HARN + "ok(len(rep) == 1 and any(e[0] == 'fsync' and e[1] == o['dir'] for e in ev[rep[0] + 1:]))"))])

b.nt('쌓인 쓰기가 얼마나 되나',
     '큰 파일을 복사하는 동안 1초마다 `/proc/meminfo` 에서 두 값을 모은 기록이 `/srv/mem/dirty.log` 에 있습니다. `Dirty` 는 아직 내려보내지 않은 양, `Writeback` 은 지금 내려보내는 중인 양입니다(KiB). 커널 설정은 `/srv/mem/sysctl.txt` 에 있습니다.\n\n'
     '- `vm.dirty_background_bytes`: 둘의 합이 이 값을 넘으면 커널이 **뒤에서** 내려보내기 시작\n- `vm.dirty_bytes`: 이 값에 가까워지면 쓰는 프로세스를 **붙잡아** 늦춤\n\n'
     '`/tmp/dirty.txt` 에 두 줄을 쓰세요.\n\n'
     '- 첫째 줄: `Dirty + Writeback` 이 `dirty_background_bytes` 를 처음 넘은 시각(`HH:MM:SS`)\n- 둘째 줄: 기록 가운데 정전이 났다면 가장 많이 잃었을 순간의 `Dirty + Writeback` (MiB, 소수점 아래 버림)',
     '`Dirty` 만 보면 안 됩니다. 내려보내는 중인 것도 아직 끝난 것이 아닙니다(한도를 넘기 전에 `Writeback` 이 먼저 나타나기도 합니다). sysctl 값은 **바이트**이고 기록은 **KiB** 이니 단위를 맞추세요(÷ 1024). KiB 를 MiB 로 바꿀 때도 1024 로 나눕니다.',
     "cd /srv/mem; cat sysctl.txt; head -5 dirty.log\nB=$(awk -F= '/dirty_background_bytes/ {print $2 / 1024}' sysctl.txt)\n"
     "awk -v b=$B '!/^#/ { s = $2 + $3; if (s > b && !t) t = $1; if (s > m) m = s } END { print t; print int(m / 1024) }' dirty.log > /tmp/dirty.txt\ncat /tmp/dirty.txt\n\n"
     "# 지금 값은 grep -E '^(Dirty|Writeback):' /proc/meminfo 로 본다\n# 기본 설정은 bytes 가 아니라 비율(dirty_background_ratio 10, dirty_ratio 20)이다. 메모리가 큰 서버에서는 수십 GB 까지 쌓일 수 있어, 한꺼번에 내려갈 때 멈칫한다\n# 그런 서버는 bytes 로 작게 잡아 자주 조금씩 내려보내게 한다",
     setup(r'''
         fresh('/srv/mem', '/tmp/dirty.txt')
         bg = r.choice([128, 256, 384]) * 1048576; hard = bg * 4
         put('/srv/mem/sysctl.txt', f"vm.dirty_background_bytes={bg}\nvm.dirty_bytes={hard}\nvm.dirty_expire_centisecs=3000\nvm.dirty_writeback_centisecs=500\n")
         t0 = 9 * 3600 + r.randint(0, 3000); bgk = bg // 1024; first = only = None
         while not first or first == only:  # 한도를 넘고, Dirty 만 보면 시각이 달라지는 기록이 나올 때까지
          rows = []; d, w = 2000, 0; first = only = None; best = 0
          step = bgk // r.randint(4, 5)
          for i in range(40):
              if i < 24: d += step + r.randint(-step // 5, step // 5)
              if d + w > bgk or i > 24: x = min(d, int(step * (0.8 + r.random() * .3)))
              elif d > bgk * 0.8: x = int(bgk * 0.1)
              else: x = 0
              if i > 24 and d < step: x = max(0, d - r.randint(300, 3000))
              d -= x; w = min(w - w // 2 + x, hard // 1024 - d)
              s = d + w; ts = t0 + i; stamp = '%02d:%02d:%02d' % (ts // 3600, ts // 60 % 60, ts % 60)
              if s > bgk and not first: first = stamp
              if d > bgk and not only: only = stamp
              best = max(best, s); rows.append(f"{stamp} {d} {w}")
         put('/srv/mem/dirty.log', '# 시각 Dirty(KiB) Writeback(KiB)\n' + '\n'.join(rows) + '\n')
         ans('dirty', [first, str(best // 1024)])
     '''),
     [chk('두 값이 기록과 맞는다', same_lines('/tmp/dirty.txt', 'dirty', ordered=True))])

b.nt('믿을 수 있는 dd 측정 고르기',
     '새 디스크의 쓰기 속도를 여섯 사람이 `dd` 로 쟀습니다. 명령과 결과가 `/srv/bench/*.txt` 에 있습니다. 서버 메모리는 256GB 이고 쓴 양은 1GiB 입니다.\n\n'
     '1. **디스크에 닿는 시간까지 포함된** 측정의 파일 이름을 한 줄에 하나씩 `/tmp/real.txt` 에 쓰세요. 나머지는 페이지 캐시에 복사하는 속도를 잰 것입니다.\n'
     '2. 직접 재 봅니다. 0 으로 채운 64MiB 파일 `/srv/bench/my.bin` 을 만들되 끝날 때 디스크까지 내리게 하세요. 쓴 `dd` 명령을 `/srv/bench/my.sh` 에 적어 `sh /srv/bench/my.sh` 로 실행하고, dd 가 찍은 결과(표준 오류)는 `/srv/bench/my.log` 에 남깁니다.',
     '`conv=fsync` 와 `conv=fdatasync` 는 다 쓴 뒤 한 번 내리고 나서 시간을 찍습니다. `oflag=dsync` 는 블록마다 내리고, `oflag=direct` 는 페이지 캐시를 건너뜁니다. 측정이 **끝난 뒤에** 따로 부른 `sync` 는 dd 의 시간에 들어가지 않습니다. 표준 오류는 `2>` 로 받습니다.',
     "cd /srv/bench; grep -H '^\\$' *.txt\n(grep -lE '^\\$ dd .*(conv=(fsync|fdatasync)|oflag=(direct|dsync))' *.txt) > /tmp/real.txt\ncat /tmp/real.txt\n"
     "echo 'dd if=/dev/zero of=/srv/bench/my.bin bs=1M count=64 conv=fsync 2> /srv/bench/my.log' > my.sh\nsh my.sh\ncat /srv/bench/my.log\n\n"
     "# conv=fsync 는 데이터와 메타데이터를, fdatasync 는 데이터를 내린 뒤 끝난다. 순차 쓰기 속도를 볼 때 무난하다\n# oflag=dsync 에 작은 bs 를 주면 '한 건씩 안전하게 쓰기' 의 속도가 나온다. DB 커밋에 가깝다\n# 메모리보다 훨씬 작은 양을 옵션 없이 쓰면 어떤 디스크든 GB/s 가 나온다. 자세한 성능은 fio 로 잰다",
     setup(r'''
         fresh('/srv/bench', '/tmp/real.txt')
         names = r.sample(['kim', 'lee', 'park', 'choi', 'jung', 'kang', 'yoon', 'han'], 6)
         real = r.sample(['conv=fsync', 'conv=fdatasync', 'oflag=direct', 'oflag=dsync'], 3)
         fake = ['', '; sync', r.choice([' conv=notrunc', ' oflag=append conv=notrunc', ' status=progress'])]
         jobs = [(x, True) for x in real] + [(x, False) for x in fake]; r.shuffle(jobs); out = []
         for n, (o, ok_) in zip(names, jobs):
             sp = r.uniform(180, 520) if ok_ else r.uniform(1500, 2600); s = 1073.741824 / sp
             o2 = (' ' + o if ok_ else o)
             rate = f"{sp:.0f} MB/s" if sp < 1000 else f"{sp / 1000:.1f} GB/s"
             put(f'/srv/bench/{n}.txt', f"$ dd if=/dev/zero of=/data/t.bin bs=1M count=1024{o2}\n1024+0 records in\n1024+0 records out\n1073741824 bytes (1.1 GB, 1.0 GiB) copied, {s:.6g} s, {rate}\n")
             if ok_: out.append(n + '.txt')
         ans('real', out)
     '''),
     [chk('디스크까지 포함한 측정만 골랐다', same_lines('/tmp/real.txt', 'real')),
      chk('64MiB 파일을 디스크까지 내리며 만들고 dd 결과를 남겼다', check(r"""
          p = '/srv/bench/my.bin'
          cmd = '\n'.join(lines('/srv/bench/my.sh')).replace('\\\n', ' ')
          sync = any(re.search(r'\bdd\s(?:[^#;|&]|>&)*(conv=\S*(fsync|fdatasync)|oflag=\S*(direct|sync))', x) for x in cmd.split('\n') if not x.startswith('#'))
          ok(sync and os.path.isfile(p) and os.path.getsize(p) == 64 << 20 and not open(p, 'rb').read().strip(b'\0') and any(re.match(r'67108864 bytes .*copied', x) for x in lines('/srv/bench/my.log')))
      """))])

b.choice('커밋마다 fsync 하면',
         '데이터베이스는 커밋할 때마다 로그를 fsync 합니다. fsync 한 번에 5ms 걸리는 디스크에서 접속 하나가 차례로 커밋하면 초당 200건이 한계입니다. 여러 접속이 동시에 커밋할 때 이 한계를 넘는 방법은 무엇인가요?',
         'fsync 한 번은 그때까지 로그에 쌓인 것을 모두 내립니다.',
         ['여러 커밋을 모아 fsync 한 번으로 함께 내린다', '커밋마다 fsync 를 두 번씩 불러 겹쳐 돌린다', '로그를 여러 파일로 나눠 파일마다 fsync 한다', '커밋이 끝났다고 먼저 답하고 fsync 는 하지 않는다'], 0,
         '**그룹 커밋**입니다. 한 접속이 fsync 를 기다리는 동안 다른 접속들의 로그가 쌓이고, 다음 fsync 한 번이 그것을 모두 내립니다. fsync 없이 먼저 답하면 빠르지만 정전 때 "커밋됐다" 고 답한 데이터를 잃습니다. 배터리나 콘덴서로 보호되는 쓰기 캐시가 있는 장치는 fsync 자체가 훨씬 빨라집니다.')
b.choice('fsync 가 오류를 돌려주면',
         '디스크 오류로 `fsync()` 가 `EIO` 를 돌려줬습니다. 프로그램이 `fsync()` 를 한 번 더 불렀더니 이번에는 성공했습니다. 어떻게 해야 하나요?',
         '리눅스는 내려보내기에 실패한 페이지를 어떻게 표시해 두는지 생각해 보세요.',
         ['믿지 말고, 쓴 내용을 처음부터 다시 쓴다', '성공했으니 데이터가 안전하다고 본다', '파일을 닫으면 자동으로 다시 내려간다', '읽어 봐서 내용이 보이면 안전하다고 본다'], 0,
         '리눅스에서는 내려보내기에 실패해도 그 페이지를 깨끗한 것으로 표시할 수 있습니다. 그래서 두 번째 fsync 는 할 일이 없어 성공하지만 데이터는 디스크에 없습니다. 읽어 보면 메모리의 내용이 보여 멀쩡해 보입니다. PostgreSQL 은 이 때문에 fsync 가 실패하면 멈추고 로그(WAL)로 다시 복구하도록 바꿨습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: EX + '''cd /srv/mem
cat sysctl.txt

# 기준을 KiB 로 바꾼다. 268435456 ÷ 1024 = 262144
echo $((268435456 / 1024))

# 줄마다 Dirty 와 Writeback 을 더해 옆에 붙여 본다
awk '{print $0, $2 + $3}' dirty.log

# 마지막 칸이 기준을 처음 넘은 줄의 시각이 첫째 줄, 마지막 칸의 가장 큰 값 ÷ 1024 가 둘째 줄이다
cat > /tmp/dirty.txt <<'EOF'
09:35:12
611
EOF

# 지금 값은 grep -E '^(Dirty|Writeback):' /proc/meminfo 로 본다
# 기본 설정은 bytes 가 아니라 비율(dirty_background_ratio 10, dirty_ratio 20)이다. 메모리가 큰 서버에서는 수십 GB 까지 쌓일 수 있어, 한꺼번에 내려갈 때 멈칫한다
# 그런 서버는 bytes 로 작게 잡아 자주 조금씩 내려보내게 한다''',
})

if __name__ == '__main__':
    preview(b)
