import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 622: ACL 과 쿼터로 공유 공간 관리. 명세: docs/specs/spec_gap_set622.md
# 샌드박스 linux(setfacl·getfacl·quota 도구 없음). getfacl·repquota 출력은 샘플로 읽고 명령은 파일에 적는다.

S122 = """rm -f /tmp/*.txt /tmp/*.log
cat > /tmp/getfacl.log <<'EOF'
# file: shared
# owner: root
# group: devs
user::rwx
user:kim:rw-
user:lee:r--
group::r-x
group:ops:r-x
mask::rwx
other::---
EOF
cat > /tmp/repquota.log <<'EOF'
*** Report for user quotas on device /dev/sdb1
Block grace time: 7days; Inode grace time: 7days
                        Block limits                File limits
User            used    soft    hard  grace    used  soft  hard  grace
----------------------------------------------------------------------
kim       --  102400  204800  256000              120     0     0
lee       +-  230000  204800  256000  6days        80     0     0
han       --    5000  204800  256000               10     0     0
EOF
true"""

b = SetBuilder(622, 'ACL 과 쿼터로 공유 공간 관리: setfacl·getfacl, 기본 ACL, 사용자 쿼터',
               '기본 권한(소유자·그룹·기타)만으로는 "kim 은 읽고 쓰기, lee 는 읽기만" 같은 세밀한 공유를 표현하기 어렵습니다. ACL 은 사용자·그룹별 권한을 추가하고, 쿼터는 사용자별 사용 용량을 제한합니다. getfacl 출력에서 개별 사용자 항목을 읽고, setfacl 로 항목을 추가·삭제하고 새 파일에 상속되는 기본 ACL 을 설정하는 명령을 적고, repquota 출력에서 한도를 넘은 사용자를 찾습니다. 샌드박스에는 해당 도구가 없어 샘플로 읽고 명령은 파일에 적습니다.',
               'linux', '스토리지', 70, 882, '👥',
               [{"title": "acl 매뉴얼", "url": "https://man7.org/linux/man-pages/man5/acl.5.html"}, {"title": "setfacl 매뉴얼", "url": "https://man7.org/linux/man-pages/man1/setfacl.1.html"}], 22)

b.use_case = '여러 사람이 쓰는 공유 폴더를 맡았을 때, ACL 로 사람마다 권한을 나누고 쿼터로 한 사람이 공간을 독차지하지 않게 할 수 있어요.'

b.nt('개별 지정된 사용자', '`/tmp/getfacl.log` 는 `getfacl shared` 의 출력입니다. `user::` 는 파일 소유자, `user:이름:` 은 **소유자 외에 따로 권한을 준 사용자**입니다. 따로 지정된 사용자의 **이름**을 이름순으로 한 줄에 하나씩 `/tmp/acl_users.txt` 에 저장하세요. (이름만)',
     '콜론으로 쪼갠 둘째 칸이 비어 있는 `user::` 줄은 소유자 줄입니다.',
     "cat /tmp/getfacl.log\nawk -F: '$1==\"user\" && $2!=\"\" {print $2}' /tmp/getfacl.log | sort > /tmp/acl_users.txt\ncat /tmp/acl_users.txt\n\n# kim 은 읽기·쓰기, lee 는 읽기만 갖는다. mask 는 이름 있는 사용자·그룹이 가질 수 있는 권한의 상한이다",
     S122, [chk('목록이 맞다', '[ "$(tr "\\n" " " < /tmp/acl_users.txt | xargs)" = "kim lee" ]')])
b.nt('사용자에게 권한 주기', '디렉터리 `shared` 에 사용자 `han` 이 **읽기와 쓰기**를 할 수 있도록 ACL 항목을 **추가하는** `setfacl` 명령 한 줄을 `/tmp/set_acl.txt` 에 적으세요. (실행하지 않습니다)',
     '항목을 추가하거나 수정하는 옵션이 있습니다. 대상은 `u:이름:권한` 형태입니다.',
     "echo 'setfacl -m u:han:rw shared' > /tmp/set_acl.txt\ncat /tmp/set_acl.txt\n\n# 권한 문자는 r, w, x 의 조합이다. 디렉터리에서 안으로 들어가려면 x 도 필요하다. 설정 후 ls -l 에서 권한 끝에 + 가 붙으면 ACL 이 있다는 표시다",
     S122, joined('/tmp/set_acl.txt', [chk('han 에게 읽기·쓰기를 준다', 'grep -Eq "^[[:space:]]*(sudo )?setfacl( --modify|[[:space:]]-m)[ =]?(u|user):han:rw-?[[:space:]]+shared[[:space:]]*$" /tmp/set_acl.txt')]))
b.nt('새 파일에 상속되는 ACL', '디렉터리 `/srv/shared` 안에 **앞으로 만들어질 파일과 디렉터리에도** 그룹 `ops` 가 **읽기와 실행**을 하도록 하는 `setfacl` 명령 한 줄을 `/tmp/default_acl.txt` 에 적으세요. 이미 있는 파일이 아니라 새로 생길 것에 대한 규칙입니다.',
     '"기본(default)" ACL 을 지정하는 옵션이 있습니다. 앞의 문제와 다른 점은 그것뿐입니다.',
     "echo 'setfacl -d -m g:ops:rx /srv/shared' > /tmp/default_acl.txt\ncat /tmp/default_acl.txt\n\n# -d 없이 건 ACL 은 지금 있는 대상에만 적용된다. 기본 ACL 은 getfacl 에서 default: 로 시작하는 줄로 보이고 새 항목이 만들어질 때 상속된다",
     S122, joined('/tmp/default_acl.txt', [chk('기본 ACL 로 ops 에게 rx 를 준다', r'''grep -E "^[[:space:]]*(sudo )?setfacl[[:space:]]" /tmp/default_acl.txt | grep -E -- "(^|[[:space:]])(-[A-Za-z]*d[A-Za-z]*|--default)([[:space:]]|$)|[[:space:]=](d|default):" | grep -E -- "(^|[[:space:]])(-[A-Za-z]*m[A-Za-z]*|--modify)([[:space:]=]|$)" | grep -E "(g|group):ops:r-?x([[:space:]]|$)" | grep -Eq "[[:space:]]/srv/shared[[:space:]]*$"''')]))
b.nt('한도를 넘은 사용자', '`/tmp/repquota.log` 는 `repquota` 의 사용자 쿼터 보고서입니다. 사용자 이름 다음 두 글자 중 **첫 글자가 `+`** 이면 블록 사용량이 **소프트 한도를 넘었다**는 뜻입니다. 소프트 한도를 넘은 사용자의 **이름**을 한 줄에 하나씩 `/tmp/over_quota.txt` 에 저장하세요. (이름만)',
     '사용자 이름 바로 뒤의 두 글자 표시를 보세요. 한도를 넘지 않으면 `-` 입니다.',
     "grep -E '^[a-z]+ +[+-]' /tmp/repquota.log | awk '$2 ~ /^\\+/ {print $1}' > /tmp/over_quota.txt\ncat /tmp/over_quota.txt\n\n# lee 는 소프트 한도 204800 을 넘은 230000 이고 유예 기간(grace) 6일이 남았다. 이 기간이 지나면 하드 한도처럼 더 쓸 수 없다",
     S122, [chk('목록이 맞다', '[ "$(cat /tmp/over_quota.txt)" = lee ]')])
b.choice('소프트와 하드 한도', '사용자 쿼터에서 소프트 한도와 하드 한도의 차이로 알맞은 것은?', '넘었을 때 유예 기간이 있는 쪽과 없는 쪽을 구분해 보세요.',
         ['소프트는 유예 기간 동안 넘어도 되고 하드는 절대 안 된다', '소프트는 읽기 전용 한도이고 하드는 쓰기 전용 한도다', '소프트는 파일 수에, 하드는 용량에만 적용되는 한도다', '둘은 이름만 다를 뿐 동작과 효과가 완전히 같다'], 0,
         '소프트 한도는 유예 기간(grace) 동안 초과를 허용하고 경고를 주며 기간이 끝나면 쓰기가 막힙니다. 하드 한도는 어떤 경우에도 넘을 수 없습니다. 용량(블록)과 파일 수(inode)에 각각 둘 다 정할 수 있습니다.')
b.choice('mask 의 역할', 'getfacl 출력에 `mask::r--` 가 있는데 `user:kim:rw-` 항목이 있습니다. kim 의 **실제 유효 권한**은?', 'mask 는 이름 있는 사용자·그룹이 가질 수 있는 권한의 상한입니다.',
         ['읽기만 가능하다(상한이 r--)', '항목 그대로 읽기와 쓰기가 모두 가능하다', '모든 권한이 사라져 아무것도 못 한다', '읽기·쓰기에 더해 실행까지 가능하다'], 0,
         '유효 권한은 항목의 권한과 mask 의 교집합이라 rw- 와 r-- 의 교집합인 r-- 가 됩니다. chmod 로 그룹 권한을 바꾸면 mask 가 함께 바뀌어 ACL 이 의도치 않게 줄어드는 일이 흔합니다.')
b.choice('+ 표시', '`ls -l` 에서 `-rw-rw----+` 처럼 권한 끝에 `+` 가 보입니다. 의미는?', '기본 권한 표시만으로는 다 표현되지 않는 것이 있다는 뜻입니다.',
         ['기본 권한 외의 ACL 항목이 있다', '파일 내용이 암호화돼 저장돼 있다', '파일이 두 개의 복사본으로 복제돼 있다', '파일에 쓰기 잠금이 걸려 있어 수정할 수 없다'], 0,
         '`+` 는 확장 ACL 이 있다는 표시입니다. 정확한 내용은 getfacl 로 확인합니다. 이런 파일은 기본 권한 숫자만 보고 접근 가능 여부를 판단하면 틀릴 수 있습니다.')
b.fill('ACL 항목 삭제', '`setfacl` 에서 ACL 항목을 **삭제**하는 옵션을 채우세요.', '지정한 항목 하나만 지우는 옵션을 매뉴얼의 옵션 표에서 고르세요.',
       'setfacl -{0} u:han shared', ['x', 'm', 'b', 'k'], [0],
       '`-x` 는 지정한 항목을 지웁니다. `-m` 은 수정·추가, `-b` 는 모든 ACL 제거, `-k` 는 기본 ACL 제거입니다.')
b.order('공유 디렉터리 만들기', '팀 공유 디렉터리에 새로 만들어지는 파일에도 그룹 접근이 상속되게 하는 올바른 순서로 놓으세요.', '상속은 규칙을 먼저 건 뒤에 만든 파일에만 적용됩니다.',
        ['getfacl 로 새 파일의 ACL 을 확인한다', '디렉터리에 기본 ACL 을 건다', '디렉터리를 만든다', '그 안에 새 파일을 만든다'], [2, 1, 3, 0],
        '디렉터리를 만들고, 기본 ACL 을 걸고, 그 안에 새 파일을 만든 뒤 getfacl 로 상속됐는지 확인합니다. 기본 ACL 은 이미 있는 파일에는 적용되지 않습니다.')

if __name__ == '__main__':
    preview(b)
