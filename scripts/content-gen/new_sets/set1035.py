import sys, os, io, tarfile, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1035: 스토리지 단원 21 실습 — SMART 퀴즈 597(재할당·대기 섹터, 온도, SSD·NVMe 마모, 교체 시점) 바로 뒤에 둔다.
# 근거: 2026-12-04 스토리지·가상화 공개 준비. 스토리지 실습 비율 24%(기준 29%). 진짜 명령 실습 우선.
# 샌드박스 linux 에는 smartctl 도 진짜 디스크도 없다. 대신 디스크 열 개의 `smartctl -a` 출력(smartmontools 7.2 형식, SATA HDD·SSD 와 NVMe)을
#   파일로 두고, grep·awk 로 판정 결과·RAW_VALUE·온도·남은 수명을 읽어 교체할 디스크를 고른다.
# 비교한 세트: 597(SMART 개념 퀴즈), 580(LVM·RAID 상태 읽기), 1016(Ceph 출력 읽기).
# 새 각도: 여러 디스크의 출력에서 기준대로 골라내기. 함정 — Seagate 의 Raw_Read_Error_Rate 큰 RAW 값(정상),
#   온도 RAW 의 괄호 안 숫자와 Airflow 의 Min/Max, PASSED 인데 섹터 문제가 있는 디스크, 디스크가 아니라 케이블 문제인 CRC 오류.
# 출력은 장치 이름을 바꿔 무작위로 섞는다(SATA 7개 → sda~sdg, NVMe 3개 → nvme0~nvme2). 정답 대응표는 /var/tmp/.lab_map.

HEAD = ("smartctl 7.2 2020-12-30 r5155 [x86_64-linux-5.15.0-91-generic] (local build)\n"
        "Copyright (C) 2002-20, Bruce Allen, Christian Franke, www.smartmontools.org\n\n"
        "=== START OF INFORMATION SECTION ===\n")
ATTR_HDR = ("SMART Attributes Data Structure revision number: 10\n"
            "Vendor Specific SMART Attributes with Thresholds:\n"
            "ID# ATTRIBUTE_NAME          FLAG     VALUE WORST THRESH TYPE      UPDATED  WHEN_FAILED RAW_VALUE\n")

def row(i, name, flag, v, w, t, typ, upd, wf, raw):
    return f"{i:>3} {name:<23} {flag}   {v:03d}   {w:03d}   {t:03d}    {typ:<9} {upd:<8}     {wf:<7} {raw}\n"

def hdd(model, serial, cap, health, realloc=(100, 0), pend=0, unc=0, crc=0, temp=34, tmax=48, poh=21034, rre=215634512):
    rv, rraw = realloc
    s = HEAD + (f"Model Family:     Seagate Exos 7E8\nDevice Model:     {model}\nSerial Number:    {serial}\n"
                f"User Capacity:    {cap}\nSector Sizes:     512 bytes logical, 4096 bytes physical\nRotation Rate:    7200 rpm\n"
                "SMART support is: Available - device has SMART capability.\nSMART support is: Enabled\n\n"
                "=== START OF READ SMART DATA SECTION ===\n"
                f"SMART overall-health self-assessment test result: {health}\n")
    if health != 'PASSED':
        s += "Drive failure expected in less than 24 hours. SAVE ALL DATA.\nSee vendor-specific Attribute list for failed Attributes.\n"
    s += "\n" + ATTR_HDR
    s += row(1, 'Raw_Read_Error_Rate', '0x000f', 83, 64, 44, 'Pre-fail', 'Always', '-', rre)
    s += row(3, 'Spin_Up_Time', '0x0003', 91, 90, 0, 'Pre-fail', 'Always', '-', 0)
    s += row(5, 'Reallocated_Sector_Ct', '0x0033', rv, rv, 10, 'Pre-fail', 'Always', 'FAILING_NOW' if rv <= 10 else '-', rraw)
    s += row(7, 'Seek_Error_Rate', '0x000f', 88, 60, 45, 'Pre-fail', 'Always', '-', 712384051)
    s += row(9, 'Power_On_Hours', '0x0032', 100 - poh // 1000, 100 - poh // 1000, 0, 'Old_age', 'Always', '-', poh)
    s += row(12, 'Power_Cycle_Count', '0x0032', 100, 100, 20, 'Old_age', 'Always', '-', 41)
    s += row(190, 'Airflow_Temperature_Cel', '0x0022', 100 - temp, 100 - tmax, 0, 'Old_age', 'Always', '-', f"{temp} (Min/Max 22/{tmax})")
    s += row(194, 'Temperature_Celsius', '0x0022', temp, tmax, 0, 'Old_age', 'Always', '-', f"{temp} (0 18 0 0 0)")
    s += row(197, 'Current_Pending_Sector', '0x0012', 100, 100, 0, 'Old_age', 'Always', '-', pend)
    s += row(198, 'Offline_Uncorrectable', '0x0010', 100, 100, 0, 'Old_age', 'Offline', '-', unc)
    s += row(199, 'UDMA_CRC_Error_Count', '0x003e', 200, 199 if crc else 200, 0, 'Old_age', 'Always', '-', crc)
    s += "\nSMART Error Log Version: 1\nNo Errors Logged\n"
    return s

def ssd(life):
    s = HEAD + ("Model Family:     Intel S4510/S4610/S4500/S4600 Series SSDs\nDevice Model:     INTEL SSDSC2KB960G8\nSerial Number:    PHYF8412003C960CGN\n"
                "User Capacity:    960,197,124,096 bytes [960 GB]\nRotation Rate:    Solid State Device\n"
                "SMART support is: Available - device has SMART capability.\nSMART support is: Enabled\n\n"
                "=== START OF READ SMART DATA SECTION ===\nSMART overall-health self-assessment test result: PASSED\n\n" + ATTR_HDR)
    s += row(5, 'Reallocated_Sector_Ct', '0x0032', 100, 100, 0, 'Old_age', 'Always', '-', 0)
    s += row(9, 'Power_On_Hours', '0x0032', 100, 100, 0, 'Old_age', 'Always', '-', 35120)
    s += row(12, 'Power_Cycle_Count', '0x0032', 100, 100, 0, 'Old_age', 'Always', '-', 18)
    s += row(190, 'Temperature_Case', '0x0022', 69, 59, 0, 'Old_age', 'Always', '-', "31 (Min/Max 18/41)")
    s += row(194, 'Temperature_Celsius', '0x0022', 100, 100, 0, 'Old_age', 'Always', '-', 31)
    s += row(197, 'Current_Pending_Sector', '0x0012', 100, 100, 0, 'Old_age', 'Always', '-', 0)
    s += row(199, 'CRC_Error_Count', '0x003e', 100, 100, 0, 'Old_age', 'Always', '-', 0)
    s += row(231, 'SSD_Life_Left', '0x0033', life, life, 1, 'Pre-fail', 'Always', '-', 0)
    s += row(233, 'Media_Wearout_Indicator', '0x0032', life, life, 0, 'Old_age', 'Always', '-', 0)
    s += row(241, 'Total_LBAs_Written', '0x0032', 100, 100, 0, 'Old_age', 'Always', '-', 4987362114)
    s += "\nSMART Error Log Version: 1\nNo Errors Logged\n"
    return s

def nvme(serial, warn, temp, spare, used, media=0):
    failed = warn != 0
    s = HEAD + ("Model Number:                       SAMSUNG MZQL21T9HCJR-00A07\n"
                f"Serial Number:                      {serial}\nFirmware Version:                   GDC5602Q\n"
                "Total NVM Capacity:                 1,920,383,410,176 [1.92 TB]\n\n"
                "=== START OF SMART DATA SECTION ===\n"
                f"SMART overall-health self-assessment test result: {'FAILED!' if failed else 'PASSED'}\n")
    if failed:
        s += "- available spare has fallen below threshold\n"
    s += ("\nSMART/Health Information (NVMe Log 0x02)\n"
          f"Critical Warning:                   0x{warn:02x}\n"
          f"Temperature:                        {temp} Celsius\n"
          f"Available Spare:                    {spare}%\n"
          "Available Spare Threshold:          10%\n"
          f"Percentage Used:                    {used}%\n"
          "Data Units Read:                    912,384,201 [467 TB]\n"
          "Data Units Written:                 1,402,118,327 [717 TB]\n"
          "Power On Hours:                     26,511\n"
          "Unsafe Shutdowns:                   9\n"
          f"Media and Data Integrity Errors:    {media}\n"
          "Warning  Comp. Temperature Time:    0\n"
          "Critical Comp. Temperature Time:    0\n"
          "Temperature Sensor 1:               " + f"{temp} Celsius\n")
    return s

# 프로필(글자) → 내용. 글자는 정답 대응표에만 쓰고 학습자에게는 장치 이름만 보인다.
PROFILES = {
    'A': hdd('ST4000NM002A-2HZ101', 'WJG0A1K2', '4,000,787,030,016 bytes [4.00 TB]', 'PASSED'),                       # 건강
    'B': hdd('ST4000NM002A-2HZ101', 'WJG0B7Q4', '4,000,787,030,016 bytes [4.00 TB]', 'PASSED', realloc=(100, 12)),     # 재할당만(지켜볼 것)
    'C': hdd('ST4000NM002A-2HZ101', 'WJG0C3M9', '4,000,787,030,016 bytes [4.00 TB]', 'PASSED', realloc=(100, 48), pend=8, unc=8, crc=3),  # PASSED 인데 대기·복구 불가
    'D': hdd('ST4000NM002A-2HZ101', 'WJG0D5T1', '4,000,787,030,016 bytes [4.00 TB]', 'PASSED', crc=340),               # 케이블
    'E': hdd('ST4000NM002A-2HZ101', 'WJG0E2H8', '4,000,787,030,016 bytes [4.00 TB]', 'PASSED', temp=58, tmax=61),      # 뜨거움
    'F': ssd(4),                                                                                                       # SSD 수명 끝
    'J': hdd('ST4000NM002A-2HZ101', 'WJG0J9X6', '4,000,787,030,016 bytes [4.00 TB]', 'FAILED!', realloc=(5, 2016), pend=0, temp=49, tmax=52),  # FAILED
    'G': nvme('S64ANS0T512041', 0, 71, 100, 97),                                                                       # 수명 끝 + 뜨거움
    'H': nvme('S64ANS0T512077', 1, 44, 8, 41),                                                                         # 예비 영역 부족(FAILED)
    'I': nvme('S64ANS0T512103', 0, 41, 100, 12),                                                                       # 건강
}
buf = io.BytesIO()
with tarfile.open(fileobj=buf, mode='w:gz') as t:
    for k, v in PROFILES.items():
        data = v.encode()
        ti = tarfile.TarInfo(k); ti.size = len(data); ti.mtime = 1764806400
        t.addfile(ti, io.BytesIO(data))
B64 = base64.b64encode(buf.getvalue()).decode()

D = "/root/smart"
MAP = "/var/tmp/.lab_map"
SETUP = (f"rm -rf {D} /tmp/*.txt /var/tmp/.lab_*; mkdir -p {D} /var/tmp/.lab_src && cd /var/tmp/.lab_src && echo {B64} | base64 -d | tar xzf - && "
         "shuf() { for x in \"$@\"; do echo \"$(od -An -N2 -tu2 /dev/urandom) $x\"; done | sort -n | awk '{print $2}'; }; "
         "set -- $(shuf A B C D E F J); for d in sda sdb sdc sdd sde sdf sdg; do mv $1 " + D + "/$d.txt; echo \"$1 $d\" >> " + MAP + "; shift; done; "
         "set -- $(shuf G H I); for d in nvme0 nvme1 nvme2; do mv $1 " + D + "/$d.txt; echo \"$1 $d\" >> " + MAP + "; shift; done; "
         "cd / && rm -rf /var/tmp/.lab_src")

def exp(letters):
    """정답 장치 이름들(정렬)."""
    pat = '|'.join(letters)
    return f"$(awk '$1 ~ /^({pat})$/ {{print $2}}' {MAP} | sort)"

def got(f):
    """학습자 답: /dev/·경로·.txt 를 떼고 빈 줄을 빼 정렬."""
    return f"$(sed 's:.*/::; s:\\.txt$::; s/[[:space:]]*$//' {f} 2>/dev/null | grep -v '^$' | sort)"

def same(f, letters, label):
    return chk(label, f'[ -s {f} ] && [ "{got(f)}" = "{exp(letters)}" ]')

b = SetBuilder(1035, 'SMART 출력으로 바꿀 디스크 고르기: FAILED 판정, PASSED 인데 위험한 디스크, 케이블 문제, 뜨거운 디스크, 남은 수명, 교체 목록',
               '디스크 열 개의 smartctl -a 출력을 grep·awk 로 읽어, 판정 결과만으로는 놓치는 위험(대기·복구 불가 섹터)과 디스크 탓이 아닌 문제(케이블 CRC 오류)를 가려내고, SSD·NVMe 의 남은 수명과 온도를 읽어 교체할 디스크 목록을 만듭니다. 샌드박스에는 smartctl 과 진짜 디스크가 없어 출력 파일만 둡니다.',
               'linux', '스토리지', 21, 0, '🩺',
               [{"title": "smartctl(8)", "url": "https://www.smartmontools.org/browser/trunk/smartmontools/smartctl.8.in"}, {"title": "Backblaze: Hard Drive SMART Stats", "url": "https://www.backblaze.com/blog/hard-drive-smart-stats/"}, {"title": "NVM Express Base Specification: SMART / Health Information", "url": "https://nvmexpress.org/specifications/"}], 1035)
b.use_case = '디스크 여러 개의 SMART 출력을 보고 지금 바꿀 디스크와 지켜볼 디스크, 케이블을 볼 디스크를 나눠야 할 때, 기준대로 골라낼 수 있어요.'

INTRO = (f'`{D}` 에 서버 디스크 열 개의 `smartctl -a` 출력이 장치 이름별로 있습니다(`sda.txt` ~ `sdg.txt` 는 SATA, `nvme0.txt` ~ `nvme2.txt` 는 NVMe). '
         'SATA 출력의 속성 표는 열이 `ID# ATTRIBUTE_NAME FLAG VALUE WORST THRESH TYPE UPDATED WHEN_FAILED RAW_VALUE` 순서입니다. '
         '답에는 장치 이름(`sdc`, `nvme1` 처럼)을 이름순으로 한 줄에 하나씩 씁니다.\n\n')

# 1
b.nt('FAILED 판정을 받은 디스크',
     INTRO + '먼저 디스크 스스로 **고장 판정(FAILED)** 을 낸 장치를 `/tmp/failed.txt` 에 쓰세요.',
     '모든 출력에 `SMART overall-health self-assessment test result:` 줄이 있습니다. grep -l 은 맞는 줄이 있는 파일 이름만 보여 줍니다.',
     f"grep 'test result' {D}/*.txt\ngrep -l 'test result: FAILED' {D}/*.txt | xargs -n1 basename | sed 's/\\.txt$//' > /tmp/failed.txt\ncat /tmp/failed.txt\n\n# SATA 는 정규화 VALUE 가 THRESH 이하로 떨어진 Pre-fail 속성(WHEN_FAILED 가 FAILING_NOW)이 있으면, NVMe 는 Critical Warning 이 0 이 아니면 FAILED 가 된다. FAILED 면 바로 바꾼다",
     SETUP,
     [same('/tmp/failed.txt', ['J', 'H'], 'FAILED 장치를 모두, 그것만 적었다')])

# 2
b.nt('PASSED 인데 섹터 문제가 있는 디스크',
     INTRO + 'PASSED 는 "곧 고장 난다는 증거가 아직 정해진 기준을 넘지 않았다" 는 뜻일 뿐입니다. **PASSED 를 받은 SATA 디스크** 가운데 '
     '`Reallocated_Sector_Ct`(5), `Current_Pending_Sector`(197), `Offline_Uncorrectable`(198) 의 **RAW_VALUE 합이 0 보다 큰** 장치를 `/tmp/sector.txt` 에 쓰세요.',
     'RAW_VALUE 는 10번째 열입니다. 정규화 VALUE(4번째 열)는 100 이나 200 에서 줄어드는 점수라 아직 높게 나와도 RAW 는 0 이 아닐 수 있습니다.',
     f"for f in {D}/sd*.txt; do\n  grep -q 'test result: PASSED' $f || continue\n  awk '$1 == 5 || $1 == 197 || $1 == 198 {{s += $10}} END {{exit !(s > 0)}}' $f && basename $f .txt\ndone > /tmp/sector.txt\ncat /tmp/sector.txt\n\n# Backblaze 의 통계에서도 5·187·188·197·198 의 RAW 가 0 이 아니면 고장 확률이 크게 오른다. 판정은 PASSED 라도 이 값들은 따로 지켜본다",
     SETUP,
     [same('/tmp/sector.txt', ['B', 'C'], 'PASSED 이면서 섹터 문제가 있는 장치를 모두, 그것만 적었다')])

# 3
b.nt('디스크가 아니라 케이블 문제',
     INTRO + '`UDMA_CRC_Error_Count`(199) 는 디스크와 컨트롤러 사이에서 데이터가 깨진 횟수입니다. 대개 케이블·백플레인 문제이고 디스크 표면 문제가 아닙니다. '
     '**CRC 오류(199 RAW)가 0 보다 크면서 5·197·198 의 RAW 는 모두 0** 인 SATA 장치를 `/tmp/cable.txt` 에 쓰세요. 이 디스크는 바꾸기 전에 케이블부터 봅니다.',
     '2번처럼 awk 로 한 파일에서 두 값을 함께 모은 뒤 END 에서 조건을 따지세요.',
     f"for f in {D}/sd*.txt; do\n  awk '$1 == 199 {{c = $10}} $1 == 5 || $1 == 197 || $1 == 198 {{s += $10}} END {{exit !(c > 0 && s == 0)}}' $f && basename $f .txt\ndone > /tmp/cable.txt\ncat /tmp/cable.txt\n\n# CRC 오류는 늘지 않는지가 중요하다. 케이블을 바꾼 뒤에도 RAW 값은 0 으로 돌아가지 않으니, 바꾼 뒤 숫자가 더 오르는지 본다",
     SETUP,
     [same('/tmp/cable.txt', ['D'], '케이블을 볼 장치만 적었다')])

# 4
b.nt('뜨거운 디스크',
     INTRO + '지금 온도가 **50도를 넘는** 장치를 `장치 온도` 형식(예: `sdc 52`)으로 이름순으로 `/tmp/hot.txt` 에 쓰세요. '
     'SATA 는 `Temperature_Celsius`(194) 의 RAW_VALUE, NVMe 는 `Temperature:` 줄을 봅니다. RAW 뒤 괄호 안 숫자나 `Min/Max` 는 지금 온도가 아닙니다.',
     'RAW_VALUE 가 `58 (0 18 0 0 0)` 처럼 여러 칸이어도 awk 의 $10 은 첫 숫자 하나입니다. NVMe 는 `/^Temperature:/` 로 시작하는 줄의 두 번째 칸입니다.',
     f"for f in {D}/*.txt; do\n  t=$(awk '$1 == 194 {{print $10}} /^Temperature:/ {{print $2}}' $f)\n  [ \"$t\" -gt 50 ] && echo \"$(basename $f .txt) $t\"\ndone | sort > /tmp/hot.txt\ncat /tmp/hot.txt\n\n# HDD 는 대개 50도 위에서 오래 돌면 고장률이 오른다. NVMe 는 Warning Comp. Temperature Time(경고 온도를 넘은 시간)도 함께 본다. 온도 문제는 디스크를 바꾸기 전에 냉각을 고친다",
     SETUP,
     [chk('뜨거운 장치와 온도를 모두, 그것만 적었다',
          f'[ -s /tmp/hot.txt ] && [ "$(awk \'NF {{sub(".*/", "", $1); sub("\\\\.txt$", "", $1); print $1, $2}}\' /tmp/hot.txt | sort)" = "$(awk \'$1 == "E" {{print $2, 58}} $1 == "G" {{print $2, 71}}\' {MAP} | sort)" ]')])

# 5
b.nt('남은 수명이 10% 미만인 SSD·NVMe',
     INTRO + 'SSD 는 쓸 수 있는 양이 정해져 있습니다. **남은 수명이 10% 미만**인 장치를 `/tmp/worn.txt` 에 쓰세요. '
     'SATA SSD 는 `SSD_Life_Left`(231) 의 정규화 VALUE 가 남은 수명(%)이고, NVMe 는 `Percentage Used` 가 쓴 비율이라 100 에서 빼면 남은 수명입니다.',
     'SATA SSD 는 속성 231 의 4번째 열, NVMe 는 Percentage Used 줄의 숫자입니다. % 기호는 awk 에서 +0 으로 떼어 낼 수 있습니다.',
     f"for f in {D}/*.txt; do\n  left=$(awk '$1 == 231 {{print $4 + 0}} /^Percentage Used:/ {{print 100 - $3}}' $f)\n  [ -n \"$left\" ] && [ \"$left\" -lt 10 ] && basename $f .txt\ndone > /tmp/worn.txt\ncat /tmp/worn.txt\n\n# HDD 출력에는 두 줄이 모두 없어 left 가 비고 건너뛴다. Percentage Used 는 100 을 넘을 수도 있다(보증 쓰기량을 넘김). 예비 영역(Available Spare)이 문턱 아래로 내려가면 Critical Warning 이 켜진다",
     SETUP,
     [same('/tmp/worn.txt', ['F', 'G'], '수명이 거의 끝난 장치를 모두, 그것만 적었다')])

# 6
b.nt('교체 목록 만들기',
     INTRO + '다음 기준 가운데 **하나라도** 맞는 장치를 교체 목록 `/tmp/replace.txt` 에 쓰세요.\n\n'
     '- 판정이 FAILED\n- SATA 의 `Current_Pending_Sector`(197) 또는 `Offline_Uncorrectable`(198) RAW 가 1 이상(읽지 못하는 섹터가 있다)\n- 남은 수명이 10% 미만\n\n'
     '재할당(5)만 있는 디스크, CRC 오류만 있는 디스크, 뜨겁기만 한 디스크는 넣지 않습니다.',
     '파일마다 세 기준을 차례로 따져 맞으면 이름을 찍고, 한 장치가 여러 번 찍힐 수 있으니 마지막에 sort -u 로 겹침을 없애세요.',
     f"for f in {D}/*.txt; do\n  grep -q 'test result: FAILED' $f && basename $f .txt                                              # FAILED\n  awk '$1 == 197 || $1 == 198 {{s += $10}} END {{exit !(s > 0)}}' $f && basename $f .txt                # 읽지 못하는 섹터\n  left=$(awk '$1 == 231 {{print $4 + 0}} /^Percentage Used:/ {{print 100 - $3}}' $f)\n  [ -n \"$left\" ] && [ \"$left\" -lt 10 ] && basename $f .txt                                        # 수명\ndone | sort -u > /tmp/replace.txt\ncat /tmp/replace.txt\n\n# 재할당만 늘어난 디스크는 숫자가 계속 오르는지 지켜보고, RAID 라면 교체 전에 예비 디스크를 준비해 둔다. 대기 섹터가 있는 디스크는 다음 읽기에서 오류를 낼 수 있어 RAID 재구성 중 두 번째 장애의 흔한 원인이 된다",
     SETUP,
     [same('/tmp/replace.txt', ['C', 'F', 'G', 'H', 'J'], '교체할 장치를 모두, 그것만 적었다')])

b.choice('Raw_Read_Error_Rate 가 2억',
         'Seagate HDD 의 SMART 속성 `1 Raw_Read_Error_Rate` 가 VALUE 083, THRESH 044, RAW_VALUE 215634512 입니다. 어떻게 판단할까요?',
         '정규화 VALUE 와 THRESH 를 비교해 보세요. RAW 의 뜻은 제조사마다 다릅니다.',
         ['VALUE 가 THRESH 보다 높아 정상이다', 'RAW 가 2억이라 곧 고장 난다', '읽기 오류가 2억 번이라 바로 바꿔야 한다', 'RAW 가 0 이 아니라 FAILED 판정이다'], 0,
         'Seagate 는 이 속성의 RAW 에 오류 수와 읽은 섹터 수를 섞어 담아 늘 큰 값이 나옵니다. 이런 속성은 정규화 VALUE 가 THRESH 위인지로 봅니다. RAW 를 그대로 믿어도 되는 것은 5·197·198·199 처럼 개수를 세는 속성입니다.')

b.fill('RAW_VALUE 열 고르기',
       'smartctl -a 의 속성 표에서 Power_On_Hours(9) 로 디스크가 켜져 있던 시간을 꺼내려 합니다. 그 줄은 `  9 Power_On_Hours 0x0032 079 079 000 Old_age Always - 21034` 처럼 생겼습니다. 빈칸을 고르세요.',
       '열은 ID#, ATTRIBUTE_NAME, FLAG, VALUE, WORST, THRESH, TYPE, UPDATED, WHEN_FAILED, RAW_VALUE 순서입니다.',
       "awk '$1 == 9 {print {0}}' sda.txt",
       ['$10', '$4', '$6', '$2'], [0],
       '시간 수는 RAW_VALUE 인 10번째 열 `$10`(21034)입니다. `$4` 는 정규화 VALUE(079)로, 제조사가 정한 점수라 시간이 아닙니다. `$6` 은 THRESH, `$2` 는 속성 이름입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: EX + '''cd /root/smart

# PASSED 를 받은 SATA 디스크만 추린다
grep 'test result' sd*.txt

# 세 속성의 맨 끝 칸(RAW_VALUE)이 하나라도 0 이 아닌 디스크를 찾는다
grep -E 'Reallocated_Sector|Current_Pending|Offline_Uncorr' sd*.txt

printf '%s\\n' sde sdg > /tmp/sector.txt

# Backblaze 의 통계에서도 5·187·188·197·198 의 RAW 가 0 이 아니면 고장 확률이 크게 오른다. 판정은 PASSED 라도 이 값들은 따로 지켜본다''',
    3: EX + '''cd /root/smart

# CRC 오류의 맨 끝 칸이 0 이 아닌 디스크를 찾는다
grep UDMA_CRC sd*.txt

# 그 디스크들의 5·197·198 이 모두 0 인지 본다. 0 이 아닌 것이 있으면 디스크 문제도 있는 것이라 뺀다
grep -E 'Reallocated_Sector|Current_Pending|Offline_Uncorr' sd*.txt

printf '%s\\n' sdd > /tmp/cable.txt

# CRC 오류는 늘지 않는지가 중요하다. 케이블을 바꾼 뒤에도 RAW 값은 0 으로 돌아가지 않으니, 바꾼 뒤 숫자가 더 오르는지 본다''',
    4: EX + '''cd /root/smart

# SATA 는 RAW_VALUE 의 첫 숫자, NVMe 는 Temperature: 뒤의 숫자가 지금 온도다
grep Temperature_Celsius sd*.txt
grep '^Temperature:' nvme*.txt

# 50 을 넘는 것만 이름순으로 적는다
cat > /tmp/hot.txt <<'EOF'
nvme1 71
sdd 58
EOF

# HDD 는 대개 50도 위에서 오래 돌면 고장률이 오른다. NVMe 는 Warning Comp. Temperature Time(경고 온도를 넘은 시간)도 함께 본다. 온도 문제는 디스크를 바꾸기 전에 냉각을 고친다''',
    5: EX + '''cd /root/smart

# SATA SSD 는 네 번째 칸(VALUE)이 남은 수명이다
grep SSD_Life_Left sd*.txt

# NVMe 는 쓴 비율이라 90% 를 넘으면 남은 수명이 10% 미만이다
grep 'Percentage Used' nvme*.txt

printf '%s\\n' nvme0 sdb > /tmp/worn.txt

# HDD 출력에는 두 줄이 모두 없다. Percentage Used 는 100 을 넘을 수도 있다(보증 쓰기량을 넘김). 예비 영역(Available Spare)이 문턱 아래로 내려가면 Critical Warning 이 켜진다''',
    6: EX + '''cd /root/smart

# 기준 1: 판정이 FAILED
grep -l 'test result: FAILED' *.txt

# 기준 2: 197 이나 198 의 맨 끝 칸이 1 이상
grep -E 'Current_Pending|Offline_Uncorr' sd*.txt

# 기준 3: 남은 수명 10% 미만
grep SSD_Life_Left sd*.txt
grep 'Percentage Used' nvme*.txt

# 하나라도 걸린 장치를 한 번씩만 적는다
printf '%s\\n' nvme1 nvme2 sda sde sdf > /tmp/replace.txt

# 재할당만 늘어난 디스크는 숫자가 계속 오르는지 지켜보고, RAID 라면 교체 전에 예비 디스크를 준비해 둔다. 대기 섹터가 있는 디스크는 다음 읽기에서 오류를 낼 수 있어 RAID 재구성 중 두 번째 장애의 흔한 원인이 된다''',
})

if __name__ == '__main__':
    preview(b)
