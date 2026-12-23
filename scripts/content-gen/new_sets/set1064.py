import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from gen_pilot_sets import *
from os_lab import ospy
# 세트 1064: OpenStack 단원 40(인증과 운영) 실습 2 — Keystone 토큰·카탈로그·REST·애플리케이션 자격 증명. 1062 뒤에 둔다.
# 근거: 2026-12-07 Jiho "컨텐츠 보강, 실습 보강 작업 시작하자". OpenStack 실습 비율 13.5% → 29% 목표(lab-ratio-remaining).
# 샌드박스 openstack: 문제마다 새 프로젝트, 학습자는 member. 터미널에는 OS_CLOUD=etude(clouds.yaml)와 같은 값의 /root/openrc 가 있다(openstack-session.ts).
#   2026-12-07 클라우드 제어부에서 확인: catalog list·show 는 되고 endpoint list·role assignment list 는 403.
#   토큰으로 curl 해 Neutron REST(GET·POST /v2.0/networks) 가 된다. application credential create --role reader 로 만든 자격으로
#   OS_AUTH_TYPE=v3applicationcredential 인증이 되고, 그 자격으로 network create 는 403(rule:create_network is disallowed by policy).
#   OS_AUTH_URL 이 /v2.0 이면 "Cannot use v2 authentication with domain scope", 프로젝트 이름이 틀리면 401.
#   access rules 를 단 자격은 서비스 쪽 설정이 없어 허용한 경로도 401 이라 다루지 않는다.
# 비교한 세트: 361(Keystone 기초 퀴즈), 387(Fernet·토큰 범위·앱 자격 증명 퀴즈), 362(인증 정보·로그 퀴즈), 607(openrc·토큰·카탈로그·REST, 샘플 출력 읽기),
#   586(401·403 상황집, 샘플 읽기). 607·586 은 읽기만 했다. 여기서는 내 프로젝트의 진짜 토큰·카탈로그·자격으로 직접 해 본다.

b = SetBuilder(1064, 'OpenStack 인증 손연습: 카탈로그에서 주소 찾기, 토큰으로 REST 부르기, 고장 난 openrc 고치기, CI 용 읽기 전용 자격, 유출된 자격 폐기',
               'Keystone 이 하는 일, 곧 토큰을 주고 서비스 주소(카탈로그)를 알려 주는 일을 진짜 명령으로 다룹니다. 토큰으로 API 를 직접 부르고, 인증이 안 되는 openrc 를 고치고, 비밀번호 대신 CI 에 줄 읽기 전용 애플리케이션 자격 증명을 만들고, 유출된 자격을 찾아 폐기합니다.',
               'openstack', 'OpenStack', 40, 0, '🔑',
               [{"title": "openstack catalog·token 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/catalog.html"},
                {"title": "애플리케이션 자격 증명", "url": "https://docs.openstack.org/keystone/latest/user/application_credentials.html"},
                {"title": "Neutron 네트워크 API", "url": "https://docs.openstack.org/api-ref/network/v2/"}], 1064)
b.use_case = '인증 오류를 openrc 에서 바로 고치고, 비밀번호 대신 권한을 줄인 애플리케이션 자격을 CI 에 주고, 유출된 자격을 폐기할 수 있어요.'

PROJ = 'openstack token issue -f value -c project_id'

# 1 카탈로그
b.nt('카탈로그에서 서비스 주소 찾기',
     '스크립트에서 Nova(compute) API 를 직접 부르려고 합니다. 이 클라우드의 카탈로그에서 **compute 서비스의 public 주소**를 찾아 `/tmp/compute_url.txt` 에 주소만 한 줄로 적으세요(예: `http://…:8774/v2.1`).',
     '`openstack catalog list` 는 서비스마다 public·internal·admin 주소를 보여 줍니다. `openstack catalog show compute -f json` 의 `endpoints` 에서 `interface` 가 `public` 인 것의 `url` 을 고릅니다.',
     "openstack catalog list\n"
     "openstack catalog show compute -f json | jq -r '.endpoints[] | select(.interface == \"public\") | .url' > /tmp/compute_url.txt\n"
     "cat /tmp/compute_url.txt\n\n"
     "# 카탈로그는 토큰을 받을 때 함께 온다. internal·admin 주소는 클라우드 안쪽용이라 바깥에서는 닿지 않는 경우가 많다\n"
     "# openstack 명령도 같은 카탈로그에서 주소를 찾아 부른다(--debug 로 실제 URL 을 볼 수 있다)",
     'true',
     [chk('적은 주소가 compute 의 public 주소다',
          '[ "$(tr -d " \\n" < /tmp/compute_url.txt)" = "$(openstack catalog show compute -f json | jq -r \'.endpoints[] | select(.interface == "public") | .url\')" ]')])

# 2 REST
b.nt('토큰으로 네트워크 API 직접 부르기',
     'openstack 명령이 없는 서버에서 curl 로 API 를 부르는 연습입니다. `openstack` 명령은 토큰을 받고 주소를 찾는 데만 쓰고, 나머지는 `curl` 로 하세요.\n\n'
     '1. Neutron(network) API 에 `POST` 로 네트워크 `rest-net` 을 만드세요.\n'
     '2. 이어서 `GET` 으로 네트워크 목록을 받아 응답 JSON 을 그대로 `/tmp/networks.json` 에 저장하세요.',
     '`openstack token issue -f value -c id` 가 토큰입니다. 요청 머리글 `X-Auth-Token: 토큰` 을 붙이고, 주소는 `openstack catalog show network` 의 public url 뒤에 `/v2.0/networks` 를 붙입니다. 만들 때 본문은 `{"network": {"name": "rest-net"}}`, 머리글 `Content-Type: application/json` 입니다.',
     "T=$(openstack token issue -f value -c id)\n"
     "N=$(openstack catalog show network -f json | jq -r '.endpoints[] | select(.interface == \"public\") | .url')\n"
     "curl -s -X POST -H \"X-Auth-Token: $T\" -H 'Content-Type: application/json' -d '{\"network\": {\"name\": \"rest-net\"}}' $N/v2.0/networks | jq .network.status\n"
     "curl -s -H \"X-Auth-Token: $T\" $N/v2.0/networks > /tmp/networks.json\n"
     "jq -r '.networks[].name' /tmp/networks.json\n\n"
     "# 토큰은 기본 1시간쯤 유효하다. 토큰이 만료되거나 틀리면 401 이 오고, 토큰은 맞지만 권한이 없으면 403 이 온다\n"
     "# 목록에는 내 네트워크와 함께 공유된 외부 네트워크(public)도 보인다",
     'true',
     [chk('rest-net 이 만들어졌고 /tmp/networks.json 이 그 네트워크를 담은 API 응답이다',
          'ids=$(openstack network list --name rest-net -f value -c ID) && [ -n "$ids" ] && '
          'f=$(jq -r \'.networks[] | select(.name == "rest-net") | .id\' /tmp/networks.json) && [ -n "$f" ] && '
          'for i in $f; do echo "$ids" | grep -qx "$i" || exit 1; done')])

# 3 openrc 고치기
BROKEN = ("sed -e \"s#/v3'\\$#/v2.0'#\" -e \"s/^export OS_PROJECT_NAME=.*/export OS_PROJECT_NAME='etude-app-old'/\" /root/openrc > /root/app-openrc.sh && chmod 600 /root/app-openrc.sh")
b.nt('인증이 안 되는 openrc 고치기',
     '동료가 쓰던 `/root/app-openrc.sh` 를 받았는데 불러온 뒤 명령을 치면 인증 오류가 납니다. 비밀번호는 맞습니다.\n\n'
     '`/root/app-openrc.sh` 를 고쳐서, `OS_CLOUD` 없이 이 파일만 불러와도(`. /root/app-openrc.sh`) **이 터미널의 프로젝트**로 인증되게 하세요. 비밀번호 방식은 그대로 둡니다.',
     '`env -u OS_CLOUD sh -c \'. /root/app-openrc.sh; openstack token issue\'` 로 시험합니다. 오류를 하나씩 읽으세요. "Cannot use v2 authentication" 은 인증 주소(`OS_AUTH_URL`)의 API 버전 문제이고, 401 은 사용자·비밀번호·프로젝트 중 하나가 틀렸다는 뜻입니다. 맞는 값은 `/root/openrc` 와 비교해 보세요.',
     "env -u OS_CLOUD sh -c '. /root/app-openrc.sh; openstack token issue'   # Cannot use v2 authentication with domain scope\n"
     "diff /root/openrc /root/app-openrc.sh\n"
     "sed -i 's#/v2.0'\"'\"'$#/v3'\"'\"'#' /root/app-openrc.sh\n"
     "env -u OS_CLOUD sh -c '. /root/app-openrc.sh; openstack token issue'   # 401: 프로젝트 이름이 틀림\n"
     "sed -i \"s/^export OS_PROJECT_NAME=.*/$(grep '^export OS_PROJECT_NAME=' /root/openrc)/\" /root/app-openrc.sh\n"
     "env -u OS_CLOUD sh -c '. /root/app-openrc.sh; openstack token issue -c project_id'\n\n"
     "# Keystone v3 는 주소가 .../v3 로 끝난다. 401 은 어느 값이 틀렸는지 알려 주지 않는다(공격자에게 힌트를 주지 않으려고). 값 하나씩 확인한다\n"
     "# OS_CLOUD 가 있으면 clouds.yaml 이 함께 쓰이니, openrc 를 시험할 때는 env -u OS_CLOUD 로 뺀다",
     BROKEN,
     [chk('파일만으로 이 프로젝트에 인증된다(비밀번호 방식)',
          'grep -q "^export OS_PASSWORD=" /root/app-openrc.sh && ! grep -q "APPLICATION_CREDENTIAL\\|OS_CLOUD\\|OS_TOKEN" /root/app-openrc.sh && '
          '[ "$(env -i PATH="$PATH" HOME=/nonexistent sh -c \'. /root/app-openrc.sh && openstack token issue -f value -c project_id\' 2>/dev/null)" = "$(' + PROJ + ')" ]')])

# 4 CI 용 읽기 전용 자격
b.nt('CI 에 줄 읽기 전용 애플리케이션 자격 증명 만들기',
     'CI 가 서버 목록만 읽으면 되는데, 지금은 사람 계정 비밀번호를 쓰고 있습니다. 비밀번호 대신 쓸 **애플리케이션 자격 증명** `ci-ro` 를 만드세요. 조건은 다음과 같습니다.\n\n'
     '- 역할은 `reader` 하나만(읽기만 가능)\n- `2027-01-01T00:00:00` 에 만료\n\n'
     '그리고 CI 가 불러올 `/root/ci.env` 를 만드세요. `OS_CLOUD` 없이 이 파일만 불러오면 `ci-ro` 로 인증되어야 하고, 비밀이 들어 있으니 권한은 `600` 입니다.',
     '`openstack application credential create --role reader --expiration 2027-01-01T00:00:00 ci-ro -f json` 이 ID 와 secret 을 한 번만 보여 줍니다. 환경 변수는 `OS_AUTH_TYPE=v3applicationcredential`, `OS_AUTH_URL`, `OS_APPLICATION_CREDENTIAL_ID`, `OS_APPLICATION_CREDENTIAL_SECRET` 입니다.',
     "openstack application credential create --role reader --expiration 2027-01-01T00:00:00 ci-ro -f json > /tmp/ci-ro.json\n"
     "cat > /root/ci.env <<EOF\nexport OS_AUTH_TYPE=v3applicationcredential\n"
     "export OS_AUTH_URL=$(. /root/openrc; echo $OS_AUTH_URL)\n"
     "export OS_APPLICATION_CREDENTIAL_ID=$(jq -r .ID /tmp/ci-ro.json)\n"
     "export OS_APPLICATION_CREDENTIAL_SECRET=$(jq -r .Secret /tmp/ci-ro.json)\nEOF\n"
     "chmod 600 /root/ci.env; rm /tmp/ci-ro.json\n"
     "env -u OS_CLOUD sh -c '. /root/ci.env; openstack server list; openstack network create x 2>&1 | tail -1'   # 목록은 되고 만들기는 403\n\n"
     "# 애플리케이션 자격은 프로젝트 하나에 묶이고, 역할을 줄일 수 있고, 만료가 있고, 사람 비밀번호가 바뀌어도 그대로 동작한다\n"
     "# secret 은 만들 때만 보이니 바로 비밀 저장소에 옮긴다. 잃어버리면 지우고 새로 만든다",
     'true',
     [chk('ci-ro 가 reader 하나만 갖고 2027-01-01 에 만료된다',
          '[ "$(openstack application credential show ci-ro -f json | jq -r \'"\\([.Roles[].name] | sort | join(",")) \\(."Expires At")"\')" = "reader 2027-01-01T00:00:00.000000" ]'),
      chk('/root/ci.env 가 600 이고 이 파일만으로 ci-ro 로 인증된다',
          '[ "$(stat -c %a /root/ci.env)" = 600 ] && ! grep -q "OS_PASSWORD\\|OS_CLOUD" /root/ci.env && '
          '[ -n "$(env -i PATH="$PATH" HOME=/nonexistent sh -c \'. /root/ci.env && openstack token issue -f value -c project_id\' 2>/dev/null)" ] && '
          '[ "$(env -i sh -c \'. /root/ci.env; echo "$OS_AUTH_TYPE $OS_APPLICATION_CREDENTIAL_ID"\')" = "v3applicationcredential $(openstack application credential show ci-ro -f value -c ID)" ]')])

# 5 유출된 자격 폐기
LEAK = ospy('import random\n'
            'ids = {}\n'
            'for n in ("deploy-bot", "backup-job", "laptop-mina"):\n'
            '    ids[n] = c.identity.create_application_credential(user=c.current_user_id, name=n).id\n'
            'leak = random.choice(sorted(ids))\n'
            'open("/root/leak-report.txt", "w").write("2026-12-07 공개 저장소에서 발견된 키\\nOS_APPLICATION_CREDENTIAL_ID=%s\\n" % ids[leak])\n')
b.nt('유출된 애플리케이션 자격 찾아 폐기하기',
     '보안팀이 공개 저장소에 올라간 자격을 찾아 `/root/leak-report.txt` 로 알려 왔습니다. 이 프로젝트에는 애플리케이션 자격이 여러 개 있습니다.\n\n'
     '보고서의 ID 에 해당하는 자격만 **지우고**, 다른 자격은 그대로 두세요. 그리고 지운 자격의 이름을 `/tmp/revoked.txt` 에 적으세요.',
     '`openstack application credential list` 로 ID 와 이름을 맞춰 봅니다. `openstack application credential delete 이름또는ID` 로 지우면 그 자격으로 받은 토큰도 함께 무효가 됩니다.',
     "cat /root/leak-report.txt\nid=$(grep -o 'ID=.*' /root/leak-report.txt | cut -d= -f2)\n"
     "openstack application credential list\n"
     "openstack application credential show $id -f value -c Name > /tmp/revoked.txt\n"
     "openstack application credential delete $id\nopenstack application credential list\n\n"
     "# 비밀번호가 유출되면 사람 계정 전체가 위험하지만, 애플리케이션 자격은 그것 하나만 지우면 된다. 쓰던 곳에는 새 자격을 만들어 준다\n"
     "# 지우기 전에 이름을 적어 두면 어느 시스템에 새 자격을 줘야 하는지 알 수 있다",
     LEAK,
     [chk('유출된 자격만 지웠고 이름을 맞게 적었다',
          'id=$(grep -o "ID=.*" /root/leak-report.txt | cut -d= -f2) && l=$(openstack application credential list -f json) && '
          '[ "$(printf "%s\\n" "$l" | jq -r --arg i "$id" \'map(select(.ID == $i)) | length\')" = 0 ] && '
          '[ "$(printf "%s\\n" "$l" | jq -r \'map(.Name) | sort | join(" ")\')" = "$(printf "deploy-bot\\nbackup-job\\nlaptop-mina\\n" | grep -vx "$(tr -d " \\n" < /tmp/revoked.txt)" | sort | tr "\\n" " " | sed "s/ $//")" ] && '
          '[ "$(printf "%s\\n" "$l" | jq length)" = 2 ]')])

b.choice('CI 에 무엇을 줄까',
         'CI 파이프라인이 OpenStack 에 서버 목록을 조회해야 합니다. 가장 안전한 인증 방법은?',
         '권한을 줄이고, 유출되면 그것만 끊을 수 있는 방법입니다.',
         ['reader 역할만 담은 만료 있는 애플리케이션 자격 증명', '관리자 계정 비밀번호를 CI 비밀로 저장', '사람 계정의 openrc 를 그대로 복사', '토큰을 한 번 받아 CI 설정에 영구히 적어 둠'], 0,
         '애플리케이션 자격 증명은 프로젝트 하나에 묶이고 역할을 줄이고 만료를 걸 수 있으며, 유출되면 그것만 지우면 됩니다. 사람 비밀번호는 바뀌면 CI 가 멈추고 유출되면 계정 전체가 위험합니다. 토큰은 금방 만료되어 영구히 쓸 수 없습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''openstack catalog list

# compute 줄의 public 주소를 그대로 적는다
echo http://10.250.0.1:8774/v2.1 > /tmp/compute_url.txt

# 카탈로그는 토큰을 받을 때 함께 온다. internal·admin 주소는 클라우드 안쪽용이라 바깥에서는 닿지 않는 경우가 많다
# openstack 명령도 같은 카탈로그에서 주소를 찾아 부른다(--debug 로 실제 URL 을 볼 수 있다)''',
    2: '''# 토큰은 길어서 변수에 담아 두고, network 의 public 주소는 눈으로 보고 옮긴다
T=$(openstack token issue -f value -c id)
openstack catalog show network

# 네트워크를 만든다
curl -s -X POST -H "X-Auth-Token: $T" -H 'Content-Type: application/json' -d '{"network": {"name": "rest-net"}}' http://10.250.0.1:9696/v2.0/networks

# 목록을 받아 저장한다
curl -s -H "X-Auth-Token: $T" http://10.250.0.1:9696/v2.0/networks > /tmp/networks.json
cat /tmp/networks.json

# 토큰은 기본 1시간쯤 유효하다. 토큰이 만료되거나 틀리면 401 이 오고, 토큰은 맞지만 권한이 없으면 403 이 온다
# 목록에는 내 네트워크와 함께 공유된 외부 네트워크(public)도 보인다''',
    3: EX + '''env -u OS_CLOUD sh -c '. /root/app-openrc.sh; openstack token issue'

# v2 인증 주소라는 오류가 난다. 되는 파일과 견주면 인증 주소와 프로젝트 이름이 다르다
diff /root/openrc /root/app-openrc.sh

```edit /root/app-openrc.sh
-export OS_AUTH_URL='http://10.250.0.1:5001/v2.0'
+export OS_AUTH_URL='http://10.250.0.1:5001/v3'
```
```edit /root/app-openrc.sh
-export OS_PROJECT_NAME='etude-app-old'
+export OS_PROJECT_NAME='etude-v-2d0af5df'
```

env -u OS_CLOUD sh -c '. /root/app-openrc.sh; openstack token issue -c project_id'

# Keystone v3 는 주소가 .../v3 로 끝난다. 401 은 어느 값이 틀렸는지 알려 주지 않는다(공격자에게 힌트를 주지 않으려고). 값 하나씩 확인한다
# OS_CLOUD 가 있으면 clouds.yaml 이 함께 쓰이니, openrc 를 시험할 때는 env -u OS_CLOUD 로 뺀다''',
    4: '''openstack application credential create --role reader --expiration 2027-01-01T00:00:00 ci-ro -f json > /tmp/ci-ro.json
cat /tmp/ci-ro.json
grep AUTH_URL /root/openrc

# 네 줄을 적는다. ID 와 Secret 은 위 출력에서 복사해 편집기로 적어도 된다
echo 'export OS_AUTH_TYPE=v3applicationcredential' > /root/ci.env
echo 'export OS_AUTH_URL=http://10.250.0.1:5001/v3' >> /root/ci.env
echo "export OS_APPLICATION_CREDENTIAL_ID=$(jq -r .ID /tmp/ci-ro.json)" >> /root/ci.env
echo "export OS_APPLICATION_CREDENTIAL_SECRET=$(jq -r .Secret /tmp/ci-ro.json)" >> /root/ci.env
chmod 600 /root/ci.env
rm /tmp/ci-ro.json

# 목록은 되고 만들기는 403 이다
env -u OS_CLOUD sh -c '. /root/ci.env; openstack server list; openstack network create x'

# 애플리케이션 자격은 프로젝트 하나에 묶이고, 역할을 줄일 수 있고, 만료가 있고, 사람 비밀번호가 바뀌어도 그대로 동작한다
# secret 은 만들 때만 보이니 바로 비밀 저장소에 옮긴다. 잃어버리면 지우고 새로 만든다''',
    5: EX + '''cat /root/leak-report.txt
openstack application credential list

# 보고서의 ID 와 같은 줄의 이름을 적고, ID 로 지운다
echo laptop-mina > /tmp/revoked.txt
openstack application credential delete 7951b694470346899d2330088de45d60
openstack application credential list

# 비밀번호가 유출되면 사람 계정 전체가 위험하지만, 애플리케이션 자격은 그것 하나만 지우면 된다. 쓰던 곳에는 새 자격을 만들어 준다
# 지우기 전에 이름을 적어 두면 어느 시스템에 새 자격을 줘야 하는지 알 수 있다''',
})

if __name__ == '__main__':
    preview(b)
