import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1262: 스토리지 단원 21(스토리지 기초) 실습 — 실습 4개(퀴즈 없음). 단원 21 은 실습 비율 약 33%.
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘".
# 비교한 세트(단원 21): 581(tar 전체·증분 백업, 체크섬 목록, 전체+증분 복원, 변조 찾기), 1026(dd·gzip 이미지, split 나눠 담기, 파티션 꺼내기),
#   1031(백업 RPO·보관 정책), 1027(손 RAID·패리티), 1013(LVM 보관본·mdadm.conf), 1011(NFS), 1016·1030(Ceph), 1029(/proc/diskstats),
#   1035(SMART), 1037·1049(sfdisk, 1049 의 '오류 섹터는 어느 파티션인가' 는 파티션까지만), 593(RAID 쓰기 비용 퀴즈), 580·598(LVM·mdstat 읽기).
#   그 밖에 691·782(하드 링크 스냅샷), 1021(희소 파일), 866·985(멀티파트 개념·HTTP ETag 캐시)도 grep 으로 봤다.
# 겹치지 않게: (1) 581 은 증분(스냅샷 파일을 이어 씀)만 다룬다. 여기서는 레벨 0 스냅샷 파일을 복사해 쓰는 차등 백업과 그 복원.
#   (2) 고정 크기 블록 중복 제거 비율 손계산과 어긋난 정렬(머리 붙은 이미지)은 어디에도 없다.
#   (3) 1049 는 섹터→파티션까지. 여기서는 섹터→파일시스템 블록→inode→파일 경로(debugfs icheck·ncheck, 오프셋 열기).
#   (4) 오브젝트 스토리지의 멀티파트 ETag(조각별 MD5 의 MD5 + "-조각수")로 받은 파일 검증 — 866 은 개념 퀴즈, 985 는 HTTP 캐시 ETag.
# 샌드박스 linux(etude-linux: tar 1.34, e2fsprogs 1.46.5 debugfs, sfdisk, split, md5sum·sha256sum, xxd, python3). rsync·mdadm·lvm 은 없다.
# 마운트는 못 하므로 이미지 파일로 한다. 기대값은 /var/tmp/.lab_* (위협 모델 안).

D = '/srv/st'

def prep(body):
    return f"rm -rf {D} /var/tmp/.lab_*; mkdir -p {D} && cd {D} && " + body

b = SetBuilder(1262, '백업 용량과 상한 파일 찾기: 차등 백업, 블록 중복 제거 비율, 오류 섹터의 파일 찾기, 멀티파트 ETag 로 받은 파일 검증',
               '백업과 디스크를 손으로 다룹니다. tar 로 전체 백업 뒤의 변경을 모두 담는 차등 백업을 뜨고, 백업 이미지들을 4KiB 블록으로 나눠 중복 제거 비율을 재고, '
               '커널 로그의 오류 섹터가 어느 파일을 망가뜨렸는지 찾고, 오브젝트 스토리지에서 받은 파일을 ETag 로 검증합니다.',
               'linux', '스토리지', 21, 0, '💾',
               [{"title": "GNU tar: Using tar to Perform Incremental Dumps", "url": "https://www.gnu.org/software/tar/manual/html_node/Incremental-Dumps.html"},
                {"title": "debugfs(8): icheck, ncheck", "url": "https://man7.org/linux/man-pages/man8/debugfs.8.html"},
                {"title": "split(1)", "url": "https://man7.org/linux/man-pages/man1/split.1.html"},
                {"title": "AWS S3: Checking object integrity", "url": "https://docs.aws.amazon.com/AmazonS3/latest/userguide/checking-object-integrity.html"}], 1262)
b.use_case = '전체+차등 백업을 운영하고, 중복 제거로 줄어들 용량을 재고, 디스크 오류 섹터로 망가진 파일을 찾고, 오브젝트 스토리지에서 받은 파일이 온전한지 가릴 수 있어요.'

# 1 차등 백업
S1 = prep(r'''mkdir -p src/etc src/data src/www backup
for f in etc/app.conf etc/db.conf data/users.csv data/orders.csv data/stock.csv www/index.html www/app.js; do
  head -c 600 /dev/urandom | od -An -tx1 | tr -d ' \n' > src/$f; echo >> src/$f; done
tar -g backup/full.snar -czf backup/full.tar.gz -C src .
sha256sum backup/full.snar backup/full.tar.gz > /var/tmp/.lab_full
sleep 1
set -- $(ls src/etc/* src/data/* src/www/* | sed 's#^src/##' | shuf)
echo "changed $(date +%s)" >> src/$1; echo "changed again" >> src/$2; rm src/$3
n=new-$(od -An -N2 -tu2 /dev/urandom | tr -d ' ').csv; echo new > src/data/$n
printf './%s\n./%s\n./data/%s\n' $1 $2 $n | sort > /var/tmp/.lab_changed
echo "./$3" > /var/tmp/.lab_deleted
printf '일 01:00  full.tar.gz  (tar -g full.snar, 레벨 0)\n월~화      src 가 바뀌었다(파일 수정·추가·삭제)\n수 01:00  ? 차등 백업 차례\n' > backup/schedule.txt''')

b.nt('전체 백업 뒤의 변경을 모두 담는 차등 백업',
     f'`{D}/backup/full.tar.gz` 는 일요일에 `{D}/src` 를 뜬 **전체 백업**이고, 그때 상태를 기록한 스냅샷 파일이 `full.snar` 입니다(`schedule.txt`). '
     '이 팀은 복원할 때 전체 + 마지막 차등 **두 개만** 풀도록 **차등 백업**을 씁니다.\n\n'
     f'수요일 차등 백업을 `{D}/backup/diff-wed.tar.gz` 로 뜨세요. 일요일 뒤에 바뀌거나 생긴 파일이 **모두** 들어 있어야 하고, 바뀌지 않은 파일은 넣지 않습니다. '
     '전체 → 차등 순으로 복원했을 때 지금 `src` 와 같아야 하므로, **일요일 뒤에 지운 파일은 복원 결과에서도 없어야** 합니다. '
     '`full.tar.gz` 와 `full.snar` 는 **그대로** 두어야 합니다(내일 차등 백업도 같은 기준으로 떠야 합니다).',
     '`tar -g 스냅샷파일`(`--listed-incremental`)은 백업을 뜨면서 그 스냅샷 파일을 **지금 상태로 고쳐 씁니다**. 그래서 같은 파일을 계속 쓰면 증분(어제 뒤의 변경)이 됩니다. '
     '차등은 매번 레벨 0 스냅샷의 **복사본**을 주고 뜹니다. 복원은 전체를 푼 뒤 차등을 `tar -x -g /dev/null` 로 풀면 지워진 파일까지 반영됩니다.',
     f"cd {D}/backup; cat schedule.txt\n"
     "cp full.snar wed.snar\n"
     f"tar -g wed.snar -czf diff-wed.tar.gz -C {D}/src .\n"
     "tar -tzf diff-wed.tar.gz | grep -v '/$'\n"
     "sha256sum full.snar\n\n"
     "# 복원 연습: 전체 → 차등 순으로 풀고 원본과 비교한다\n"
     "mkdir -p /tmp/r && tar -xzf full.tar.gz -C /tmp/r && tar -xzf diff-wed.tar.gz -g /dev/null -C /tmp/r\n"
     f"diff -r /tmp/r {D}/src && echo same; rm -rf /tmp/r\n\n"
     "# 증분은 날마다 작지만 복원 때 전체 + 모든 증분이 다 있어야 한다. 차등은 날이 갈수록 커지지만 복원에 두 개만 있으면 된다\n"
     "# 삭제는 아카이브 안 디렉터리 목록으로 기록된다. -g /dev/null 없이 풀면 지워진 파일이 되살아난 채로 남는다",
     S1,
     [chk('diff-wed.tar.gz 에 바뀐·새 파일만 모두 들어 있다',
          f'[ "$(tar -tzf {D}/backup/diff-wed.tar.gz 2>/dev/null | grep -v "/$" | sed "s#^\\([^.]\\)#./\\1#" | sort)" = "$(cat /var/tmp/.lab_changed)" ]'),
      chk('전체 + 차등으로 복원하면 지금 src 와 같다(지운 파일 포함)',
          f't=/tmp/.ck1.$(od -An -N4 -tu4 /dev/urandom | tr -d " "); mkdir -p $t && tar -xzf {D}/backup/full.tar.gz -C $t 2>/dev/null && '
          f'tar -xzf {D}/backup/diff-wed.tar.gz -g /dev/null -C $t 2>/dev/null && [ ! -e "$t/$(cat /var/tmp/.lab_deleted)" ] && diff -r $t {D}/src >/dev/null && r=0 || r=1; rm -rf $t; exit $r'),
      chk('full.tar.gz 와 full.snar 는 그대로다',
          f'cd {D} && sha256sum -c --quiet /var/tmp/.lab_full >/dev/null 2>&1')])

# 2 블록 중복 제거 비율
S2 = prep(r'''mkdir -p repo
python3 - <<'EOF'
import os, random, hashlib
B = 4096
mon = [os.urandom(B) for _ in range(random.randint(200, 260))]
tue = list(mon)
for i in random.sample(range(len(tue)), random.randint(15, 40)): tue[i] = os.urandom(B)
tue += [os.urandom(B) for _ in range(random.randint(3, 12))]
wed = list(tue)
for i in random.sample(range(len(wed)), random.randint(15, 40)): wed[i] = os.urandom(B)
tail = os.urandom(random.randint(500, 3500))
files = {'mon.img': b''.join(mon), 'tue.img': b''.join(tue), 'wed.img': b''.join(wed) + tail}
files['thu.img'] = os.urandom(512) + files['wed.img']
seen = set(); total = 0; owner = {}
for n, d in files.items():
    for o in range(0, len(d), B):
        h = hashlib.sha256(d[o:o + B]).hexdigest(); total += 1; seen.add(h); owner.setdefault(h, set()).add(n)
    open('/srv/st/repo/' + n, 'wb').write(d)
noshare = [n for n in files if all(owner[hashlib.sha256(files[n][o:o + B]).hexdigest()] == {n} for o in range(0, len(files[n]), B))]
open('/var/tmp/.lab_dedup', 'w').write('%d %d %.2f %s\n' % (total, len(seen), total / len(seen), ' '.join(noshare)))
EOF
printf '백업 저장소: 고정 크기 4KiB 블록 단위 중복 제거(같은 내용 블록은 한 번만 저장)\n대상: repo/ 안의 이미지 4개. thu.img 는 앞에 512바이트 머리를 붙이는 다른 도구로 내보냈다.\n' > note.txt''')

b.nt('4KiB 블록 단위 중복 제거로 얼마나 줄어드나',
     f'`{D}/repo/` 에 날마다 뜬 VM 이미지 백업 네 개가 있습니다. 새 백업 저장소는 **4KiB 고정 크기 블록** 단위로 중복을 없앱니다(`note.txt`). '
     f'네 파일을 그 방식대로 나눠 세고, 결과를 `{D}/dedup.txt` 에 아래 형식으로 쓰세요.\n\n'
     '```\ntotal=전체 블록 수(파일 끝의 4KiB 가 안 되는 조각도 한 블록)\nunique=서로 다른 블록 수\nratio=total/unique (소수 둘째 자리)\n'
     'noshare=다른 파일과 겹치는 블록이 하나도 없는 파일 이름\n```',
     '`split -b 4096 파일 접두어` 로 4KiB 조각을 만들고 `sha256sum` 으로 조각마다 지문을 뽑습니다. 지문을 모두 모아 `sort | uniq` 로 서로 다른 것을 셉니다. '
     '파일마다 지문 목록을 따로 두면 다른 파일과 겹치는지 `grep -F -f` 나 `comm` 으로 볼 수 있습니다.',
     f"cd {D}; cat note.txt; rm -rf /tmp/ch; mkdir -p /tmp/ch && cd /tmp/ch\n"
     f"for f in {D}/repo/*.img; do n=$(basename $f .img); split -b 4096 -a 4 $f c.; sha256sum c.* | cut -d' ' -f1 > $n.h; rm -f c.*; done\n"
     "t=$(cat *.h | wc -l); u=$(cat *.h | sort -u | wc -l)\n"
     "ns=; for h in *.h; do sort -u $h > a.s; ls *.h | grep -vx \"$h\" | xargs cat | sort -u > b.s\n"
     "  [ -z \"$(comm -12 a.s b.s)\" ] && ns=$(basename $h .h).img; done\n"
     f"printf 'total=%s\\nunique=%s\\nratio=%s\\nnoshare=%s\\n' $t $u $(awk -v t=$t -v u=$u 'BEGIN{{printf \"%.2f\", t/u}}') $ns > {D}/dedup.txt; cat {D}/dedup.txt\n\n"
     "# thu.img 는 내용이 wed.img 와 거의 같지만 512바이트가 밀려 4KiB 경계가 모두 어긋나, 고정 크기 블록으로는 하나도 겹치지 않는다\n"
     "# 그래서 백업 도구 중에는 내용을 보고 조각 경계를 정하는(가변 길이) 방식을 쓰는 것도 있다",
     S2,
     [chk('total·unique 가 맞다',
          f'set -- $(cat /var/tmp/.lab_dedup); f={D}/dedup.txt; [ "$(sed -n "s/^total= *//p" $f | tr -d " \\r")" = "$1" ] && [ "$(sed -n "s/^unique= *//p" $f | tr -d " \\r")" = "$2" ]'),
      chk('ratio 가 맞다(소수 둘째 자리)',
          f'set -- $(cat /var/tmp/.lab_dedup); v=$(sed -n "s/^ratio= *//p" {D}/dedup.txt | tr -d " \\r"); [ -n "$v" ] && awk -v v="$v" -v e="$3" "BEGIN{{d=v-e; exit !(v ~ /^[0-9.]+$/ && d<=0.011 && d>=-0.011)}}"'),
      chk('noshare 가 맞다',
          f'set -- $(cat /var/tmp/.lab_dedup); [ "$(sed -n "s/^noshare= *//p" {D}/dedup.txt | tr -d " \\r")" = "$4" ]')])

# 3 오류 섹터 → 파일
S3 = prep(r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' '); st=$(( (r % 3 + 1) * 2048 ))
mkdir -p seed/db seed/home/mina seed/home/joon seed/etc
for f in db/ledger.db db/index.db home/mina/report.pdf home/joon/photo.jpg home/joon/notes.txt etc/app.conf db/wal.log; do
  head -c $(( ( $(od -An -N2 -tu2 /dev/urandom | tr -d ' ') % 60 + 20) * 4096 )) /dev/urandom > seed/$f; done
truncate -s 64M p.img; mkfs.ext4 -q -b 4096 -d seed p.img
truncate -s 80M disk.img; printf 'label: gpt\nstart=%s, size=64MiB, type=L, name=data\n' $st | sfdisk -q disk.img
dd if=p.img of=disk.img bs=512 seek=$st conv=notrunc 2>/dev/null
: > /var/tmp/.lab_bad; secs=
for f in $(cd seed && find . -type f | sed 's/^\.//' | shuf | head -2); do
  set -- $(debugfs -R "blocks $f" p.img 2>/dev/null); shift $(( $(od -An -N1 -tu1 /dev/urandom | tr -d ' ') % $# ))
  secs="$secs $((st + $1 * 8 + $(od -An -N1 -tu1 /dev/urandom | tr -d ' ') % 8))"; echo $f >> /var/tmp/.lab_bad; done
fb=$(debugfs -R "ffb 1 12000" p.img 2>/dev/null | sed -n 's/.*: *\([0-9]*\).*/\1/p'); secs="$secs $((st + fb * 8 + 3))"
sort -o /var/tmp/.lab_bad /var/tmp/.lab_bad; rm -rf seed p.img
t=100000; for s in $secs $(echo $secs | tr ' ' '\n' | shuf | head -1); do t=$((t + 37)); for k in 1 2; do
  echo "[$t.$((k*211))] sd 2:0:0:0: [sdb] tag#$k FAILED Result: hostbyte=DID_OK driverbyte=DRIVER_OK"
  echo "[$t.$((k*211+5))] blk_update_request: critical medium error, dev sdb, sector $s op 0x0:(READ) flags 0x0 phys_seg 1 prio class 0"; done; done > kern.log
echo "[$((t+60)).100] EXT4-fs (sdc1): mounted filesystem with ordered data mode" >> kern.log''')

b.nt('커널 로그의 오류 섹터가 망가뜨린 파일 찾기',
     f'데이터 디스크 `sdb` 에서 읽기 오류가 났습니다. 커널 로그는 `{D}/kern.log`, 그 디스크의 이미지는 `{D}/disk.img`(GPT, 첫 파티션이 ext4) 입니다. '
     '로그의 섹터 번호는 **디스크 맨 앞부터** 센 512바이트 섹터입니다.\n\n'
     f'오류 섹터에 데이터가 있던 **파일의 경로**(파일시스템 안 경로, 예: `/etc/app.conf`)를 한 줄에 하나씩 `{D}/damaged.txt` 에 쓰세요. '
     '어느 파일에도 쓰이지 않은 자리의 오류는 복원할 파일이 없으므로 적지 않습니다.',
     '`sfdisk -d` 로 파티션 시작 섹터를, `dumpe2fs -h` 로 블록 크기를 봅니다. 파일시스템 블록 번호 = (섹터 − 파티션 시작) × 512 ÷ 블록 크기(나머지는 버림). '
     '`debugfs -R "icheck 블록"` 은 그 블록을 쓰는 inode 를, `debugfs -R "ncheck inode"` 는 inode 의 경로를 알려 줍니다. '
     'debugfs 는 `"disk.img?offset=바이트"` 처럼 파티션 시작 위치를 주고 열 수 있습니다(또는 dd 로 파티션만 떼어 냅니다).',
     f"cd {D}; grep -o 'sector [0-9]*' kern.log | sort -u\n"
     "st=$(sfdisk -d disk.img | sed -n 's/^disk.img1 : start= *\\([0-9]*\\),.*/\\1/p'); img=\"disk.img?offset=$((st * 512))\"\n"
     "bs=$(dumpe2fs -h \"$img\" 2>/dev/null | sed -n 's/^Block size: *//p'); echo start=$st bs=$bs\n"
     ": > damaged.txt\nfor s in $(grep -o 'sector [0-9]*' kern.log | cut -d' ' -f2 | sort -u); do\n"
     "  blk=$(( (s - st) * 512 / bs ))\n"
     "  ino=$(debugfs -R \"icheck $blk\" \"$img\" 2>/dev/null | awk -v b=$blk '$1==b && $2 ~ /^[0-9]+$/ {print $2}')\n"
     "  echo \"sector $s -> block $blk -> inode ${ino:-없음}\"\n"
     "  [ -n \"$ino\" ] && debugfs -R \"ncheck $ino\" \"$img\" 2>/dev/null | awk -v i=$ino '$1==i {print $2}' >> damaged.txt\ndone\n"
     "sort -u -o damaged.txt damaged.txt; cat damaged.txt\n\n"
     "# 파티션 시작을 빼지 않으면 엉뚱한 블록을 보게 된다. 같은 섹터가 여러 번 찍히는 건 재시도 때문이라 한 번만 센다\n"
     "# 운영에서는 이 목록의 파일을 백업에서 되살리고, 디스크는 SMART 를 보고 교체를 정한다",
     S3,
     [chk('damaged.txt 가 망가진 파일 목록과 같다',
          f'[ -f {D}/damaged.txt ] && [ "$(tr -d " \\r" < {D}/damaged.txt | tr -s / | grep . | sort -u)" = "$(cat /var/tmp/.lab_bad)" ]')])

# 4 멀티파트 ETag
S4 = prep(r'''mkdir -p dl; P=8388608
etag() { s=$(stat -c %s "$1"); if [ $s -le $P ]; then md5sum "$1" | cut -d' ' -f1; else
  t=/tmp/.et$$; mkdir -p $t; split -b $P "$1" $t/p.; n=$(ls $t | wc -l)
  echo "$(for p in $t/p.*; do md5sum $p | cut -d' ' -f1; done | tr -d '\n' | xxd -r -p | md5sum | cut -d' ' -f1)-$n"; rm -rf $t; fi; }
rn() { od -An -N4 -tu4 /dev/urandom | tr -d ' '; }
for k in app-config.tar.gz:s db-2026-12-14.dump:m media-2026-12-14.tar:m logs-2026-12-14.tar.gz:m schema.sql:s; do
  n=${k%:*}; if [ ${k#*:} = s ]; then sz=$(( $(rn) % 3000000 + 500000 )); else sz=$(( $(rn) % 12000000 + 9000000 )); fi
  head -c $sz /dev/urandom > dl/$n; printf '%-26s %9s  "%s"\n' $n $sz $(etag dl/$n) >> objects.txt; done
flip() { python3 -c 'import os,sys; f=open(sys.argv[1],"r+b"); n=os.path.getsize(sys.argv[1]); o=int.from_bytes(os.urandom(4),"big")%n; f.seek(o); c=f.read(1)[0]; f.seek(o); f.write(bytes([(c+1)%256]))' $1; echo ${1#dl/}; }
{ flip dl/$(echo app-config.tar.gz schema.sql | tr ' ' '\n' | shuf | head -1)
  for n in $(echo db-2026-12-14.dump media-2026-12-14.tar logs-2026-12-14.tar.gz | tr ' ' '\n' | shuf | head -$(( $(rn) % 2 + 1 ))); do flip dl/$n; done; } | sort > /var/tmp/.lab_broken
sed -i '1i # 버킷 backup-prod 목록(이름, 바이트, ETag). 올린 도구는 8MiB(8388608바이트)보다 큰 파일을 8MiB 조각으로 나눠 올렸다' objects.txt''')

b.nt('멀티파트 ETag 로 받은 파일이 온전한지 가리기',
     f'오브젝트 스토리지 버킷에서 백업 파일 다섯 개를 `{D}/dl/` 로 받았습니다. 버킷 목록 `{D}/objects.txt` 에 각 객체의 크기와 **ETag** 가 있습니다. '
     f'받는 중 내용이 바뀐 파일을 가려 그 **파일 이름**을 한 줄에 하나씩 `{D}/broken.txt` 에 쓰세요.\n\n'
     '`md5sum` 결과를 ETag 와 그냥 비교하면 일부는 맞지 않습니다. ETag 끝에 `-숫자` 가 붙은 객체는 여러 조각으로 나눠 올린(멀티파트) 것입니다.',
     '한 번에 올린 객체의 ETag 는 보통(암호화 방식에 따라 다를 수 있음) 파일 전체의 MD5 입니다. 멀티파트로 올린 객체는 **조각마다 MD5 를 구해 그 16바이트 값들을 이어 붙인 것의 MD5** 뒤에 `-조각 수` 를 붙입니다. '
     '`split -b 8M` 으로 같은 크기로 나누고, 조각 MD5(16진수)를 이어 `xxd -r -p` 로 바이트로 바꾼 뒤 `md5sum` 합니다. '
     '그래서 같은 파일이라도 조각 크기를 다르게 올리면 ETag 가 달라집니다.',
     f"cd {D}; cat objects.txt; : > broken.txt\n"
     "grep -v '^#' objects.txt | while read n sz e; do e=$(echo $e | tr -d '\"')\n"
     "  case $e in\n"
     "    *-*) rm -rf /tmp/pp; mkdir /tmp/pp; split -b 8M dl/$n /tmp/pp/p.\n"
     "         c=$(for p in /tmp/pp/p.*; do md5sum $p | cut -d' ' -f1; done | tr -d '\\n' | xxd -r -p | md5sum | cut -d' ' -f1)-$(ls /tmp/pp | wc -l) ;;\n"
     "    *) c=$(md5sum dl/$n | cut -d' ' -f1) ;;\n"
     "  esac\n"
     "  if [ \"$c\" = \"$e\" ]; then echo \"OK  $n\"; else echo \"BAD $n\"; echo $n >> broken.txt; fi\ndone\n"
     "cat broken.txt\n\n"
     "# 조각 수는 ETag 끝(-3)에서 바로 읽힌다. 올린 도구의 조각 크기를 모르면 크기÷조각 수 근처의 MiB 값을 넣어 맞춰 보는 수밖에 없다\n"
     "# 받는 쪽 검증을 확실히 하려면 올릴 때 SHA-256 같은 체크섬을 따로 남겨 두는 편이 낫다",
     S4,
     [chk('broken.txt 가 망가진 파일 목록과 같다',
          f'[ -f {D}/broken.txt ] && [ "$(tr -d " \\r" < {D}/broken.txt | sed "s#^dl/##" | grep . | sort -u)" = "$(cat /var/tmp/.lab_broken)" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    3: EX + '''cd /srv/st

# 오류가 난 섹터. 같은 섹터가 여러 번 찍히니 한 번씩만 본다
grep -o 'sector [0-9]*' kern.log | sort -u

# 파티션이 시작하는 섹터를 보고, 그 위치부터 파티션만 떼어 낸다
sfdisk -d disk.img
dd if=disk.img of=/tmp/part.img bs=512 skip=6144
dumpe2fs -h /tmp/part.img | grep 'Block size'

# 섹터마다 파일시스템 블록 번호를 구한다. (섹터 - 시작) x 512 / 블록 크기
echo $(( (23412 - 6144) * 512 / 4096 ))

# 블록 -> inode -> 경로 순서로 찾는다. block not found 면 아무 파일도 쓰지 않는 자리다
debugfs -R "icheck 2158" /tmp/part.img
debugfs -R "ncheck 14" /tmp/part.img

# 나머지 섹터도 같은 방법으로 찾아 경로를 적는다
printf '%s\\n' /db/ledger.db /db/wal.log > damaged.txt

# 파티션 시작을 빼지 않으면 엉뚱한 블록을 보게 된다. 같은 섹터가 여러 번 찍히는 건 재시도 때문이라 한 번만 센다
# 운영에서는 이 목록의 파일을 백업에서 되살리고, 디스크는 SMART 를 보고 교체를 정한다''',
    4: EX + '''cd /srv/st
cat objects.txt

# ETag 에 -숫자 가 없는 파일은 MD5 를 그대로 비교한다
md5sum dl/app-config.tar.gz dl/schema.sql

# -숫자 가 붙은 파일은 8MiB 조각마다 MD5 를 구하고, 그 값들을 바이트로 이어 붙여 다시 MD5 를 구한다
for f in dl/*.dump dl/media* dl/logs*; do echo $f; split -b 8M --filter=md5sum $f | cut -c1-32 | xxd -r -p | md5sum; done

# 목록의 ETag 와 다른 파일을 적는다
printf '%s\\n' app-config.tar.gz media-2026-12-14.tar logs-2026-12-14.tar.gz > broken.txt

# 조각 수는 ETag 끝(-3)에서 바로 읽힌다. 올린 도구의 조각 크기를 모르면 크기÷조각 수 근처의 MiB 값을 넣어 맞춰 보는 수밖에 없다
# 받는 쪽 검증을 확실히 하려면 올릴 때 SHA-256 같은 체크섬을 따로 남겨 두는 편이 낫다''',
})

if __name__ == '__main__':
    preview(b)
