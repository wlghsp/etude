import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 621: LUKS 디스크 암호화 맛보기. 명세: docs/specs/spec_gap_set621.md
# 샌드박스 linux(cryptsetup·장치 매핑 없음). luksDump 출력은 샘플로 읽고, 명령과 crypttab 줄은 파일에 적는다.

S121 = """rm -f /tmp/*.txt /tmp/*.log /tmp/crypttab
cat > /tmp/luksdump.log <<'EOF'
LUKS header information
Version:        2
Epoch:          5
Data segments:
  0: crypt
	cipher: aes-xts-plain64
Keyslots:
  0: luks2
	Key:        512 bits
  1: luks2
	Key:        512 bits
Tokens:
Digests:
  0: pbkdf2
EOF
cat > /tmp/crypttab <<'EOF'
# <name> <device> <keyfile> <options>
EOF
true"""

b = SetBuilder(621, 'LUKS 디스크 암호화 맛보기: 포맷·열기·파일시스템·닫기, 키슬롯, crypttab',
               'LUKS 는 디스크를 통째로 암호화해 장치를 분실·도난당해도 내용을 읽지 못하게 하는 리눅스 표준 방식입니다. luksDump 출력에서 키슬롯 수를 읽고, 포맷·열기·파일시스템 만들기·마운트·닫기 명령의 순서를 적고, 부팅 때 자동으로 여는 crypttab 줄을 쓰고, 암호를 잃으면 복구할 수 없다는 점과 암호화가 지켜 주는 범위를 정리합니다. 샌드박스에는 cryptsetup 과 장치 매핑이 없어 샘플로 읽고 명령은 파일에 적습니다.',
               'linux', '스토리지', 70, 881, '🔐',
               [{"title": "cryptsetup 매뉴얼", "url": "https://man7.org/linux/man-pages/man8/cryptsetup.8.html"}, {"title": "crypttab 매뉴얼", "url": "https://man7.org/linux/man-pages/man5/crypttab.5.html"}], 21)

b.use_case = '노트북이나 반출되는 서버 디스크를 보호해야 할 때, LUKS 로 암호화 디스크를 만들고 부팅 때 자동으로 여는 설정까지 할 수 있어요.'

b.nt('사용 중인 키슬롯', '`/tmp/luksdump.log` 는 `cryptsetup luksDump` 의 출력입니다. LUKS 는 암호(키)를 담는 **키슬롯**을 여럿 가질 수 있고, `Keyslots:` 아래에 사용 중인 슬롯이 `번호: luks2` 로 나열됩니다. **사용 중인 키슬롯 개수**를 숫자만 `/tmp/slots.txt` 에 저장하세요.',
     '`Keyslots:` 아래에 `숫자: luks2` 형태의 줄이 있습니다. 다른 구역의 비슷한 줄과 구분하세요.',
     "cat /tmp/luksdump.log\ngrep -c '^  [0-9]*: luks' /tmp/luksdump.log > /tmp/slots.txt\ncat /tmp/slots.txt\n\n# 슬롯이 둘이므로 서로 다른 암호 두 개로 열 수 있다. 하나는 비상용으로 따로 보관하면 암호를 바꾸거나 잃었을 때 대비가 된다. luksAddKey 로 추가한다",
     S121, [chk('저장한 값이 맞다', '[ "$(tr -d " \\n" < /tmp/slots.txt)" = 2 ]')])
b.nt('만들고 열고 파일시스템', '새 디스크 `/dev/vdb` 를 **LUKS 로 포맷하고, `secure` 라는 이름으로 열고, 열린 장치에 ext4 파일시스템을 만드는** 명령 세 줄을 `/tmp/luks_cmds.txt` 에 순서대로 적으세요. (실행하지 않습니다. 열린 장치는 `/dev/mapper/이름` 으로 나타납니다)',
     '포맷과 열기는 `cryptsetup` 의 하위 명령이고, 파일시스템은 매핑된 이름의 장치에 만듭니다.',
     "printf '%s\\n' 'cryptsetup luksFormat /dev/vdb' 'cryptsetup open /dev/vdb secure' 'mkfs.ext4 /dev/mapper/secure' > /tmp/luks_cmds.txt\ncat /tmp/luks_cmds.txt\n\n# 파일시스템은 /dev/vdb 가 아니라 /dev/mapper/secure 에 만든다. /dev/vdb 에 직접 만들면 암호화 헤더가 지워진다. luksFormat 은 기존 데이터를 파괴한다",
     S121, [chk('LUKS 로 포맷한다', 'grep -Eq "^[[:space:]]*(sudo )?cryptsetup[[:space:]]+(.*[[:space:]])?luksFormat([[:space:]].*)?[[:space:]]/dev/vdb([[:space:]]|$)" /tmp/luks_cmds.txt'), chk('secure 로 연다', 'grep -Eq "^[[:space:]]*(sudo )?cryptsetup[[:space:]]+(.*[[:space:]])?(open|luksOpen)[[:space:]]+(.*[[:space:]])?/dev/vdb[[:space:]]+secure([[:space:]].*)?$" /tmp/luks_cmds.txt'), chk('매핑 장치에 ext4 를 만든다', 'grep -Eq "^[[:space:]]*(sudo )?(mkfs\\.ext4|mke2fs -t ext4|mkfs -t ext4)( -[A-Za-z]+( [^ ]+)?)* /dev/mapper/secure[[:space:]]*$" /tmp/luks_cmds.txt'), chk('포맷, 열기, 파일시스템 순서다', '[ "$(grep -n luksFormat /tmp/luks_cmds.txt | head -1 | cut -d: -f1)" -lt "$(grep -nE "(open|luksOpen)" /tmp/luks_cmds.txt | head -1 | cut -d: -f1)" ] && [ "$(grep -nE "(open|luksOpen)" /tmp/luks_cmds.txt | head -1 | cut -d: -f1)" -lt "$(grep -nE "mkfs|mke2fs" /tmp/luks_cmds.txt | head -1 | cut -d: -f1)" ]')])
b.nt('안전하게 닫기', '`/mnt/secure` 에 마운트된 `secure` 장치를 **마운트 해제하고 LUKS 매핑을 닫는** 명령 두 줄을 `/tmp/close_cmds.txt` 에 순서대로 적으세요. (실행하지 않습니다)',
     '매핑을 닫으려면 그 장치를 쓰는 곳이 없어야 합니다.',
     "printf '%s\\n' 'umount /mnt/secure' 'cryptsetup close secure' > /tmp/close_cmds.txt\ncat /tmp/close_cmds.txt\n\n# 마운트된 채로 close 하면 장치 사용 중 오류가 난다. 닫으면 키가 메모리에서 지워져 다시 열려면 암호가 필요하다",
     S121, [chk('마운트를 해제한다', 'grep -Eq "^[[:space:]]*(sudo )?umount (/mnt/secure|/dev/mapper/secure)[[:space:]]*$" /tmp/close_cmds.txt'), chk('매핑을 닫는다', 'grep -Eq "^[[:space:]]*(sudo )?cryptsetup (close|luksClose) secure[[:space:]]*$" /tmp/close_cmds.txt'), chk('해제가 먼저다', '[ "$(grep -n umount /tmp/close_cmds.txt | head -1 | cut -d: -f1)" -lt "$(grep -nE "(close|luksClose)" /tmp/close_cmds.txt | head -1 | cut -d: -f1)" ]')])
b.nt('부팅 때 자동으로 열기', '`/tmp/crypttab` 에 암호화 장치를 부팅 때 여는 줄을 추가하세요. 이름 `secure`, 장치 `UUID=aaaa-bbbb`, 키 파일 없음(`none`, 부팅 때 암호를 묻습니다), 옵션 `luks` 입니다. 열은 공백으로 구분합니다. (기존 주석 줄은 그대로)',
     '필드 순서는 파일 맨 위 주석에 적혀 있습니다.',
     "echo 'secure UUID=aaaa-bbbb none luks' >> /tmp/crypttab\ncat /tmp/crypttab\n\n# 이 줄은 열기만 한다. 마운트는 /etc/fstab 에 /dev/mapper/secure 를 따로 적어야 한다. 키 파일을 쓰면 암호 입력 없이 열리지만 그 파일이 곧 열쇠라 보관 위치가 중요하다",
     S121, [chk('crypttab 줄이 정확하다', 'awk \'!/^#/ && $1=="secure" && $2=="UUID=aaaa-bbbb" && $3=="none" && $4 ~ /luks/ {f=1} END{exit !f}\' /tmp/crypttab'), chk('주석 줄이 남았다', 'grep -q "^# <name>" /tmp/crypttab')])
b.choice('암호를 잃으면', 'LUKS 로 암호화한 디스크의 **모든 키슬롯의 암호를 잃었습니다.** 어떻게 되나요?', '암호화의 목적을 생각해 보세요. 열쇠 없이 열 수 있다면 보호가 아닙니다.',
         ['데이터를 복구할 수 없다', '관리자 권한으로 암호를 재설정할 수 있다', '제조사에 요청하면 복구해 준다', '디스크를 재부팅하면 자동으로 풀린다'], 0,
         'LUKS 는 암호에서 키를 만들어 데이터를 암호화하므로, 암호도 키 파일도 없으면 복구할 방법이 없습니다. 그래서 비상용 암호를 `luksAddKey` 로 키슬롯에 따로 등록해 보관합니다. 헤더 백업(`luksHeaderBackup`)은 헤더가 손상될 때를 위한 것이고 암호 분실은 복구하지 못합니다.')
b.choice('암호화가 지켜 주는 범위', '서버의 LUKS 디스크가 **열려서 마운트된 상태**입니다. 이때 디스크 암호화가 막아 주지 못하는 것은?', '암호화는 디스크가 닫혀 있을 때의 보호입니다.',
         ['서버에 로그인한 공격자가 마운트된 파일을 읽는 것', '디스크를 뽑아 다른 곳에서 읽으려는 시도', '폐기한 디스크에서 데이터를 복원하려는 시도', '분실한 장비에서 디스크를 꺼내 분석하는 시도'], 0,
         'LUKS 는 저장된(at-rest) 데이터를 지킵니다. 열려서 마운트되면 운영체제가 평문으로 읽어 주므로 로그인한 공격자나 악성 프로세스는 읽을 수 있습니다. 접근 권한과 별개의 보호입니다.')
b.choice('luksFormat 주의', '데이터가 들어 있는 `/dev/vdb` 에 `cryptsetup luksFormat` 을 실행하면 어떻게 되나요?', '"포맷"이라는 이름 그대로입니다.',
         ['기존 데이터가 파괴되고 암호화된 빈 장치가 된다', '기존 데이터가 그대로 보존된 채 암호화된다', '아무 일도 일어나지 않고 확인 메시지만 뜬다', '파일시스템만 지워지고 파티션은 그대로 남는다'], 0,
         'luksFormat 은 장치 앞부분에 LUKS 헤더를 쓰고 데이터는 새 키로 취급하므로 이전 내용을 읽을 수 없게 됩니다. 이미 데이터가 있다면 백업한 뒤 포맷하거나 다른 방식의 변환 도구를 써야 합니다.')
b.fill('LUKS 포맷', '장치를 처음 LUKS 로 만드는 `cryptsetup` 하위 명령을 채우세요.', '`luks` 로 시작하고 만든다는 뜻의 단어가 이어집니다.',
       'cryptsetup {0} /dev/vdb', ['luksFormat', 'luksOpen', 'luksClose', 'luksDump'], [0],
       '`luksFormat` 은 LUKS 헤더를 만들어 장치를 암호화합니다. `luksOpen` 은 열기, `luksClose` 는 닫기, `luksDump` 는 헤더 정보 출력입니다.')
b.order('암호화 디스크 만들기', '새 디스크에 암호화된 파일시스템을 만들어 사용하는 올바른 순서로 놓으세요.', '매핑 장치가 있어야 그 위에 파일시스템을 만들 수 있습니다.',
        ['매핑된 장치를 마운트한다', 'LUKS 로 장치를 포맷한다', '매핑된 장치에 파일시스템을 만든다', '암호로 장치를 열어 매핑한다'], [1, 3, 2, 0],
        '장치를 LUKS 로 포맷하고, 열어서 /dev/mapper 장치로 매핑하고, 그 위에 파일시스템을 만든 뒤, 마운트해서 사용합니다.')

if __name__ == '__main__':
    preview(b)
