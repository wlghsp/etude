-- 세트 1027. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1027.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1027, 'RAID 를 손으로 해 보기: 컨트롤러 없이 RAID 0 볼륨 되살리기, chunk 크기와 디스크 순서 찾기, 패리티로 잃은 디스크 만들기, 안 맞는 줄무늬 찾기, RAID 5·6 용량', 'RAID 가 디스크에 데이터를 어떻게 나눠 쓰고 패리티로 어떻게 되살리는지 이미지 파일에 dd·cmp·perl 로 직접 해 봅니다. 샌드박스에는 mdadm 이 없어 디스크 대신 이미지 파일을 씁니다.', 'linux', '스토리지'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1027);
UPDATE quest_set SET display_order = 0, unit_id = (SELECT id FROM unit WHERE id = 21), icon = '🧩' WHERE id = 1027;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = 'RAID 컨트롤러가 죽어 디스크만 남았거나 디스크 하나를 잃었을 때, 줄무늬와 패리티로 데이터를 되살리는 원리대로 직접 꺼낼 수 있어요.' WHERE id = 1027;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1027, 1, 'RAID 0 디스크 두 장에서 볼륨 되살리기', 'RAID 0(줄무늬) 컨트롤러가 고장 나 디스크 두 장만 남았습니다. 각 디스크를 통째로 뜬 이미지가 `/srv/raid/disk0.img`(첫 번째 디스크)와 `/srv/raid/disk1.img` 입니다. 이 배열은 chunk 크기 **64KiB** 로, 볼륨의 0번 chunk 는 disk0, 1번은 disk1, 2번은 다시 disk0 … 순서로 번갈아 썼습니다.

두 이미지를 다시 엮어 원래 볼륨을 `/restore/vol.img` 로 만드세요. 볼륨에는 ext4 파일시스템이 들어 있어서, 제대로 엮었다면 점검(`e2fsck -fn`)이 깨끗해야 합니다.', 'dd 의 bs 를 chunk 크기로 맞추면 skip=i, count=1 로 i 번째 chunk 하나만 읽을 수 있습니다. i 를 0 부터 늘려 가며 disk0 의 i 번째, disk1 의 i 번째를 번갈아 이어 붙이면 됩니다.', 'ls -l /srv/raid
n=$(( $(stat -c %s /srv/raid/disk0.img) / 65536 ))
for i in $(seq 0 $((n-1))); do
  dd if=/srv/raid/disk0.img bs=64K skip=$i count=1 status=none
  dd if=/srv/raid/disk1.img bs=64K skip=$i count=1 status=none
done > /restore/vol.img
blkid /restore/vol.img
e2fsck -fn /restore/vol.img

# RAID 0 은 볼륨을 chunk 단위로 잘라 디스크마다 번갈아 쓴다. 디스크 하나만으로는 파일 하나도 온전히 읽을 수 없어서, 한 장만 잃어도 볼륨 전체를 잃는다', '["sh", "-c", "rm -rf /srv/raid /restore /tmp/src /tmp/*.txt /var/tmp/.lab_answer; mkdir -p /srv/raid /restore /tmp/src/data /tmp/src/conf; for i in $(seq 1 24); do head -c $(( $(od -An -N2 -tu2 /dev/urandom) * 3 )) /dev/urandom > /tmp/src/data/f$i.bin; done; echo \\"order=$(od -An -N4 -tu4 /dev/urandom | tr -d '' '')\\" > /tmp/src/conf/app.conf; truncate -s 8M /tmp/vol.img; mke2fs -q -t ext4 -d /tmp/src /tmp/vol.img; rm -rf /tmp/src; sha256sum /tmp/vol.img | cut -d'' '' -f1 > /var/tmp/.lab_answer; N=$(( 8192 / 64 )); for i in $(seq 0 $((N-1))); do if [ $((i%2)) = 0 ]; then o=/srv/raid/disk0.img; else o=/srv/raid/disk1.img; fi; dd if=/tmp/vol.img bs=64K skip=$i count=1 status=none >> $o; done; rm -f /tmp/vol.img"]', '["sh", "-c", "( [ \\"$(blkid -p -s TYPE -o value /restore/vol.img 2>/dev/null)\\" = ext4 ] && e2fsck -fn /restore/vol.img >/dev/null 2>&1 ) && ( [ \\"$(sha256sum /restore/vol.img 2>/dev/null | cut -d\\" \\" -f1)\\" = \\"$(sed -n 1p /var/tmp/.lab_answer)\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "ext4 로 보이고 점검이 깨끗하다", "cmd": ["sh", "-c", "[ \\"$(blkid -p -s TYPE -o value /restore/vol.img 2>/dev/null)\\" = ext4 ] && e2fsck -fn /restore/vol.img >/dev/null 2>&1"]}, {"label": "원래 볼륨과 똑같다", "cmd": ["sh", "-c", "[ \\"$(sha256sum /restore/vol.img 2>/dev/null | cut -d\\" \\" -f1)\\" = \\"$(sed -n 1p /var/tmp/.lab_answer)\\" ]"]}]', '[{"title": "dd(1)", "url": "https://man7.org/linux/man-pages/man1/dd.1.html"}, {"title": "cmp(1)", "url": "https://man7.org/linux/man-pages/man1/cmp.1.html"}, {"title": "Linux md(4) - RAID 수준과 chunk", "url": "https://man7.org/linux/man-pages/man4/md.4.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1027 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1027, 2, 'chunk 크기와 디스크 순서를 모를 때', '이번에는 설정 기록이 없는 RAID 0 디스크 두 장 `/srv/raid/sdb.img`·`/srv/raid/sdc.img` 가 남았습니다. 어느 쪽이 첫 번째 디스크인지, chunk 크기가 16·32·128KiB 중 무엇인지 모릅니다. 볼륨에는 ext4 가 들어 있습니다.

맞는 조합을 찾아 볼륨을 `/restore/vol.img` 로 되살리고, 찾은 chunk 크기를 KiB 단위 숫자만 `/tmp/chunk.txt` 에 쓰세요. 디스크 이미지는 고치지 마세요.', '첫 번째 디스크의 맨 앞 chunk 에는 볼륨의 맨 앞(ext4 슈퍼블록)이 있습니다. 순서를 잘못 고르면 blkid 가 아무것도 못 알아봅니다. chunk 크기를 잘못 고르면 blkid 는 ext4 라고 해도 e2fsck -fn 이 오류를 냅니다. 조합마다 엮어 보고 점검 결과로 고르세요.', 'blkid -p /srv/raid/sdb.img /srv/raid/sdc.img   # 맨 앞에 ext4 슈퍼블록이 보이는 쪽이 첫 번째 디스크
if blkid -p /srv/raid/sdb.img >/dev/null 2>&1; then first=/srv/raid/sdb.img; second=/srv/raid/sdc.img; else first=/srv/raid/sdc.img; second=/srv/raid/sdb.img; fi
for c in 16 32 128; do
  n=$(( $(stat -c %s $first) / (c*1024) ))
  for i in $(seq 0 $((n-1))); do
    dd if=$first bs=${c}K skip=$i count=1 status=none
    dd if=$second bs=${c}K skip=$i count=1 status=none
  done > /tmp/try.img
  if e2fsck -fn /tmp/try.img >/dev/null 2>&1; then echo "chunk $c OK"; echo $c > /tmp/chunk.txt; cp /tmp/try.img /restore/vol.img; fi
done
cat /tmp/chunk.txt

# 실제로는 mdadm --examine 의 Chunk Size·Device Role 을 먼저 본다. 메타데이터까지 없으면 이렇게 파일시스템이 말이 되는 조합을 찾는 것이 복구 도구들이 하는 일이다', '["sh", "-c", "rm -rf /srv/raid /restore /tmp/src /tmp/*.txt /var/tmp/.lab_answer; mkdir -p /srv/raid /restore /tmp/src/data /tmp/src/conf; for i in $(seq 1 24); do head -c $(( $(od -An -N2 -tu2 /dev/urandom) * 3 )) /dev/urandom > /tmp/src/data/f$i.bin; done; echo \\"order=$(od -An -N4 -tu4 /dev/urandom | tr -d '' '')\\" > /tmp/src/conf/app.conf; truncate -s 8M /tmp/vol.img; mke2fs -q -t ext4 -d /tmp/src /tmp/vol.img; rm -rf /tmp/src; sha256sum /tmp/vol.img | cut -d'' '' -f1 > /var/tmp/.lab_answer; set -- 16 32 128; shift $(( $(od -An -N1 -tu1 /dev/urandom) % 3 )); C=$1; echo $C >> /var/tmp/.lab_answer; if [ $(( $(od -An -N1 -tu1 /dev/urandom) % 2 )) = 0 ]; then A=/srv/raid/sdb.img; B=/srv/raid/sdc.img; else A=/srv/raid/sdc.img; B=/srv/raid/sdb.img; fi; N=$(( 8192 / ${C} )); for i in $(seq 0 $((N-1))); do if [ $((i%2)) = 0 ]; then o=$A; else o=$B; fi; dd if=/tmp/vol.img bs=${C}K skip=$i count=1 status=none >> $o; done; rm -f /tmp/vol.img"]', '["sh", "-c", "( [ \\"$(tr -d \\" \\\\n\\" < /tmp/chunk.txt 2>/dev/null)\\" = \\"$(sed -n 2p /var/tmp/.lab_answer)\\" ] ) && ( [ \\"$(sha256sum /restore/vol.img 2>/dev/null | cut -d\\" \\" -f1)\\" = \\"$(sed -n 1p /var/tmp/.lab_answer)\\" ] ) && ( [ -s /srv/raid/sdb.img ] && [ -s /srv/raid/sdc.img ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "chunk 크기가 맞다", "cmd": ["sh", "-c", "[ \\"$(tr -d \\" \\\\n\\" < /tmp/chunk.txt 2>/dev/null)\\" = \\"$(sed -n 2p /var/tmp/.lab_answer)\\" ]"]}, {"label": "원래 볼륨과 똑같다", "cmd": ["sh", "-c", "[ \\"$(sha256sum /restore/vol.img 2>/dev/null | cut -d\\" \\" -f1)\\" = \\"$(sed -n 1p /var/tmp/.lab_answer)\\" ]"]}, {"label": "디스크 이미지 두 장이 그대로 있다", "cmd": ["sh", "-c", "[ -s /srv/raid/sdb.img ] && [ -s /srv/raid/sdc.img ]"]}]', '[{"title": "dd(1)", "url": "https://man7.org/linux/man-pages/man1/dd.1.html"}, {"title": "cmp(1)", "url": "https://man7.org/linux/man-pages/man1/cmp.1.html"}, {"title": "Linux md(4) - RAID 수준과 chunk", "url": "https://man7.org/linux/man-pages/man4/md.4.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1027 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1027, 3, '패리티로 잃은 디스크 다시 만들기', '데이터 디스크 두 장과 패리티 디스크 한 장으로 된 배열에서 `disk1` 이 고장 나 빠졌습니다. 남은 것은 `/srv/raid/disk0.img` 와 `/srv/raid/parity.img` 입니다. 패리티는 같은 위치의 disk0 바이트와 disk1 바이트를 XOR 한 값입니다(RAID 5 는 이 패리티를 디스크마다 돌려 가며 두지만 원리는 같습니다).

잃은 disk1 을 `/restore/disk1.img` 로 다시 만드세요. 두 파일을 바이트끼리 XOR 하는 데는 perl 을 쓸 수 있습니다.', 'A XOR B = P 이면 A XOR P = B 입니다. perl 에서 문자열 두 개에 ^ 를 쓰면 바이트끼리 XOR 합니다. 두 파일을 같은 크기 조각으로 읽어 조각끼리 XOR 한 결과를 이어서 출력하세요.', 'perl -e ''open(A,"<:raw",shift); open(B,"<:raw",shift); binmode STDOUT;
  while (read(A,$x,65536)) { read(B,$y,65536); print $x ^ $y }'' /srv/raid/disk0.img /srv/raid/parity.img > /restore/disk1.img
ls -l /restore/disk1.img

# 남은 디스크를 전부 끝까지 읽어야 하나를 되살릴 수 있다. 그래서 큰 디스크의 RAID 5 는 재구축이 오래 걸리고, 그동안 디스크 하나가 더 고장 나면 데이터를 잃는다(RAID 6 이 패리티를 둘 두는 이유)', '["sh", "-c", "rm -rf /srv/raid /restore /tmp/src /tmp/*.txt /var/tmp/.lab_answer; mkdir -p /srv/raid /restore /tmp/src/data /tmp/src/conf; head -c 4M /dev/urandom > /srv/raid/disk0.img; head -c 4M /dev/urandom > /tmp/d1.img; perl -e ''open(A,\\"<:raw\\",shift); open(B,\\"<:raw\\",shift); binmode STDOUT; while (read(A,$x,65536)) { read(B,$y,65536); print $x ^ $y }'' /srv/raid/disk0.img /tmp/d1.img > /srv/raid/parity.img; sha256sum /tmp/d1.img | cut -d'' '' -f1 > /var/tmp/.lab_answer; rm -f /tmp/d1.img; rm -rf /tmp/src"]', '["sh", "-c", "( [ \\"$(sha256sum /restore/disk1.img 2>/dev/null | cut -d\\" \\" -f1)\\" = \\"$(cat /var/tmp/.lab_answer)\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "되살린 disk1 이 원래 디스크와 똑같다", "cmd": ["sh", "-c", "[ \\"$(sha256sum /restore/disk1.img 2>/dev/null | cut -d\\" \\" -f1)\\" = \\"$(cat /var/tmp/.lab_answer)\\" ]"]}]', '[{"title": "dd(1)", "url": "https://man7.org/linux/man-pages/man1/dd.1.html"}, {"title": "cmp(1)", "url": "https://man7.org/linux/man-pages/man1/cmp.1.html"}, {"title": "Linux md(4) - RAID 수준과 chunk", "url": "https://man7.org/linux/man-pages/man4/md.4.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1027 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1027, 4, '패리티가 안 맞는 줄무늬 찾기', '정기 점검(scrub)에서 `mismatch_cnt` 가 0 이 아니라는 경고가 왔습니다. `/srv/raid/disk0.img`·`/srv/raid/disk1.img`·`/srv/raid/parity.img` 는 chunk 64KiB 인 배열의 세 디스크이고, 패리티는 disk0 와 disk1 을 XOR 한 값이어야 합니다. 어딘가 한 chunk 에서 바이트 몇 개가 조용히 바뀌었습니다.

패리티가 맞지 않는 **chunk 번호**(0 부터 셉니다)를 숫자만 `/tmp/bad_chunk.txt` 에 쓰세요. 디스크 이미지는 고치지 마세요.', 'disk0 와 disk1 을 XOR 해 "있어야 할 패리티"를 만들고, 실제 parity.img 와 cmp 로 비교하면 처음 다른 바이트 위치가 나옵니다. cmp 는 위치를 1 부터 셉니다. 바이트 위치를 chunk 크기로 나누면 chunk 번호입니다.', 'perl -e ''open(A,"<:raw",shift); open(B,"<:raw",shift); binmode STDOUT;
  while (read(A,$x,65536)) { read(B,$y,65536); print $x ^ $y }'' /srv/raid/disk0.img /srv/raid/disk1.img > /tmp/expect.img
cmp /tmp/expect.img /srv/raid/parity.img
# 예: differ: byte 2297123, line 9001
pos=$(cmp /tmp/expect.img /srv/raid/parity.img | awk ''{print $5}'' | tr -d ,)
echo $(( (pos - 1) / 65536 )) > /tmp/bad_chunk.txt
cat /tmp/bad_chunk.txt

# 패리티만으로는 데이터 디스크와 패리티 중 어느 쪽이 틀렸는지 모른다. md 의 repair 는 패리티를 데이터에 맞춰 다시 쓸 뿐이라, 그 chunk 에 걸친 파일은 백업과 체크섬으로 확인해야 한다', '["sh", "-c", "rm -rf /srv/raid /restore /tmp/src /tmp/*.txt /var/tmp/.lab_answer; mkdir -p /srv/raid /restore /tmp/src/data /tmp/src/conf; head -c 4M /dev/urandom > /srv/raid/disk0.img; head -c 4M /dev/urandom > /srv/raid/disk1.img; perl -e ''open(A,\\"<:raw\\",shift); open(B,\\"<:raw\\",shift); binmode STDOUT; while (read(A,$x,65536)) { read(B,$y,65536); print $x ^ $y }'' /srv/raid/disk0.img /srv/raid/disk1.img > /srv/raid/parity.img; k=$(( $(od -An -N1 -tu1 /dev/urandom) % 62 + 1 )); off=$(( k * 65536 + $(od -An -N2 -tu2 /dev/urandom) % 60000 )); head -c 16 /dev/urandom | dd of=/srv/raid/disk1.img bs=1 seek=$off conv=notrunc status=none; echo $k > /var/tmp/.lab_answer; sha256sum /srv/raid/*.img > /var/tmp/.lab_sums; rm -rf /tmp/src"]', '["sh", "-c", "( [ \\"$(tr -d \\" \\\\n\\" < /tmp/bad_chunk.txt 2>/dev/null)\\" = \\"$(cat /var/tmp/.lab_answer)\\" ] ) && ( sha256sum -c --quiet /var/tmp/.lab_sums >/dev/null 2>&1 )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "chunk 번호가 맞다", "cmd": ["sh", "-c", "[ \\"$(tr -d \\" \\\\n\\" < /tmp/bad_chunk.txt 2>/dev/null)\\" = \\"$(cat /var/tmp/.lab_answer)\\" ]"]}, {"label": "디스크 이미지를 고치지 않았다", "cmd": ["sh", "-c", "sha256sum -c --quiet /var/tmp/.lab_sums >/dev/null 2>&1"]}]', '[{"title": "dd(1)", "url": "https://man7.org/linux/man-pages/man1/dd.1.html"}, {"title": "cmp(1)", "url": "https://man7.org/linux/man-pages/man1/cmp.1.html"}, {"title": "Linux md(4) - RAID 수준과 chunk", "url": "https://man7.org/linux/man-pages/man4/md.4.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1027 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1027, 5, '크기가 다른 디스크로 만든 RAID 5·6 의 용량', '새 서버의 디스크 네 장으로 RAID 를 만들려 합니다. `/srv/raid/disks.txt` 에 디스크마다 이름과 크기(바이트)가 있는데, 모델이 섞여 크기가 조금씩 다릅니다. 네 장을 모두 써서 RAID 5 로 만들 때와 RAID 6 으로 만들 때 쓸 수 있는 용량을 **GiB** 단위 정수로 구해, 첫 줄에 RAID 5, 둘째 줄에 RAID 6 값을 `/tmp/usable.txt` 에 쓰세요. (1GiB = 1073741824 바이트, 메타데이터가 차지하는 공간은 무시합니다.)', 'RAID 는 모든 디스크를 가장 작은 디스크 크기만큼만 씁니다. RAID 5 는 디스크 한 장 몫, RAID 6 은 두 장 몫을 패리티에 씁니다.', 'cat /srv/raid/disks.txt
min=$(sort -k2 -n /srv/raid/disks.txt | head -1 | awk ''{print $2 / 1073741824}'')
echo $(( 3 * min )) > /tmp/usable.txt
echo $(( 2 * min )) >> /tmp/usable.txt
cat /tmp/usable.txt

# 큰 디스크의 남는 부분은 버려진다. 크기가 다른 디스크를 섞을 때는 가장 작은 디스크가 기준이고, 나중에 교체 디스크도 그보다 작으면 넣을 수 없다', '["sh", "-c", "rm -rf /srv/raid /restore /tmp/src /tmp/*.txt /var/tmp/.lab_answer; mkdir -p /srv/raid /restore /tmp/src/data /tmp/src/conf; rm -rf /tmp/src; : > /var/tmp/.lab_answer; min=999999; i=0; for d in sdb sdc sdd sde; do g=$(( 1800 + $(od -An -N2 -tu2 /dev/urandom) % 200 )); [ $g -lt $min ] && min=$g; printf ''%s %d\\\\n'' /dev/$d $(( g * 1073741824 )) >> /srv/raid/disks.txt; i=$((i+1)); done; echo $(( 3 * min )) >> /var/tmp/.lab_answer; echo $(( 2 * min )) >> /var/tmp/.lab_answer"]', '["sh", "-c", "( [ \\"$(sed -n 1p /tmp/usable.txt 2>/dev/null | tr -d \\" \\")\\" = \\"$(sed -n 1p /var/tmp/.lab_answer)\\" ] ) && ( [ \\"$(sed -n 2p /tmp/usable.txt 2>/dev/null | tr -d \\" \\")\\" = \\"$(sed -n 2p /var/tmp/.lab_answer)\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "RAID 5 용량이 맞다", "cmd": ["sh", "-c", "[ \\"$(sed -n 1p /tmp/usable.txt 2>/dev/null | tr -d \\" \\")\\" = \\"$(sed -n 1p /var/tmp/.lab_answer)\\" ]"]}, {"label": "RAID 6 용량이 맞다", "cmd": ["sh", "-c", "[ \\"$(sed -n 2p /tmp/usable.txt 2>/dev/null | tr -d \\" \\")\\" = \\"$(sed -n 2p /var/tmp/.lab_answer)\\" ]"]}]', '[{"title": "dd(1)", "url": "https://man7.org/linux/man-pages/man1/dd.1.html"}, {"title": "cmp(1)", "url": "https://man7.org/linux/man-pages/man1/cmp.1.html"}, {"title": "Linux md(4) - RAID 수준과 chunk", "url": "https://man7.org/linux/man-pages/man4/md.4.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1027 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1027, 6, 'RAID 0 디스크 한 장만 남았을 때', 'chunk 64KiB 인 RAID 0 디스크 두 장 중 한 장이 완전히 고장 났습니다. 남은 한 장에서 무엇을 건질 수 있을까요?', '볼륨의 연속된 내용이 디스크에 어떻게 놓이는지 떠올려 보세요.', NULL, NULL, '[]', 'choice', '["파일의 절반은 온전히 남는다", "64KiB 보다 큰 파일은 거의 온전히 건질 수 없고, 파일시스템 구조도 반쪽이라 사실상 볼륨 전체를 잃는다", "파일시스템 점검으로 빠진 chunk 를 다시 만들 수 있다", "패리티가 있어 시간이 걸려도 모두 되살릴 수 있다"]', 1, 'RAID 0 은 볼륨을 chunk 단위로 번갈아 씁니다. chunk 보다 큰 파일은 두 디스크에 나뉘어 있어 한쪽만으로는 이어지지 않고, 파일시스템 메타데이터도 반쪽만 남습니다. 패리티가 없으니 되살릴 근거도 없습니다. RAID 0 은 성능을 위한 구성이고, 데이터 보호는 백업에 맡깁니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1027 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1027, 7, '잃은 디스크 되살리기 공식', '데이터 디스크 D0·D1 과 패리티 P(= D0 XOR D1) 로 된 배열에서 D0 를 잃었습니다. 빈칸을 고르세요.', 'XOR 은 같은 값을 두 번 하면 원래대로 돌아옵니다.', NULL, NULL, '[]', 'fill', '["P", "D0", "D1", "0"]', NULL, 'D1 XOR P = D1 XOR (D0 XOR D1) = D0 입니다. 남은 디스크 전부와 패리티를 XOR 하면 잃은 하나를 다시 만들 수 있어서, 패리티 하나로는 디스크 하나까지만 견딥니다.', '[0]', 'D0 = D1 XOR {0}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1027 AND order_index = 7);
