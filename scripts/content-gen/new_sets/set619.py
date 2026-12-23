import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 619: Swift 접근 제어와 임시 URL. 명세: docs/specs/spec_gap_set619.md
# 샌드박스 linux(Swift 없음). stat 출력은 샘플로 읽고 명령은 파일에 적는다.

S119 = """rm -f /tmp/*.txt /tmp/*.log
cat > /tmp/stat.log <<'EOF'
               Account: AUTH_0123456789abcdef0123456789abcdef
             Container: photos
               Objects: 120
                 Bytes: 52428800
              Read ACL: .r:*,.rlistings
             Write ACL:
               Sync To:
              Sync Key:
EOF
cat > /tmp/tempurl.log <<'EOF'
https://swift.example.com/v1/AUTH_0123456789abcdef0123456789abcdef/photos/a.jpg?temp_url_sig=0123456789abcdef0123456789abcdef01234567&temp_url_expires=1763650000
EOF
true"""

b = SetBuilder(619, 'Swift 접근 제어와 임시 URL: 컨테이너 ACL, 공개 읽기, tempurl',
               'Swift 는 기본적으로 인증된 사용자만 접근하며, 컨테이너 ACL 로 익명 읽기나 다른 프로젝트 접근을 열 수 있습니다. 로그인 없이 시간 제한으로 오브젝트를 공유하는 임시 URL(tempurl)은 계정에 비밀 키를 두고 서명으로 만듭니다. stat 출력에서 ACL 을 읽고, 만료 시각을 해석하고, 공개 읽기·키 설정·임시 URL 생성 명령을 적고, 공개 ACL 의 위험과 키 교체의 효과를 정리합니다. 샌드박스에는 Swift 가 없어 샘플로 읽습니다.',
               'linux', 'OpenStack', 41, 879, '🗂️',
               [{"title": "Swift 컨테이너 ACL", "url": "https://docs.openstack.org/swift/latest/overview_acl.html"}, {"title": "Swift 임시 URL", "url": "https://docs.openstack.org/swift/latest/api/temporary_url_middleware.html"}], 19)
b.use_case = '오브젝트를 로그인 없이 잠깐 공유해야 할 때, 컨테이너 ACL 대신 임시 URL 을 만들고 키 교체로 공유를 끊을 수 있어요.'

b.nt('읽기 ACL 읽기', '`/tmp/stat.log` 는 `swift stat photos` 의 출력입니다. `Read ACL` 은 누가 이 컨테이너를 읽을 수 있는지 정합니다. **Read ACL 의 값**을 `/tmp/read_acl.txt` 에 저장하세요. (콜론 뒤 값만, 앞뒤 공백 제외)',
     '`Read ACL:` 줄에서 첫 콜론 뒤의 내용입니다. 값 자체에도 콜론이 들어 있습니다.',
     "grep 'Read ACL' /tmp/stat.log | sed 's/^[^:]*: *//' > /tmp/read_acl.txt\ncat /tmp/read_acl.txt\n\n# .r:* 는 모든 Referer(익명 포함)의 읽기 허용, .rlistings 는 목록 조회 허용이다. 즉 인증 없이 누구나 오브젝트를 읽고 목록도 볼 수 있다",
     S119, [chk('저장한 값이 맞다', '[ "$(cat /tmp/read_acl.txt)" = ".r:*,.rlistings" ]')])
b.nt('공개 읽기 켜기', '컨테이너 `docs` 를 **로그인 없이 누구나 오브젝트를 읽을 수 있게(목록 조회는 제외)** 하는 `swift post` 명령 한 줄을 `/tmp/public.txt` 에 적으세요. (실행하지 않습니다)',
     '`swift post` 에는 읽기 ACL 을 지정하는 옵션이 있고, 익명 읽기를 뜻하는 ACL 값이 있습니다.',
     "echo \"swift post -r '.r:*' docs\" > /tmp/public.txt\ncat /tmp/public.txt\n\n# 목록까지 열려면 .rlistings 를 덧붙인다. 개인정보나 내부 파일이 있는 컨테이너에는 절대 쓰지 않는다. 되돌리려면 -r '' 로 비운다",
     S119, joined('/tmp/public.txt', [chk('swift post 로 읽기 ACL 을 건다', r'''grep -Eq "^[[:space:]]*(sudo )?swift( .*)? post( .*)? (-r|--read-acl)[ =]?['\"]?[.]r:[*]['\"]?( |$)" /tmp/public.txt'''), chk('docs 컨테이너다', 'grep -Eq "(^|[[:space:]])docs([[:space:]]|$)" /tmp/public.txt'), chk('목록 조회는 열지 않았다', '! grep -q rlistings /tmp/public.txt'), chk('주석이 아닌 명령이 한 줄이다', '[ "$(grep -cvE "^[[:space:]]*(#|$)" /tmp/public.txt)" = 1 ]')]))
b.nt('임시 URL 만료 시각', '`/tmp/tempurl.log` 의 URL 끝 `temp_url_expires` 는 만료 시각을 유닉스 시간(초)으로 나타냅니다. 이 시각을 **UTC 의 `YYYY-MM-DD HH:MM:SS` 형식**으로 바꿔 `/tmp/expires.txt` 에 저장하세요.',
     '`=` 뒤의 숫자를 뽑아 날짜로 바꾸는 `date` 옵션이 있습니다. 표준시를 지정하세요.',
     "n=$(grep -o 'temp_url_expires=[0-9]*' /tmp/tempurl.log | cut -d= -f2)\ndate -u -d @$n '+%Y-%m-%d %H:%M:%S' > /tmp/expires.txt\ncat /tmp/expires.txt\n\n# 이 시각이 지나면 URL 은 서명이 맞아도 거부된다. 서명에는 메서드·만료 시각·경로가 들어 있어 바꾸면 무효가 된다",
     S119, [chk('올바른 UTC 시각이다', '[ "$(cat /tmp/expires.txt)" = "2025-11-20 14:46:40" ]')])
b.nt('임시 URL 키 설정', '임시 URL 서명에 쓰는 **계정 키**를 `mysecretkey` 로 설정하는 `swift post` 명령 한 줄을 `/tmp/setkey.txt` 에 적으세요. 키는 계정의 메타데이터 `Temp-URL-Key` 에 저장됩니다.',
     '계정 메타데이터를 지정하는 옵션이 있습니다. `이름:값` 형태로 줍니다.',
     "echo \"swift post -m 'Temp-URL-Key:mysecretkey'\" > /tmp/setkey.txt\ncat /tmp/setkey.txt\n\n# 컨테이너 이름 없이 쓰면 계정에 설정된다. 키를 바꾸면 그 키로 만든 모든 URL 이 즉시 무효가 된다. 교체를 대비해 Temp-URL-Key-2 도 지원한다",
     S119, joined('/tmp/setkey.txt', [chk('swift post 로 메타데이터를 건다', r'''grep -Eiq "^[[:space:]]*(sudo )?swift( .*)? post( .*)? (-m|--meta)[ =]?['\"]?Temp-URL-Key:mysecretkey['\"]?[[:space:]]*$" /tmp/setkey.txt'''), chk('컨테이너 이름이 붙지 않았다(계정 설정)', '! grep -Eq "post[[:space:]]+[a-z]" /tmp/setkey.txt')]))
b.nt('임시 URL 만들기', '경로 `/v1/AUTH_0123456789abcdef0123456789abcdef/photos/a.jpg` 의 오브젝트를 **GET 으로, 1시간(3600초) 동안** 받을 수 있는 임시 URL 을 만드는 `swift tempurl` 명령 한 줄을 `/tmp/tempurl_cmd.txt` 에 적으세요. 키는 `mysecretkey` 입니다.',
     '`swift tempurl` 은 메서드, 유효 시간(초), 경로, 키를 순서대로 받습니다.',
     "echo 'swift tempurl GET 3600 /v1/AUTH_0123456789abcdef0123456789abcdef/photos/a.jpg mysecretkey' > /tmp/tempurl_cmd.txt\ncat /tmp/tempurl_cmd.txt\n\n# 출력되는 경로 뒤에 스토리지 URL 의 호스트를 붙여 전달한다. 받는 사람은 토큰 없이 GET 만 가능하고 시간이 지나면 거부된다",
     S119, joined('/tmp/tempurl_cmd.txt', [chk('swift tempurl GET 3600 이다', 'grep -Eiq "^[[:space:]]*(sudo )?swift( .*)? tempurl GET 3600 " /tmp/tempurl_cmd.txt'), chk('경로와 키가 있다', 'grep -Fq "/v1/AUTH_0123456789abcdef0123456789abcdef/photos/a.jpg mysecretkey" /tmp/tempurl_cmd.txt')]))
b.choice('공개 ACL 의 위험', '컨테이너에 `.r:*,.rlistings` 읽기 ACL 을 걸어 두었습니다. 가장 알맞은 설명은?', '읽기를 허용하는 대상의 범위를 생각해 보세요.',
         ['누구나 목록을 보고 오브젝트를 받을 수 있다', '같은 프로젝트의 사용자만 읽을 수 있게 된다', '읽기와 쓰기가 모두 누구에게나 열리게 된다', '클라우드 관리자만 읽을 수 있게 제한된다'], 0,
         '.r:* 는 Referer 와 무관하게 익명 읽기를, .rlistings 는 목록 조회를 허용합니다. 쓰기는 열리지 않지만 내부 파일이 노출될 수 있으므로 공개용 컨테이너에만 씁니다.')
b.choice('ACL 과 임시 URL', '외부 협력사에게 파일 하나를 **하루 동안만** 받을 수 있게 하려 합니다. 가장 알맞은 방법은?', '시간 제한이 있고 계정이나 컨테이너 전체를 열지 않는 방법입니다.',
         ['그 오브젝트의 24시간짜리 임시 URL 을 만들어 전달한다', '컨테이너를 공개 읽기로 바꿨다가 하루 뒤에 되돌린다', '협력사에 관리자 토큰을 만들어 하루 동안 맡긴다', '컨테이너를 삭제한 뒤 파일을 이메일로 보낸다'], 0,
         '임시 URL 은 한 오브젝트에 대해 메서드와 만료 시각이 서명으로 고정되어, 컨테이너 ACL 을 건드리지 않고 기간을 정해 공유할 수 있습니다. 공개 ACL 은 다른 파일도 노출하고 관리자 토큰은 과도한 권한입니다.')
b.choice('키를 바꾸면', '계정의 `Temp-URL-Key` 를 새 값으로 바꾸면 이전에 만든 임시 URL 은 어떻게 되나요?', '서명은 키로 만들어집니다.',
         ['이전 키로 만든 URL 이 모두 즉시 무효가 된다', '만료 시각까지 그대로 유효하다', '새 키로 자동 재서명되어 계속 유효하다', '다운로드만 거부되고 업로드는 가능하다'], 0,
         '서명 검증은 현재 키(Temp-URL-Key, Temp-URL-Key-2)로 하므로 키를 바꾸면 이전 서명은 맞지 않아 모두 거부됩니다. 유출된 URL 을 한꺼번에 무효화할 때도 이 방법을 씁니다.')
b.fill('임시 URL 메서드', '`swift tempurl` 의 첫 인자는 허용할 HTTP 메서드입니다. 오브젝트를 **내려받게** 하려면 무엇을 쓰나요?', '오브젝트를 읽는 메서드입니다.',
       'swift tempurl {0} 3600 /v1/AUTH_x/photos/a.jpg KEY', ['GET', 'PUT', 'DELETE', 'HEAD'], [0],
       'GET 은 읽기(다운로드), PUT 은 업로드, DELETE 는 삭제를 허용합니다. HEAD 는 메타데이터만 조회합니다. 필요한 최소 메서드만 허용합니다.')
b.order('임시 URL 공유 절차', '임시 URL 로 파일을 공유하는 올바른 순서로 놓으세요.', '서명에는 키가 필요하고, 전달하기 전에 URL 이 만들어져 있어야 합니다.',
        ['받는 사람이 URL 로 토큰 없이 내려받는다', '계정에 임시 URL 키를 설정한다', '경로·시간·키로 임시 URL 을 만든다', '완성된 URL 을 받는 사람에게 전달한다'], [1, 2, 3, 0],
        '먼저 계정 키를 설정하고, 그 키로 서명한 URL 을 만들어 전달하면, 받는 사람이 유효 시간 안에 토큰 없이 내려받습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''cat /tmp/stat.log

# Read ACL: 뒤의 값을 그대로 옮긴다. * 가 파일 이름으로 바뀌지 않게 따옴표로 감싼다
echo '.r:*,.rlistings' > /tmp/read_acl.txt

# .r:* 는 모든 Referer(익명 포함)의 읽기 허용, .rlistings 는 목록 조회 허용이다. 즉 인증 없이 누구나 오브젝트를 읽고 목록도 볼 수 있다''',
    3: '''cat /tmp/tempurl.log

# temp_url_expires= 뒤의 수(초)를 @ 뒤에 붙이면 date 가 날짜로 바꿔 준다. -u 는 UTC 다
date -u -d @$(grep -o 'temp_url_expires=[0-9]*' /tmp/tempurl.log | cut -d= -f2) '+%Y-%m-%d %H:%M:%S' > /tmp/expires.txt
cat /tmp/expires.txt

# 이 시각이 지나면 URL 은 서명이 맞아도 거부된다. 서명에는 메서드·만료 시각·경로가 들어 있어 바꾸면 무효가 된다''',
})

if __name__ == '__main__':
    preview(b)
