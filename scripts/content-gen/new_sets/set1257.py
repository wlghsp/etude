import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from gen_pilot_sets import *
from os_lab import ospy, PY
# 세트 1257: OpenStack 단원 41(오브젝트와 자동화) 실습 5 — 자동화 스크립트 5: 네트워크 환경을 JSON 으로 내보내 다른 주소로 복제하기,
#   CI 전용 clouds.yaml·secure.yaml 나눠 쓰기, revision_number 와 If-Match 로 동시에 고쳐도 잃지 않는 갱신, 409·503 에만 물러서며 다시 시도하기.
#   1136 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달). 단원 41 은 실습 30.8%.
# 샌드박스에 Swift·Heat 가 없어(spec_openstack_lab.md 범위 밖) 단원 41 의 실습은 CLI·SDK·REST 자동화로 다룬다(1067·1089·1121·1136 과 같은 결정).
# 비교한 세트(새 세트·마이그레이션·스냅숏을 함께 grep): 1067(CSV, 태그 정리, 멱등 생성 스크립트, --min/--max, 이름 겹침), 1089(SDK 보고서,
#   상태 기다리기, 목록 맞추기), 1121(인벤토리, next 링크, 만료 정리, N+1), 1136(보안 그룹 백업 복원, 규칙 감사, 사용량, --dry-run),
#   1064(애플리케이션 자격 만들기·ci.env 환경 변수·폐기), 1093(토큰 인증), 1087(상태 코드 가르기·쿼터), 1061·1065·1137(서브넷·라우터·
#   allowed-address 로 VIP 열기·주소 풀), 1086(라우터 정적 경로), 1060·1091·1131(키페어), 1112(429 재시도, 다른 분야), 619(Swift).
#   겹치지 않게: 1번은 네트워크·서브넷·라우터·키페어 묶음을 내보내 주소를 옮겨 복제하는 일(1136 은 보안 그룹 하나를 같은 모양으로 되살림).
#   2번은 자격은 setup 이 만들어 주고 clouds.yaml 프로필과 secure.yaml 분리·OS_CLIENT_CONFIG_FILE 만 다룬다(1064 는 자격 만들기와 환경 변수).
#   3번은 allowed_address_pairs 를 재료로 쓰지만 주제는 If-Match 낙관적 잠금이다(1065 는 VIP 하나 열기). secure.yaml·If-Match·
#   revision_number·OS_CLIENT_CONFIG_FILE 은 OpenStack 쪽 어디에도 없었다. 4번 재시도는 1112 가 HAProxy 429 를 다뤘고, 여기는
#   openstack 오류 문장에서 다시 해도 되는 실패(409·503)만 가려내는 일이다.
#   애플리케이션 자격의 access rules 는 이 제어부에서 규칙에 맞는 요청도 401 이라(서비스 쪽 설정 필요로 보임) 다루지 않는다.
# 2026-12-15 클라우드 제어부(os-kA, 학습자 자격)에서 확인: Neutron 은 If-Match: revision_number=N 이 낡았으면 거절하고
#   ("RevisionNumberConstraintFailed ... Constrained to 1, but current revision is 2") 갱신마다 revision_number 가 1 오른다.
#   OS_CLIENT_CONFIG_FILE·OS_CLIENT_SECURE_FILE 로 고른 clouds.yaml·secure.yaml 이 합쳐져 v3applicationcredential 인증이 되고,
#   secure.yaml 이 없으면 "Missing value application_credential_secret" 로 실패한다. reader 자격은 목록은 되고 network create 는 403.
#   학습자는 라우터에 public 외부 게이트웨이를 걸 수 있다. 서버를 지운 바로 뒤 network delete 는 409 없이 지워졌다(그래서 4번은
#   가짜 명령으로 실패를 만든다). 실제 오류 문장: "ConflictException: 409: Client Error for url: …, Security Group … in use.",
#   "ForbiddenException: 403: … Quota exceeded for …", "No SecurityGroup found for …", "BadRequestException: 400: …".
#   503 은 여기서 만들 수 없어 보지 못했다. 가짜 명령의 503 문장("HttpException: 503: Server Error for url: …")은 openstacksdk 가
#   이름 없는 상태 코드를 HttpException 으로 올리는 것을 따라 지은 것이다.
#   학습자 이미지에 curl·jq·/opt/osc/bin/python(cryptography 포함)이 있고 ssh-keygen 은 없다. 정답 사본은 /var/tmp/.lab_* (위협 모델 안).


def sdk(code):
    src = 'import openstack\nc = openstack.connect()\n' + code
    assert "'" not in src
    return f"{PY} -c '{src}'"


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


b = SetBuilder(1257, 'OpenStack 자동화 손연습 5: 환경을 JSON 으로 내보내 복제, CI 전용 clouds.yaml, 동시에 고쳐도 잃지 않는 갱신, 409 에만 물러서며 다시 시도',
               'openstack 명령·REST·jq 로 운영 자동화를 더 짭니다. 네트워크 환경을 JSON 으로 내보내 다른 주소 대역에 그대로 복제하고, CI 가 쓸 '
               'clouds.yaml 과 비밀 파일을 나누고, 두 스크립트가 같은 자원을 동시에 고쳐도 한쪽 변경이 사라지지 않게 하고, 다시 해도 되는 실패에만 '
               '물러서며 다시 시도합니다.',
               'openstack', 'OpenStack', 41, 0, '🤖',
               [{"title": "Neutron API: revisions (If-Match)", "url": "https://docs.openstack.org/api-ref/network/v2/#revisions"},
                {"title": "openstacksdk: clouds.yaml 설정", "url": "https://docs.openstack.org/openstacksdk/latest/user/config/configuration.html"},
                {"title": "openstack subnet 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/subnet.html"}], 1257)
b.use_case = '네트워크 환경을 내보내 다른 대역에 복제하고, CI 자격을 비밀 파일로 나눠 두고, 동시에 도는 스크립트가 서로의 변경을 덮지 않게 하고, 다시 해도 되는 실패만 재시도할 수 있어요.'

# 1 환경 복제
SNAP = ('import json\n'
        'def snap(p):\n'
        '    n = c.network.find_network(p + "-net", ignore_missing=False)\n'
        '    s = c.network.find_subnet(p + "-sub", ignore_missing=False)\n'
        '    r = c.network.find_router(p + "-rtr", ignore_missing=False)\n'
        '    k = c.compute.find_keypair(p + "-key", ignore_missing=False)\n'
        '    pub = c.network.find_network("public").id\n'
        '    gw = (r.external_gateway_info or {}).get("network_id")\n'
        '    ifs = sorted("SUB" if x.fixed_ips[0]["subnet_id"] == s.id else "other" for x in c.network.ports(device_id=r.id, device_owner="network:router_interface"))\n'
        '    return {"desc": n.description, "sub_on_net": s.network_id == n.id, "cidr": s.cidr, "gw": s.gateway_ip,\n'
        '            "pools": sorted([x["start"], x["end"]] for x in s.allocation_pools), "dns": list(s.dns_nameservers),\n'
        '            "routes": sorted([x["destination"], x["nexthop"]] for x in s.host_routes), "dhcp": s.is_dhcp_enabled,\n'
        '            "rgw": "public" if gw == pub else str(gw), "ifs": ifs, "key": k.public_key.strip()}\n')
ENV = ('import random\n'
       'from cryptography.hazmat.primitives.asymmetric import ed25519\nfrom cryptography.hazmat.primitives import serialization as ser\n'
       'A = random.randint(30, 80)\nB = random.randrange(0, 200, 2)\np = "10.%d.%d." % (A, B)\nq = "10.%d.%d." % (A, B + 1)\n'
       'g = random.choice([1, 254])\ns0 = random.choice([20, 50, 100])\ne0 = s0 + random.choice([49, 99])\nh = random.choice([5, 10, 250])\n'
       'dns = random.sample(["10.0.0.53", "10.0.1.53", "1.1.1.1", "8.8.8.8", "9.9.9.9"], 2)\n'
       'n = c.network.create_network(name="blue-net", description="blue env " + str(random.randint(100, 999)))\n'
       'sb = c.network.create_subnet(network_id=n.id, name="blue-sub", ip_version=4, cidr=p + "0/24", gateway_ip=p + str(g),\n'
       '    allocation_pools=[{"start": p + str(s0), "end": p + str(e0)}], dns_nameservers=dns,\n'
       '    host_routes=[{"destination": "172.%d.0.0/16" % random.randint(16, 31), "nexthop": p + str(h)}], is_dhcp_enabled=random.choice([True, False]))\n'
       'r = c.network.create_router(name="blue-rtr", external_gateway_info={"network_id": c.network.find_network("public").id})\n'
       'c.network.add_interface_to_router(r, subnet_id=sb.id)\n'
       'key = ed25519.Ed25519PrivateKey.generate().public_key().public_bytes(ser.Encoding.OpenSSH, ser.PublicFormat.OpenSSH).decode() + " deploy@blue"\n'
       'c.compute.create_keypair(name="blue-key", public_key=key)\n'
       + SNAP +
       'blue = json.dumps(snap("blue"), sort_keys=True)\n'
       'open("/var/tmp/.lab_blue", "w").write(blue)\n'
       'open("/var/tmp/.lab_green", "w").write(blue.replace(p, q))\n')

b.nt('네트워크 환경을 JSON 으로 내보내 다른 대역에 복제하기',
     '`blue` 환경(네트워크 `blue-net`, 서브넷 `blue-sub`, 라우터 `blue-rtr`, 키페어 `blue-key`)과 똑같은 `green` 환경을 만들어 새 버전을 시험하려 합니다. '
     '두 환경이 나중에 서로 이어질 수 있게 주소 대역만 바로 다음 /24 로 옮깁니다(예: `blue-sub` 이 `10.41.6.0/24` 면 `green-sub` 은 `10.41.7.0/24`).\n\n'
     '- `green-net`: 설명(description)이 `blue-net` 과 같습니다.\n'
     '- `green-sub`(`green-net` 안): 새 대역에서 게이트웨이·할당 풀·정적 경로(host route)의 다음 홉은 **같은 자리(끝자리)** 의 주소로 옮기고, '
     'DNS 서버·정적 경로의 목적지·DHCP 켜짐 여부는 그대로 씁니다.\n'
     '- `green-rtr`: `blue-rtr` 처럼 외부 게이트웨이가 `public` 이고, `green-sub` 에만 붙어 있습니다.\n'
     '- `green-key`: `blue-key` 와 같은 공개 키입니다.\n\n'
     '`blue` 쪽 자원은 바꾸지 마세요.',
     '`openstack network show blue-net -f json`, `subnet show`, `router show`, `keypair show --public-key blue-key` 로 먼저 파일에 내보내 두면 '
     '그 파일에서 값을 꺼내 쓸 수 있습니다. 서브넷 JSON 의 `allocation_pools`·`dns_nameservers`·`host_routes`·`gateway_ip`·`enable_dhcp` 를 보세요. '
     '주소 앞 세 자리만 `sed` 로 바꾸면 끝자리는 그대로 남습니다. `subnet create` 의 `--allocation-pool start=,end=`, `--dns-nameserver`(값마다 한 번), '
     '`--host-route destination=,gateway=`, `--dhcp`/`--no-dhcp` 를 씁니다.',
     "mkdir -p /root/export && cd /root/export\n"
     "openstack network show blue-net -f json > net.json\nopenstack subnet show blue-sub -f json > sub.json\n"
     "openstack keypair show --public-key blue-key > key.pub\n"
     "old=$(jq -r .cidr sub.json | cut -d. -f1-3)\n"
     "new=$(echo $old | awk -F. '{print $1 \".\" $2 \".\" $3 + 1}')\n"
     "nx() { echo \"$1\" | sed \"s/^$old\\./$new./\"; }\n"
     "openstack network create green-net --description \"$(jq -r .description net.json)\"\n"
     "set -- --network green-net --subnet-range $(nx \"$(jq -r .cidr sub.json)\") --gateway $(nx \"$(jq -r .gateway_ip sub.json)\")\n"
     "for x in $(jq -r '.allocation_pools[] | \"\\(.start),\\(.end)\"' sub.json); do set -- \"$@\" --allocation-pool start=$(nx ${x%,*}),end=$(nx ${x#*,}); done\n"
     "for x in $(jq -r '.dns_nameservers[]' sub.json); do set -- \"$@\" --dns-nameserver $x; done\n"
     "for x in $(jq -r '.host_routes[] | \"\\(.destination),\\(.nexthop)\"' sub.json); do set -- \"$@\" --host-route destination=${x%,*},gateway=$(nx ${x#*,}); done\n"
     "if [ \"$(jq -r .enable_dhcp sub.json)\" = true ]; then set -- \"$@\" --dhcp; else set -- \"$@\" --no-dhcp; fi\n"
     "openstack subnet create \"$@\" green-sub\n"
     "openstack router create green-rtr\nopenstack router set --external-gateway public green-rtr\nopenstack router add subnet green-rtr green-sub\n"
     "openstack keypair create --public-key key.pub green-key\n"
     "openstack subnet show green-sub -c cidr -c gateway_ip -c allocation_pools -c host_routes\n\n"
     "# 내보낸 JSON 은 서버가 정한 값(ID, revision_number, created_at)까지 담는다. 다시 만들 때는 사람이 정한 설정만 골라 옮긴다\n"
     "# 할당 풀을 안 주면 서브넷 전체가 풀이 되고, 게이트웨이를 안 주면 .1 이 된다. 원본이 기본값이 아니면 빠뜨리기 쉽다\n"
     "# 개인 키는 OpenStack 에 없다. 같은 키페어는 공개 키로만 옮길 수 있고, 개인 키는 원래 가진 사람이 그대로 쓴다",
     ospy(ENV),
     [chk('green-net·green-sub 의 설명·대역·게이트웨이·할당 풀·DNS·정적 경로·DHCP 가 요구대로다',
          sdk(SNAP + 'want = json.loads(open("/var/tmp/.lab_green").read())\n'
              'try:\n    got = snap("green")\nexcept Exception:\n    got = {}\n'
              'ks = ["desc", "sub_on_net", "cidr", "gw", "pools", "dns", "routes", "dhcp"]\n'
              'print("ok" if all(got.get(x) == want[x] for x in ks) else "no")\n') + ' 2>/dev/null | grep -qx ok'),
      chk('green-rtr 는 외부 게이트웨이가 public 이고 green-sub 에만 붙었고, green-key 는 blue-key 와 같은 공개 키다',
          sdk(SNAP + 'want = json.loads(open("/var/tmp/.lab_green").read())\n'
              'try:\n    got = snap("green")\nexcept Exception:\n    got = {}\n'
              'print("ok" if all(got.get(x) == want[x] for x in ["rgw", "ifs", "key"]) else "no")\n') + ' 2>/dev/null | grep -qx ok'),
      chk('blue 쪽 자원은 그대로다',
          sdk(SNAP + 'want = json.loads(open("/var/tmp/.lab_blue").read())\n'
              'print("ok" if snap("blue") == want else "no")\n') + ' 2>/dev/null | grep -qx ok')])

# 2 CI 전용 clouds.yaml
CI = ('import random, json\n'
      'me = c.current_user_id\n'
      'nm = "ci-ro-%d" % random.randint(1000, 9999)\n'
      'a = c.identity.create_application_credential(user=me, name=nm, roles=[{"name": "reader"}])\n'
      'json.dump({"name": nm, "id": a.id, "secret": a.secret, "auth_url": c.config.config["auth"]["auth_url"], "region": c.config.region_name}, open("/root/ci-ro.json", "w"), indent=2)\n'
      'open("/var/tmp/.lab_ac", "w").write(a.id + "\\n")\n'
      'open("/var/tmp/.lab_sec", "w").write(a.secret + "\\n")\n')
CIENV = 'env -i PATH=/usr/local/bin:/usr/bin:/bin HOME=/root OS_CLIENT_CONFIG_FILE=/root/ci/clouds.yaml OS_CLIENT_SECURE_FILE=/root/ci/secure.yaml OS_CLOUD=ci '

b.nt('CI 전용 clouds.yaml 과 secure.yaml 나눠 두기',
     '보안팀이 CI 용 읽기 전용(reader) 애플리케이션 자격 증명을 만들어 `/root/ci-ro.json` 으로 넘겨 주었습니다(ID·secret·인증 주소·리전). '
     'CI 러너는 다음 환경 변수로 openstack 명령을 돌립니다.\n\n'
     '```\nOS_CLIENT_CONFIG_FILE=/root/ci/clouds.yaml\nOS_CLIENT_SECURE_FILE=/root/ci/secure.yaml\nOS_CLOUD=ci\n```\n\n'
     '- `/root/ci/clouds.yaml` 에 프로필 `ci` 를 두고 이 자격으로 인증하게 하세요. 이 파일은 저장소에 함께 올릴 것이라 **secret 을 넣지 않습니다.**\n'
     '- secret 은 `/root/ci/secure.yaml` 에만 두고, 이 파일은 주인만 읽고 쓸 수 있게(`600`) 합니다.\n'
     '- 옮긴 뒤 `/root/ci-ro.json` 은 지웁니다.\n\n'
     '지금 쓰는 기본 프로필(`OS_CLOUD=etude`)은 그대로 동작해야 합니다.',
     'clouds.yaml 의 프로필에는 `auth_type: v3applicationcredential` 과 `auth:` 아래 `auth_url`·`application_credential_id` 를 둡니다. '
     'secure.yaml 은 같은 모양(`clouds:` → `ci:` → `auth:`)으로 `application_credential_secret` 만 담으면, 두 파일이 프로필 이름으로 합쳐집니다. '
     '시험은 `env -i PATH=$PATH HOME=/root OS_CLIENT_CONFIG_FILE=… OS_CLIENT_SECURE_FILE=… OS_CLOUD=ci openstack server list` 처럼 다른 변수를 비우고 합니다.',
     "mkdir -p /root/ci\n"
     "f=/root/ci-ro.json\n"
     "cat > /root/ci/clouds.yaml <<EOF\nclouds:\n  ci:\n    auth_type: v3applicationcredential\n    auth:\n"
     "      auth_url: $(jq -r .auth_url $f)\n      application_credential_id: $(jq -r .id $f)\n"
     "    region_name: $(jq -r .region $f)\n    interface: public\n    identity_api_version: 3\nEOF\n"
     "(umask 077; printf 'clouds:\\n  ci:\\n    auth:\\n      application_credential_secret: %s\\n' \"$(jq -r .secret $f)\" > /root/ci/secure.yaml)\n"
     "chmod 600 /root/ci/secure.yaml\nrm $f\n"
     "env -i PATH=$PATH HOME=/root OS_CLIENT_CONFIG_FILE=/root/ci/clouds.yaml OS_CLIENT_SECURE_FILE=/root/ci/secure.yaml OS_CLOUD=ci openstack server list\n"
     "env -i PATH=$PATH HOME=/root OS_CLIENT_CONFIG_FILE=/root/ci/clouds.yaml OS_CLIENT_SECURE_FILE=/root/ci/secure.yaml OS_CLOUD=ci openstack network create x || echo '읽기 전용이라 거절됨'\n\n"
     "# clouds.yaml 과 secure.yaml 은 프로필 이름으로 합쳐진다. 설정은 리뷰하고 저장소에 두고, 비밀만 CI 의 비밀 저장소에서 파일로 넣어 준다\n"
     "# secure.yaml 이 없으면 'Missing value application_credential_secret' 오류가 난다. 자격 파일을 넘겨받은 뒤에는 남겨 두지 않는다",
     ospy(CI),
     [chk('CI 환경 변수만으로 ci 프로필이 그 reader 자격으로 인증된다',
          CIENV + sdk('a = c.session.auth.get_access(c.session)\n'
                      'ok = a.role_names == ["reader"] and (a.application_credential or {}).get("id") == open("/var/tmp/.lab_ac").read().strip()\n'
                      'print("ok" if ok else "no")\n') + ' 2>/dev/null | grep -qx ok'),
      chk('secret 은 clouds.yaml 에 없고 secure.yaml(권한 600)에만 있으며 /root/ci-ro.json 은 지워졌다',
          's=$(cat /var/tmp/.lab_sec) && [ -f /root/ci/clouds.yaml ] && ! grep -qF "$s" /root/ci/clouds.yaml && '
          '! grep -q application_credential_secret /root/ci/clouds.yaml && grep -qF "$s" /root/ci/secure.yaml && '
          '[ "$(stat -c %a /root/ci/secure.yaml)" = 600 ] && [ ! -e /root/ci-ro.json ]'),
      chk('기본 프로필 etude 는 그대로 동작한다', 'OS_CLOUD=etude openstack token issue -f value -c project_id >/dev/null 2>&1')])

# 3 If-Match
VIP = ('import random\n'
       'n = net("vip-net", "10.40.0.0/24")\n'
       'pairs = [{"ip_address": "10.40.0.%d" % x} for x in sorted(random.sample(range(200, 250), 2))]\n'
       'pt = c.network.create_port(name="lb-port", network_id=n.id, allowed_address_pairs=pairs)\n'
       'open("/var/tmp/.lab_port", "w").write(pt.id + "\\n")\n'
       'ep = c.session.get_endpoint(service_type="network", interface="public").rstrip("/")\n'
       'open("/var/tmp/.lab_n", "w").write(ep + "\\n")\n'
       'src = open("/root/add-vip.sh").read().replace("@N@", ep).replace("@P@", pt.id)\n'
       'open("/root/add-vip.sh", "w").write(src)\n')
ADDVIP = r'''#!/bin/sh
# 포트 lb-port 의 허용 주소 쌍(allowed_address_pairs)에 VIP 하나를 더한다. 사용법: sh /root/add-vip.sh 10.40.0.10
# 배포 파이프라인 여러 개가 이 스크립트를 동시에 부른다.
ip=$1
N=@N@
P=@P@
T=$(openstack token issue -f value -c id)
cur=$(curl -s -H "X-Auth-Token: $T" "$N/v2.0/ports/$P")
body=$(echo "$cur" | jq -c --arg ip "$ip" '{port: {allowed_address_pairs: (.port.allowed_address_pairs + [{ip_address: $ip}])}}')
curl -s -o /dev/null -X PUT -H "X-Auth-Token: $T" -H "Content-Type: application/json" -d "$body" "$N/v2.0/ports/$P"
'''
# 채점용 가짜 curl: 학습자 스크립트의 PUT 바로 앞에서 '동료' 가 VIP 하나를 먼저 더한다(FIRE 번째 PUT 까지). 진짜 curl 은 /usr/bin/curl.
# 채점이 끝나면 쌍 목록을 채점 전 값으로 되돌린다(쌍 개수 한도 10 안에 머물게).
SHIM = (r'''d=$(mktemp -d) && N=$(cat /var/tmp/.lab_n) && P=$(cat /var/tmp/.lab_port) && T=$(openstack token issue -f value -c id) && '''
        r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d " ") && me=10.98.$((r % 250)).$((r / 250 % 250 + 1)) && '''
        r'''before=$(curl -s -H "X-Auth-Token: $T" "$N/v2.0/ports/$P" | jq -c "[.port.allowed_address_pairs[].ip_address] | sort") && '''
        r'''echo 0 > $d/fired && cat > $d/curl <<EOF && chmod +x $d/curl && '''
        '\n'
        r'''#!/bin/sh
case " \$* " in *" PUT "*|*" -XPUT "*|*"--request=PUT"*)
  k=\$((\$(cat $d/fired) + 1)); echo \$k > $d/fired
  if [ \$k -le FIRE ]; then
    b=\$(/usr/bin/curl -s -H "X-Auth-Token: $T" "$N/v2.0/ports/$P" | jq -c --arg ip 10.99.$((r % 250)).\$k '{port: {allowed_address_pairs: (.port.allowed_address_pairs + [{ip_address: \$ip}])}}')
    /usr/bin/curl -s -o /dev/null -X PUT -H "X-Auth-Token: $T" -H "Content-Type: application/json" -d "\$b" "$N/v2.0/ports/$P"
  fi;;
esac
exec /usr/bin/curl "\$@"
EOF
''')
RESTORE = (r'''b=$(jq -c "{port: {allowed_address_pairs: [.[] | {ip_address: .}]}}" <<EOF
$before
EOF
); [ -n "$before" ] && curl -s -o /dev/null -X PUT -H "X-Auth-Token: $T" -H "Content-Type: application/json" -d "$b" "$N/v2.0/ports/$P"; rm -rf $d; [ "$ok" = 1 ]''')
GOT = r'''got=$(curl -s -H "X-Auth-Token: $T" "$N/v2.0/ports/$P" | jq -c "[.port.allowed_address_pairs[].ip_address] | sort")'''

b.nt('동시에 고쳐도 남의 변경을 덮지 않게: revision_number 와 If-Match',
     '`/root/add-vip.sh` 는 포트 `lb-port` 의 허용 주소 쌍(allowed_address_pairs)에 VIP 를 하나 더합니다. 목록 전체를 읽고, 하나를 붙여, 목록 전체를 PUT 으로 다시 씁니다. '
     '그런데 배포 파이프라인 두 개가 거의 동시에 돌면 가끔 한쪽 VIP 가 사라집니다.\n\n'
     '스크립트를 고치세요.\n\n'
     '- PUT 은 읽었을 때의 `revision_number` 가 그대로일 때만 반영되게 `If-Match: revision_number=N` 머리글을 붙입니다.\n'
     '- 그사이 누가 바꿔 거절되면 다시 읽어서 다시 씁니다. 모두 **최대 5번** PUT 하고, 그래도 안 되면 0 이 아닌 코드로 끝냅니다. 성공하면 0 으로 끝냅니다.\n'
     '- API 는 지금처럼 `curl` 로(경로 없이 `curl` 로, PUT 은 `-X PUT`) 부르세요. 채점은 `curl` 을 바꿔 끼워 PUT 바로 앞에 다른 파이프라인이 VIP 를 더하는 상황을 만듭니다.',
     '포트 JSON 의 `.port.revision_number` 를 같이 읽습니다. Neutron 은 낡은 번호로 온 PUT 을 거절하고 본문에 `RevisionNumberConstraintFailed` 를 줍니다. '
     '`curl -s -o /tmp/out -w "%{http_code}"` 로 상태 코드를 받아 200 이면 끝, 아니면 다시 읽기부터 되풀이합니다. 한 번 거절됐는지 손으로 보려면 '
     '같은 번호로 PUT 을 두 번 보내 보세요.',
     "cat > /root/add-vip.sh <<EOF\n#!/bin/sh\n# 포트 lb-port 의 허용 주소 쌍에 VIP 하나를 더한다. 읽은 뒤 바뀌었으면 다시 읽어 최대 5번까지 쓴다\n"
     "ip=\\$1\nN=$(cat /var/tmp/.lab_n)\nP=$(openstack port show lb-port -f value -c id)\n"
     "T=\\$(openstack token issue -f value -c id)\nout=\\$(mktemp)\n"
     "for try in 1 2 3 4 5; do\n"
     "  cur=\\$(curl -s -H \"X-Auth-Token: \\$T\" \"\\$N/v2.0/ports/\\$P\")\n"
     "  rev=\\$(echo \"\\$cur\" | jq -r .port.revision_number)\n"
     "  body=\\$(echo \"\\$cur\" | jq -c --arg ip \"\\$ip\" '{port: {allowed_address_pairs: (.port.allowed_address_pairs + [{ip_address: \\$ip}])}}')\n"
     "  code=\\$(curl -s -o \\$out -w '%{http_code}' -X PUT -H \"X-Auth-Token: \\$T\" -H \"If-Match: revision_number=\\$rev\" -H \"Content-Type: application/json\" -d \"\\$body\" \"\\$N/v2.0/ports/\\$P\")\n"
     "  [ \"\\$code\" = 200 ] && { rm -f \\$out; exit 0; }\n"
     "  echo \"try \\$try: HTTP \\$code \\$(jq -r .NeutronError.type \\$out 2>/dev/null)\" >&2\n"
     "done\nrm -f \\$out\nexit 1\nEOF\n"
     "sh /root/add-vip.sh 10.40.0.10 && openstack port show lb-port -c allowed_address_pairs\n\n"
     "# 읽고-고치고-통째로 쓰는 갱신은 그사이 끼어든 변경을 지운다. 낡은 revision_number 의 PUT 은 거절되니 다시 읽어 합치면 된다(낙관적 잠금)\n"
     "# openstack port set --allowed-address 도 안에서 목록을 읽어 통째로 쓰니 같은 경쟁이 생길 수 있다",
     put('/root/add-vip.sh', ADDVIP) + ' && ' + ospy(VIP),
     [chk('PUT 직전에 다른 파이프라인이 끼어들어도 두 VIP 와 원래 VIP 가 모두 남는다',
          SHIM.replace('FIRE', '1') + 'ok=0; PATH=$d:$PATH sh /root/add-vip.sh $me >/dev/null 2>&1 && ' + GOT + ' && '
          'echo "$got" | jq -e --arg me $me --arg co 10.99.$((r % 250)).1 --argjson b "$before" \'index($me) != null and index($co) != null and ($b - .) == []\' >/dev/null && ok=1; '
          + RESTORE),
      chk('계속 끼어들면 5번 쓰고 0 이 아닌 코드로 끝난다',
          SHIM.replace('FIRE', '99') + 'ok=0; PATH=$d:$PATH sh /root/add-vip.sh $me >/dev/null 2>&1; rc=$?; '
          '[ $rc != 0 ] && [ "$(cat $d/fired)" = 5 ] && ok=1; ' + RESTORE)])

# 4 재시도
NAIVE = r'''#!/bin/sh
# 사용법: sh /root/retry.sh 명령 [인자...]  예) sh /root/retry.sh openstack security group delete web
for i in 1 2 3 4 5; do
  "$@" && exit 0
  sleep 1
done
exit 1
'''
TEARDOWN = r'''#!/bin/sh
# 밤마다 CI 가 남긴 시험 환경을 치운다. 서버를 지운 뒤 포트가 다 풀리기 전에 보안 그룹·네트워크를 지우면 409 가 날 수 있어 retry.sh 로 감싼다.
sh /root/retry.sh openstack server delete --wait ci-app
sh /root/retry.sh openstack security group delete ci-sg
sh /root/retry.sh openstack network delete ci-net
'''
# 채점용 가짜 명령: 부를 때마다 차례대로 정해 둔 결과를 내고 시각을 적는다. 오류 문장은 실제 openstack 출력 꼴이고, URL 의 ID 에 409·503 이 섞여 있다.
MSG = {
    '409': "Failed to delete security group with name or ID 'ci-sg': ConflictException: 409: Client Error for url: http://10.250.0.1:9696/v2.0/security-groups/4f2a5030-1c7e-4d2b-9a11-77e3b0c1d2e4, Security Group 4f2a5030-1c7e-4d2b-9a11-77e3b0c1d2e4 in use.",
    '503': "HttpException: 503: Server Error for url: http://10.250.0.1:9696/v2.0/networks/8d1c2e7a-0b44-4c61-a3f9-15e6d2b7c0aa, Service Unavailable",
    '403': "ForbiddenException: 403: Client Error for url: http://10.250.0.1:8774/v2.1/servers, Quota exceeded for instances: Requested 1, but already used 5 of 5 instances (request 409-503)",
    '404': "Failed to delete network with name or ID 'ci-net-409': No Network found for ci-net-409",
    '400': "BadRequestException: 400: Client Error for url: http://10.250.0.1:9696/v2.0/ports/a5034090-2b1d-4e8f-9c3a-503409c0ffee, Invalid input for operation: 503 is not a valid port.",
}


def fake(plan):
    """plan: 시도 차례별 결과('ok' 또는 상태 코드). 마지막 값이 그 뒤에도 되풀이된다."""
    cases = ''.join(f"{i + 1}) s={p};; " for i, p in enumerate(plan))  # @S@ 는 채점이 sed 로 $s 값을 넣는다
    body = ('#!/bin/sh\nn=$(($(cat D/n) + 1)); echo $n > D/n; date +%s.%N >> D/t\n'
            f'case $n in {cases}*) s={plan[-1]};; esac\n'
            'case $s in ok) echo "deleted ci-sg"; exit 0;;\n'
            + ''.join(f"{k}) echo \"{v}\" >&2;;\n" for k, v in MSG.items())
            + 'esac\nexit 1\n')
    b64 = base64.b64encode(body.encode()).decode()
    return f'd=$(mktemp -d) && echo 0 > $d/n && : > $d/t && echo {b64} | base64 -d | sed -e "s#D/#$d/#g" -e "s#@S@#${{s:-}}#g" > $d/fake && chmod +x $d/fake && '


def gaps(want):
    """시도 사이 간격이 RETRY_DELAYS 의 값과 맞는지(값 이상, 값+0.6 미만)."""
    return f'awk -v w="{want}" \'BEGIN {{ k = split(w, a, " ") }} NR > 1 {{ g = $1 - p; i = NR - 1; if (i > k || g < a[i] - 0.05 || g > a[i] + 0.6) bad = 1 }} {{ p = $1 }} END {{ exit (bad || NR != k + 1) }}\' $d/t'


DL = 'RETRY_DELAYS="0.2 0.4 0.8 1.6"'
b.nt('다시 해도 되는 실패(409·503)에만 물러서며 다시 시도하기',
     '`/root/teardown.sh` 는 CI 가 남긴 시험 환경을 치우며 명령마다 `/root/retry.sh` 로 감쌉니다. 지금 `retry.sh` 는 무엇이든 1초마다 5번 다시 하는데, '
     '쿼터 초과(403)나 이름 오타(없음)처럼 다시 해도 소용없는 실패까지 붙잡고 있어 밤 작업이 늘어지고 로그가 지저분합니다.\n\n'
     '`sh /root/retry.sh 명령 [인자...]` 가 다음처럼 동작하게 고치세요.\n\n'
     '- 명령이 성공하면 그 출력을 그대로 내고 0 으로 끝납니다.\n'
     '- 실패했고 오류가 **409(충돌)나 503(서비스 잠시 불가)** 이면 기다렸다가 다시 합니다. 기다리는 시간은 환경 변수 `RETRY_DELAYS` 의 값을 차례로 쓰고 '
     '(없으면 `1 2 4 8`), 값을 다 쓰면 마지막 시도의 종료 코드로 끝납니다. 기본값이면 모두 5번 시도합니다.\n'
     '- 그 밖의 실패(400·403·404·"No … found" 등)는 다시 하지 않고 바로 그 종료 코드로 끝납니다.\n'
     '- 오류 메시지는 표준 오류로 그대로 보여야 합니다.\n\n'
     'openstack 명령의 HTTP 오류는 `ConflictException: 409: Client Error for url: http://…/security-groups/ID, …` 처럼 `…Exception: 상태코드:` 꼴로 찍힙니다(409 는 이 서버에서 이 꼴로 확인했고, 503 도 openstacksdk 가 같은 꼴로 낸다고 보고 채점용 가짜 명령도 그렇게 만들었습니다).',
     '오류를 파일로 받아(`"$@" 2>$err`) 판정한 뒤 `cat $err >&2` 로 다시 보여 주면 됩니다. 그냥 `grep 409` 로 찾으면 URL 의 ID 나 메시지 속 숫자에 '
     '409 가 섞여 있을 때 잘못 다시 시도합니다. `for d in $RETRY_DELAYS` 로 돌면 기다림 목록이 곧 재시도 횟수가 됩니다.',
     "cat > /root/retry.sh <<'EOF'\n#!/bin/sh\n# 사용법: sh /root/retry.sh 명령 [인자...]  409·503 에만 RETRY_DELAYS(기본 1 2 4 8) 대로 기다렸다가 다시 한다\n"
     "delays=${RETRY_DELAYS:-1 2 4 8}\nerr=$(mktemp)\n"
     "for d in $delays last; do\n"
     "  \"$@\" 2>\"$err\"; rc=$?\n  cat \"$err\" >&2\n"
     "  [ $rc = 0 ] && break\n  [ \"$d\" = last ] && break\n"
     "  grep -qE 'Exception: (409|503):' \"$err\" || break\n"
     "  echo \"retry.sh: 종료 코드 $rc, ${d}초 뒤 다시 시도\" >&2\n  sleep \"$d\"\ndone\nrm -f \"$err\"\nexit $rc\nEOF\n"
     "RETRY_DELAYS='0.2 0.4' sh /root/retry.sh openstack security group delete no-such-group; echo rc=$?\n\n"
     "# 409 는 '지금은 안 된다'(쓰는 중·상태 전환 중)라 조금 뒤 될 수 있고, 503 은 서비스가 잠깐 못 받는다는 뜻이다. 403 쿼터·404 없음·400 잘못된 입력은 기다려도 같다\n"
     "# 기다림을 늘려 가며(1·2·4·8초) 다시 하면 막힌 서비스에 요청을 쏟아붓지 않는다. 판정은 숫자만이 아니라 'Exception: 409:' 꼴로 해야 ID 속 숫자에 속지 않는다",
     put('/root/retry.sh', NAIVE) + ' && ' + put('/root/teardown.sh', TEARDOWN),
     [chk('409 두 번 뒤 성공: 세 번째에 성공하고 기다림이 RETRY_DELAYS 대로다',
          fake(['409', '409', 'ok']) + f'o=$({DL} sh /root/retry.sh $d/fake 2>/dev/null) && [ "$o" = "deleted ci-sg" ] && ' + gaps('0.2 0.4') + '; rc=$?; rm -rf $d; exit $rc'),
      chk('503 은 다시 하고, 기본 기다림은 1초부터다',
          fake(['503', 'ok']) + 'o=$(env -u RETRY_DELAYS sh /root/retry.sh $d/fake 2>/dev/null) && [ "$o" = "deleted ci-sg" ] && ' + gaps('1') + '; rc=$?; rm -rf $d; exit $rc'),
      chk('403·404·400 은 다시 하지 않고 바로 실패한다(ID 속 409·503 에 속지 않는다)',
          'for s in 403 404 400; do ' + fake(['@S@']) +
          f'{{ {DL} sh /root/retry.sh $d/fake 2>$d/err; [ $? != 0 ]; }} && [ "$(cat $d/n)" = 1 ] && grep -qE "Exception|found" $d/err; rc=$?; rm -rf $d; [ $rc = 0 ] || exit 1; done'),
      chk('409 가 계속되면 5번 시도하고 실패 코드와 오류 메시지를 남긴다',
          fake(['409']) + f'{{ {DL} sh /root/retry.sh $d/fake 2>$d/err; [ $? != 0 ]; }} && grep -q "ConflictException: 409" $d/err && ' + gaps('0.2 0.4 0.8 1.6') + '; rc=$?; rm -rf $d; exit $rc')])

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    4: dict(file='/root/retry.sh', runs=["RETRY_DELAYS='0.2 0.4' sh /root/retry.sh openstack security group delete no-such-group; echo rc=$?", 'RETRY_DELAYS=\'0.2 0.4\' sh /root/retry.sh sh -c \'echo "ConflictException: 409: in use" >&2; exit 1\'; echo rc=$?'], desc=[('지금 `retry.sh` 는 무엇이든 1초마다 5번 다시 하는데', '예전 `retry.sh` 는 무엇이든 1초마다 5번 다시 해서'), ('지저분합니다.', '지저분했습니다. 그래서 새로 쓰고 있습니다.'), ('가 다음처럼 동작하게 고치세요', '가 다음처럼 동작하게 완성하세요')], code=r'''
#!/bin/sh
# 사용법: sh /root/retry.sh 명령 [인자...]  409, 503 에만 기다렸다가 다시 한다
err=$(mktemp)

#[ 기다릴 시간을 차례로 돈다: RETRY_DELAYS 의 값(없으면 1 2 4 8) 뒤에 last 를 붙인다
#> ${이름:-기본값} 은 변수가 비었을 때 기본값을 쓴다. 지금은 last 뿐이라 한 번만 해 보고 끝난다
#| for d in last; do
for d in ${RETRY_DELAYS:-1 2 4 8} last; do
#]
  # 명령을 돌리며 오류를 파일로 받고, 그대로 다시 보여 준다
  "$@" 2>"$err"
  rc=$?
  cat "$err" >&2

  # 성공했거나 마지막 시도면 끝낸다
  [ $rc = 0 ] && break
  [ "$d" = last ] && break

  #[ $err 파일에서 grep -E 로 "Exception: 상태코드:" 꼴을 찾아, 409 나 503 이 아니면 break 로 끝낸다
  #> 오류는 "ConflictException: 409: …" 꼴이다. grep -qE 'Exception: (409|503):' 가 못 찾으면 || 뒤가 돈다. 숫자만 찾으면 주소 속 409 에도 걸린다
  grep -qE 'Exception: (409|503):' "$err" || break
  #]
  echo "retry.sh: 종료 코드 $rc, ${d}초 뒤 다시 시도" >&2
  sleep "$d"
done
rm -f "$err"
exit $rc
'''),
})

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''openstack network show blue-net -c description
openstack subnet show blue-sub -c cidr -c gateway_ip -c allocation_pools -c dns_nameservers -c host_routes -c enable_dhcp
openstack router show blue-rtr -c external_gateway_info -c interfaces_info

# 위 값에서 blue 대역 10.45.90 만 10.45.91 로 바꿔 넣는다. DNS 와 경로의 목적지는 그대로 둔다
openstack network create green-net --description 'blue env 405'
openstack subnet create --network green-net --subnet-range 10.45.91.0/24 --gateway 10.45.91.254 --allocation-pool start=10.45.91.20,end=10.45.91.119 --dns-nameserver 1.1.1.1 --dns-nameserver 10.0.1.53 --host-route destination=172.24.0.0/16,gateway=10.45.91.250 --no-dhcp green-sub

openstack router create green-rtr
openstack router set --external-gateway public green-rtr
openstack router add subnet green-rtr green-sub

# 키페어는 공개 키를 파일로 내보내 새 이름으로 등록한다
openstack keypair show --public-key blue-key > /tmp/key.pub
openstack keypair create --public-key /tmp/key.pub green-key
openstack subnet show green-sub -c cidr -c gateway_ip -c allocation_pools -c host_routes

# 내보낸 JSON 은 서버가 정한 값(ID, revision_number, created_at)까지 담는다. 다시 만들 때는 사람이 정한 설정만 골라 옮긴다
# 할당 풀을 안 주면 서브넷 전체가 풀이 되고, 게이트웨이를 안 주면 .1 이 된다. 원본이 기본값이 아니면 빠뜨리기 쉽다
# 개인 키는 OpenStack 에 없다. 같은 키페어는 공개 키로만 옮길 수 있고, 개인 키는 원래 가진 사람이 그대로 쓴다''',
    2: EX + '''cat /root/ci-ro.json
mkdir -p /root/ci

# secret 만 담은 secure.yaml 을 만든다. 편집기로 네 줄을 적어도 된다
printf 'clouds:\\n  ci:\\n    auth:\\n      application_credential_secret: %s\\n' "$(jq -r .secret /root/ci-ro.json)" > /root/ci/secure.yaml
chmod 600 /root/ci/secure.yaml

# secret 을 뺀 나머지는 clouds.yaml 에 적는다
```edit /root/ci/clouds.yaml
+clouds:
+  ci:
+    auth_type: v3applicationcredential
+    auth:
+      auth_url: http://10.250.0.1:5001/v3
+      application_credential_id: 3fbf67f37dc845d3aa9cb3f761335d19
+    region_name: RegionOne
+    interface: public
+    identity_api_version: 3
```

OS_CLIENT_CONFIG_FILE=/root/ci/clouds.yaml OS_CLIENT_SECURE_FILE=/root/ci/secure.yaml OS_CLOUD=ci openstack server list

# 서버 목록이 나왔으면 넘겨받은 자격 파일을 지운다
rm -f /root/ci-ro.json

# clouds.yaml 과 secure.yaml 은 프로필 이름으로 합쳐진다. 설정은 리뷰하고 저장소에 두고, 비밀만 CI 의 비밀 저장소에서 파일로 넣어 준다
# secure.yaml 이 없으면 'Missing value application_credential_secret' 오류가 난다. 자격 파일을 넘겨받은 뒤에는 남겨 두지 않는다''',
    3: '''cat /root/add-vip.sh

# 읽을 때 revision_number 도 받아 If-Match 로 보내고, 거절되면 읽기부터 다시 한다
```edit /root/add-vip.sh
+for try in 1 2 3 4 5; do
 cur=$(curl -s -H "X-Auth-Token: $T" "$N/v2.0/ports/$P")
+rev=$(echo "$cur" | jq -r .port.revision_number)
```
```edit /root/add-vip.sh
-curl -s -o /dev/null -X PUT -H "X-Auth-Token: $T" -H "Content-Type: application/json" -d "$body" "$N/v2.0/ports/$P"
+code=$(curl -s -o /dev/null -w '%{http_code}' -X PUT -H "X-Auth-Token: $T" -H "If-Match: revision_number=$rev" -H "Content-Type: application/json" -d "$body" "$N/v2.0/ports/$P")
+[ "$code" = 200 ] && exit 0
+echo "try $try: HTTP $code"
+done
+exit 1
```

sh /root/add-vip.sh 10.40.0.10; openstack port show lb-port -c allowed_address_pairs

# 읽고-고치고-통째로 쓰는 갱신은 그사이 끼어든 변경을 지운다. 낡은 revision_number 의 PUT 은 거절되니 다시 읽어 합치면 된다(낙관적 잠금)
# openstack port set --allowed-address 도 안에서 목록을 읽어 통째로 쓰니 같은 경쟁이 생길 수 있다''',
}, no_run=[2, 3])

if __name__ == '__main__':
    preview(b)
