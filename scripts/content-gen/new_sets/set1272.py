import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1272: 스토리지 단원 21(스토리지 기초) 실습 2 — 1262 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘".
# 비교한 세트(단원 21): 1262(차등 백업·중복 제거 비율·오류 섹터→파일·멀티파트 ETag), 581(tar 전체·증분, 체크섬 목록, 부분 복원, 변조 찾기),
#   1026(dd·gzip 이미지, split), 1031(RPO, 14일 넘은 백업, 14일 이상은 일요일만 남기는 정리), 1027(손 RAID 0·패리티·RAID 5·6 용량),
#   1013(LVM 보관본·mdadm.conf·뒤처진 디스크), 580·598(mdstat [U_]·mdadm --detail 의 Failed Devices·State 읽기), 1029(/proc/diskstats),
#   593(RAID 쓰기 비용 퀴즈), 1011·595(NFS·iSCSI), 1016·1030·623(Ceph·복제 용량), 1035·597(SMART), 1037·1049(sfdisk).
#   그 밖에 676(tar --strip-components 로 일부만 풀기), 691(재현 가능한 tar --numeric-owner 로 만들기), 1265(멀티파트), 782(스냅샷 공간)도 grep 으로 봤다.
# 겹치지 않게: (1) 1031 의 정리는 "14일 + 일요일" 한 규칙. 여기서는 일간 7·주간 4·월간 12 를 겹쳐 쓰는 GFS 이고, 빠진 날 때문에
#   "일요일"·"1일" 로 고르면 틀리게 만들었다(주의 마지막 백업, 달의 첫 백업). (2) 676 은 풀 위치만, 691 은 만들 때 소유자 고정.
#   여기서는 다른 서버의 백업을 이 서버에서 복원할 때 이름이 같은 사용자의 uid 가 달라 생기는 소유자 어긋남(--numeric-owner)과 목록 대조.
#   (3) 580·598 은 장애 디스크·State 를 읽기만 한다. 여기서는 배열마다 "다음에 잃으면 데이터가 사라지는 디스크" 를 RAID 수준과
#   RaidDevice 번호로 따진다(RAID10 near=2 의 짝, 재구축 중인 디스크는 아직 사본이 아님, RAID6 은 하나 빠져도 여유). (4) 3-2-1 규칙 점검은 어디에도 없다.
# 샌드박스 linux(etude-linux: tar 1.34, useradd·usermod·groupmod, python3, awk(mawk), date). rsync·mdadm·lvm 은 없어 mdadm --detail 은 저장된 출력으로 읽는다.
# 기대값은 /var/tmp/.lab_* (위협 모델 안).

D = '/srv/st'

def prep(body):
    return f"rm -rf {D} /var/tmp/.lab_*; mkdir -p {D} && cd {D} && " + body

b = SetBuilder(1272, '백업 정책과 RAID 여유 점검: GFS 보관 정책으로 백업 정리, 다른 서버의 백업을 소유자 그대로 복원, 다음 디스크를 잃으면 끝나는 RAID, 3-2-1 규칙 점검',
               '백업과 RAID 운영의 기본 판단을 손으로 해 봅니다. 일간·주간·월간을 겹쳐 남기는 GFS 정책대로 백업을 정리하고, 다른 서버에서 뜬 tar 백업을 숫자 uid·권한까지 그대로 복원해 목록과 대조하고, '
               'mdadm --detail 출력으로 지금 잃으면 데이터가 사라지는 디스크를 고르고, 백업 목록이 3-2-1 규칙을 지키는지 점검합니다.',
               'linux', '스토리지', 21, 0, '💾',
               [{"title": "GNU tar: Options for extracting (--numeric-owner, --same-owner)", "url": "https://www.gnu.org/software/tar/manual/html_node/Attributes.html"},
                {"title": "GNU tar: --strip-components", "url": "https://www.gnu.org/software/tar/manual/html_node/transform.html"},
                {"title": "md(4): RAID10 near layout", "url": "https://man7.org/linux/man-pages/man4/md.4.html"},
                {"title": "mdadm(8)", "url": "https://man7.org/linux/man-pages/man8/mdadm.8.html"}], 1272)
b.use_case = 'GFS 보관 정책대로 오래된 백업을 고르고, 다른 서버의 백업을 소유자·권한까지 똑같이 복원해 확인하고, 위험한 RAID 디스크를 가려내고, 백업이 3-2-1 규칙을 지키는지 볼 수 있어요.'

# 1 GFS 보관 정책
S1 = prep(r'''mkdir -p backup
python3 - <<'EOF'
import datetime, random, os, collections
today = datetime.date.today()
days = [today - datetime.timedelta(i) for i in range(430)]
skip = set(d for d in days[1:] if random.random() < 0.06)
skip.add(today - datetime.timedelta(random.randint(1, 5)))                       # 최근 며칠 중 하루 실패
suns = [d for d in days if d.isoweekday() == 7 and 7 <= (today - d).days < 22]
skip.add(random.choice(suns))                                                    # 최근 일요일 하나 실패
firsts = [d for d in days if d.day == 1 and 40 <= (today - d).days < 300]
skip.add(random.choice(firsts))                                                  # 어느 달 1일 실패
have = sorted(d for d in days if d not in skip)
keep = set(have[-7:])
wk = collections.OrderedDict()
for d in have: wk[d.isocalendar()[:2]] = d                                       # 주(월~일)의 마지막 백업
keep |= set(list(wk.values())[-4:])
mo = collections.OrderedDict()
for d in have: mo.setdefault((d.year, d.month), d)                               # 달의 첫 백업
keep |= set(list(mo.values())[-12:])
for d in have:
    open('backup/db-%s.tar.gz' % d.strftime('%Y%m%d'), 'wb').write(os.urandom(64))
open('/var/tmp/.lab_keep', 'w').write(''.join('db-%s.tar.gz\n' % d.strftime('%Y%m%d') for d in sorted(keep)))
EOF
cat > backup/POLICY.txt <<'EOF'
db 백업 보관 정책 (파일 이름의 날짜 기준, 주는 월요일~일요일)
- 일간: 가장 최근 백업 7개
- 주간: 각 주의 마지막 백업, 가장 최근 4주 치
- 월간: 각 달의 첫 백업, 가장 최근 12달 치
주·달은 진행 중인 것도 하나로 치고, 백업이 하나라도 있는 주·달만 센다.
셋 중 하나에라도 들면 남긴다. 백업이 실패한 날은 파일이 없다.
EOF
sha256sum backup/POLICY.txt > /var/tmp/.lab_policy''')

b.nt('GFS 보관 정책대로 백업 정리하기',
     f'`{D}/backup` 에 매일 밤 뜬 db 백업 `db-YYYYMMDD.tar.gz` 가 1년 넘게 쌓였습니다. 보관 정책은 `POLICY.txt` 에 있습니다. '
     '일간·주간·월간 세 세대를 겹쳐 남기는 이런 방식을 GFS(Grandfather-Father-Son) 보관이라고 합니다.\n\n'
     '- 일간: **가장 최근 백업 7개** (최근 7일이 아닙니다)\n'
     '- 주간: 각 주(월~일)의 **마지막 백업**, 가장 최근 4주 치\n'
     '- 월간: 각 달의 **첫 백업**, 가장 최근 12달 치\n\n'
     '셋 중 하나에라도 드는 백업은 남기고 나머지 백업은 지우세요. 백업이 실패한 날은 파일이 없으니 "일요일 것", "1일 것" 으로 고르면 틀릴 수 있습니다. '
     '`POLICY.txt` 는 그대로 둡니다.',
     '이름에서 날짜만 꺼내 정렬하면 일간은 `tail -7` 입니다. `date -d 20261213 +%G%V` 는 ISO 주(월요일 시작) 번호를 주므로 주마다 가장 늦은 날짜를, '
     '`YYYYMM` 앞 여섯 자리로 묶어 달마다 가장 이른 날짜를 고릅니다. 남길 목록을 먼저 파일로 만든 뒤 그 밖의 것만 지웁니다.',
     f"cd {D}/backup; cat POLICY.txt\n"
     "ls db-*.tar.gz | sed 's/^db-//; s/.tar.gz$//' | sort > /tmp/dates\n"
     "{\n"
     "  tail -7 /tmp/dates\n"
     "  while read d; do echo \"$(date -d $d +%G%V) $d\"; done < /tmp/dates | awk '{last[$1]=$2} END {for (w in last) print w, last[w]}' | sort | tail -4 | cut -d' ' -f2\n"
     "  awk '{m=substr($1,1,6); if (!(m in first)) first[m]=$1} END {for (m in first) print m, first[m]}' /tmp/dates | sort | tail -12 | cut -d' ' -f2\n"
     "} | sort -u > /tmp/keep\n"
     "wc -l < /tmp/keep\n"
     "for f in db-*.tar.gz; do d=${f#db-}; d=${d%.tar.gz}; grep -qx $d /tmp/keep || rm $f; done\n"
     "ls\n\n"
     "# 지우기 전에 rm 을 echo 로 바꿔 목록부터 본다. 세 세대가 겹치는 날(이번 달 첫 백업이 최근 7개 안에 있는 등)이 있어 남는 수는 23개보다 적을 수 있다\n"
     "# 일요일이 실패한 주는 토요일 백업이 그 주의 마지막이고, 1일이 실패한 달은 2일 백업이 그 달의 첫 백업이다",
     S1,
     [chk('정책에 드는 백업이 모두 남아 있다',
          f'while read f; do [ -f {D}/backup/$f ] || exit 1; done < /var/tmp/.lab_keep'),
      chk('정책 밖의 백업은 지워졌다',
          f'[ "$(cd {D}/backup && ls db-*.tar.gz 2>/dev/null | sort)" = "$(sort /var/tmp/.lab_keep)" ]'),
      chk('POLICY.txt 는 그대로다',
          f'cd {D} && sha256sum -c --quiet /var/tmp/.lab_policy >/dev/null 2>&1')])

# 2 다른 서버의 백업을 소유자 그대로 복원
S2 = prep(r'''umask 022; mkdir -p backup
r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' '); U1=$((1500 + r % 200)); U2=$((U1 + 300))
userdel svc 2>/dev/null; groupdel svc 2>/dev/null
groupadd -g $U1 svc && useradd -u $U1 -g $U1 -M -s /usr/sbin/nologin svc
B=/tmp/.build1272; rm -rf $B; A=$B/srv/app; mkdir -p $A/bin $A/conf $A/data $A/releases/v3
printf '#!/bin/sh\nexec java -jar /srv/app/current/app.jar\n' > $A/bin/run.sh
echo "port=$((8000 + r % 900))" > $A/conf/app.conf
head -c 32 /dev/urandom | od -An -tx1 | tr -d ' \n' > $A/conf/secret.key
head -c 3000 /dev/urandom > $A/data/items.db
head -c 5000 /dev/urandom > $A/releases/v3/app.jar
ln -s releases/v3 $A/current
chown 0:$U1 $A/bin/run.sh; chmod 750 $A/bin/run.sh
chown $U1:$U1 $A/conf/app.conf $A/conf/secret.key $A/data $A/data/items.db
chmod 640 $A/conf/app.conf; chmod 600 $A/conf/secret.key; chmod 2770 $A/data; chmod 660 $A/data/items.db
chown 0:$U1 $A/conf; chmod 750 $A/conf
tar -C $B -czf backup/app-web01.tar.gz srv/app
(cd $A && find . -mindepth 1 -printf '%m %U %G %y %p\n' | sort -k5) > /var/tmp/.lab_meta
(cd $A && find . -type f -exec sha256sum {} + | sort -k2) > /var/tmp/.lab_sum
cp /var/tmp/.lab_meta backup/app-web01.meta; cp /var/tmp/.lab_sum backup/app-web01.sha256
rm -rf $B
usermod -u $U2 svc && groupmod -g $U2 svc
cat > backup/README.txt <<'EOF'
app-web01.tar.gz   web01 의 /srv/app 을 뜬 백업 (tar -C / -czf ... srv/app)
app-web01.meta     web01 에서 /srv/app 안에서 찍은 목록: 권한 uid gid 종류 경로  (find . -mindepth 1 -printf '%m %U %G %y %p\n' | sort -k5)
app-web01.sha256   web01 에서 /srv/app 안에서 찍은 sha256sum 목록
EOF''')

b.nt('다른 서버의 백업을 소유자·권한 그대로 복원하기',
     f'`{D}/backup/app-web01.tar.gz` 는 web01 서버의 `/srv/app` 을 뜬 백업입니다(`README.txt`). 복원 연습으로 이 서버의 `{D}/restore` 에 풀어서, '
     '복원본이 web01 의 원본과 **똑같은지** 확인하려고 합니다. 복원본은 나중에 web01 과 같은 uid 체계를 쓰는 서버의 디스크로 그대로 옮겨 갑니다.\n\n'
     f'- `{D}/restore/conf/app.conf` 처럼 **앞의 `srv/app/` 없이** 풉니다.\n'
     '- 내용은 `app-web01.sha256` 과, 권한·**숫자** uid·gid·종류는 `app-web01.meta` 와 같아야 합니다.\n\n'
     '이 서버에도 `svc` 라는 사용자가 있지만 uid·gid 가 web01 과 다릅니다(`id svc`).',
     'root 로 풀면 tar 는 권한과 소유자를 되살립니다. 이때 소유자는 아카이브에 적힌 **이름**이 이 서버에 있으면 이 서버의 그 이름 uid 로 바꿔 넣습니다. '
     '아카이브에 적힌 숫자를 그대로 쓰려면 `--numeric-owner` 를 줍니다. 앞 경로 두 단계는 `--strip-components=2` 로 뗍니다. '
     '풀고 나서 meta 와 같은 명령으로 목록을 찍어 `diff` 하고, `sha256sum -c` 로 내용을 봅니다.',
     f"cd {D}/backup; cat README.txt; id svc\n"
     "tar -tvzf app-web01.tar.gz | head\n"
     f"mkdir -p {D}/restore\n"
     f"tar -xzpf app-web01.tar.gz --numeric-owner --strip-components=2 -C {D}/restore\n"
     f"cd {D}/restore\n"
     "find . -mindepth 1 -printf '%m %U %G %y %p\\n' | sort -k5 | diff - ../backup/app-web01.meta && echo meta-same\n"
     "sha256sum -c ../backup/app-web01.sha256\n\n"
     "# --numeric-owner 없이 풀면 svc 소유 파일이 이 서버의 svc uid 로 바뀌어 meta 와 어긋난다. 이 서버에서 쓸 복원이면 그게 맞을 수도 있지만,\n"
     "# 다른 서버로 옮길 디스크나 chroot 안에 풀 때는 숫자를 그대로 둬야 한다\n"
     "# 복원 연습은 '풀렸다' 에서 멈추지 않고 내용(sha256)과 메타데이터(권한·소유자)를 원본 목록과 대조해야 끝난다",
     S2,
     [chk('srv/app 없이 풀렸고 내용이 sha256 목록과 같다',
          f'[ -f {D}/restore/conf/app.conf ] && [ ! -e {D}/restore/srv ] && cd {D}/restore && sha256sum -c --quiet /var/tmp/.lab_sum >/dev/null 2>&1'),
      chk('권한·숫자 uid·gid·종류가 meta 와 같다',
          f'[ -d {D}/restore ] && [ "$(cd {D}/restore && find . -mindepth 1 -printf "%m %U %G %y %p\\n" | sort -k5)" = "$(cat /var/tmp/.lab_meta)" ]')])

# 3 다음 디스크를 잃으면 끝나는 RAID
S3 = prep(r'''mkdir -p md
python3 - <<'EOF'
import random
D = 1953382400  # KiB, 디스크 한 장
pool = ['/dev/sd' + c for c in 'bcdefghijklmnopqrstuvwxyz']; random.shuffle(pool)
def dev(): return pool.pop()
def mm(d): i = ord(d[-1]) - ord('a'); return (8 if i < 16 else 65), (i % 16) * 16
arrays = [('raid1', random.choice([2, 3])), ('raid5', 4), ('raid6', random.choice([5, 6])), ('raid10', 4), ('raid10', 6)]
names = ['md%d' % i for i in range(5)]; random.shuffle(names)
fatal = []
for (lvl, n), md in zip(arrays, names):
    slots = {}
    for rd in range(n): slots[rd] = ['active', dev()]
    faulty = []
    if lvl == 'raid1':
        slots[random.randrange(n)][0] = 'rebuilding'
    elif lvl == 'raid5':
        if random.random() < 0.75: slots[random.randrange(n)][0] = 'removed'
    elif lvl == 'raid6':
        slots[random.randrange(n)][0] = 'removed'
    elif n == 4:
        slots[random.randrange(4)][0] = 'removed'
    else:
        for p in random.sample([0, 1, 2], 2): slots[p * 2 + random.randrange(2)][0] = 'removed'
    rem = [rd for rd in slots if slots[rd][0] == 'removed']
    if rem and random.random() < 0.6: faulty.append(slots[rem[0]][1])
    ok = {rd: s[1] for rd, s in slots.items() if s[0] == 'active'}
    c = len(ok)
    if lvl == 'raid1' and c == 1: fatal += [(md, d) for d in ok.values()]
    if lvl == 'raid5' and c == n - 1: fatal += [(md, d) for d in ok.values()]
    if lvl == 'raid6' and c == n - 2: fatal += [(md, d) for d in ok.values()]
    if lvl == 'raid10':
        fatal += [(md, d) for rd, d in ok.items() if (rd ^ 1) not in ok]
    data = {'raid1': 1, 'raid5': n - 1, 'raid6': n - 2, 'raid10': n // 2}[lvl] * D
    reb = any(s[0] == 'rebuilding' for s in slots.values())
    deg = c < n
    state = 'clean' + (', degraded' if deg else '') + (', recovering' if reb else '')
    present = [s for s in slots.values() if s[0] != 'removed']
    L = ['/dev/%s:' % md, '           Version : 1.2', '     Creation Time : Tue Mar  4 10:12:%02d 2025' % random.randrange(60),
         '        Raid Level : %s' % lvl, '        Array Size : %d (%.2f GiB %.2f GB)' % (data, data / 1048576, data * 1024 / 1e9),
         '     Used Dev Size : %d (%.2f GiB %.2f GB)' % (D, D / 1048576, D * 1024 / 1e9),
         '      Raid Devices : %d' % n, '     Total Devices : %d' % (len(present) + len(faulty)), '       Persistence : Superblock is persistent', '',
         '             State : %s' % state, '    Active Devices : %d' % c, '   Working Devices : %d' % len(present),
         '    Failed Devices : %d' % len(faulty), '     Spare Devices : %d' % (1 if reb else 0), '']
    if lvl in ('raid5', 'raid6'): L += ['            Layout : left-symmetric', '        Chunk Size : 512K', '']
    if lvl == 'raid10': L += ['            Layout : near=2', '        Chunk Size : 512K', '']
    if reb: L += ['    Rebuild Status : %d%% complete' % random.randint(5, 90), '']
    L += ['    Number   Major   Minor   RaidDevice State']
    num = 0
    for rd in range(n):
        st, d = slots[rd]
        if st == 'removed':
            L.append('       -       0        0     %4d      removed' % rd)
        else:
            L.append('    %4d     %3d     %4d     %4d      %s   %s' % ((num,) + mm(d) + (rd,) + ('active sync' if st == 'active' else 'spare rebuilding', d)))
        num += 1
    L.append('')
    for d in faulty:
        L.append('    %4d     %3d     %4d        -      faulty   %s' % ((num,) + mm(d) + (d,))); num += 1
    open('md/%s.txt' % md, 'w').write('\n'.join(L) + '\n')
open('/var/tmp/.lab_fatal', 'w').write(''.join('%s %s\n' % x for x in sorted(fatal)))
EOF''')

b.nt('다음 디스크를 잃으면 데이터가 사라지는 RAID 디스크 고르기',
     f'`{D}/md/` 에 서버의 RAID 배열 다섯 개(`md0`~`md4`)에 `mdadm --detail` 을 한 결과가 저장돼 있습니다. 교체 디스크가 하나씩밖에 없어서, '
     '**지금 이 디스크 한 장이 더 고장 나면 그 배열의 데이터를 잃는** 디스크부터 챙기려고 합니다.\n\n'
     f'그런 디스크를 모두 찾아 `{D}/next-fatal.txt` 에 한 줄에 하나씩 `배열이름 디스크`(예: `md3 /dev/sdk`) 로 적으세요. 그런 디스크가 없는 배열은 적지 않습니다.\n\n'
     '- RAID1 은 동기화된 사본이 하나 남으면, RAID5 는 하나 빠지면, RAID6 은 둘 빠지면 남은 디스크 하나하나가 그런 디스크입니다.\n'
     '- RAID10(`near=2`)은 RaidDevice 0·1, 2·3, 4·5 가 서로 같은 데이터를 가진 짝입니다. 짝을 잃은 디스크만 그런 디스크입니다.\n'
     '- `spare rebuilding` 디스크는 아직 다 채워지지 않아 사본으로 세지 않습니다.',
     '`active sync` 줄만 사본입니다. 장치 줄의 네 번째 칸이 RaidDevice 번호이고, `faulty` 줄은 그 칸이 `-` 입니다. '
     '배열마다 `Raid Level`·`Raid Devices` 와 active sync 인 RaidDevice 번호를 모아 위 규칙을 적용합니다. 디스크 이름 순서는 RaidDevice 순서와 상관없습니다.',
     f"cd {D}/md; cat md*.txt\n"
     "for f in md*.txt; do\n"
     "  awk -v md=${f%.txt} '\n"
     "    /Raid Level :/ {lvl = $4}\n"
     "    /Raid Devices :/ {n = $4}\n"
     "    $4 ~ /^[0-9]+$/ && $5 == \"active\" && $6 == \"sync\" {ok[$4] = $NF; c++}\n"
     "    END {\n"
     "      for (rd in ok) {\n"
     "        if (lvl == \"raid1\" && c == 1) print md, ok[rd]\n"
     "        if (lvl == \"raid5\" && c == n - 1) print md, ok[rd]\n"
     "        if (lvl == \"raid6\" && c == n - 2) print md, ok[rd]\n"
     "        if (lvl == \"raid10\") { p = (rd % 2 == 0) ? rd + 1 : rd - 1; if (!(p in ok)) print md, ok[rd] }\n"
     "      }\n"
     "    }' $f\n"
     f"done | sort > {D}/next-fatal.txt\n"
     f"cat {D}/next-fatal.txt\n\n"
     "# 같은 'clean, degraded' 라도 RAID6 은 하나 빠진 채로 한 장 더 견디고, RAID10 은 빠진 디스크의 짝만 위험하다\n"
     "# 재구축 중(recovering)인 RAID1 2장은 재구축이 끝나기 전까지 원래 남은 한 장이 유일한 사본이다\n"
     "# 위험한 디스크가 있는 배열은 백업이 최근 것인지부터 확인하고, 재구축 중에는 그 배열에 무거운 작업을 미루는 편이 낫다",
     S3,
     [chk('next-fatal.txt 가 다음에 잃으면 끝나는 디스크 목록과 같다',
          f'[ -f {D}/next-fatal.txt ] && [ "$(tr -s " \\t" " " < {D}/next-fatal.txt | sed "s/^ //; s/ $//; s#^/dev/##" | grep . | sort -u)" = "$(cat /var/tmp/.lab_fatal)" ]')])

# 4 3-2-1 규칙 점검
S4 = prep(r'''python3 - <<'EOF'
import random
pool = ['erp-db', 'mail', 'wiki', 'git', 'hr-files', 'crm-db', 'cctv', 'build-cache', 'ldap', 'billing-db', 'docs', 'chat']
def gen():
    rows, ans, naive = [], set(), set()
    for ds in random.sample(pool, 9):
        site = random.choice(['dc1', 'dc2'])
        rows.append((ds, 'primary', 'prod', 'disk', site, 'OK'))
        for i in range(random.randint(2, 4)):
            media = random.choice(['disk', 'tape', 'object', 'object', 'snapshot'])
            s = site if media == 'snapshot' else random.choice([site, site, 'dc1' if site == 'dc2' else 'dc2', 'cloud'])
            v = 'FAIL' if random.random() < 0.15 else 'OK'
            rows.append((ds, 'backup', '%s-%d' % (media, i + 1), media, s, v))
        for strict in (True, False):
            mine = [r for r in rows if r[0] == ds and (not strict or (r[3] != 'snapshot' and r[5] == 'OK'))]
            bad = set()
            if len(mine) < 3: bad.add((ds, 'copies'))
            if len(set(r[3] for r in mine)) < 2: bad.add((ds, 'media'))
            if not any(r[4] != site for r in mine): bad.add((ds, 'offsite'))
            (ans if strict else naive).update(bad)
    return rows, ans, naive
while True:
    rows, ans, naive = gen()
    kinds = set(k for _, k in ans); dss = set(d for d, _ in ans)
    if kinds == {'copies', 'media', 'offsite'} and len(naive) < len(ans) - 1 and 3 <= 9 - len(dss) <= 5 \
       and any(r[3] == 'snapshot' for r in rows) and any(r[5] == 'FAIL' for r in rows): break
random.shuffle(rows)
open('inventory.csv', 'w').write('dataset,role,copy,media,site,verify\n' + ''.join(','.join(r) + '\n' for r in rows))
open('/var/tmp/.lab_321', 'w').write(''.join('%s %s\n' % x for x in sorted(ans)))
EOF
sha256sum inventory.csv > /var/tmp/.lab_inv''')

b.nt('백업 목록이 3-2-1 규칙을 지키는지 점검하기',
     f'`{D}/inventory.csv` 는 데이터셋마다 원본(`role=primary`)과 백업 사본이 어디에 있는지 모은 목록입니다. '
     '팀의 규칙은 3-2-1 입니다: 데이터 사본이 **3개 이상**(원본 포함), 그 사본들이 **2가지 이상의 매체**(`media`)에, 그중 **1개 이상은 원본과 다른 장소**(`site`)에 있어야 합니다.\n\n'
     '사본을 셀 때 다음 둘은 빼고 셉니다.\n'
     '- `media=snapshot`: 원본과 같은 장비 위의 스냅샷이라 장비가 망가지면 함께 사라집니다.\n'
     '- `verify=FAIL`: 마지막 복원 검증에 실패한 사본입니다.\n\n'
     f'규칙을 어긴 데이터셋을 `{D}/violations.txt` 에 `데이터셋 어긴규칙` 으로 한 줄에 하나씩 적으세요. 어긴규칙은 `copies`·`media`·`offsite` 중 하나이고, '
     '여러 규칙을 어겼으면 줄을 나눠 모두 적습니다. 지키는 데이터셋은 적지 않습니다. `inventory.csv` 는 고치지 않습니다.',
     '먼저 원본 줄로 데이터셋마다 원본의 site 를 기억하고(awk 로 같은 파일을 두 번 읽으면 편합니다), 두 번째로 읽을 때 snapshot·FAIL 을 뺀 줄만 '
     '사본 수, 매체 종류, 원본과 다른 site 여부를 모읍니다. 원본 줄(disk)도 사본 하나이자 매체 하나로 셉니다.',
     f"cd {D}; sort -t, -k1,1 inventory.csv\n"
     "awk -F, '\n"
     "  NR == FNR { if ($2 == \"primary\") home[$1] = $5; next }\n"
     "  FNR > 1 && $4 != \"snapshot\" && $6 != \"FAIL\" {\n"
     "    n[$1]++; if (!(($1, $4) in seen)) { seen[$1, $4] = 1; m[$1]++ }; if ($5 != home[$1]) off[$1] = 1 }\n"
     "  END { for (d in home) { if (n[d] < 3) print d, \"copies\"; if (m[d] < 2) print d, \"media\"; if (!(d in off)) print d, \"offsite\" } }\n"
     "' inventory.csv inventory.csv | sort > violations.txt\n"
     "cat violations.txt\n\n"
     "# 스냅샷은 실수로 지운 파일을 되찾는 데는 좋지만 장비 고장·랜섬웨어에는 원본과 함께 당할 수 있어 3-2-1 의 사본으로 세지 않았다\n"
     "# 검증에 실패한 사본은 있다고 믿으면 안 된다. 요즘은 여기에 변경 불가능한 사본 1개, 복원 검증 오류 0 을 더한 3-2-1-1-0 으로 말하기도 한다",
     S4,
     [chk('violations.txt 가 규칙을 어긴 데이터셋·규칙 목록과 같다',
          f'[ -f {D}/violations.txt ] && [ "$(tr -s " \\t," "  " < {D}/violations.txt | sed "s/^ //; s/ $//" | grep . | sort -u)" = "$(cat /var/tmp/.lab_321)" ]'),
      chk('inventory.csv 는 그대로다',
          f'cd {D} && sha256sum -c --quiet /var/tmp/.lab_inv >/dev/null 2>&1')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/st/backup
cat POLICY.txt

# 일간: 마지막 7개
ls db-* | tail -7

# 주간: 날짜 앞에 ISO 주 번호를 붙여 본다. 주 번호가 바뀌기 직전 것이 그 주의 마지막 백업이다
for f in $(ls db-* | tail -35); do d=${f:3:8}; echo "$(date -d $d +%G-%V) $d"; done

# 월간: 앞 9글자(db-YYYYMM)가 처음 나오는 줄만 남기면 달마다 첫 백업이다
ls db-* | uniq -w 9 | tail -12

# 남길 목록을 만든다. 주간 4개는 위에서 본 날짜를 적는다
(ls db-* | tail -7; ls db-* | uniq -w 9 | tail -12; printf 'db-%s.tar.gz\\n' 20261206 20261212 20261220 20261223) | sort -u > /tmp/keep

# 목록에 없는 백업을 먼저 눈으로 보고, 맞으면 지운다
ls db-* | grep -vxFf /tmp/keep
ls db-* | grep -vxFf /tmp/keep | xargs rm
ls

# 세 세대가 겹치는 날(이번 달 첫 백업이 최근 7개 안에 있는 등)이 있어 남는 수는 23개보다 적을 수 있다
# 일요일이 실패한 주는 토요일 백업이 그 주의 마지막이고, 1일이 실패한 달은 2일 백업이 그 달의 첫 백업이다''',
    3: EX + '''cd /srv/st/md

# 배열마다 레벨, 장치 수, 디스크 상태만 본다
grep -E 'Raid Level|Raid Devices|active sync|rebuilding|faulty' md*.txt

# active sync 만 센다. RAID1 은 1장, RAID5 는 하나 모자랄 때, RAID6 은 둘 모자랄 때 남은 디스크를 모두 적는다
# RAID10 은 0·1, 2·3, 4·5 짝에서 혼자 남은 디스크만 적는다
cat > /srv/st/next-fatal.txt <<'EOF'
md1 /dev/sdj
md3 /dev/sdk
md3 /dev/sdl
md3 /dev/sds
md4 /dev/sdn
md4 /dev/sdx
EOF

# 같은 'clean, degraded' 라도 RAID6 은 하나 빠진 채로 한 장 더 견디고, RAID10 은 빠진 디스크의 짝만 위험하다
# 재구축 중(recovering)인 RAID1 2장은 재구축이 끝나기 전까지 원래 남은 한 장이 유일한 사본이다
# 위험한 디스크가 있는 배열은 백업이 최근 것인지부터 확인하고, 재구축 중에는 그 배열에 무거운 작업을 미루는 편이 낫다''',
})

if __name__ == '__main__':
    preview(b)
