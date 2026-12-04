-- 세트 1006. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1006.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1006, '스왑 파일과 시그니처 다루기: 스왑 파일 만들기, 남은 시그니처 읽기, 백업 남기며 지우기, 실수로 지운 것 되살리기', '앞 퀴즈에서 본 mkswap 과 wipefs 를 디스크 이미지 파일에 직접 써 봅니다. 스왑 파일을 안전한 권한으로 만들고, 다시 쓸 디스크에 남은 파일시스템 표시(시그니처)를 읽고, 백업을 남기며 지우고, 실수로 지운 것을 백업으로 되살립니다.', 'linux', '스토리지'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1006);
UPDATE quest_set SET display_order = 0, unit_id = (SELECT id FROM unit WHERE id = 71), icon = '🧽' WHERE id = 1006;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '메모리가 모자란 서버에 스왑 파일을 붙이거나, 다른 용도로 쓰던 디스크를 다시 쓰기 전에 남은 흔적을 지우고, 잘못 지웠을 때 되살리는 데 써요.' WHERE id = 1006;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1006, 1, '스왑 파일 만들기', '`/srv/swap/swapfile` 에 64MiB 크기의 스왑 파일을 만드세요. 다른 사용자가 읽을 수 없게 권한은 600 이어야 하고, 레이블은 `swap1` 입니다. 이 실습 환경은 `swapon` 권한이 없으니 스왑 영역을 만드는 데까지만 합니다.', '빈 파일을 원하는 크기로 만든 뒤(fallocate 나 dd), 권한을 먼저 좁히고 mkswap 으로 스왑 영역 표시를 씁니다. mkswap 에는 레이블 옵션이 있습니다.', 'mkdir -p /srv/swap
fallocate -l 64M /srv/swap/swapfile
chmod 600 /srv/swap/swapfile
mkswap -L swap1 /srv/swap/swapfile
blkid /srv/swap/swapfile

# 실제 서버라면 swapon /srv/swap/swapfile 로 켜고, fstab 에 ''/srv/swap/swapfile none swap defaults 0 0'' 을 넣는다. 권한이 넓으면 메모리 내용이 새어 나갈 수 있어 mkswap 이 경고한다', '["sh", "-c", "rm -rf /srv/wipe /srv/swap /tmp/sig.txt /root/wipefs-*.bak /var/tmp/.wipe_answer; mkdir -p /srv/wipe"]', '["sh", "-c", "( [ \\"$(stat -c %s /srv/swap/swapfile 2>/dev/null)\\" = 67108864 ] ) && ( [ \\"$(stat -c %a /srv/swap/swapfile)\\" = 600 ] ) && ( [ \\"$(blkid -s TYPE -o value /srv/swap/swapfile)\\" = swap ] && [ \\"$(blkid -s LABEL -o value /srv/swap/swapfile)\\" = swap1 ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "64MiB 파일이다", "cmd": ["sh", "-c", "[ \\"$(stat -c %s /srv/swap/swapfile 2>/dev/null)\\" = 67108864 ]"]}, {"label": "권한이 600 이다", "cmd": ["sh", "-c", "[ \\"$(stat -c %a /srv/swap/swapfile)\\" = 600 ]"]}, {"label": "스왑 영역이고 레이블이 swap1 이다", "cmd": ["sh", "-c", "[ \\"$(blkid -s TYPE -o value /srv/swap/swapfile)\\" = swap ] && [ \\"$(blkid -s LABEL -o value /srv/swap/swapfile)\\" = swap1 ]"]}]', '[{"title": "mkswap(8)", "url": "https://man7.org/linux/man-pages/man8/mkswap.8.html"}, {"title": "wipefs(8)", "url": "https://man7.org/linux/man-pages/man8/wipefs.8.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1006 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1006, 2, '남아 있는 시그니처 읽기', '다시 쓰려는 옛 디스크 `/srv/wipe/old.img` 에 이전 용도의 표시(시그니처)가 남아 있습니다. 지우지 말고 어떤 종류의 시그니처가 어느 위치(오프셋)에 있는지 `종류 오프셋` 꼴로 `/tmp/sig.txt` 에 쓰세요(예: `xfs 0x0`).', 'wipefs 를 옵션 없이 실행하면 지우지 않고 찾은 시그니처를 보여 줍니다. 표의 OFFSET·TYPE 칸을 보세요.', 'wipefs /srv/wipe/old.img
wipefs /srv/wipe/old.img | awk ''NR==2 {print $3, $2}'' > /tmp/sig.txt
cat /tmp/sig.txt

# ext4 의 표시(매직 넘버 53 ef)는 0x438, 4KiB 페이지 스왑의 표시(SWAPSPACE2)는 0xff6 에 있다. 이 몇 바이트만 지워도 blkid 가 알아보지 못한다', '["sh", "-c", "rm -rf /srv/wipe /srv/swap /tmp/sig.txt /root/wipefs-*.bak /var/tmp/.wipe_answer; mkdir -p /srv/wipe; truncate -s 32M /srv/wipe/old.img; if [ $(( $(od -An -tu1 -N1 /dev/urandom | tr -d '' '') % 2 )) = 0 ]; then mke2fs -q -t ext4 /srv/wipe/old.img; else mkswap /srv/wipe/old.img >/dev/null 2>&1; fi; wipefs /srv/wipe/old.img | awk ''NR==2 {print $3, $2}'' > /var/tmp/.wipe_answer"]', '["sh", "-c", "( [ -n \\"$(blkid -s TYPE -o value /srv/wipe/old.img)\\" ] ) && ( [ -s /var/tmp/.wipe_answer ] && [ \\"$(tr -s \\" \\\\t\\\\n\\" \\" \\" < /tmp/sig.txt | sed \\"s/^ //; s/ $//\\")\\" = \\"$(cat /var/tmp/.wipe_answer)\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "시그니처를 지우지 않았다", "cmd": ["sh", "-c", "[ -n \\"$(blkid -s TYPE -o value /srv/wipe/old.img)\\" ]"]}, {"label": "종류와 오프셋이 맞다", "cmd": ["sh", "-c", "[ -s /var/tmp/.wipe_answer ] && [ \\"$(tr -s \\" \\\\t\\\\n\\" \\" \\" < /tmp/sig.txt | sed \\"s/^ //; s/ $//\\")\\" = \\"$(cat /var/tmp/.wipe_answer)\\" ]"]}]', '[{"title": "mkswap(8)", "url": "https://man7.org/linux/man-pages/man8/mkswap.8.html"}, {"title": "wipefs(8)", "url": "https://man7.org/linux/man-pages/man8/wipefs.8.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1006 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1006, 3, '백업을 남기며 시그니처 지우기', '`/srv/wipe/reuse.img` 를 새 용도로 쓰려고 남은 시그니처를 모두 지우려 합니다. 혹시 잘못된 디스크일 때 되살릴 수 있게, 지운 바이트의 백업 파일을 `/root` 에 남기며 지우세요.', 'wipefs 에는 모두 지우는 옵션과, 지우기 전에 백업 파일을 남기는 옵션이 있습니다. 백업 파일은 실행한 사용자의 홈 폴더에 생깁니다. 지우기 전에 `-n` 으로 무엇이 지워질지 먼저 보세요.', 'wipefs -n -a /srv/wipe/reuse.img
wipefs -a -b /srv/wipe/reuse.img
ls /root/wipefs-*
blkid /srv/wipe/reuse.img; echo $?

# 백업 파일 이름에 장치 이름과 오프셋이 들어 있다(wipefs-reuse.img-0x00000438.bak). 운영 디스크라면 지우기 전에 장치 이름을 두 번 확인한다', '["sh", "-c", "rm -rf /srv/wipe /srv/swap /tmp/sig.txt /root/wipefs-*.bak /var/tmp/.wipe_answer; mkdir -p /srv/wipe; truncate -s 32M /srv/wipe/reuse.img; mke2fs -q -t ext4 -L oldlogs /srv/wipe/reuse.img"]', '["sh", "-c", "( [ -z \\"$(blkid -s TYPE -o value /srv/wipe/reuse.img)\\" ] && [ -z \\"$(wipefs /srv/wipe/reuse.img 2>/dev/null)\\" ] ) && ( ls /root/wipefs-reuse.img-0x*.bak >/dev/null 2>&1 )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "시그니처가 남아 있지 않다", "cmd": ["sh", "-c", "[ -z \\"$(blkid -s TYPE -o value /srv/wipe/reuse.img)\\" ] && [ -z \\"$(wipefs /srv/wipe/reuse.img 2>/dev/null)\\" ]"]}, {"label": "/root 에 백업 파일이 있다", "cmd": ["sh", "-c", "ls /root/wipefs-reuse.img-0x*.bak >/dev/null 2>&1"]}]', '[{"title": "mkswap(8)", "url": "https://man7.org/linux/man-pages/man8/mkswap.8.html"}, {"title": "wipefs(8)", "url": "https://man7.org/linux/man-pages/man8/wipefs.8.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1006 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1006, 4, '실수로 지운 시그니처 되살리기', '동료가 `/srv/wipe/data.img` 를 다른 디스크로 착각해 `wipefs -a -b` 로 시그니처를 지웠습니다. 다행히 `/root` 에 백업 파일이 남아 있습니다. 백업을 원래 자리에 다시 써서 `blkid` 가 원래 UUID 의 ext4 로 알아보게 하세요. 데이터 영역은 지워지지 않았습니다.', '백업 파일 이름 끝의 0x... 가 지운 자리(바이트 오프셋)입니다. dd 로 그 자리에 백업 내용을 쓰되, 파일 나머지를 자르지 않게 하세요(`seek`, `bs=1`, `conv=notrunc`).', 'ls /root/wipefs-data.img-*
blkid /srv/wipe/data.img; echo $?
f=$(ls /root/wipefs-data.img-0x*.bak)
off=${f##*-0x}; off=${off%.bak}
dd if=$f of=/srv/wipe/data.img bs=1 seek=$((0x$off)) conv=notrunc
blkid /srv/wipe/data.img

# wipefs 는 표시 몇 바이트만 지우므로, 그 바이트만 되돌리면 파일시스템이 그대로 살아난다. notrunc 가 없으면 dd 가 이미지를 잘라 버린다', '["sh", "-c", "rm -rf /srv/wipe /srv/swap /tmp/sig.txt /root/wipefs-*.bak /var/tmp/.wipe_answer; mkdir -p /srv/wipe; truncate -s 32M /srv/wipe/data.img; mke2fs -q -t ext4 -L data /srv/wipe/data.img; blkid -s UUID -o value /srv/wipe/data.img > /var/tmp/.wipe_answer; cd /root && wipefs -q -a -b /srv/wipe/data.img"]', '["sh", "-c", "( [ \\"$(stat -c %s /srv/wipe/data.img)\\" = 33554432 ] ) && ( [ \\"$(blkid -s TYPE -o value /srv/wipe/data.img)\\" = ext4 ] ) && ( [ -s /var/tmp/.wipe_answer ] && [ \\"$(blkid -s UUID -o value /srv/wipe/data.img)\\" = \\"$(cat /var/tmp/.wipe_answer)\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "이미지 크기가 그대로다", "cmd": ["sh", "-c", "[ \\"$(stat -c %s /srv/wipe/data.img)\\" = 33554432 ]"]}, {"label": "ext4 로 다시 알아본다", "cmd": ["sh", "-c", "[ \\"$(blkid -s TYPE -o value /srv/wipe/data.img)\\" = ext4 ]"]}, {"label": "원래 UUID 그대로다", "cmd": ["sh", "-c", "[ -s /var/tmp/.wipe_answer ] && [ \\"$(blkid -s UUID -o value /srv/wipe/data.img)\\" = \\"$(cat /var/tmp/.wipe_answer)\\" ]"]}]', '[{"title": "mkswap(8)", "url": "https://man7.org/linux/man-pages/man8/mkswap.8.html"}, {"title": "wipefs(8)", "url": "https://man7.org/linux/man-pages/man8/wipefs.8.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1006 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1006, 5, '스왑 파일 권한', '스왑 파일을 만들고 `mkswap` 을 했더니 `insecure permissions 0644` 경고가 납니다. 왜 문제일까요?', '스왑에는 무엇이 내려가 쓰이는지 생각해 보세요.', NULL, NULL, '[]', 'choice', '["커널이 스왑 파일을 쓸 수 없다", "메모리에서 내려간 내용(비밀번호 등)을 다른 사용자가 읽을 수 있다", "스왑이 켜지지 않는다", "디스크 공간이 두 배로 든다"]', 1, '스왑에는 메모리 내용이 그대로 내려가 쓰입니다. 누구나 읽을 수 있으면 다른 사용자가 비밀번호 같은 값을 볼 수 있으니 `chmod 600` 으로 root 만 읽게 합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1006 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1006, 6, '지우기 전에 무엇이 지워질지 보기', '디스크의 시그니처를 모두 지우기 전에, 실제로는 지우지 않고 무엇이 지워질지만 보려 합니다. 빈칸을 고르세요.', '많은 도구에서 "실행하지 않고 보여만 주기" 옵션은 같은 글자입니다.', NULL, NULL, '[]', 'fill', '["-n", "-f", "-b", "-q"]', NULL, '`-n`(--no-act)은 실제로 쓰지 않고 지울 것만 보여 줍니다. `-f` 는 강제, `-b` 는 백업 남기기, `-q` 는 조용히입니다.', '[0]', 'wipefs {0} -a /dev/sdb', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1006 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1006, 7, '다른 용도로 쓰던 디스크를 다시 쓰는 순서', '예전에 다른 서버에서 쓰던 디스크를 새 스왑 영역으로 다시 쓰려 합니다. 안전한 순서로 카드를 놓으세요.', '되돌릴 수 있는 길을 남겨 두고 지웁니다.', NULL, NULL, '[]', 'order', '["mkswap 으로 새 스왑 영역을 만든다", "wipefs 로 남은 시그니처를 읽어 맞는 디스크인지 확인한다", "blkid 로 swap 으로 보이는지 확인한다", "wipefs -a -b 로 백업을 남기며 지운다"]', NULL, '먼저 남은 시그니처로 맞는 디스크인지 확인하고, 백업을 남기며 지운 뒤, 새 스왑 영역을 만들고, blkid 로 결과를 확인합니다.', '[1, 3, 0, 2]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1006 AND order_index = 7);
