import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 868: 파일·이미지 저장과 전송 첫 실습 (시스템 설계 새 단원 88, 2026-12-02 사용자 요청 "가장 자주 부딪히는 문제 순서로", "쉬운거부터 해도 좋습니다").
# 범위: docs/specs/spec_system_design_category.md "단원 추가 (2026-12-02)" 3번 행. 쉬운 실습 규칙(26회차): 과제 하나에 개념 하나, 첫 문장이 할 일, 힌트가 명령을 짚음, 풀이 1~3줄.
# 실제 객체 저장소·CDN 대신 폴더와 셸 스크립트로 흉내 낸다(etude-linux 에 nginx·S3 없음). 소재(게시판 첨부, 프로필 사진)는 사용자가 정하지 않아 추정으로 골랐다.
# 비교한 세트:
#  - 785:3(서버 로컬 디스크의 업로드 파일을 공유 저장소로): 저장 위치. 여기서는 저장소 안에서의 크기 제한·이름 충돌·캐시되는 주소를 다룬다.
#  - 776:9(사용자별 응답을 CDN 이 저장하지 못하게 private)·777(캐시 만료 몰림)·827(값이 바뀌면 캐시 지우기): 3번은 지우기가 아니라 주소에 버전을 넣어 CDN 이 새 파일을 새 주소로 받게 한다.
# 새 각도: 1 너무 큰 파일은 저장 전에 거절 2 같은 이름의 파일이 서로 덮어쓰지 않게 3 바뀐 프로필 사진이 CDN 에 막혀 안 보일 때 주소에 버전 넣기
# 학습자는 root (etude-linux). 경로는 모두 절대 경로. 채점은 채점 쪽에서 만든 파일을 올리고 내려받아 내용과 원본 호출 횟수로 판단한다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def up(t, files, dirs='store'):
    D = f'/srv/lab/{t}'
    return (f"rm -rf {D}; mkdir -p " + ' '.join(f'{D}/{d}' for d in dirs.split()) + '; '
            + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, _ in files))

b = SetBuilder(868, '파일 저장 첫 실습: 너무 큰 파일 막기, 같은 이름 덮어쓰기 막기, 바뀐 사진이 CDN 에 막힐 때',
               '게시판 첨부 파일과 프로필 사진을 저장하고 내려주는 작은 서비스에서, 큰 파일이 디스크를 채우거나, 같은 이름의 파일이 남의 파일을 덮어쓰거나, '
               '사진을 바꿨는데 CDN 에 남은 옛 사진이 계속 보이는 문제를 스크립트 한 줄씩 고치며 파일 저장과 전송의 기본을 확인합니다.',
               'linux', '시스템 설계', 88, 832, '🗂️',
               [{"title": "RFC 9110: 413 Content Too Large", "url": "https://www.rfc-editor.org/rfc/rfc9110.html#name-413-content-too-large"},
                {"title": "MDN: HTTP caching (versioned URLs)", "url": "https://developer.mozilla.org/en-US/docs/Web/HTTP/Caching"},
                {"title": "md5sum(1)", "url": "https://man7.org/linux/man-pages/man1/md5sum.1.html"}], 868)
b.use_case = '업로드가 디스크를 채우거나 파일이 서로 덮어써지거나 바꾼 이미지가 안 보일 때, 크기 제한·고유 이름·버전 주소로 고칠 수 있어요.'

# ---------------------------------------------------------------- 1 크기 제한
UP1 = ("#!/bin/sh\n# 첨부 파일 올리기. 사용: upload.sh 파일경로\n"
       "D=/srv/lab/s1\n"
       "n=$(basename \"$1\")\n"
       "cp \"$1\" $D/store/$n\n"
       "echo \"200 저장: $n\"\n")
S1 = up('s1', [('upload.sh', UP1)])
MK = 'w=/tmp/.u$$; mkdir -p $w; '
b.nt('누군가 2GB 동영상을 첨부해 디스크가 찼다',
     '`/srv/lab/s1/upload.sh` 를 고쳐서 **5MB(5,242,880바이트)보다 큰 파일은 저장하지 않고 `413` 으로 시작하는 줄을 출력하고 실패로** 끝나게 하세요. 5MB 이하 파일은 지금처럼 저장돼야 합니다.\n\n'
     '- 저장 폴더는 `/srv/lab/s1/store` 입니다.\n'
     '- 지금 상태 확인: `head -c 6000000 /dev/zero > /tmp/big.bin; /srv/lab/s1/upload.sh /tmp/big.bin; ls -l /srv/lab/s1/store`\n'
     '- 채점은 6MB 파일과 1MB 파일을 만들어 올려 봅니다.',
     '`stat -c %s 파일` 은 파일 크기를 바이트로 보여 줍니다. `cp` 줄 앞에 `[ $(stat -c %s "$1") -gt 5242880 ] && { echo "413 파일이 너무 큽니다"; exit 1; }` 를 넣어 보세요.',
     "sed -i '/^cp /i [ $(stat -c %s \"$1\") -gt 5242880 ] \\&\\& { echo \"413 파일이 너무 큽니다\"; exit 1; }' /srv/lab/s1/upload.sh\n"
     "head -c 6000000 /dev/zero > /tmp/big.bin; /srv/lab/s1/upload.sh /tmp/big.bin; ls -l /srv/lab/s1/store\n\n"
     "# 저장한 뒤 지우면 그 사이 디스크가 이미 찬다. 실제 서버는 본문을 다 받기 전에 Content-Length 를 보고, 끝까지 받으면서도 한도를 넘는 순간 끊는다",
     S1, [chk('6MB 파일은 413 으로 거절되고 저장되지 않는다', MK + 'n=up$(date +%N).bin; head -c 6000000 /dev/zero > $w/$n; out=$(/srv/lab/s1/upload.sh $w/$n); r=$?; rm -rf $w; '
                                                    '[ $r -ne 0 ] && echo "$out" | grep -q "^413" && [ ! -e /srv/lab/s1/store/$n ]'),
          chk('5MB 이하 파일은 그대로 저장된다', MK + 'n=up$(date +%N).bin; head -c 1000000 /dev/urandom > $w/$n; /srv/lab/s1/upload.sh $w/$n >/dev/null; '
                                              'cmp -s $w/$n /srv/lab/s1/store/$n; r=$?; rm -rf $w; [ $r = 0 ]')])

# ---------------------------------------------------------------- 2 같은 이름 덮어쓰기
UP2 = ("#!/bin/sh\n# 첨부 파일 올리기. 사용: upload.sh 파일경로 → 내려받을 때 쓸 이름을 알려 준다\n"
       "D=/srv/lab/s2\n"
       "n=$(basename \"$1\")\n"
       "cp \"$1\" $D/store/$n\n"
       "echo \"200 저장: $n\"\n")
GET2 = ("#!/bin/sh\n# 첨부 파일 내려받기. 사용: get.sh 저장된이름\n"
        "cat \"/srv/lab/s2/store/$1\"\n")
S2 = up('s2', [('upload.sh', UP2), ('get.sh', GET2)])
TWO = ('w=/tmp/.u$$; mkdir -p $w/a $w/b; echo "지아의 사진 $(date +%N)" > $w/a/photo.jpg; echo "민수의 사진 $(date +%N)" > $w/b/photo.jpg; '
       'na=$(/srv/lab/s2/upload.sh $w/a/photo.jpg | sed -n "s/^200 저장: //p"); nb=$(/srv/lab/s2/upload.sh $w/b/photo.jpg | sed -n "s/^200 저장: //p"); ')
b.nt('두 사람이 올린 photo.jpg 가 서로 덮어썼다',
     '`/srv/lab/s2/upload.sh` 를 고쳐서 **같은 이름의 파일을 여러 사람이 올려도 서로 덮어쓰지 않게** 하세요. 올릴 때 알려 주는 이름(`200 저장: 이름`)으로 `get.sh 이름` 을 하면 각자 올린 파일이 그대로 나와야 합니다.\n\n'
     '- 지금은 원래 파일 이름 그대로 저장해서, 나중에 올린 `photo.jpg` 가 먼저 올린 것을 덮어씁니다.\n'
     '- 지금 상태 확인: `mkdir -p /tmp/a /tmp/b; echo A > /tmp/a/photo.jpg; echo B > /tmp/b/photo.jpg; /srv/lab/s2/upload.sh /tmp/a/photo.jpg; /srv/lab/s2/upload.sh /tmp/b/photo.jpg; /srv/lab/s2/get.sh photo.jpg`\n'
     '- 저장 이름에 원래 이름을 남겨도 되지만, 겹치지 않는 부분이 꼭 들어가야 합니다.',
     '저장 이름을 겹치지 않게 만들면 됩니다. `n=$(basename "$1")` 줄을 `n=$(date +%s%N)-$(basename "$1")` 로 바꾸면 나노초 시각이 앞에 붙습니다.',
     "sed -i 's#^n=$(basename \"$1\")#n=$(date +%s%N)-$(basename \"$1\")#' /srv/lab/s2/upload.sh\n"
     "echo A > /tmp/a.jpg; /srv/lab/s2/upload.sh /tmp/a.jpg\n\n"
     "# 저장소의 키는 서버가 만든 고유한 값으로 하고, 사용자가 붙인 원래 이름은 DB 에 따로 둔다. 원래 이름을 경로에 그대로 쓰면 '../' 같은 이름으로 다른 폴더에 쓰는 문제도 생긴다",
     S2, [chk('먼저 올린 파일이 그대로 남아 있다', TWO + '/srv/lab/s2/get.sh "$na" 2>/dev/null | grep -q "^지아의 사진"; r=$?; rm -rf $w; [ $r = 0 ] && [ -n "$na" ]'),
          chk('나중에 올린 파일도 따로 받을 수 있다', TWO + '/srv/lab/s2/get.sh "$nb" 2>/dev/null | grep -q "^민수의 사진"; r=$?; rm -rf $w; [ $r = 0 ] && [ "$na" != "$nb" ]')])

# ---------------------------------------------------------------- 3 버전 주소
ORIGIN3 = ("#!/bin/sh\n# 원본 저장소: 주소의 경로에 맞는 파일을 내준다(? 뒤는 무시). 부를 때마다 origin.log 에 남는다. 사용: origin.sh 주소\n"
           "D=/srv/lab/s3\n"
           "echo \"$1\" >> $D/origin.log\n"
           "p=${1%%\\?*}\n"
           "cat \"$D/origin$p\"\n")
CDN3 = ("#!/bin/sh\n# CDN(흉내): 한 번 받은 주소는 영원히 캐시에서 준다(이미지는 오래 캐시하도록 설정됨). 사용: cdn.sh 주소\n"
        "D=/srv/lab/s3\n"
        "k=$(printf %s \"$1\" | md5sum | cut -c1-32)\n"
        "[ -f $D/cache/$k ] || $D/origin.sh \"$1\" > $D/cache/$k\n"
        "cat $D/cache/$k\n")
SET3 = ("#!/bin/sh\n# 프로필 사진 바꾸기. 사용: set_photo.sh 사용자 파일경로\n"
        "cp \"$2\" /srv/lab/s3/origin/img/$1.jpg\n")
PROF3 = ("#!/bin/sh\n# 프로필 화면이 쓸 사진 주소. 사용: photo_url.sh 사용자\n"
         "D=/srv/lab/s3\n"
         "echo \"/img/$1.jpg\"\n")
S3 = up('s3', [('origin.sh', ORIGIN3), ('cdn.sh', CDN3), ('set_photo.sh', SET3), ('photo_url.sh', PROF3)], 'origin/img cache') + '; : > /srv/lab/s3/origin.log'
RESET3 = (put('/srv/lab/s3/origin.sh', ORIGIN3) + '; ' + put('/srv/lab/s3/cdn.sh', CDN3) + '; ' + put('/srv/lab/s3/set_photo.sh', SET3)
          + '; chmod +x /srv/lab/s3/origin.sh /srv/lab/s3/cdn.sh /srv/lab/s3/set_photo.sh; ')
VIEW = '/srv/lab/s3/cdn.sh "$(/srv/lab/s3/photo_url.sh $u)"'
b.nt('프로필 사진을 바꿨는데 다들 옛 사진을 본다',
     '`/srv/lab/s3/photo_url.sh` 를 고쳐서 **사진 내용이 바뀌면 주소도 바뀌게**(주소에 버전을 넣게) 하세요. 그러면 CDN 은 새 주소를 처음 보는 주소로 여겨 원본에서 새 사진을 받아 옵니다. 사진이 그대로면 주소도 그대로여서 CDN 캐시를 계속 써야 합니다.\n\n'
     '- 사진은 `/srv/lab/s3/origin/img/사용자.jpg` 에 있습니다. 원본 저장소(`origin.sh`)는 주소의 `?` 뒤를 무시하고, CDN(`cdn.sh`)은 `?` 뒤까지 포함한 주소 전체로 캐시합니다.\n'
     '- 지금 상태 확인: `echo A > /tmp/p; /srv/lab/s3/set_photo.sh mina /tmp/p; /srv/lab/s3/cdn.sh "$(/srv/lab/s3/photo_url.sh mina)"; echo B > /tmp/p; /srv/lab/s3/set_photo.sh mina /tmp/p; /srv/lab/s3/cdn.sh "$(/srv/lab/s3/photo_url.sh mina)"` 가 두 번 다 A 를 보여 줍니다.\n'
     '- CDN 과 원본, 사진 바꾸기 스크립트는 고칠 수 없습니다(채점이 다시 놓습니다). CDN 캐시를 지우는 것도 답이 아닙니다(채점이 옛 사진의 캐시가 남아 있는지 봅니다).',
     '내용이 같으면 같고 바뀌면 달라지는 값(해시)을 주소에 붙이면 됩니다. `md5sum < 파일 | cut -c1-8` 은 내용의 해시 앞 8글자입니다. '
     'echo 줄을 `echo "/img/$1.jpg?v=$(md5sum < $D/origin/img/$1.jpg | cut -c1-8)"` 로 바꿔 보세요.',
     "sed -i 's#^echo \"/img/$1.jpg\"#echo \"/img/$1.jpg?v=$(md5sum < $D/origin/img/$1.jpg | cut -c1-8)\"#' /srv/lab/s3/photo_url.sh\n"
     "echo A > /tmp/p; /srv/lab/s3/set_photo.sh mina /tmp/p; /srv/lab/s3/cdn.sh \"$(/srv/lab/s3/photo_url.sh mina)\"\n"
     "echo B > /tmp/p; /srv/lab/s3/set_photo.sh mina /tmp/p; /srv/lab/s3/cdn.sh \"$(/srv/lab/s3/photo_url.sh mina)\"\n\n"
     "# 주소에 버전을 넣으면 CDN 캐시를 지우지 않아도(지우기는 느리고 비용이 든다) 새 사진이 바로 보이고, 이미지는 아주 오래 캐시해도 된다. 실제로는 해시를 파일 이름에 넣는 경우가 많다",
     S3, [chk('사진을 바꾸면 CDN 을 거쳐도 새 사진이 보인다', RESET3 + 'u=u$(date +%N); echo "photo1 $u" > /tmp/.p$$; /srv/lab/s3/set_photo.sh $u /tmp/.p$$; ' + VIEW + ' >/dev/null; '
                                                        'echo "photo2 $u" > /tmp/.p$$; /srv/lab/s3/set_photo.sh $u /tmp/.p$$; rm -f /tmp/.p$$; ' + VIEW + ' | grep -qx "photo2 $u" && grep -lx "photo1 $u" /srv/lab/s3/cache/* 2>/dev/null | grep -q .'),
          chk('사진이 그대로면 CDN 캐시를 계속 쓴다', RESET3 + 'u=u$(date +%N); echo "same $u" > /tmp/.p$$; /srv/lab/s3/set_photo.sh $u /tmp/.p$$; rm -f /tmp/.p$$; '
                                                 'for i in 1 2 3; do ' + VIEW + ' | grep -qx "same $u" || exit 1; done; [ $(grep -c "/img/$u.jpg" /srv/lab/s3/origin.log) -eq 1 ]')])

# 4
b.choice('큰 파일을 막는 시점', '1번 실습처럼 5MB 를 넘는 파일을 거절합니다. 실제 웹 서버에서 이 검사를 언제 하는 것이 가장 좋을까요?', '디스크와 네트워크를 쓰기 전에 막을수록 좋습니다.',
         ['Content-Length 를 먼저 보고, 받는 중에도 넘으면 끊는다', '파일을 끝까지 받아 디스크에 저장한 뒤 크기를 재서 넘으면 지운다', '저장한 파일들을 매일 밤 모두 훑어 보고, 5MB 를 넘는 것을 골라 지운다', '브라우저 화면에서 5MB 넘는 파일은 아예 고르지 못하게 막는다'], 0,
         '요청 머리의 크기(Content-Length)를 먼저 보면 본문을 받기 전에 거절하고, 크기를 속이거나 알려 주지 않는 요청도 받는 중에 한도를 넘는 순간 끊으면 디스크와 대역폭을 아낍니다. '
         '다 받은 뒤 지우면 그동안 디스크와 대역폭을 이미 썼고, 밤에 지우면 하루 동안 디스크가 찰 수 있습니다. 화면 검사는 편의일 뿐 API 를 직접 부르는 요청은 막지 못합니다.')
# 5
b.fill('내용이 바뀌면 바뀌는 짧은 값', '3번 실습처럼 사진 내용으로 버전 값을 만들려고 합니다. 빈칸을 채우세요.', '내용의 해시(요약값)를 계산하는 명령입니다.',
       'v=$({0} < /srv/lab/s3/origin/img/mina.jpg | cut -c1-8)', ['md5sum', 'wc -c', 'date +%s', 'stat -c %i'], [0],
       '`md5sum` 은 내용이 1바이트만 바뀌어도 다른 값을 내고, 같으면 언제나 같은 값을 냅니다. `wc -c` 는 크기라 크기가 같은 다른 사진을 못 가리고, `date +%s` 는 부를 때마다 바뀌어 캐시를 전혀 못 쓰며, `stat -c %i`(파일 번호)는 덮어써도 그대로일 수 있습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 복사하기 전에 파일 크기를 보고, 5MB(5242880바이트)를 넘으면 거절한다
```edit /srv/lab/s1/upload.sh
 n=$(basename "$1")
+[ $(stat -c %s "$1") -gt 5242880 ] && { echo "413 파일이 너무 큽니다"; exit 1; }
 cp "$1" $D/store/$n
```

head -c 6000000 /dev/zero > /tmp/big.bin; /srv/lab/s1/upload.sh /tmp/big.bin; ls -l /srv/lab/s1/store

# 저장한 뒤 지우면 그 사이 디스크가 이미 찬다. 실제 서버는 본문을 다 받기 전에 Content-Length 를 보고, 끝까지 받으면서도 한도를 넘는 순간 끊는다''',
    2: '''# 저장할 이름 앞에 시각(나노초)을 붙여 겹치지 않게 한다
```edit /srv/lab/s2/upload.sh
 D=/srv/lab/s2
-n=$(basename "$1")
+n=$(date +%s%N)-$(basename "$1")
 cp "$1" $D/store/$n
```

echo A > /tmp/a.jpg; /srv/lab/s2/upload.sh /tmp/a.jpg

# 저장소의 키는 서버가 만든 고유한 값으로 하고, 사용자가 붙인 원래 이름은 DB 에 따로 둔다. 원래 이름을 경로에 그대로 쓰면 '../' 같은 이름으로 다른 폴더에 쓰는 문제도 생긴다''',
    3: '''# 주소 뒤에 사진 내용의 해시를 붙인다. 사진이 바뀌면 주소도 바뀌어 CDN 이 새로 가져간다
```edit /srv/lab/s3/photo_url.sh
 D=/srv/lab/s3
-echo "/img/$1.jpg"
+echo "/img/$1.jpg?v=$(md5sum < $D/origin/img/$1.jpg | cut -c1-8)"
```

echo A > /tmp/p; /srv/lab/s3/set_photo.sh mina /tmp/p; /srv/lab/s3/cdn.sh "$(/srv/lab/s3/photo_url.sh mina)"
echo B > /tmp/p; /srv/lab/s3/set_photo.sh mina /tmp/p; /srv/lab/s3/cdn.sh "$(/srv/lab/s3/photo_url.sh mina)"

# 주소에 버전을 넣으면 CDN 캐시를 지우지 않아도(지우기는 느리고 비용이 든다) 새 사진이 바로 보이고, 이미지는 아주 오래 캐시해도 된다. 실제로는 해시를 파일 이름에 넣는 경우가 많다'''
})

if __name__ == '__main__':
    preview(b)
