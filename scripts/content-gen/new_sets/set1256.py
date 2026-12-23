import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from gen_pilot_sets import *
from os_lab import ospy, PY
# 세트 1256: OpenStack 단원 36(서비스 지도) 실습 4 — 서비스마다 따로 걸린 접속 설정(clouds.yaml 의 <서비스>_interface·_endpoint_override) 고치기,
#   마이크로버전을 올리자 사라진 Nova 대리 API(이미지·보안 그룹)를 주인 서비스(Glance·Neutron)로 옮기기, 유출된 토큰이 살아 있는지 Keystone 에 묻고 끊기,
#   이름이 같은 보안 그룹 중 서버에 실제로 붙은 것을 Neutron 포트에서 찾기. 1093 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달). 단원 36 은 실습 30.9%.
# 비교한 세트(단원 36 전부): 353·354·390(퀴즈), 1068(카탈로그 포트·버전 문서·마이크로버전이 모자랄 때·요청 ID·서버의 포트와 이미지),
#   1090(명령이 부르는 서비스·확장·ID 종류·유동 IP·쿼터 서비스·주인 잃은 포트), 1093(토큰 재사용·주소 점검·오류 출처·NIC 하나에만 SG·태그 옮기기·토큰 속 역할).
#   다른 단원: 1064(카탈로그 주소·openrc 의 v2.0/프로젝트 고치기·애플리케이션 자격 만들기/지우기), 1121(next 링크), 1067(같은 이름 서버), 1087(오류 코드).
#   새 세트·마이그레이션·스냅숏에 _interface/_endpoint_override, OS_CLIENT_CONFIG_FILE, token revoke, X-Subject-Token, 2.36 대리 API 제거(/images,
#   /os-security-groups 404), locked_reason 마이크로버전, "More than one SecurityGroup" 은 없다(2026-12-15 grep).
#   겹치지 않게: 1064 의 openrc 고치기는 인증(주소 버전·프로젝트)이 틀린 것, 여기 1번은 인증은 되고 서비스 하나의 주소 고르기만 틀린 것.
#   1068 의 마이크로버전은 모자라서 실패, 여기 2번은 올렸더니 Nova 가 대신 주던 API 가 404 가 되어 주인 서비스로 옮긴다.
#   1064 는 애플리케이션 자격을 지우는 일, 여기 3번은 자격은 살리고 토큰만 끊으며 살아 있는지는 Keystone 에 묻는다(다른 서비스는 캐시로 200).
#   1093 의 4번은 NIC 하나에만 SG 붙이기, 여기 4번은 이름이 같은 SG 둘 중 서버에 붙은 것을 포트의 ID 로 가린다.
# 2026-12-15 클라우드 제어부(os-kB, 학습자 자격)에서 확인:
#   카탈로그 internal 주소는 이름(etude-os-neutron 등)이라 학습자 망에서 이름 풀이가 실패한다. clouds.yaml 의 network_interface: internal 이면 network list 만
#   NameResolutionError, image_endpoint_override 가 틀리면 image list 와 server list 가 실패(server list 는 이미지 이름 때문에 Glance 도 부른다), flavor list 는 된다.
#   OS_CLIENT_CONFIG_FILE 로 다른 clouds.yaml 을 쓰고 auth_type v3applicationcredential 이 된다. configuration show 가 서비스별 설정을 보여 준다.
#   compute 2.1~2.35 에서 /images·/os-networks·/os-security-groups·/os-floating-ips 200, 2.36 부터 404. /limits 는 그대로 200.
#   학습자는 자기 토큰(애플리케이션 자격으로 받은 것 포함)을 token revoke 할 수 있고, GET /v3/auth/tokens(X-Subject-Token)로 200/404 검증이 된다.
#   이미 폐기된 토큰을 다시 revoke 하면 "Failed to validate token (HTTP 404)" 로 rc 1. 폐기 직후 Nova·Neutron·Glance 는 한 번 받아 본 토큰을 약 300초 동안
#   계속 200 으로 받았다(keystonemiddleware 토큰 캐시로 보임, 300초 뒤 둘 다 401).
#   같은 이름 SG 가 둘이면 server add security group 이 "More than one SecurityGroup exists with the name", server show 의 security_groups 는 name 만 준다.
#   학습자 한도: 네트워크 3, 서브넷 3, SG 5, 서버 5, RAM 2560. 문제마다 새 프로젝트를 받는다. 정답 사본은 /var/tmp/.lab_* (위협 모델 안).

def sdk(code):
    src = 'import openstack\nc = openstack.connect()\n' + code
    assert "'" not in src
    return f"{PY} -c '{src}'"

def ok(code):
    return sdk(code) + ' 2>/dev/null | grep -qx ok'

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

b = SetBuilder(1256, 'OpenStack 서비스 지도 손연습 4: 서비스 하나만 안 될 때 접속 설정, 사라진 Nova 대리 API, 유출 토큰 끊기, 이름이 같은 보안 그룹',
               '서비스가 나뉘어 있어서 생기는 문제를 손으로 풉니다. 한 서비스만 실패하는 CI 설정을 고치고, 마이크로버전을 올리자 404 가 된 Nova 대리 API 를 '
               'Glance·Neutron 으로 옮기고, 유출된 토큰이 살아 있는지 Keystone 에 물어 끊고, 이름이 같은 보안 그룹 중 서버에 붙은 것을 Neutron 포트에서 찾습니다.',
               'openstack', 'OpenStack', 36, 0, '🗺️',
               [{"title": "openstacksdk 설정(clouds.yaml)", "url": "https://docs.openstack.org/openstacksdk/latest/user/config/configuration.html"},
                {"title": "Compute API 마이크로버전 기록", "url": "https://docs.openstack.org/nova/latest/reference/api-microversion-history.html"},
                {"title": "Keystone API: 토큰 검증과 폐기", "url": "https://docs.openstack.org/api-ref/identity/v3/#authentication-and-token-management"},
                {"title": "openstack security group 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/security-group.html"}], 1256)
b.use_case = '서비스 하나만 안 되는 접속 설정을 고치고, 없어진 Nova 대리 API 를 주인 서비스로 옮기고, 유출된 토큰을 Keystone 기준으로 끊고, 같은 이름 자원을 ID 로 가릴 수 있어요.'

NET = 'n = net("app-net", "10.20.0.0/24")\n'

# 1 서비스별 접속 설정
CI = ('import random\n'
      'K = c.session.get_endpoint(service_type="identity", interface="public")\n'
      'for o in c.identity.application_credentials(user=c.current_user_id):\n'
       '    if o.name == "ci-runner": c.identity.delete_application_credential(c.current_user_id, o.id)\n'
       'ac = c.identity.create_application_credential(user=c.current_user_id, name="ci-runner")\n'
      'bad = random.sample(["network_interface: internal", "image_endpoint_override: http://10.250.0.1:9393", "compute_interface: internal"], 2)\n'
      'y = ["clouds:", "  ci:", "    auth_type: v3applicationcredential", "    auth:", "      auth_url: " + K,\n'
      '     "      application_credential_id: " + ac.id, "      application_credential_secret: " + ac.secret,\n'
      '     "    region_name: RegionOne", "    interface: public", "    identity_api_version: 3"] + ["    " + x for x in bad]\n'
      'import os\nos.makedirs("/root/ci", exist_ok=True)\n'
      'open("/root/ci/clouds.yaml", "w").write("\\n".join(y) + "\\n")\nos.chmod("/root/ci/clouds.yaml", 0o600)\n'
      'open("/var/tmp/.lab_ci", "w").write(ac.id + "\\n")\n')

CIENV = 'export OS_CLIENT_CONFIG_FILE=/root/ci/clouds.yaml OS_CLOUD=ci; '

b.nt('한 서비스만 실패하는 CI 접속 설정 고치기',
     'CI 는 애플리케이션 자격으로 `/root/ci/clouds.yaml` 의 클라우드 `ci` 를 씁니다. 이렇게 불러 시험합니다.\n\n'
     '```\nexport OS_CLIENT_CONFIG_FILE=/root/ci/clouds.yaml OS_CLOUD=ci\nopenstack token issue\n```\n\n'
     '인증은 됩니다. 그런데 `openstack server list`, `openstack network list`, `openstack image list` 가운데 일부가 실패합니다. 누군가 서비스별 설정을 잘못 넣어 둔 것입니다.\n\n'
     '- `/root/ci/clouds.yaml` 을 고쳐 `ci` 로 세 명령이 모두 되게 하세요.\n'
     '- 인증 방식(애플리케이션 자격 `ci-runner`)과 `interface: public` 은 그대로 둡니다. 여러분 계정의 비밀번호로 바꾸지 않습니다.',
     '`openstack --debug network list 2>&1 | grep "REQ: curl"` 이 실제로 부른 주소입니다. 카탈로그(`openstack catalog list`)와 비교해 보세요. 서비스마다 public·internal·admin 주소가 있고, '
     'internal 주소는 이 터미널에서 이름 풀이가 안 됩니다. `openstack configuration show` 는 지금 쓰이는 설정을 보여 줍니다. '
     '`network_interface` 처럼 `서비스_interface`, `서비스_endpoint_override` 는 그 서비스 하나에만 걸리는 설정입니다.',
     CIENV + "\n"
     "for c in 'server list' 'network list' 'image list'; do echo \"== $c\"; openstack $c >/dev/null && echo ok; done\n"
     "openstack --debug network list 2>&1 | grep 'REQ: curl' | head -1   # internal 주소(etude-os-neutron)로 간다면 network_interface 문제\n"
     "grep -nE '_interface:|_endpoint_override:' /root/ci/clouds.yaml\n"
     "sed -i '/_interface:/d; /_endpoint_override:/d' /root/ci/clouds.yaml\n"
     "for c in 'server list' 'network list' 'image list'; do echo \"== $c\"; openstack $c >/dev/null && echo ok; done\n\n"
     "# 인증(Keystone)은 auth_url 로 가고, 그 뒤 서비스 주소는 토큰과 함께 받은 카탈로그에서 서비스·interface·region 으로 고른다\n"
     "# 그래서 token issue 는 되는데 서비스 하나만 실패할 수 있다. server list 는 이미지 이름을 채우려고 Glance 도 불러서 이미지 설정이 틀리면 함께 실패한다\n"
     "# internal 주소는 클라우드 안쪽(서비스끼리) 쓰는 주소라 바깥 CI 에서는 닿지 않는 경우가 많다",
     ospy(CI),
     [chk('ci 로 server list·network list·image list 가 모두 된다',
          CIENV + 'openstack server list >/dev/null 2>&1 && openstack network list >/dev/null 2>&1 && openstack image list >/dev/null 2>&1'),
      chk('인증은 그대로 ci-runner 애플리케이션 자격이고 interface 는 public 이다',
          CIENV + 'j=$(openstack configuration show -f json 2>/dev/null) && '
          '[ "$(printf "%s" "$j" | jq -r \'.auth_type + " " + .interface + " " + .["auth.application_credential_id"]\')" = "v3applicationcredential public $(cat /var/tmp/.lab_ci)" ]')])

# 2 사라진 Nova 대리 API
REPORT = r'''#!/bin/sh
# 프로젝트 점검 보고서: 서버와 잠금 사유, 쓸 수 있는 이미지, 보안 그룹
T=$(openstack token issue -f value -c id)
N=$(openstack catalog show compute -f json | jq -r '.endpoints[] | select(.interface == "public") | .url')
V="OpenStack-API-Version: compute 2.1"
echo "[servers]"
curl -s -H "X-Auth-Token: $T" -H "$V" "$N/servers/detail" | jq -r '.servers[] | "\(.name) \(.locked_reason // "-")"' | sort
echo "[images]"
curl -s -H "X-Auth-Token: $T" -H "$V" "$N/images" | jq -r '.images[].name' | sort
echo "[security groups]"
curl -s -H "X-Auth-Token: $T" -H "$V" "$N/os-security-groups" | jq -r '.security_groups[].name' | sort
'''

PROXY = ('import random\n' + NET +
         'names = random.sample(["web1", "web2", "api1", "db1", "mq1"], 3)\n'
         'reasons = random.sample(["감사 증거 보존", "결제 마감 주간", "DB 이전 대기", "고객사 시연"], 2)\n'
         'ss = [srv(x, n) for x in names]\n'
         'for k, s in enumerate(ss):\n    s = c.compute.wait_for_server(s, interval=0.5)\n'
         '    if k < 2:\n        c.compute.lock_server(s, locked_reason=reasons[k])\n'
         'c.network.create_security_group(name=random.choice(["web", "app", "edge"]) + "-sg-" + str(random.randint(10, 99)))\n')

EXPECT = ('out = ["[servers]"] + sorted(s.name + " " + (s.locked_reason or "-") for s in c.compute.servers() if s.status != "DELETED")\n'
          'out += ["[images]"] + sorted(i.name for i in c.image.images())\n'
          'out += ["[security groups]"] + sorted(g.name for g in c.network.security_groups())\n'
          'print("\\n".join(out))\n')

b.nt('마이크로버전을 올리자 404 가 된 Nova 대리 API 옮기기',
     '`/root/report.sh` 는 서버·이미지·보안 그룹을 모두 **Nova(compute) 주소 하나로** 묻는 옛 스크립트입니다. 잠긴 서버가 있는데도 잠금 사유가 모두 `-` 로 나옵니다. '
     '잠금 사유(`locked_reason`)는 compute 마이크로버전 2.73 부터 응답에 들어 있습니다.\n\n'
     '- `sh /root/report.sh` 가 서버마다 실제 잠금 사유를 찍게 고치세요(잠기지 않은 서버는 `-`).\n'
     '- `[images]`·`[security groups]` 칸도 지금처럼 이름이 정렬되어 나와야 합니다.\n'
     '- 출력 형식(칸 제목, 한 줄에 하나, 정렬)은 바꾸지 않습니다.',
     '먼저 `V` 의 버전을 2.73 이상으로 올려 보세요. 그러면 이미지·보안 그룹 칸이 비는데, `curl -i` 로 보면 404 입니다. '
     'Nova 의 `/images`·`/os-security-groups` 는 Glance·Neutron 을 대신 불러 주던 **대리(proxy) API** 라 마이크로버전 2.36 부터 없습니다. '
     '이미지는 Glance(`openstack catalog show image` 주소 + `/v2/images`), 보안 그룹은 Neutron(`network` 주소 + `/v2.0/security-groups`)에 직접 묻습니다. '
     '`openstack image list`·`openstack security group list` 를 써도 됩니다.',
     "sh /root/report.sh | head -5\n"
     "sed -i 's/compute 2.1\"/compute 2.73\"/' /root/report.sh\n"
     "sh /root/report.sh   # 이미지·보안 그룹 칸이 빈다\n"
     "T=$(openstack token issue -f value -c id); N=$(openstack catalog show compute -f json | jq -r '.endpoints[] | select(.interface == \"public\") | .url')\n"
     "curl -s -i -H \"X-Auth-Token: $T\" -H 'OpenStack-API-Version: compute 2.73' \"$N/images\" | head -1   # 404\n"
     "cat > /root/report.sh <<'EOF'\n"
     "#!/bin/sh\n"
     "# 프로젝트 점검 보고서: 서버와 잠금 사유, 쓸 수 있는 이미지, 보안 그룹\n"
     "T=$(openstack token issue -f value -c id)\n"
     "url() { openstack catalog show $1 -f json | jq -r '.endpoints[] | select(.interface == \"public\") | .url'; }\n"
     "N=$(url compute); G=$(url image); Q=$(url network)\n"
     "V=\"OpenStack-API-Version: compute 2.73\"\n"
     "echo \"[servers]\"\n"
     "curl -s -H \"X-Auth-Token: $T\" -H \"$V\" \"$N/servers/detail\" | jq -r '.servers[] | \"\\(.name) \\(.locked_reason // \"-\")\"' | sort\n"
     "echo \"[images]\"\n"
     "curl -s -H \"X-Auth-Token: $T\" \"$G/v2/images\" | jq -r '.images[].name' | sort\n"
     "echo \"[security groups]\"\n"
     "curl -s -H \"X-Auth-Token: $T\" \"$Q/v2.0/security-groups\" | jq -r '.security_groups[].name' | sort\n"
     "EOF\n"
     "cat /root/report.sh\nsh /root/report.sh\n\n"
     "# 처음 Nova 는 이미지·네트워크·보안 그룹·유동 IP 를 직접 다루거나 대신 불러 주었다. 지금 그 자원의 주인은 Glance·Neutron 이고,\n"
     "# Nova 의 대리 API 는 2.36 부터 404 다. 2.35 이하로 묶어 두면 계속 되지만, 그러면 그 뒤에 생긴 필드(locked_reason 2.73 등)를 못 받는다\n"
     "# 마이크로버전을 올릴 때는 새 필드만 보지 말고 사라지는 API 도 함께 확인한다(Compute API 마이크로버전 기록)",
     ospy(PROXY) + ' && ' + put('/root/report.sh', REPORT) + ' && chmod +x /root/report.sh',
     [chk('report.sh 가 잠금 사유와 이미지·보안 그룹을 맞게 찍는다',
          '[ "$(sh /root/report.sh 2>/dev/null)" = "$(' + sdk(EXPECT) + ' 2>/dev/null)" ]')])

# 3 유출 토큰
TOK = ('import random, json, urllib.request\n'
       'K = c.session.get_endpoint(service_type="identity", interface="public").rstrip("/")\n'
       'N = c.session.get_endpoint(service_type="compute", interface="public").rstrip("/")\n'
       'for o in c.identity.application_credentials(user=c.current_user_id):\n'
       '    if o.name == "ci-deploy": c.identity.delete_application_credential(c.current_user_id, o.id)\n'
       'ac = c.identity.create_application_credential(user=c.current_user_id, name="ci-deploy")\n'
       'body = json.dumps({"auth": {"identity": {"methods": ["application_credential"], "application_credential": {"id": ac.id, "secret": ac.secret}}}}).encode()\n'
       'def mint():\n'
       '    r = urllib.request.urlopen(urllib.request.Request(K + "/auth/tokens", data=body, headers={"Content-Type": "application/json"}))\n'
       '    return r.headers["X-Subject-Token"]\n'
       'jobs = random.sample(range(4100, 4999), 4)\n'
       'toks = [mint() for _ in jobs]\n'
       'for t in toks:\n'
       '    urllib.request.urlopen(urllib.request.Request(N + "/servers", headers={"X-Auth-Token": t})).read()\n'
       'dead = random.sample(range(4), random.choice([1, 2]))\n'
       'for k in dead:\n'
       '    urllib.request.urlopen(urllib.request.Request(K + "/auth/tokens", method="DELETE", headers={"X-Auth-Token": c.auth_token, "X-Subject-Token": toks[k]}))\n'
       'log = []\n'
       'for k, (j, t) in enumerate(zip(jobs, toks)):\n'
       '    log += ["2026-12-15T09:%02d:%02dZ job=%d step=checkout ok" % (10 + k, k * 7, j),\n'
       '            "2026-12-15T09:%02d:%02dZ job=%d step=deploy + export OS_TOKEN=%s" % (10 + k, k * 7 + 3, j, t),\n'
       '            "2026-12-15T09:%02d:%02dZ job=%d step=deploy openstack server list ok" % (10 + k, k * 7 + 5, j)]\n'
       'open("/root/ci-job.log", "w").write("\\n".join(log) + "\\n")\n'
       'open("/var/tmp/.lab_acid", "w").write(ac.id + "\\n")\n'
       'open("/var/tmp/.lab_tok", "w").write(" ".join(str(jobs[k]) for k in range(4) if k not in dead) + "\\n" + " ".join(toks) + "\\n")\n')

b.nt('유출된 토큰이 살아 있는지 Keystone 에 묻고 끊기',
     'CI 로그 `/root/ci-job.log` 에 디버그 설정 실수로 토큰(`OS_TOKEN=…`)이 그대로 찍혔고, 이 로그가 외부 공유 폴더에 올라갔습니다. '
     '토큰은 CI 용 애플리케이션 자격 `ci-deploy` 로 받은 것입니다. 그중 몇 개는 이미 지난번 담당자가 폐기했습니다.\n\n'
     '- 로그에 찍힌 토큰 중 **아직 쓸 수 있는 토큰을 모두 폐기**하세요.\n'
     '- 폐기하기 전에 살아 있던 토큰의 job 번호를 `/tmp/alive.txt` 에 한 줄에 하나씩 적으세요(보고용).\n'
     '- CI 는 `ci-deploy` 를 계속 써야 하므로 자격은 지우지 않습니다.',
     '토큰이 살아 있는지는 토큰을 발급한 **Keystone** 에 묻습니다: '
     '`curl -s -o /dev/null -w "%{http_code}" -H "X-Auth-Token: 내토큰" -H "X-Subject-Token: 볼토큰" 키스톤주소/auth/tokens` 가 200 이면 살아 있고 404 면 무효입니다'
     '(내 토큰은 `openstack token issue -f value -c id`, 주소는 `openstack catalog show identity`). '
     '폐기는 `openstack token revoke 토큰` 입니다. Nova 나 Neutron 에 그 토큰으로 요청해 보는 것은 믿을 만한 확인이 아닙니다(아래 해설).',
     "K=$(openstack catalog show identity -f json | jq -r '.endpoints[] | select(.interface == \"public\") | .url')\n"
     "M=$(openstack token issue -f value -c id)\n"
     ": > /tmp/alive.txt\n"
     "grep -o 'job=[0-9]* step=deploy + export OS_TOKEN=.*' /root/ci-job.log | sed 's/job=\\([0-9]*\\).*OS_TOKEN=/\\1 /' |\n"
     "while read job t; do\n"
     "  code=$(curl -s -o /dev/null -w '%{http_code}' -H \"X-Auth-Token: $M\" -H \"X-Subject-Token: $t\" \"$K/auth/tokens\")\n"
     "  echo \"$job $code\"\n"
     "  if [ \"$code\" = 200 ]; then echo $job >> /tmp/alive.txt; openstack token revoke \"$t\"; fi\n"
     "done\n"
     "cat /tmp/alive.txt\nopenstack application credential list -c Name\n\n"
     "# 토큰은 Keystone 이 발급하고, Nova·Neutron·Glance 는 받은 토큰을 Keystone 에 물어 검증한 뒤 그 결과를 잠시 캐시해 둔다\n"
     "# 이 환경에서는 폐기 직후에도 한 번 받아 본 토큰을 Nova·Neutron·Glance 가 약 5분 동안 200 으로 받아 주었다. 그래서 '서비스에 해 보니 된다' 로는 판단할 수 없다\n"
     "# 같은 까닭으로 폐기한 직후 몇 분은 그 토큰이 다른 서비스에서 통할 수 있다. 자격 자체가 새었다면 애플리케이션 자격을 지우고 새로 만든다(이 문제는 토큰만 새었다)",
     ospy(TOK),
     [chk('로그에 찍힌 토큰이 모두 Keystone 에서 무효다',
          'K=$(openstack catalog show identity -f json | jq -r \'.endpoints[] | select(.interface == "public") | .url\') && M=$(openstack token issue -f value -c id) && '
          'for t in $(sed -n 2p /var/tmp/.lab_tok); do [ "$(curl -s -o /dev/null -w "%{http_code}" -H "X-Auth-Token: $M" -H "X-Subject-Token: $t" "$K/auth/tokens")" = 404 ] || exit 1; done'),
      chk('살아 있던 토큰의 job 번호를 맞게 적었다',
          '[ "$(tr -d "\\r" < /tmp/alive.txt 2>/dev/null | grep -o "[0-9][0-9]*" | sort -u | tr "\\n" " ")" = "$(head -1 /var/tmp/.lab_tok | tr " " "\\n" | sort -u | tr "\\n" " ")" ]'),
      chk('애플리케이션 자격 ci-deploy 는 그대로 있다',
          '[ "$(openstack application credential list -f value -c ID -c Name | grep -cx "$(cat /var/tmp/.lab_acid) ci-deploy")" = 1 ]')])

# 4 이름이 같은 보안 그룹
SG = ('import random\n' + NET +
      'a = c.network.create_security_group(name="web", description="웹 서비스 그룹")\n'
      'z = c.network.create_security_group(name="web", description="웹 서비스 그룹")\n'
      'use, other = random.sample([a, z], 2)\n'
      's = c.compute.create_server(name="app1", flavor_id="m1.tiny", image_id=img, networks=[{"uuid": n.id}], security_groups=[{"name": use.id}])\n'
      'c.compute.wait_for_server(s, interval=0.5)\n'
      'rs = sorted(r.id for r in c.network.security_group_rules(security_group_id=other.id))\n'
      'open("/var/tmp/.lab_sg", "w").write(use.id + "\\n" + other.id + "\\n" + " ".join(rs) + "\\n")\n')

b.nt('이름이 같은 보안 그룹 중 서버에 붙은 것 찾기',
     '서버 `app1` 에 사내망에서 상태 확인 포트를 열어 달라는 요청이 왔습니다. `app1` 의 보안 그룹은 `openstack server show app1` 에 `web` 으로 나옵니다. '
     '그런데 이 프로젝트에는 이름이 `web` 인 보안 그룹이 **둘** 있어 `openstack security group rule create … web` 이 "More than one SecurityGroup" 오류로 멈춥니다.\n\n'
     '- `app1` 에 실제로 붙은 `web` 그룹에만 들어오는 규칙 `tcp 8080, 출발지 10.0.0.0/8` 을 더하세요.\n'
     '- 다른 `web` 그룹의 규칙은 그대로 둡니다.',
     '`server show` 의 보안 그룹은 Nova 가 이름만 보여 주는 것이라 둘을 가를 수 없습니다. 보안 그룹은 Neutron **포트**에 ID 로 붙어 있습니다: '
     '`openstack port list --server app1 -c ID -c "Security Groups"` 또는 `openstack port show 포트 -c security_group_ids`. '
     '규칙은 이름 대신 그 ID 로 만듭니다: `openstack security group rule create --ingress --protocol tcp --dst-port 8080 --remote-ip 10.0.0.0/8 그룹ID`.',
     "openstack server show app1 -c security_groups\n"
     "openstack security group list -c ID -c Name\n"
     "p=$(openstack port list --server app1 -f value -c ID)\n"
     "g=$(openstack port show $p -f json -c security_group_ids | jq -r '.security_group_ids[0]')\n"
     "echo $g\n"
     "openstack security group rule create --ingress --protocol tcp --dst-port 8080 --remote-ip 10.0.0.0/8 $g\n"
     "openstack security group rule list $g --protocol tcp\n\n"
     "# 보안 그룹의 주인은 Neutron 이고 포트에 ID 로 붙는다. Nova 의 server show 는 이름만 옮겨 보여 준다\n"
     "# 이름은 겹칠 수 있으니 스크립트·자동화에서는 ID 로 다룬다. 같은 이름을 만든 쪽을 찾으면 하나는 이름을 바꿔 두는 것이 좋다",
     ospy(SG),
     [chk('app1 에 붙은 web 그룹에 tcp 8080 · 10.0.0.0/8 들어오는 규칙이 있다',
          ok('use = open("/var/tmp/.lab_sg").read().split("\\n")[0]\n'
             'p = list(c.network.ports(device_id=c.compute.find_server("app1").id))\n'
             'r = [x for x in c.network.security_group_rules(security_group_id=use) if x.direction == "ingress" and x.protocol == "tcp" '
             'and x.port_range_min == 8080 and x.port_range_max == 8080 and x.remote_ip_prefix == "10.0.0.0/8"]\n'
             'print("ok" if r and len(p) == 1 and p[0].security_group_ids == [use] else "no")\n')),
      chk('다른 web 그룹의 규칙은 그대로다',
          ok('l = open("/var/tmp/.lab_sg").read().split("\\n")\n'
             'print("ok" if sorted(r.id for r in c.network.security_group_rules(security_group_id=l[1])) == sorted(l[2].split()) else "no")\n'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# ci 로 세 명령을 해 본다
export OS_CLIENT_CONFIG_FILE=/root/ci/clouds.yaml OS_CLOUD=ci
openstack server list
openstack network list
openstack image list
cat /root/ci/clouds.yaml

# 서비스 하나에만 걸리는 _interface, _endpoint_override 줄을 지운다
```edit /root/ci/clouds.yaml
     identity_api_version: 3
-    compute_interface: internal
-    image_endpoint_override: http://10.250.0.1:9393
```

for c in server network image; do OS_CLIENT_CONFIG_FILE=/root/ci/clouds.yaml OS_CLOUD=ci openstack $c list; done

# 인증(Keystone)은 auth_url 로 가고, 그 뒤 서비스 주소는 토큰과 함께 받은 카탈로그에서 서비스·interface·region 으로 고른다
# 그래서 token issue 는 되는데 서비스 하나만 실패할 수 있다. server list 는 이미지 이름을 채우려고 Glance 도 불러서 이미지 설정이 틀리면 함께 실패한다
# internal 주소는 클라우드 안쪽(서비스끼리) 쓰는 주소라 바깥 CI 에서는 닿지 않는 경우가 많다''',
    2: '''cat /root/report.sh
sh /root/report.sh

# 버전을 2.73 으로 올려야 잠금 사유가 나온다. 그러면 Nova 의 /images 와 /os-security-groups 는 404 가 되니 Glance 와 Neutron 에 묻는 명령으로 바꾼다
```edit /root/report.sh
-V="OpenStack-API-Version: compute 2.1"
+V="OpenStack-API-Version: compute 2.73"
```
```edit /root/report.sh
-curl -s -H "X-Auth-Token: $T" -H "$V" "$N/images" | jq -r '.images[].name' | sort
+openstack image list -f value -c Name | sort
```
```edit /root/report.sh
-curl -s -H "X-Auth-Token: $T" -H "$V" "$N/os-security-groups" | jq -r '.security_groups[].name' | sort
+openstack security group list -f value -c Name | sort
```

sh /root/report.sh

# 처음 Nova 는 이미지·네트워크·보안 그룹·유동 IP 를 직접 다루거나 대신 불러 주었다. 지금 그 자원의 주인은 Glance·Neutron 이고,
# Nova 의 대리 API 는 2.36 부터 404 다. 2.35 이하로 묶어 두면 계속 되지만, 그러면 그 뒤에 생긴 필드(locked_reason 2.73 등)를 못 받는다
# 마이크로버전을 올릴 때는 새 필드만 보지 말고 사라지는 API 도 함께 확인한다(Compute API 마이크로버전 기록)''',
    3: EX + '''grep OS_TOKEN /root/ci-job.log | cut -c1-80
openstack catalog show identity

# job 마다 토큰을 꺼내 Keystone 에 묻는다. 200 이면 살아 있고 404 면 이미 폐기됐다
M=$(openstack token issue -f value -c id)
for j in 4861 4871 4489 4158; do T=$(grep "job=$j .*OS_TOKEN=" /root/ci-job.log | sed 's/.*OS_TOKEN=//'); curl -s -o /dev/null -w "$j %{http_code}\\n" -H "X-Auth-Token: $M" -H "X-Subject-Token: $T" http://10.250.0.1:5001/v3/auth/tokens; done

# 200 이 나온 job 번호를 먼저 적는다. 폐기하고 나면 모두 404 라 구별할 수 없다
```edit /tmp/alive.txt
+4871
+4489
+4158
```

# 적어 둔 job 의 토큰을 폐기한다
openstack token revoke $(grep 'job=4871 .*OS_TOKEN=' /root/ci-job.log | sed 's/.*OS_TOKEN=//')
openstack token revoke $(grep 'job=4489 .*OS_TOKEN=' /root/ci-job.log | sed 's/.*OS_TOKEN=//')
openstack token revoke $(grep 'job=4158 .*OS_TOKEN=' /root/ci-job.log | sed 's/.*OS_TOKEN=//')

# 토큰은 Keystone 이 발급하고, Nova·Neutron·Glance 는 받은 토큰을 Keystone 에 물어 검증한 뒤 그 결과를 잠시 캐시해 둔다
# 이 환경에서는 폐기 직후에도 한 번 받아 본 토큰을 Nova·Neutron·Glance 가 약 5분 동안 200 으로 받아 주었다. 그래서 '서비스에 해 보니 된다' 로는 판단할 수 없다
# 같은 까닭으로 폐기한 직후 몇 분은 그 토큰이 다른 서비스에서 통할 수 있다. 자격 자체가 새었다면 애플리케이션 자격을 지우고 새로 만든다(이 문제는 토큰만 새었다)''',
    4: EX + '''openstack security group list
openstack port list --server app1

# 이름이 web 인 그룹이 둘이다. app1 의 포트에 붙은 그룹의 ID 를 본다
openstack port show cd49860b-ada0-4af0-870f-0f48c383001a -c security_group_ids

openstack security group rule create --ingress --protocol tcp --dst-port 8080 --remote-ip 10.0.0.0/8 293c2cee-b06c-4137-86e2-a7d5c342c48b
openstack security group rule list 293c2cee-b06c-4137-86e2-a7d5c342c48b

# 보안 그룹의 주인은 Neutron 이고 포트에 ID 로 붙는다. Nova 의 server show 는 이름만 옮겨 보여 준다
# 이름은 겹칠 수 있으니 스크립트·자동화에서는 ID 로 다룬다. 같은 이름을 만든 쪽을 찾으면 하나는 이름을 바꿔 두는 것이 좋다''',
}, no_run=[3])

if __name__ == '__main__':
    preview(b)
