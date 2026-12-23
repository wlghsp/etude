import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1073: 시스템 설계 단원 88(파일·이미지 저장과 전송) 실습 2 — openssl·od·find·tar 로 파일 저장소 운영. 868 뒤에 둔다.
# 근거: 2026-12-05 실습 비율 보강(Jiho "진행하시죠", 시스템 설계 19.3% → 29% 목표). 단원 88 은 17%(퀴즈 866·867, 실습 868).
#   번호 1070~1099 (1050~1059 소진, 1063~1069 는 OpenStack 몫).
# 비교한 세트: 866(업로드 분리·비공개 파일·이어 올리기·썸네일 퀴즈, 서명된 주소 순서), 867(HTML 인 프로필 사진·남은 첨부·콜드 보관 퀴즈),
#   868(큰 첨부 막기·같은 이름 덮어쓰기·옛 사진 캐시), 1050(openssl 인증서), 리눅스 분야 find·tar 실습.
#   겹치지 않게: 서명된 주소의 서명·만료 검사를 직접 만들기(HMAC), 확장자와 다른 내용의 업로드를 첫 바이트로 가려내기,
#   글에서 참조하지 않는 첨부 중 오래된 것만 치우기, 1년 넘게 안 바뀐 계약서를 묶어 콜드 보관으로 옮기기를 다룬다.
# 샌드박스 linux(etude-linux: openssl 3.0, od, find, tar). `file` 명령은 없다(첫 바이트를 od 로 본다).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def setup(body):
    return ("rm -rf /srv/lab /srv/.lab* /tmp/*.txt; mkdir -p /srv/lab; " + put('/srv/.lab_s.sh', 'set -e\ncd /srv/lab\n' + body)
            + "; sh /srv/.lab_s.sh; rc=$?; rm -f /srv/.lab_s.sh; [ $rc = 0 ]")

b = SetBuilder(1073, '파일 저장소 실습 2: 서명된 주소 검사, 확장자와 다른 업로드, 아무도 안 쓰는 첨부, 콜드 보관',
               '파일 저장소를 운영하며 생기는 일을 `openssl`·`od`·`find`·`tar` 로 직접 처리합니다. 서명된 내려받기 주소에서 만료뿐 아니라 서명까지 검사하고, '
               '이미지라며 올라온 파일 중 내용이 다른 것을 첫 바이트로 가려내고, 글에서 쓰지 않는 첨부 중 오래된 것만 치우고, 1년 넘게 안 바뀐 계약서를 묶어 콜드 보관으로 옮깁니다.',
               'linux', '시스템 설계', 88, 0, '🗂️',
               [{"title": "openssl-dgst (HMAC)", "url": "https://docs.openssl.org/3.0/man1/openssl-dgst/"},
                {"title": "Amazon S3: Presigned URLs", "url": "https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html"},
                {"title": "List of file signatures", "url": "https://en.wikipedia.org/wiki/List_of_file_signatures"},
                {"title": "find(1)", "url": "https://man7.org/linux/man-pages/man1/find.1.html"}], 1073)
b.use_case = '파일 내려받기 주소를 안전하게 만들거나, 수상한 업로드·남은 첨부·오래된 파일을 정리해야 할 때 명령 몇 줄로 처리할 수 있어요.'

# 1 서명된 주소
SIGN = ("#!/bin/sh\n# 내려받기 주소 만들기. 사용: sign.sh 경로 유효초  →  경로?exp=만료시각&sig=서명\n"
        "p=\"$1\"; e=$(( $(date +%s) + $2 ))\n"
        "s=$(printf '%s|%s' \"$p\" \"$e\" | openssl dgst -sha256 -hmac \"$(cat /srv/lab/secret)\" | awk '{print $NF}')\n"
        "echo \"$p?exp=$e&sig=$s\"\n")
VERIFY = ("#!/bin/sh\n# 내려받기 주소 검사. 사용: verify.sh '경로?exp=..&sig=..'  →  ok(종료 0) 또는 denied(종료 1)\n"
          "u=\"$1\"\n"
          "p=${u%%\\?*}\n"
          "e=$(echo \"$u\" | sed -n 's/.*[?&]exp=\\([0-9]*\\).*/\\1/p')\n"
          "s=$(echo \"$u\" | sed -n 's/.*[?&]sig=\\([0-9a-f]*\\).*/\\1/p')\n"
          "if [ -z \"$e\" ] || [ \"$e\" -lt \"$(date +%s)\" ]; then echo denied; exit 1; fi\n"
          "echo ok\n")
S1 = setup("tr -dc A-Za-z0-9 </dev/urandom | head -c 32 > secret\n"
           + put('sign.sh', SIGN) + "\n" + put('verify.sh', VERIFY) + "\nchmod +x sign.sh verify.sh\n")
V = '/srv/lab/verify.sh'
b.nt('서명된 내려받기 주소: 만료만 보고 서명은 안 본다',
     '비공개 파일은 `/srv/lab/sign.sh 경로 유효초` 가 만든 주소(`경로?exp=만료시각&sig=서명`)로만 내려받게 했습니다. 서명은 비밀 키 `/srv/lab/secret` 으로 `경로|만료시각` 을 HMAC-SHA256 한 16진수 값입니다. '
     '그런데 `/srv/lab/verify.sh` 는 **만료만 확인**해서, 누가 주소의 경로를 다른 파일로 바꾸거나 `exp` 를 늘려도 통과합니다.\n\n'
     '`verify.sh` 를 고쳐서 **서명이 맞고 만료 전**일 때만 `ok`(종료 코드 0), 아니면 `denied`(종료 코드 1)를 내게 하세요. `sign.sh` 와 비밀 키는 그대로 둡니다.',
     '`sign.sh` 와 같은 방법으로 `경로|exp` 의 서명을 다시 계산해 주소의 `sig` 와 비교하세요: `printf \'%s|%s\' "$p" "$e" | openssl dgst -sha256 -hmac "$(cat /srv/lab/secret)" | awk \'{print $NF}\'`. 만료 검사 다음 줄에 넣으면 됩니다.',
     "cat > /srv/lab/verify.sh <<'EOF'\n#!/bin/sh\nu=\"$1\"\np=${u%%\\?*}\ne=$(echo \"$u\" | sed -n 's/.*[?&]exp=\\([0-9]*\\).*/\\1/p')\ns=$(echo \"$u\" | sed -n 's/.*[?&]sig=\\([0-9a-f]*\\).*/\\1/p')\n"
     "if [ -z \"$e\" ] || [ \"$e\" -lt \"$(date +%s)\" ]; then echo denied; exit 1; fi\n"
     "want=$(printf '%s|%s' \"$p\" \"$e\" | openssl dgst -sha256 -hmac \"$(cat /srv/lab/secret)\" | awk '{print $NF}')\n"
     "if [ \"$s\" != \"$want\" ]; then echo denied; exit 1; fi\necho ok\nEOF\n"
     "cat /srv/lab/verify.sh\nu=$(/srv/lab/sign.sh /files/report.pdf 60); /srv/lab/verify.sh \"$u\"\n/srv/lab/verify.sh \"$(echo $u | sed 's#report#salary#')\"\n\n"
     "# 서명된 주소(S3 presigned URL 등)는 경로·만료·권한을 서명에 함께 묶어, 하나라도 바꾸면 서명이 맞지 않게 한다. 비교는 실제 서비스에서는 시간 차가 새지 않는 상수 시간 비교를 쓴다",
     S1,
     [chk('제대로 만든 주소는 ok', f'u=$(/srv/lab/sign.sh /files/a$(date +%N).pdf 60); {V} "$u" >/dev/null && [ "$({V} "$u")" = ok ]'),
      chk('경로를 바꾸면 denied', f'u=$(/srv/lab/sign.sh /files/a.pdf 60); t=$(echo "$u" | sed "s#/files/a.pdf#/files/b.pdf#"); ! {V} "$t" >/dev/null && [ "$({V} "$t")" = denied ]'),
      chk('exp 를 늘리면 denied', f'u=$(/srv/lab/sign.sh /files/a.pdf 60); e=$(echo "$u" | sed -n "s/.*exp=\\([0-9]*\\).*/\\1/p"); t=$(echo "$u" | sed "s/exp=$e/exp=$((e + 86400))/"); [ "$({V} "$t")" = denied ]'),
      chk('만료된 주소는 서명이 맞아도 denied', f'u=$(/srv/lab/sign.sh /files/a.pdf -5); ! {V} "$u" >/dev/null && [ "$({V} "$u")" = denied ]'),
      chk('서명이 없거나 엉터리면 denied', f'[ "$({V} "/files/a.pdf?exp=$(( $(date +%s) + 60 ))")" = denied ] && [ "$({V} "/files/a.pdf?exp=$(( $(date +%s) + 60 ))&sig=00ff")" = denied ]')])

# 2 확장자와 다른 업로드
S2 = setup(r'''mkdir uploads quarantine
i=0
for kind in $(for x in $(seq 1 18); do echo jpg; done; for x in $(seq 1 10); do echo png; done; echo html; echo html; echo zip; echo sh; echo pngjpg; echo jpgpng); do
  i=$((i+1)); n=$(tr -dc a-z </dev/urandom | head -c 6)
  case $kind in
    jpg)    f=$n.jpg; printf '\377\330\377\340' > uploads/$f ;;
    png)    f=$n.png; printf '\211PNG\r\n\032\n' > uploads/$f ;;
    html)   f=$n.jpg; printf '<html><script>alert(1)</script>' > uploads/$f; echo $f >> /srv/.lab_bad ;;
    zip)    f=$n.png; printf 'PK\003\004' > uploads/$f; echo $f >> /srv/.lab_bad ;;
    sh)     f=$n.jpg; printf '#!/bin/sh\nrm -rf /\n' > uploads/$f; echo $f >> /srv/.lab_bad ;;
    pngjpg) f=$n.png; printf '\377\330\377\341' > uploads/$f; echo $f >> /srv/.lab_bad ;;
    jpgpng) f=$n.jpg; printf '\211PNG\r\n\032\n' > uploads/$f; echo $f >> /srv/.lab_bad ;;
  esac
  head -c $(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 3000 + 100 )) /dev/urandom >> uploads/$f
done
sort /srv/.lab_bad -o /srv/.lab_bad
ls uploads | sort > /srv/.lab_all
''')
b.nt('이미지라며 올라왔지만 내용이 다른 파일 가려내기',
     '`/srv/lab/uploads/` 에는 사용자가 올린 프로필 사진(`.jpg`, `.png`)이 있습니다. 확장자만 보고 받았더니 HTML·압축 파일 등이 섞였습니다. 이 서버에는 `file` 명령이 없습니다.\n\n'
     '파일의 **첫 바이트**가 확장자와 맞지 않는 파일을 모두 `/srv/lab/quarantine/` 으로 옮기고(이름 그대로), 옮긴 파일 이름을 이름 순으로 한 줄에 하나씩 `/tmp/bad.txt` 에 쓰세요.\n\n'
     '- JPEG 는 `ff d8 ff` 로, PNG 는 `89 50 4e 47` 로 시작합니다.',
     '`od -An -tx1 -N4 파일` 은 첫 4바이트를 16진수로 보여 줍니다(`tr -d \' \'` 로 공백을 빼면 `ffd8ffe0` 같은 모양). 확장자별로 기대하는 앞부분과 비교하세요. `for f in *; do echo "$f $(od -An -tx1 -N4 "$f")"; done` 이면 한눈에 볼 수 있습니다.',
     "cd /srv/lab/uploads\nfor f in *; do\n  h=$(od -An -tx1 -N4 \"$f\" | tr -d ' \\n')\n  case \"$f\" in\n    *.jpg) case $h in ffd8ff*) continue ;; esac ;;\n    *.png) case $h in 89504e47) continue ;; esac ;;\n  esac\n  mv \"$f\" ../quarantine/ && echo \"$f\"\ndone | sort > /tmp/bad.txt\ncat /tmp/bad.txt\n\n"
     "# 확장자와 Content-Type 은 올리는 쪽이 마음대로 정한다. 서버는 내용의 첫 바이트(매직 넘버)로 형식을 확인하고, 이미지라면 다시 인코딩해 저장하며, 사용자 파일은 다른 도메인에서 내려준다",
     S2,
     [chk('/tmp/bad.txt 가 내용이 다른 파일 목록이다', '[ "$(grep . /tmp/bad.txt 2>/dev/null | tr -d " \\r")" = "$(cat /srv/.lab_bad)" ]'),
      chk('그 파일들만 quarantine 으로 옮겼다',
          '[ "$(ls /srv/lab/quarantine | sort)" = "$(cat /srv/.lab_bad)" ] && [ "$(ls /srv/lab/uploads | sort)" = "$(comm -23 /srv/.lab_all /srv/.lab_bad)" ]')])

# 3 아무도 안 쓰는 첨부
S3 = setup(r'''mkdir attachments trash
for i in $(seq 1 40); do a=att$(printf %03d $i); head -c 200 /dev/urandom > attachments/$a.bin; echo $a; done > /srv/.lab_allatt
shuf /srv/.lab_allatt > /srv/.lab_sh
head -24 /srv/.lab_sh | sort > /srv/.lab_used
sed -n 25,34p /srv/.lab_sh | sort > /srv/.lab_oldorphan
sed -n 35,40p /srv/.lab_sh | sort > /srv/.lab_neworphan
# 글 목록: 글번호<TAB>첨부들(쉼표). 첨부가 없는 글도 있다
{ k=0; for a in $(cat /srv/.lab_used); do k=$((k+1)); if [ $((k % 3)) = 0 ]; then printf ',%s' $a; else printf '\npost%03d\t%s' $k $a; fi; done; printf '\npost999\t\n'; } | grep . > posts.tsv
for a in $(cat /srv/.lab_allatt); do touch -d "$(( $(od -An -tu1 -N1 /dev/urandom | tr -d ' ') % 20 + 3 )) days ago" attachments/$a.bin; done
for a in $(cat /srv/.lab_neworphan); do touch -d "$(( $(od -An -tu1 -N1 /dev/urandom | tr -d ' ') % 50 + 5 )) minutes ago" attachments/$a.bin; done
''')
b.nt('글에서 안 쓰는 첨부 중 오래된 것만 치우기',
     '`/srv/lab/attachments/` 에는 첨부 파일(`attNNN.bin`)이 있고, `/srv/lab/posts.tsv` 는 글마다 쓰는 첨부 목록입니다(`글번호<TAB>첨부1,첨부2`, 확장자 없이). 글을 지워도 첨부가 남아 저장소가 계속 커집니다.\n\n'
     '**어느 글에서도 쓰지 않는** 첨부 가운데 **수정된 지 하루가 넘은 것만** `/srv/lab/trash/` 로 옮기세요. 방금 올라와 아직 글이 저장되지 않은 첨부(하루가 안 된 것)는 남겨야 합니다.',
     '쓰는 첨부 목록은 `cut -f2 posts.tsv | tr \',\' \'\\n\' | grep . | sort -u` 로, 모든 첨부는 `ls` 에서 `.bin` 을 떼어 만듭니다. `comm -13 쓰는목록 전체목록` 이 안 쓰는 첨부입니다. 하루 넘은 파일은 `find 폴더 -name 이름.bin -mtime +0` 으로 고릅니다.',
     "cd /srv/lab\ncut -f2 posts.tsv | tr ',' '\\n' | grep . | sort -u > /tmp/used.txt\nls attachments | sed 's/\\.bin$//' | sort > /tmp/all.txt\n"
     "for a in $(comm -13 /tmp/used.txt /tmp/all.txt); do find attachments -name \"$a.bin\" -mtime +0 -exec mv {} trash/ \\; ; done\nls trash | wc -l; ls attachments | wc -l\n\n"
     "# 업로드와 글 저장은 따로 일어나 그 사이에는 늘 '아직 주인 없는' 파일이 있다. 그래서 바로 지우지 않고 유예 시간을 두고, 지울 때도 휴지통에 한동안 둔다",
     S3,
     [chk('안 쓰는 오래된 첨부만 trash 에 있다', '[ "$(ls /srv/lab/trash | sed "s/\\.bin$//" | sort)" = "$(cat /srv/.lab_oldorphan)" ]'),
      chk('글에서 쓰는 첨부와 방금 올라온 첨부는 남아 있다',
          '[ "$(ls /srv/lab/attachments | sed "s/\\.bin$//" | sort)" = "$(sort -m /srv/.lab_used /srv/.lab_neworphan | sort)" ]')])

# 4 콜드 보관
S4 = setup(r'''for y in 2021 2022 2023 2024 2025; do mkdir -p contracts/$y; done
: > /srv/.lab_cold; : > /srv/.lab_warm
i=0
for y in 2021 2022 2023 2024 2025; do
  for k in $(seq 1 $(( $(od -An -tu1 -N1 /dev/urandom | tr -d ' ') % 4 + 3 ))); do
    i=$((i+1)); f=contracts/$y/c$(printf %03d $i).pdf
    head -c $(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 5000 + 500 )) /dev/urandom > $f
    if [ $(( $(od -An -tu1 -N1 /dev/urandom | tr -d ' ') % 3 )) = 0 ]; then d=$(( $(od -An -tu1 -N1 /dev/urandom | tr -d ' ') % 200 + 10 )); else d=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 1000 + 400 )); fi
    touch -d "$d days ago" $f
    if [ $d -gt 365 ]; then echo "${f#contracts/}" >> /srv/.lab_cold; else echo "${f#contracts/}" >> /srv/.lab_warm; fi
    echo "$(sha256sum < $f | cut -c1-64) ${f#contracts/}" >> /srv/.lab_sums
  done
done
sort /srv/.lab_cold -o /srv/.lab_cold; sort /srv/.lab_warm -o /srv/.lab_warm
mkdir archive
''')
b.nt('1년 넘게 안 바뀐 계약서를 묶어 콜드 보관으로 옮기기',
     '`/srv/lab/contracts/연도/` 아래 계약서 스캔본(`.pdf`)은 5년 보관해야 하지만 1년이 지나면 거의 읽지 않습니다. 비싼 디스크를 비우려고 콜드 보관으로 옮기려 합니다.\n\n'
     '**수정된 지 365일이 넘은** 계약서만 `/srv/lab/archive/cold.tar.gz` 하나로 묶으세요. 묶음 안의 경로는 `contracts/` 아래 상대 경로(예: `2022/c004.pdf`)여야 합니다. 묶은 원본은 `contracts/` 에서 지우고, 365일이 안 된 파일은 그대로 둡니다. 묶음을 풀면 원본과 똑같은 내용이어야 합니다.',
     '`cd /srv/lab/contracts && find . -name \'*.pdf\' -mtime +365` 로 고르고(앞의 `./` 는 `sed \'s#^\\./##\'` 로 뗍니다), 목록 파일을 `tar -czf ../archive/cold.tar.gz -T 목록` 으로 묶습니다. GNU tar 의 `--remove-files` 를 쓰면 묶은 파일을 지워 줍니다.',
     "cd /srv/lab/contracts\nfind . -name '*.pdf' -mtime +365 | sed 's#^\\./##' | sort > /tmp/cold.txt\ntar -czf ../archive/cold.tar.gz -T /tmp/cold.txt --remove-files\n"
     "tar -tzf ../archive/cold.tar.gz\nfind . -name '*.pdf' | sort\n\n"
     "# 실제로는 오브젝트 저장소의 수명 주기 규칙(예: 365일 뒤 Glacier 같은 아카이브 등급)으로 옮긴다. 옮기기 전에 묶음을 풀어 체크섬을 확인하고, 꺼내는 데 시간이 걸린다는 점을 업무에 알린다",
     S4,
     [chk('묶음 안이 365일 넘은 계약서의 상대 경로와 같다', '[ "$(tar -tzf /srv/lab/archive/cold.tar.gz 2>/dev/null | grep -v "/$" | sed "s#^\\./##" | sort)" = "$(cat /srv/.lab_cold)" ]'),
      chk('묶음의 내용이 원본과 같다',
          'rm -rf /tmp/.x4 && mkdir /tmp/.x4 && tar -xzf /srv/lab/archive/cold.tar.gz -C /tmp/.x4 && ok=1; for f in $(cat /srv/.lab_cold); do [ "$(sha256sum < /tmp/.x4/$f | cut -c1-64) $f" = "$(grep " $f$" /srv/.lab_sums)" ] || ok=0; done; rm -rf /tmp/.x4; [ "$ok" = 1 ]'),
      chk('옮긴 원본은 지웠고 최근 파일은 남았다', '[ "$(cd /srv/lab/contracts && find . -name "*.pdf" | sed "s#^\\./##" | sort)" = "$(cat /srv/.lab_warm)" ]')])

b.choice('서명된 주소의 서명에 경로를 넣지 않으면',
         '내려받기 주소의 서명을 `만료시각` 만 HMAC 해서 만들었습니다(경로는 서명에 넣지 않음). 어떤 일이 생길 수 있나요?',
         '주소의 어느 부분을 바꿔도 서명이 여전히 맞는지 생각해 보세요.',
         ['받은 주소의 경로만 다른 파일로 바꿔도 서명이 맞아 남의 파일을 받을 수 있다', '만료가 지나도 받을 수 있다', '서명이 너무 길어 주소가 깨진다', '아무 문제 없다. 비밀 키를 모르면 서명을 만들 수 없다'], 0,
         '서명은 묶은 값만 지킵니다. 경로가 빠지면 유효한 주소 하나로 만료 전까지 아무 파일이나 받을 수 있습니다. 그래서 경로·만료·HTTP 메서드(필요하면 사용자) 를 함께 서명합니다.')

b.fill('첫 바이트를 16진수로 보기',
       '`file` 명령이 없는 서버에서 파일의 첫 4바이트를 16진수로 보려 합니다. 빈칸을 고르세요.',
       '8진수 덤프라는 이름의 명령인데, 출력 형식을 16진수 1바이트 단위로 바꿀 수 있습니다.',
       'od -An -t{0} -N4 photo.jpg',
       ['x1', 'd1', 'c', 'o2'], [0],
       '`od -tx1` 은 1바이트씩 16진수로, `-N4` 는 앞 4바이트만, `-An` 은 앞의 주소 칸을 뺍니다. JPEG 는 `ff d8 ff`, PNG 는 `89 50 4e 47` 로 시작합니다. `xxd -l 4` 나 `head -c 4 | od -tx1` 도 같은 일을 합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''# sign.sh 와 같은 방법으로 서명을 다시 계산해, 주소에 붙은 서명과 다르면 거절한다
```edit /srv/lab/verify.sh
 if [ -z "$e" ] || [ "$e" -lt "$(date +%s)" ]; then echo denied; exit 1; fi
+want=$(printf '%s|%s' "$p" "$e" | openssl dgst -sha256 -hmac "$(cat /srv/lab/secret)" | awk '{print $NF}')
+if [ "$s" != "$want" ]; then echo denied; exit 1; fi
 echo ok
```

cat /srv/lab/verify.sh
u=$(/srv/lab/sign.sh /files/report.pdf 60); /srv/lab/verify.sh "$u"; /srv/lab/verify.sh "$(echo $u | sed 's#report#salary#')"

# 서명된 주소(S3 presigned URL 등)는 경로·만료·권한을 서명에 함께 묶어, 하나라도 바꾸면 서명이 맞지 않게 한다. 비교는 실제 서비스에서는 시간 차가 새지 않는 상수 시간 비교를 쓴다''',
    2: EX + '''cd /srv/lab/uploads

# 파일마다 이름 옆에 첫 4바이트를 찍는다
for f in *; do echo "$f $(od -An -tx1 -N4 "$f")"; done

# .jpg 인데 ff d8 ff 로 시작하지 않거나, .png 인데 89 50 4e 47 로 시작하지 않는 파일을 골라 옮긴다
mv dhkpfm.jpg gczcsg.jpg igdkzs.png lgdgag.jpg najdww.png seborm.jpg /srv/lab/quarantine/
ls /srv/lab/quarantine > /tmp/bad.txt
cat /tmp/bad.txt

# 확장자와 Content-Type 은 올리는 쪽이 마음대로 정한다. 서버는 내용의 첫 바이트(매직 넘버)로 형식을 확인하고, 이미지라면 다시 인코딩해 저장하며, 사용자 파일은 다른 도메인에서 내려준다''',
})

if __name__ == '__main__':
    preview(b)
