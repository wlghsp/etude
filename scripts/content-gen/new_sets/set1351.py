import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1351: 스토리지 단원 21 쉬운 실습 — 퀴즈 410(lvcreate·lvextend·lvreduce)·442(lvcreate -l %FREE·%VG)·411(vgcreate·pvmove·vgreduce) 바로 뒤, 실습 580 앞에 둔다.
# 근거: 2026-12-16 Jiho "분야별로 실습 세트들의 빈틈 채우기 작업 하자 아직 공개안한 분야들이 빈틈 작업 한적은 없으니". 규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조".
#   세 퀴즈에서 배운 %FREE·%VG, lvextend 의 +·-r, lvreduce 전에 파일시스템 먼저, pvmove 대상, vgreduce 를 현장 출력·보관본을 읽고 명령을 적어 손으로 해 본다.
# 샌드박스 linux: lvm2·device-mapper 가 없어(비특권) 실행할 수 없다. 580·1013 처럼 vgdisplay·lvs·df·pvs 출력 사본과 vgcfgbackup 파일을 읽고,
#   값을 계산하거나 실행할 명령을 파일에 적는다. 값·장치 이름·VG 배치는 매번 바뀌고 기대값은 /var/tmp/.lab_* 에 둔다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다).
#   명령 적기 문제는 sudo, 짧은 옵션 묶음(-rL), --size=·--resizefs, 세 가지 LV 경로(/dev/vg/lv, vg/lv, /dev/mapper/vg-lv), 절대·상대 크기, 줄 끝 역슬래시를 받는다.
#   %FREE·%VG 는 나누어떨어지게 만들어 반올림 방식(확인하지 않음)에 답이 기대지 않게 했다.
# 겹침 점검(분야 전체 실습 제목 + new_sets·migrations 를 lvcreate, %FREE, %VG, lvextend, -r, resizefs, lvreduce, resize2fs, pvmove, vgreduce, pv_used,
#   vgcfgbackup, allocatable, 익스텐트·줄이기·옮기기·빼기 로 grep):
#   580(vgs VFree·pvs PFree 0 인 PV·스냅샷 무효·mdstat, 9 는 -r 빈칸), 598(누락 PV·비활성 LV), 1013(보관본 고르기·mdadm.conf·Events, 4 는 GiB 를 PE 크기로 나눈 lvextend -l 익스텐트 수와 yes/no),
#   537(리눅스 분야: pvs 여유 PV·VFree 계산·-r 빈칸·resize2fs 로 이미지 늘리기), 578:6·1045:5(resize2fs 로 이미지 줄이기 — 그래서 여기서는 손으로 줄이지 않고 lvreduce 와의 크기·순서만 본다),
#   1038:7(XFS 는 줄일 수 없다 퀴즈). 겹치지 않게:
#   1 %FREE 와 %VG 가 받는 익스텐트 수와 %VG 가 남은 공간에 들어가는지(1013:4 는 GiB→익스텐트), 2 df 의 장치로 /data 뒤의 LV 를 찾아 lvextend -r 한 줄,
#   3 lvreduce 전에 줄일 resize2fs 크기와 순서(또는 lvreduce -r), 4 pvs -o +pv_used 로 pvmove 대상이 될 수 있는 PV(같은 VG·할당 가능·여유 ≥ 옮길 양),
#   5 vgcfgbackup 파일에서 어느 LV 도 쓰지 않는 PV(vgreduce 로 바로 뺄 수 있는 것).
# 채점은 dash, 줄 끝 역슬래시는 joined() 로 받는다.

L = '/srv/lvm'
PREP = 'set -e\nrm -rf /srv/lvm /tmp/*.txt /var/tmp/.lab_*; mkdir -p /srv/lvm/backup\n'


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


def setup(body):
    return put('/var/tmp/.s.sh', PREP + body) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


def lines_eq(f, ans):
    """빈 줄을 빼고, 줄마다 앞뒤 공백을 지운 목록이 기대값과 같다(순서 무관)"""
    return (f'[ -s /var/tmp/{ans} ] && [ -f {f} ] && [ "$(grep -v "^[[:space:]]*$" {f} | sed "s/^[[:space:]]*//; s/[[:space:]]*$//" | sort -u)" = "$(sort -u /var/tmp/{ans})" ] '
            f'&& [ "$(grep -cv "^[[:space:]]*$" {f})" = "$(sort -u /var/tmp/{ans} | wc -l)" ]')


# 명령 줄을 읽는 awk 함수들. 크기 값은 MiB 로 바꾼다(단위가 없으면 LVM 기본 단위인 MiB, resize2fs 는 단위를 요구).
AWK = r'''
function mib(v, dflt,   u, n) { u = substr(v, length(v)); n = substr(v, 1, length(v) - 1);
  if (u ~ /[gG]/ && n ~ /^[0-9]+(\.[0-9]+)?$/) return n * 1024;
  if (u ~ /[mM]/ && n ~ /^[0-9]+(\.[0-9]+)?$/) return n + 0;
  if (dflt && v ~ /^[0-9]+(\.[0-9]+)?$/) return v + 0;
  return -1 }
function parse(line,   t, n, i, x) { n = split(line, t, /[ \t]+/); i = 1; if (t[i] == "") i++; if (t[i] == "sudo") i++;
  CMD = t[i]; SIZE = ""; R = 0; NPOS = 0; delete POS;
  for (i++; i <= n; i++) { x = t[i]; if (x == "") continue;
    if (x == "-L" || x == "--size") { SIZE = t[++i]; continue }
    if (x ~ /^--size=/) { SIZE = substr(x, 8); continue }
    if (x == "--resizefs" || x == "--resizefs=y") { R = 1; continue }
    if (x ~ /^-L[-+0-9]/) { SIZE = substr(x, 3); continue }
    if (x ~ /^-[a-zA-Z]+$/) { if (x ~ /r/) R = 1; if (x ~ /L$/) SIZE = t[++i]; continue }
    if (x ~ /^-/) continue;
    POS[++NPOS] = x } }
function lvok(x, vg, lv) { return x == "/dev/" vg "/" lv || x == vg "/" lv || x == "/dev/mapper/" vg "-" lv }
function devok(x, vg, lv) { return x == "/dev/" vg "/" lv || x == "/dev/mapper/" vg "-" lv }
'''.strip().replace('\n', ' ')
ONE = lambda f: chk('주석이 아닌 명령이 한 줄이다', f'[ "$(grep -cvE "^[[:space:]]*(#|$)" {f})" = 1 ]')

# 1: vgdisplay. 두 lvcreate 계획
S1 = setup(r'''PE=$(shuf -n1 -e 4 8 16 32); TOT=$(( (1500 + RANDOM % 8000) * 10 ))
FREE=$(( TOT / 10 * (10 + RANDOM % 55) / 100 * 10 )); [ $FREE -gt 0 ]
A=$(( FREE * 6 / 10 )); V=$(( TOT * 3 / 10 )); if [ $V -le $FREE ]; then F=yes; else F=no; fi
printf '%s\n%s\n%s\n' $A $V $F > /var/tmp/.lab_ans
awk -v pe=$PE -v tot=$TOT -v free=$FREE 'BEGIN {
  printf "  --- Volume group ---\n  VG Name               vgdata\n  System ID\n  Format                lvm2\n  Metadata Areas        3\n  Metadata Sequence No  27\n  VG Access             read/write\n  VG Status             resizable\n  MAX LV                0\n  Cur LV                4\n  Open LV               4\n  Max PV                0\n  Cur PV                3\n  Act PV                3\n";
  printf "  VG Size               %.2f GiB\n  PE Size               %.2f MiB\n  Total PE              %d\n  Alloc PE / Size       %d / %.2f GiB\n  Free  PE / Size       %d / %.2f GiB\n  VG UUID               q3Tz8e-Wk1P-7bQx-Hd2a-Lm9C-Rf4s-0aYv1N\n",
    tot * pe / 1024, pe, tot, tot - free, (tot - free) * pe / 1024, free, free * pe / 1024 }' > /srv/lvm/vgdisplay.txt
cat > /srv/lvm/plan.txt <<'EOF'
[LV 추가 계획] vgdata 에 아래 둘 가운데 하나를 만들 예정입니다(어느 쪽을 쓸지 정하려고 크기를 비교합니다).
안 1) lvcreate -l 60%FREE -n lv_cache vgdata
안 2) lvcreate -l 30%VG   -n lv_cache vgdata
EOF
''')

# 2: /data 를 전체 T GiB 로. 같은 이름 lv_data 가 두 VG 에 있다
S2 = setup(r'''if [ $(( RANDOM % 2 )) = 0 ]; then DV=vgapp; OV=vgdb; OM=/var/lib/pgsql; else DV=vgdb; OV=vgapp; OM=/srv/www; fi
CUR=$(( (6 + RANDOM % 20) * 10 )); ADD=$(( (1 + RANDOM % 8) * 10 )); T=$(( CUR + ADD )); OCUR=$(( (6 + RANDOM % 20) * 10 + 5 ))
FT=$(shuf -n1 -e ext4 xfs)
echo "$DV lv_data $CUR $T" > /var/tmp/.lab_q2
{
  printf '  %-8s %-6s %-10s %8s\n' LV VG Attr LSize
  for v in vgapp vgdb; do
    if [ $v = $DV ]; then s=$CUR; else s=$OCUR; fi
    printf '  %-8s %-6s %-10s %8s\n' lv_data $v -wi-ao---- "$s.00g"
    if [ $v = vgapp ]; then printf '  %-8s %-6s %-10s %8s\n' lv_logs vgapp -wi-ao---- 20.00g; fi
  done
} > /srv/lvm/lvs.txt
{
  printf '  %-6s %3s %3s %3s %-6s %8s %8s\n' VG '#PV' '#LV' '#SN' Attr VSize VFree
  for v in vgapp vgdb; do printf '  %-6s %3s %3s %3s %-6s %8s %8s\n' $v 2 $([ $v = vgapp ] && echo 2 || echo 1) 0 wz--n- "$(( 400 + RANDOM % 100 )).00g" "$(( ADD + 40 + RANDOM % 60 )).00g"; done
} > /srv/lvm/vgs.txt
U=$(( CUR - 3 )); [ $FT = xfs ] && U=$(( CUR - 1 ))
{
  printf '%-27s %-5s %5s %5s %5s %4s %s\n' Filesystem Type Size Used Avail Use% 'Mounted on'
  printf '%-27s %-5s %5s %5s %5s %4s %s\n' /dev/sda2 ext4 49G 12G 35G 26% /
  printf '%-27s %-5s %5s %5s %5s %4s %s\n' /dev/mapper/$DV-lv_data $FT ${U}G $(( U - 1 ))G 1.0G 99% /data
  printf '%-27s %-5s %5s %5s %5s %4s %s\n' /dev/mapper/$OV-lv_data ext4 $(( OCUR - 3 ))G $(( OCUR / 2 ))G $(( OCUR / 2 - 3 ))G 50% $OM
  printf '%-27s %-5s %5s %5s %5s %4s %s\n' /dev/mapper/vgapp-lv_logs ext4 20G 7.1G 12G 38% /var/log/app
} > /srv/lvm/df-hT.txt
cat > /srv/lvm/ticket.txt <<EOF
[요청] /data 가 가득 찼습니다. /data 를 전체 ${T}GiB 가 되게 늘려 주세요. 서비스는 멈추지 않고, 파일시스템도 함께 늘려야 합니다.
EOF
''')

# 3: /home(lv_home, ext4)을 N GiB 로 줄인다
S3 = setup(r'''CUR=$(( (15 + RANDOM % 16) * 10 )); U=$(( CUR * (15 + RANDOM % 20) / 100 )); N=$(( (U + 15 + RANDOM % 20) / 10 * 10 ))
[ $N -lt $CUR ] && [ $N -gt $U ]
echo "vg0 lv_home $CUR $N $U" > /var/tmp/.lab_q3
{
  printf '  %-8s %-3s %-10s %8s\n' LV VG Attr LSize
  printf '  %-8s %-3s %-10s %8s\n' lv_home vg0 -wi-ao---- "$CUR.00g"
  printf '  %-8s %-3s %-10s %8s\n' lv_root vg0 -wi-ao---- 40.00g
  printf '  %-8s %-3s %-10s %8s\n' lv_var vg0 -wi-ao---- 60.00g
} > /srv/lvm/lvs.txt
{
  printf '%-25s %-5s %5s %5s %5s %4s %s\n' Filesystem Type Size Used Avail Use% 'Mounted on'
  printf '%-25s %-5s %5s %5s %5s %4s %s\n' /dev/mapper/vg0-lv_root ext4 40G 9.8G 28G 27% /
  printf '%-25s %-5s %5s %5s %5s %4s %s\n' /dev/mapper/vg0-lv_var ext4 59G 21G 35G 38% /var
  printf '%-25s %-5s %5s %5s %5s %4s %s\n' /dev/mapper/vg0-lv_home ext4 $(( CUR - 3 ))G ${U}G $(( CUR - 3 - U - CUR / 20 ))G $(( U * 100 / (CUR - 3) + 1 ))% /home
} > /srv/lvm/df-hT.txt
cat > /srv/lvm/ticket.txt <<EOF
[요청] vg0 에 공간을 돌려받으려고 /home(lv_home, ext4)을 ${N}GiB 로 줄입니다.
작업 시간에 /home 은 마운트를 내리고 e2fsck -f 로 점검해 둡니다.
EOF
''')

# 4: pvs -o +pv_used. 비울 PV 하나와 대상 후보들
S4 = setup(r'''set -- $(shuf -e sdb sdc sdd sde sdf sdg)
SRC=$1; G1=$2; SHORT=$3; NOALLOC=$4; OTHER=$5; MAYBE=$6
S=$(( 150 + RANDOM % 200 ))
: > /var/tmp/.lab_rows
row() { echo "$1 $2 $3 $4 $5" >> /var/tmp/.lab_rows; }
row $SRC vgdata a-- 500 $(( 500 - S ))
row $G1 vgdata a-- 500 $(( S + RANDOM % (500 - S + 1) ))
row $SHORT vgdata a-- 500 $(( S - 5 - RANDOM % 25 ))
row $NOALLOC vgdata --- 1000 $(( 700 + RANDOM % 200 ))
row $OTHER vgbak a-- 1000 $(( 800 + RANDOM % 150 ))
if [ $(( RANDOM % 2 )) = 0 ]; then MF=$(( S + RANDOM % 100 )); else MF=$(( S - 40 - RANDOM % 60 )); fi
row $MAYBE vgdata a-- 500 $MF
echo "$SRC" > /var/tmp/.lab_src
awk -v s=$S -v src=$SRC '$1 != src && $2 == "vgdata" && $3 ~ /^a/ && $5 >= s {print "/dev/" $1}' /var/tmp/.lab_rows | sort > /var/tmp/.lab_ans
[ -s /var/tmp/.lab_ans ]
{
  printf '  %-9s %-6s %-4s %-4s %8s %8s %8s\n' PV VG Fmt Attr PSize PFree Used
  sort /var/tmp/.lab_rows | awk '{printf "  %-9s %-6s %-4s %-4s %8s %8s %8s\n", "/dev/" $1, $2, "lvm2", $3, $4 ".00g", $5 ".00g", ($4 - $5) ".00g"}'
} > /srv/lvm/pvs-used.txt
rm -f /var/tmp/.lab_rows
cat > /srv/lvm/ticket.txt <<EOF
[요청] /dev/$SRC 를 교체하려고 vgdata 에서 뺍니다. 먼저 pvmove /dev/$SRC /dev/대상 처럼 대상 PV 하나를 정해 데이터를 통째로 옮길 계획입니다.
EOF
''')

# 5: vgcfgbackup 파일. 어느 LV 도 쓰지 않는 PV 찾기
S5 = setup(r'''set -- $(shuf -e sdb sdc sdd sde sdf); D0=$1; D1=$2; D2=$3; D3=$4; D4=$5
set -- $(shuf -e 0 1 2 3 4); U1=$1; U2=$2; U3=$3; U4=$4; U5=$5
K=$(( 3 + RANDOM % 2 ))
if [ $K = 4 ]; then LOGPV=$U4; UNUSED="$U5"; else LOGPV=$U1; UNUSED="$U4 $U5"; fi
: > /var/tmp/.lab_ans
for i in $UNUSED; do eval "echo /dev/\$D$i" >> /var/tmp/.lab_ans; done
sort -o /var/tmp/.lab_ans /var/tmp/.lab_ans
awk -v d="$D0 $D1 $D2 $D3 $D4" -v a=$U1 -v b=$U2 -v c=$U3 -v lg=$LOGPV -v lgs=$([ $K = 4 ] && echo 0 || echo 12800) '
function rs(k,   s, i) { s = ""; for (i = 0; i < k; i++) s = s substr("ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz0123456789", int(rand() * 58) + 1, 1); return s }
function id() { return rs(6) "-" rs(4) "-" rs(4) "-" rs(4) "-" rs(4) "-" rs(4) "-" rs(6) }
function seg(n, start, cnt, pv, pe) { printf "\n\t\t\tsegment%d {\n\t\t\t\tstart_extent = %d\n\t\t\t\textent_count = %d\t# %.6g Gigabytes\n\n\t\t\t\ttype = \"striped\"\n\t\t\t\tstripe_count = 1\t# linear\n\n\t\t\t\tstripes = [\n\t\t\t\t\t\"pv%d\", %d\n\t\t\t\t]\n\t\t\t}\n", n, start, cnt, cnt * 4 / 1024, pv, pe }
function lvh(name, nseg) { printf "\n\t\t%s {\n\t\t\tid = \"%s\"\n\t\t\tstatus = [\"READ\", \"WRITE\", \"VISIBLE\"]\n\t\t\tflags = []\n\t\t\tcreation_time = 1796000000\t# 2026-11-30 09:33:20 +0900\n\t\t\tcreation_host = \"stor01\"\n\t\t\tsegment_count = %d\n", name, id(), nseg }
BEGIN { srand(); split(d, D, " ");
  printf "# Generated by LVM2 version 2.03.16(2) (2022-05-18): Tue Dec 15 10:12:33 2026\n\ncontents = \"Text Format Volume Group\"\nversion = 1\n\ndescription = \"Created *after* executing '\''lvextend -L +30G vgdata/lv_db'\''\"\n\ncreation_host = \"stor01\"\t# Linux stor01 5.15.0-91-generic #101-Ubuntu SMP x86_64\ncreation_time = 1797300753\t# Tue Dec 15 10:12:33 2026\n\n";
  printf "vgdata {\n\tid = \"%s\"\n\tseqno = 31\n\tformat = \"lvm2\"\n\tstatus = [\"RESIZEABLE\", \"READ\", \"WRITE\"]\n\tflags = []\n\textent_size = 8192\t# 4 Megabytes\n\tmax_lv = 0\n\tmax_pv = 0\n\tmetadata_copies = 0\n\n\tphysical_volumes {\n", id();
  for (i = 0; i < 5; i++) printf "\n\t\tpv%d {\n\t\t\tid = \"%s\"\n\t\t\tdevice = \"/dev/%s\"\t# Hint only\n\n\t\t\tstatus = [\"ALLOCATABLE\"]\n\t\t\tflags = []\n\t\t\tdev_size = 209715200\t# 100 Gigabytes\n\t\t\tpe_start = 2048\n\t\t\tpe_count = 25599\t# 99.9961 Gigabytes\n\t\t}\n", i, id(), D[i + 1];
  printf "\t}\n\n\tlogical_volumes {\n";
  lvh("lv_app", 1); seg(1, 0, 12800, a, 0); printf "\t\t}\n";
  lvh("lv_db", 2); seg(1, 0, 25599, b, 0); seg(2, 25599, 7680, c, 0); printf "\t\t}\n";
  lvh("lv_logs", 1); seg(1, 0, 5120, lg, lgs); printf "\t\t}\n";
  printf "\t}\n\n}\n" }' > /srv/lvm/backup/vgdata
''')

b = SetBuilder(1351, 'LVM 명령을 출력 보고 정하기: %FREE 와 %VG 가 받는 익스텐트, /data 를 늘리는 lvextend -r, lvreduce 전에 줄일 크기, pvmove 로 옮길 곳, vgreduce 로 뺄 PV',
               '앞 퀴즈에서 배운 lvcreate·lvextend·lvreduce·pvmove·vgreduce 를 실제 서버의 출력과 메타데이터 보관 파일을 보고 정해 봅니다. '
               '이 실습 환경에는 LVM 이 없어서, 현장에서 모은 vgdisplay·lvs·df·pvs 출력과 vgcfgbackup 파일을 읽고 값을 계산하거나 실행할 명령을 파일에 적습니다.',
               'linux', '스토리지', 21, 631, '🧱',
               [{"title": "lvcreate(8)", "url": "https://man7.org/linux/man-pages/man8/lvcreate.8.html"},
                {"title": "lvextend(8)", "url": "https://man7.org/linux/man-pages/man8/lvextend.8.html"},
                {"title": "lvreduce(8)", "url": "https://man7.org/linux/man-pages/man8/lvreduce.8.html"},
                {"title": "pvmove(8)", "url": "https://man7.org/linux/man-pages/man8/pvmove.8.html"},
                {"title": "vgcfgbackup(8)", "url": "https://man7.org/linux/man-pages/man8/vgcfgbackup.8.html"}], 1351)
b.use_case = 'LV 를 만들거나 늘리고 줄일 크기를 정할 때, 디스크를 바꾸려고 PV 를 비우고 VG 에서 뺄 때 출력만 보고 안전한 명령을 고를 수 있어요.'

# 1
b.nt('%FREE 와 %VG 가 받는 익스텐트 세기',
     f'`{L}/plan.txt` 에 vgdata 에 LV 를 만드는 두 안이 있고, 지금 VG 상태는 `{L}/vgdisplay.txt`(`vgdisplay vgdata` 출력)에 있습니다. '
     '`-l` 은 크기를 익스텐트(PE) 개수로 주는 옵션이고, `%FREE` 는 VG 에 남은 익스텐트의, `%VG` 는 VG 전체 익스텐트의 비율입니다.\n\n'
     '`/tmp/extents.txt` 에 세 줄을 쓰세요(지금 상태에서 각 안을 따로 실행한다고 봅니다).\n'
     '1. 안 1 이 만들 LV 의 익스텐트 수\n2. 안 2 가 만들려는 LV 의 익스텐트 수\n3. 안 2 를 지금 실행하면 남은 공간에 들어가는지: `yes` 또는 `no`',
     'vgdisplay 의 Total PE 가 VG 전체, Free PE 가 남은 익스텐트 수입니다. 이번 값은 나누어떨어집니다.',
     f"cat {L}/plan.txt\ngrep -E 'Total PE|Free  PE' {L}/vgdisplay.txt\n"
     f"awk '/Total PE/ {{t = $3}} /Free  PE/ {{f = $5}} END {{a = f * 60 / 100; v = t * 30 / 100; print a; print v; print (v <= f ? \"yes\" : \"no\")}}' {L}/vgdisplay.txt > /tmp/extents.txt\n"
     "cat /tmp/extents.txt\n\n"
     "# %FREE 는 남은 공간만, %VG 는 이미 쓴 공간까지 포함한 VG 전체가 기준이다. 그래서 %VG 는 남은 공간보다 클 수 있고, 그러면 남은 공간이 모자라 lvcreate 가 거부한다.\n"
     "# 익스텐트 수에 PE Size 를 곱하면 LV 크기다",
     S1,
     [chk('/tmp/extents.txt 가 세 줄이다', '[ "$(grep -c . /tmp/extents.txt)" = 3 ]'),
      chk('안 1 의 익스텐트 수가 맞다', '[ "$(grep . /tmp/extents.txt | sed -n 1p | tr -d " \\t")" = "$(sed -n 1p /var/tmp/.lab_ans)" ]'),
      chk('안 2 의 익스텐트 수가 맞다', '[ "$(grep . /tmp/extents.txt | sed -n 2p | tr -d " \\t")" = "$(sed -n 2p /var/tmp/.lab_ans)" ]'),
      chk('안 2 가 들어가는지 판단이 맞다', '[ "$(grep . /tmp/extents.txt | sed -n 3p | tr -d " \\t" | tr A-Z a-z)" = "$(sed -n 3p /var/tmp/.lab_ans)" ]')])

# 2
F2 = '/tmp/extend.txt'
b.nt('/data 뒤의 LV 를 찾아 파일시스템까지 늘리기',
     f'`{L}/ticket.txt` 의 요청을 처리할 `lvextend` 명령 한 줄을 `{F2}` 에 적으세요. 서버 출력은 `{L}/df-hT.txt`(`df -hT`), `{L}/lvs.txt`(`lvs`), `{L}/vgs.txt`(`vgs`)에 있습니다. '
     '이 환경에는 LVM 이 없어 실행하지 않고 적기만 합니다.\n\n'
     '- 크기는 `-L` 로 주세요(`-L +10G` 는 지금보다 10GiB 더, `-L 100G` 는 전체 100GiB).\n'
     '- LV 는 `/dev/VG/LV` 나 `VG/LV` 꼴로 씁니다. df 의 `/dev/mapper/VG-LV` 가 같은 LV 입니다.',
     'df 의 장치 이름에 VG 와 LV 이름이 들어 있습니다. 같은 LV 이름이 여러 VG 에 있을 수 있으니 VG 까지 맞추세요. 지금 크기는 lvs 의 LSize 입니다. '
     '파일시스템도 함께 늘리는 옵션은 앞 퀴즈에서 봤습니다.',
     f"cat {L}/ticket.txt {L}/df-hT.txt {L}/lvs.txt {L}/vgs.txt\n"
     f"DEV=$(awk '$NF == \"/data\" {{print $1}}' {L}/df-hT.txt); VG=$(echo $DEV | sed 's|/dev/mapper/||; s|-.*||')\n"
     f"T=$(grep -o '[0-9]*GiB' {L}/ticket.txt | tr -d GiB)\n"
     f"echo \"lvextend -r -L ${{T}}G /dev/$VG/lv_data\" > {F2}\ncat {F2}\n\n"
     "# -r(--resizefs)는 LV 를 늘린 뒤 그 위의 파일시스템도 늘린다(ext4 는 resize2fs, xfs 는 xfs_growfs). 마운트한 채로 늘릴 수 있다.\n"
     "# -L +NG 는 지금보다 N 더, -L NG 는 전체 N 이다. + 를 빠뜨리고 늘릴 양만 적으면 지금보다 작은 크기라 lvextend 가 거부한다",
     S2,
     joined(F2, [ONE(F2),
      chk('파일시스템까지 늘리는 lvextend 다', f'grep -vE "^[[:space:]]*(#|$)" {F2} | awk \'{AWK} {{parse($0); if ((CMD == "lvextend" || CMD == "lvresize") && R) ok = 1}} END {{exit !ok}}\''),
      chk('/data 의 LV 를 가리킨다', f'read vg lv cur t < /var/tmp/.lab_q2 && grep -vE "^[[:space:]]*(#|$)" {F2} | awk -v vg=$vg -v lv=$lv \'{AWK} {{parse($0); if (NPOS >= 1 && lvok(POS[1], vg, lv)) ok = 1}} END {{exit !ok}}\''),
      chk('크기가 요청과 같다', f'read vg lv cur t < /var/tmp/.lab_q2 && grep -vE "^[[:space:]]*(#|$)" {F2} | awk -v cur=$cur -v tgt=$t \'{AWK} {{parse($0); '
          'if (SIZE ~ /^\\+/) v = cur * 1024 + mib(substr(SIZE, 2), 1); else if (SIZE ~ /^-/) v = -1; else v = mib(SIZE, 1); if (SIZE != "" && v == tgt * 1024) ok = 1} END {exit !ok}\'')]))

# 3
F3 = '/tmp/shrink.txt'
b.nt('lvreduce 전에 파일시스템을 얼마로 줄일까',
     f'`{L}/ticket.txt` 대로 /home 을 줄이려 합니다. 서버 출력은 `{L}/lvs.txt`, `{L}/df-hT.txt` 에 있습니다. 마운트 해제와 `e2fsck -f` 는 이미 했다고 보고, '
     f'**크기를 바꾸는 명령**을 실행할 순서대로 한 줄에 하나씩 `{F3}` 에 적으세요(실행하지는 않습니다).\n\n'
     '- 파일시스템 줄이기: `resize2fs 장치 크기` (예: `resize2fs /dev/vg0/lv_x 30G`, 크기에는 G 나 M 단위를 붙입니다)\n'
     '- LV 줄이기: `lvreduce -L 크기 LV` (`-L 30G` 는 전체 30GiB, `-L -10G` 는 지금보다 10GiB 덜)\n\n'
     '`lvreduce` 에 `-r` 을 붙여 파일시스템까지 한 번에 줄이는 한 줄로 적어도 됩니다.',
     '파일시스템은 LV 보다 크면 안 되고, 지금 쓰고 있는 양보다는 커야 합니다. 어느 쪽을 먼저 줄여야 데이터가 LV 밖으로 잘려 나가지 않을지 생각해 보세요.',
     f"cat {L}/ticket.txt; grep -E 'LV|lv_home' {L}/lvs.txt; grep -E 'Filesystem|/home' {L}/df-hT.txt\n"
     f"N=$(grep -o '[0-9]*GiB' {L}/ticket.txt | tr -d GiB)\n"
     f"printf 'resize2fs /dev/vg0/lv_home %sG\\nlvreduce -L %sG /dev/vg0/lv_home\\n' $(( N - 1 )) $N > {F3}\ncat {F3}\n\n"
     "# 파일시스템을 먼저 목표보다 조금 작게 줄이고, LV 를 목표 크기로 줄인 뒤, resize2fs 장치(크기 없이)로 남은 틈까지 다시 채우는 것이 흔한 안전한 방법이다.\n"
     "# 순서를 바꿔 LV 를 먼저 줄이면 파일시스템 끝부분이 LV 밖으로 잘려 데이터가 깨진다. lvreduce -r -L NG 는 이 순서를 도구가 맞춰 준다. XFS 는 줄일 수 없다",
     S3,
     joined(F3, [chk('크기를 바꾸는 명령이 있다', f'grep -vE "^[[:space:]]*(#|$)" {F3} | grep -qE "(^|[[:space:]])lvreduce[[:space:]]"'),
      chk('LV 를 요청한 크기로 줄인다',
          f'read vg lv cur n u < /var/tmp/.lab_q3 && grep -vE "^[[:space:]]*(#|$)" {F3} | awk -v vg=$vg -v lv=$lv -v cur=$cur -v n=$n \'{AWK} '
          '{parse($0); if (CMD == "lvreduce" || CMD == "lvresize") { c++; if (SIZE ~ /^-/) v = cur * 1024 - mib(substr(SIZE, 2), 1); else if (SIZE ~ /^\\+/) v = -1; else v = mib(SIZE, 1); '
          'if (SIZE != "" && v == n * 1024 && NPOS >= 1 && lvok(POS[1], vg, lv)) ok = 1 } } END {exit !(c == 1 && ok)}\''),
      chk('줄이는 순서와 파일시스템 크기가 맞다',
          f'read vg lv cur n u < /var/tmp/.lab_q3 && grep -vE "^[[:space:]]*(#|$)" {F3} | awk -v vg=$vg -v lv=$lv -v n=$n -v u=$u \'{AWK} '
          '{parse($0); k++; if (CMD == "resize2fs" && !rl) { rl = k; s = (NPOS >= 2) ? mib(POS[2], 0) : -1; rok = devok(POS[1], vg, lv) && s > u * 1024 && s <= n * 1024 } '
          'if ((CMD == "lvreduce" || CMD == "lvresize") && !lr) { lr = k; lrr = R } } '
          'END {exit !(lr && ((lrr && (!rl || (rl < lr && rok))) || (!lrr && rl && rl < lr && rok)))}\'')]))

# 4
b.nt('pvmove 로 통째로 옮길 수 있는 PV 고르기',
     f'`{L}/ticket.txt` 대로 PV 하나를 비우려 합니다. `{L}/pvs-used.txt` 는 `pvs -o +pv_used` 출력으로, 기본 열에 `Used`(그 PV 에서 LV 가 쓰고 있는 양)를 더한 것입니다. '
     'Attr 의 첫 글자 `a` 는 새 익스텐트를 받을 수 있다(allocatable)는 뜻이고, `-` 는 `pvchange -x n` 으로 받지 못하게 막아 둔 PV 입니다.\n\n'
     '`pvmove 비울PV 대상PV` 의 **대상 하나만으로** 비울 PV 의 데이터를 모두 받을 수 있는 PV 를 모두 찾아 `/tmp/targets.txt` 에 한 줄에 하나씩 장치 이름(`/dev/sdX`)으로 쓰세요.',
     'pvmove 는 같은 VG 안에서만 옮깁니다. 비울 PV 의 Used 와 후보의 PFree 를 비교하고, Attr 도 보세요.',
     f"cat {L}/ticket.txt {L}/pvs-used.txt\nSRC=$(grep -o '/dev/sd[a-z]' {L}/ticket.txt | head -1)\n"
     f"S=$(awk -v s=$SRC '$1 == s {{print $7 + 0}}' {L}/pvs-used.txt)\n"
     f"awk -v s=$S -v src=$SRC 'NR > 1 && $1 != src && $2 == \"vgdata\" && $4 ~ /^a/ && $6 + 0 >= s {{print $1}}' {L}/pvs-used.txt > /tmp/targets.txt\ncat /tmp/targets.txt\n\n"
     "# 대상을 적지 않은 pvmove /dev/sdX 는 VG 의 할당 가능한 다른 PV 들의 빈 곳에 나눠 옮긴다. 다 옮긴 뒤 vgreduce vgdata /dev/sdX, pvremove /dev/sdX 순서로 뺀다.\n"
     "# 다른 VG 의 PV 는 pvmove 대상이 될 수 없고, pvchange -x n 으로 막아 둔 PV 에도 옮겨지지 않는다",
     S4,
     [chk('/tmp/targets.txt 를 썼다', '[ -s /tmp/targets.txt ]'),
      chk('고른 PV 목록이 맞다', lines_eq('/tmp/targets.txt', '.lab_ans'))])

# 5
b.nt('vgcfgbackup 파일에서 바로 뺄 수 있는 PV 찾기',
     f'`{L}/backup/vgdata` 는 `vgcfgbackup vgdata` 로 남긴 VG 메타데이터입니다(실제 위치는 /etc/lvm/backup). '
     '`physical_volumes` 안의 `pv0`, `pv1` … 이 PV 이고, 각 PV 의 `device` 줄이 장치 이름입니다. `logical_volumes` 안의 LV 마다 segment 가 있고, '
     'segment 의 `stripes = [ "pvN", 시작익스텐트 ]` 는 그 구간이 pvN 에 있다는 뜻입니다.\n\n'
     '어느 LV 도 쓰지 않아 pvmove 없이 `vgreduce vgdata 장치` 로 바로 뺄 수 있는 PV 를 모두 찾아 `/tmp/removable.txt` 에 한 줄에 하나씩 장치 이름(`/dev/sdX`)으로 쓰세요.',
     'pvN 이름과 장치 이름의 순서는 서로 상관이 없습니다. 먼저 stripes 에 나오는 pvN 을 모으고, 나오지 않는 pvN 의 device 를 찾으세요. LV 하나가 PV 여러 개에 걸칠 수 있습니다.',
     f"grep -E 'pv[0-9] \\{{|device' {L}/backup/vgdata\ngrep -A1 'stripes' {L}/backup/vgdata | grep -o '\"pv[0-9]\"' | tr -d '\"' | sort -u > /tmp/used.txt\n"
     f"awk '/^\\t\\tpv[0-9] \\{{/ {{p = $1}} /device = / {{gsub(/\"/, \"\", $3); print p, $3}}' {L}/backup/vgdata | while read p d; do grep -qx $p /tmp/used.txt || echo $d; done > /tmp/removable.txt\n"
     "cat /tmp/removable.txt\n\n"
     "# vgreduce 는 익스텐트가 하나라도 할당된 PV 는 거부한다(먼저 pvmove 로 비운다). device 줄은 'Hint only' 로, 실제로는 PV UUID(id)로 장치를 찾는다.\n"
     "# 운영에서는 pvs -o +pv_used 로도 같은 판단을 할 수 있고, 보관 파일은 바꾸기 전 상태를 되짚거나 vgcfgrestore 로 되돌릴 때 쓴다",
     S5,
     [chk('/tmp/removable.txt 를 썼다', '[ -s /tmp/removable.txt ]'),
      chk('고른 PV 목록이 맞다', lines_eq('/tmp/removable.txt', '.lab_ans'))])

b.choice('PE 크기에 맞춰 바뀌는 LV 크기',
         'PE 크기가 32MiB 인 VG 에서 `lvcreate -L 100M -n lv_tmp vgbig` 를 실행했습니다. 만들어진 LV 의 크기는 어떻게 될까요?',
         'LV 는 익스텐트를 통째로만 가질 수 있습니다.',
         ['익스텐트 단위로 올려 128MiB 가 된다',
          '요청한 100MiB 그대로 만들어진다',
          '익스텐트 단위로 내려 96MiB 가 된다',
          '나누어떨어지지 않아 만들지 않는다'], 0,
         'LV 크기는 PE 크기의 배수여야 해서, lvcreate 는 "Rounding up size to full physical extent 128.00 MiB" 를 알리고 다음 익스텐트 경계까지 올려서 만듭니다(100/32 은 3.1 이라 4개). '
         'PE 크기는 vgcreate -s 로 VG 를 만들 때 정하므로, PE 를 크게 잡은 VG 에서는 작은 LV 일수록 이런 차이가 커집니다.')

b.fill('기본 열에 Used 를 더해 보기',
       '`pvs` 의 기본 열(PV, VG, Fmt, Attr, PSize, PFree)은 그대로 두고, PV 마다 쓰고 있는 양(Used) 열을 **더해서** 보려 합니다. 빈칸을 고르세요.',
       'lvextend -L 의 + 처럼, 앞에 붙는 글자 하나가 "바꾸기"와 "더하기"를 가릅니다.',
       'pvs -o {0}',
       ['+pv_used', 'pv_used', 'pv_used,+', '--units pv_used'], [0],
       '`-o +필드` 는 기본 열 뒤에 필드를 더하고, `-o pv_used` 처럼 + 없이 주면 기본 열 대신 그 필드만 보여 줍니다. '
       '`pv_used,+` 는 필드 이름이 아니라 오류이고, `--units` 는 크기 단위(m, g 등)를 정하는 옵션입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cat /srv/lvm/plan.txt /srv/lvm/vgdisplay.txt

# 안 1 은 남은 익스텐트(Free PE)의 60%, 안 2 는 전체(Total PE)의 30% 다
echo $((10600 * 60 / 100)) $((42400 * 30 / 100))

# 안 2 의 수가 Free PE 보다 크면 들어가지 않는다
cat > /tmp/extents.txt <<'EOF'
6360
12720
no
EOF

# %FREE 는 남은 공간만, %VG 는 이미 쓴 공간까지 포함한 VG 전체가 기준이다. 그래서 %VG 는 남은 공간보다 클 수 있고, 그러면 남은 공간이 모자라 lvcreate 가 거부한다.
# 익스텐트 수에 PE Size 를 곱하면 LV 크기다''',
    2: EX + '''cat /srv/lvm/ticket.txt

# /data 의 장치 이름 vgdb-lv_data 에서 앞이 VG, 뒤가 LV 다
grep /data /srv/lvm/df-hT.txt
cat /srv/lvm/lvs.txt /srv/lvm/vgs.txt

# 전체 크기를 말했으니 + 없이 쓰고, -r 로 파일시스템까지 함께 늘린다
echo "lvextend -r -L 130G /dev/vgdb/lv_data" > /tmp/extend.txt

# -r(--resizefs)는 LV 를 늘린 뒤 그 위의 파일시스템도 늘린다(ext4 는 resize2fs, xfs 는 xfs_growfs). 마운트한 채로 늘릴 수 있다.
# -L +NG 는 지금보다 N 더, -L NG 는 전체 N 이다. + 를 빠뜨리고 늘릴 양만 적으면 지금보다 작은 크기라 lvextend 가 거부한다''',
    3: EX + '''cat /srv/lvm/ticket.txt /srv/lvm/lvs.txt /srv/lvm/df-hT.txt

# 100GiB 로 줄인다면 파일시스템을 먼저 그보다 조금 작은 99G 로, 그다음 LV 를 100G 로 줄인다. 쓰고 있는 양(Used)보다는 커야 한다
cat > /tmp/shrink.txt <<'EOF'
resize2fs /dev/vg0/lv_home 99G
lvreduce -L 100G /dev/vg0/lv_home
EOF

# 파일시스템을 먼저 목표보다 조금 작게 줄이고, LV 를 목표 크기로 줄인 뒤, resize2fs 장치(크기 없이)로 남은 틈까지 다시 채우는 것이 흔한 안전한 방법이다.
# 순서를 바꿔 LV 를 먼저 줄이면 파일시스템 끝부분이 LV 밖으로 잘려 데이터가 깨진다. lvreduce -r -L NG 는 이 순서를 도구가 맞춰 준다. XFS 는 줄일 수 없다''',
    4: EX + '''cat /srv/lvm/ticket.txt /srv/lvm/pvs-used.txt

# 비울 PV 의 Used 를 보고, 다른 PV 중 세 가지를 모두 채우는 것을 고른다
#   VG 가 vgdata, Attr 가 a 로 시작, PFree 가 그 Used 이상
printf '%s\\n' /dev/sdb /dev/sdg > /tmp/targets.txt

# 대상을 적지 않은 pvmove /dev/sdX 는 VG 의 할당 가능한 다른 PV 들의 빈 곳에 나눠 옮긴다. 다 옮긴 뒤 vgreduce vgdata /dev/sdX, pvremove /dev/sdX 순서로 뺀다.
# 다른 VG 의 PV 는 pvmove 대상이 될 수 없고, pvchange -x n 으로 막아 둔 PV 에도 옮겨지지 않는다''',
    5: EX + '''# LV 가 쓰는 PV 를 본다
grep -A 1 stripes /srv/lvm/backup/vgdata

# PV 마다 장치 이름을 본다
grep -E 'pv[0-9] [{]|device' /srv/lvm/backup/vgdata

# stripes 에 한 번도 나오지 않은 pvN 의 device 를 적는다
printf '%s\\n' /dev/sdc /dev/sdb > /tmp/removable.txt

# vgreduce 는 익스텐트가 하나라도 할당된 PV 는 거부한다(먼저 pvmove 로 비운다). device 줄은 'Hint only' 로, 실제로는 PV UUID(id)로 장치를 찾는다.
# 운영에서는 pvs -o +pv_used 로도 같은 판단을 할 수 있고, 보관 파일은 바꾸기 전 상태를 되짚거나 vgcfgrestore 로 되돌릴 때 쓴다''',
})

if __name__ == '__main__':
    preview(b)
