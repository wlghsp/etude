import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from gen_pilot_sets import *
from os_lab import ospy, PY
# 세트 1267: OpenStack 단원 40(인증과 운영) 실습 4 — 곧 만료되는 애플리케이션 자격 찾아 갈아 끼우기, unrestricted 자격이 새었을 때 그것으로 만든 자격까지 정리,
#   청구(사용량 기록)에는 있는데 지금은 없는 서버를 ID 로 찾기, 기준 시각 전에 만든 자원만 project cleanup 으로 지우기. 1087 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달). 단원 40 은 실습 31.8%.
# 비교한 세트(단원 40 전부): 361·362·387·389(퀴즈), 1062(남은 자원·Nova 쿼터·ERROR 서버), 1064(카탈로그·REST·openrc 고치기·reader 자격 만들기·유출 자격 폐기),
#   1087(401·403·409, 네트워크·플로팅 IP 쿼터, 쓰는 중인 SG·서브넷), 586·607(샘플 읽기). 다른 단원: 1256(서비스별 clouds.yaml·토큰 revoke),
#   1257(secure.yaml·If-Match), 1067·1121·1136(태그·만료 시각 태그·dry-run 정리 스크립트), 1091·1131(키페어 교체), 1066·1143(event list).
#   새 세트·마이그레이션·스냅숏에 project cleanup, os-simple-tenant-usage, usage show, --unrestricted, application_credential 의 expires_at 비교는 없다(2026-12-15 grep).
#   겹치지 않게: 1064 는 자격을 만들고(--expiration 은 값으로만 씀) 유출되면 지우는 일, 여기 1번은 만료 시각으로 골라 같은 역할로 새로 만들어 설정을 바꾸는 일,
#   2번은 unrestricted 라서 다른 자격을 만들 수 있었다는 점과 그것으로 만든 자격이 부모를 지워도 남는다는 점. 1121 의 만료 정리는 서버 태그에 적은 시각,
#   여기 4번은 자원의 created_at 과 openstack project cleanup --created-before. 1087 의 쿼터 정리는 이름을 보고 하나씩 지우는 일이다.
#   쿼터 확인·limits show·키페어 교체 아이디어는 1062·1087·1091·1131 과 겹쳐 고르지 않았다. 서버 user_id 감사는 학습자 사용자가 하나뿐이라 갈리지 않고,
#   비밀번호 바꾸기는 터미널의 clouds.yaml 을 깨뜨려 다루지 않는다.
# 2026-12-15 클라우드 제어부(os-kA, 학습자 자격)에서 확인:
#   application credential list -f json 의 키는 "ID"·"Name"·"Roles"(이름 든 사전 목록)·"Unrestricted"·"Expires At"(2026-12-15T18:37:14.000000).
#   --role member 로 만들면 Roles 에 member·reader 가 함께 나온다. 지난 시각을 --expiration 에 주면 400 "The 'expires_at' must not be before now".
#   10분 뒤 만료되는 자격으로 받은 토큰의 expires 는 자격 만료 시각과 같았다(보통 토큰은 1시간).
#   restricted 자격으로 application credential create 는 403 "Using method 'application_credential' is not allowed for managing additional application credentials",
#   --unrestricted 자격으로는 만들어지고, 부모(unrestricted) 자격을 지워도 그것으로 만든 자격은 목록에 남고 인증된다.
#   GET compute /os-simple-tenant-usage/{project}?start=…&detailed=1 의 server_usages 에 지운 서버가 state "terminated"·ended_at 과 함께 나온다. usage show 는 대수만 준다.
#   openstack 10.3.1 의 project cleanup --auth-project --created-before 가 그 시각 전에 만든 서버·유동 IP·포트·라우터(게이트웨이·인터페이스 포함)·서브넷·네트워크·SG 를
#   지우고 default SG 와 키페어는 남긴다(키페어는 사용자 것). 약 11초. 카탈로그의 placement 주소 때문에 "Failed to contact the endpoint" 경고가 두 줄 나오지만 rc 0.
#   keypair show 에 created_at 이 있다(keypair list 에는 없다). 학습자 이미지의 date 는 GNU(-d 됨), curl·jq 있음.
#   setup 은 다시 돌 수 있게 같은 이름 자격·자원을 먼저 지운다(lessons.md). 정답 사본은 /var/tmp/.lab_* (위협 모델 안).


def sdk(code):
    src = 'import openstack\nc = openstack.connect()\n' + code
    assert "'" not in src
    return f"{PY} -c '{src}'"


def ok(code):
    return sdk(code) + ' 2>/dev/null | grep -qx ok'


b = SetBuilder(1267, 'OpenStack 인증과 운영 손연습 4: 곧 만료되는 자격 갈아 끼우기, 새어 나간 unrestricted 자격의 뒷문, 청구에만 남은 서버, 기준 시각 전 자원 정리',
               '자격과 자원의 수명을 운영합니다. 만료가 다가오는 애플리케이션 자격을 같은 역할로 갈아 끼우고, 새어 나간 unrestricted 자격이 몰래 만든 자격까지 지우고, '
               '사용량 기록에는 있는데 지금은 없는 서버를 ID 로 찾고, 기준 시각 전에 만든 자원만 project cleanup 으로 지웁니다.',
               'openstack', 'OpenStack', 40, 0, '🔐',
               [{"title": "Keystone: 애플리케이션 자격 증명", "url": "https://docs.openstack.org/keystone/latest/user/application_credentials.html"},
                {"title": "openstack application credential 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/application-credentials.html"},
                {"title": "Compute API: 사용량(os-simple-tenant-usage)", "url": "https://docs.openstack.org/api-ref/compute/#usage-reports-os-simple-tenant-usage"},
                {"title": "openstack project cleanup 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/project-cleanup.html"}], 1267)
b.use_case = '만료가 다가오는 자격을 끊김 없이 바꾸고, 새어 나간 unrestricted 자격의 뒷문을 닫고, 청구와 실제 서버를 ID 로 맞춰 보고, 기준 시각 전 자원만 안전하게 정리할 수 있어요.'

# 1 곧 만료되는 자격
EXP = ('import random, datetime\n'
       'uid = c.current_user_id\n'
       'K = c.session.get_endpoint(service_type="identity", interface="public")\n'
       'POOL = ["ci-build", "ci-deploy", "mon-collector", "backup-job", "report-bot"]\n'
       'for o in list(c.identity.application_credentials(user=uid)):\n'
       '    if o.name in POOL or (o.name.endswith("-v2") and o.name[:-3] in POOL):\n'
       '        c.identity.delete_application_credential(uid, o.id)\n'
       'names = random.sample(POOL, 4)\n'
       'ns = random.choice([1, 2])\n'
       'days = [random.randint(2, 6), random.randint(8, 12)][:ns] + [random.randint(25, 60), None, random.randint(61, 200)][:4 - ns]\n'
       'random.shuffle(days)\n'
       'now = datetime.datetime.utcnow()\n'
       'y = ["clouds:"]\nrec = []\n'
       'for nm, d in zip(names, days):\n'
       '    kw = {"expires_at": (now + datetime.timedelta(days=d, hours=random.randint(0, 20))).strftime("%Y-%m-%dT%H:%M:%S")} if d else {}\n'
       '    ac = c.identity.create_application_credential(user=uid, name=nm, roles=[{"name": random.choice(["reader", "member"])}], **kw)\n'
       '    y += ["  " + nm + ":", "    auth_type: v3applicationcredential", "    auth:", "      auth_url: " + K,\n'
       '          "      application_credential_id: " + ac.id, "      application_credential_secret: " + ac.secret,\n'
       '          "    region_name: RegionOne", "    interface: public", "    identity_api_version: 3"]\n'
       '    rec.append(" ".join([nm, "soon" if d and d < 14 else "keep", ac.id, ",".join(sorted(r["name"] for r in ac.roles))]))\n'
       'import os\nos.makedirs("/root/ci", exist_ok=True)\n'
       'open("/root/ci/clouds.yaml", "w").write("\\n".join(y) + "\\n")\nos.chmod("/root/ci/clouds.yaml", 0o600)\n'
       'open("/var/tmp/.lab_exp", "w").write("\\n".join(rec) + "\\n")\n')

# 프로필마다 실제로 인증해 보고 그 자격의 ID 를 돌려준다. 실패하면 None.
EXPCHK = ('import datetime, openstack.config, openstack.connection\n'
          'cfg = openstack.config.OpenStackConfig(config_files=["/root/ci/clouds.yaml"])\n'
          'now = datetime.datetime.utcnow()\n'
          'mine = {a.id: a for a in c.identity.application_credentials(user=c.current_user_id)}\n'
          'def used(nm):\n'
          '    try:\n'
          '        cc = openstack.connection.Connection(config=cfg.get_one(cloud=nm)); cc.authorize()\n'
          '        return cc.config.auth["application_credential_id"]\n'
          '    except Exception:\n'
          '        return None\n'
          'rows = [l.split() for l in open("/var/tmp/.lab_exp").read().split("\\n") if l]\n')

b.nt('곧 만료되는 애플리케이션 자격 갈아 끼우기',
     'CI·모니터링 작업들은 `/root/ci/clouds.yaml` 의 클라우드 항목(항목 이름 = 자격 이름)으로 애플리케이션 자격을 씁니다. 예를 들어 이렇게 부릅니다.\n\n'
     '```\nOS_CLIENT_CONFIG_FILE=/root/ci/clouds.yaml openstack --os-cloud 항목이름 token issue\n```\n\n'
     '애플리케이션 자격은 만료 시각이 지나면 인증이 안 되고, 그 자격으로 받은 토큰도 자격의 만료 시각을 넘지 못합니다. 그런데 만료를 아무도 챙기지 않았습니다.\n\n'
     '- 지금부터 **14일 안에 만료되는** 자격을 모두 찾으세요.\n'
     '- 그 자격마다 새 자격을 만드세요. 이름은 `옛이름-v2`, 역할은 옛 자격과 같게, 만료는 **지금부터 90일 이상 뒤**로 둡니다(만료 없는 자격은 안 됩니다).\n'
     '- `/root/ci/clouds.yaml` 의 그 항목이 새 자격을 쓰게 바꾸고(항목 이름은 그대로), 새 자격으로 인증되는 것을 확인한 뒤 옛 자격을 지우세요.\n'
     '- 만료가 14일보다 먼 자격, 만료가 없는 자격과 그 항목은 그대로 둡니다.',
     '`openstack application credential list -c Name -c Roles -c "Expires At"` 로 만료 시각을 봅니다(UTC). '
     '14일 뒤 시각은 `date -u -d "+14 days" +%FT%T`, 90일 넘는 만료는 `--expiration "$(date -u -d "+120 days" +%FT%T)"` 처럼 줍니다. '
     '역할은 `application credential show 이름 -f json` 의 `Roles` 에서 이름을 읽어 `--role` 로 하나씩 넘깁니다. '
     'secret 은 만들 때 한 번만 보이니 `-f json` 으로 받아 두세요. clouds.yaml 은 옛 ID·secret 두 줄만 바꾸면 됩니다.',
     "openstack application credential list -c Name -c Roles -c 'Expires At'\n"
     "L=$(date -u -d '+14 days' +%FT%T); E=$(date -u -d '+120 days' +%FT%T)\n"
     "openstack application credential list -f json | jq -r --arg L \"$L\" '.[] | select(.\"Expires At\" != null and .\"Expires At\" < $L) | .Name' > /tmp/soon.txt\n"
     "cat /tmp/soon.txt\n"
     "for n in $(cat /tmp/soon.txt); do\n"
     "  old=$(openstack application credential show $n -f value -c ID)\n"
     "  r=$(openstack application credential show $n -f json | jq -r '[.Roles[].name | \"--role \" + .] | join(\" \")')\n"
     "  openstack application credential create $r --expiration \"$E\" $n-v2 -f json > /tmp/$n-v2.json\n"
     "  id=$(jq -r .ID /tmp/$n-v2.json); sec=$(jq -r .Secret /tmp/$n-v2.json)\n"
     "  osec=$(grep -A1 \"application_credential_id: $old\" /root/ci/clouds.yaml | sed -n 's/.*application_credential_secret: //p')\n"
     "  sed -i -e \"s|$old|$id|\" -e \"s|$osec|$sec|\" /root/ci/clouds.yaml\n"
     "  OS_CLIENT_CONFIG_FILE=/root/ci/clouds.yaml openstack --os-cloud $n token issue -c expires -f value && openstack application credential delete $old\n"
     "  rm -f /tmp/$n-v2.json\n"
     "done\n"
     "openstack application credential list -c Name -c 'Expires At'\n\n"
     "# 애플리케이션 자격은 secret 을 바꿀 수 없다. 새로 만들고, 설정을 옮기고, 새 것으로 인증되는 것을 본 뒤에 옛 것을 지운다(끊김 없는 교체)\n"
     "# 이 환경에서 10분 뒤 만료되는 자격으로 받은 토큰은 만료 시각이 자격 만료와 같았다. 만료가 가까운 자격은 긴 작업 도중에 끊길 수 있다\n"
     "# 만료 없는 자격은 편하지만 새어도 스스로 끝나지 않는다. 정기 점검에서 만료가 가까운 것과 만료가 없는 것을 함께 본다",
     ospy(EXP),
     [chk('14일 안에 만료되던 항목이 새 자격(옛이름-v2, 같은 역할, 90일 이상)으로 인증되고 옛 자격은 지워졌다',
          ok(EXPCHK + 'good = True\n'
             'for nm, kind, old, roles in rows:\n'
             '    if kind != "soon": continue\n'
             '    a = mine.get(used(nm))\n'
             '    e = datetime.datetime.strptime(a.expires_at[:19], "%Y-%m-%dT%H:%M:%S") if a is not None and a.expires_at else None\n'
             '    good = good and old not in mine and a is not None and a.name == nm + "-v2" and e is not None and e >= now + datetime.timedelta(days=89) '
             'and ",".join(sorted(r["name"] for r in a.roles)) == roles\n'
             'print("ok" if good else "no")\n')),
      chk('만료가 먼 자격과 만료 없는 자격, 그 항목은 그대로다',
          ok(EXPCHK + 'print("ok" if all(old in mine and used(nm) == old for nm, kind, old, roles in rows if kind == "keep") else "no")\n'))])

# 2 unrestricted 자격의 뒷문
UNR = ('import random, json, urllib.request\n'
       'uid = c.current_user_id\n'
       'K = c.session.get_endpoint(service_type="identity", interface="public").rstrip("/")\n'
       'APP = {"ci-bootstrap": "member", "ci-build": "member", "mon-reader": "reader"}\n'
       'ROGUE = ["ci-cache", "metrics-push", "build-mirror", "ops-sync"]\n'
       'for o in list(c.identity.application_credentials(user=uid)):\n'
       '    if o.name in APP or o.name in ROGUE:\n'
       '        c.identity.delete_application_credential(uid, o.id)\n'
       'bad = random.choice(sorted(APP))\n'
       'made = {nm: c.identity.create_application_credential(user=uid, name=nm, roles=[{"name": r}], unrestricted=(nm == bad)) for nm, r in APP.items()}\n'
       'def call(url, body=None, tok=None):\n'
       '    h = {"Content-Type": "application/json"}\n'
       '    if tok: h["X-Auth-Token"] = tok\n'
       '    return urllib.request.urlopen(urllib.request.Request(url, data=json.dumps(body).encode(), headers=h))\n'
       'tok = call(K + "/auth/tokens", {"auth": {"identity": {"methods": ["application_credential"], '
       '"application_credential": {"id": made[bad].id, "secret": made[bad].secret}}}}).headers["X-Subject-Token"]\n'
       'rogue = [json.load(call(K + "/users/" + uid + "/application_credentials", {"application_credential": {"name": nm}}, tok))["application_credential"]["id"]\n'
       '         for nm in random.sample(ROGUE, random.choice([1, 2]))]\n'
       'open("/root/approved.txt", "w").write("ci-bootstrap\\tCI 러너 등록\\nci-build\\t이미지 빌드와 배포\\nmon-reader\\t모니터링 수집(읽기 전용)\\n")\n'
       'open("/var/tmp/.lab_unr", "w").write(bad + " " + made[bad].id + " " + ",".join(sorted(r["name"] for r in made[bad].roles)) + "\\n"\n'
       '    + " ".join(made[nm].id for nm in sorted(APP) if nm != bad) + "\\n" + " ".join(rogue) + "\\n")\n')

b.nt('새어 나간 unrestricted 자격과 그것으로 만든 자격 정리하기',
     '보안 점검에서 이 계정의 애플리케이션 자격 하나가 **unrestricted** 로 만들어져 있고, 그 secret 이 공유 문서에 붙어 있던 것이 드러났습니다. '
     'unrestricted 자격은 그 자격만으로 **새 애플리케이션 자격을 만들 수 있습니다**. 누군가 그 사이에 자격을 더 만들어 두었을 수 있습니다. '
     '써도 되는 자격은 `/root/approved.txt` 의 첫 칸에 적힌 것뿐입니다.\n\n'
     '- unrestricted 인 자격을 지우고, **같은 이름·같은 역할**의 보통(restricted) 자격으로 새로 만드세요. 만들 때의 `-f json` 출력을 `/root/rotated.json` 에 저장합니다(담당자에게 넘길 ID·secret).\n'
     '- 이 계정의 자격 가운데 `/root/approved.txt` 에 없는 것은 모두 지우세요.\n'
     '- 승인 목록의 나머지 자격은 그대로 둡니다.',
     '`openstack application credential list -c ID -c Name -c Unrestricted -c Roles` 로 봅니다. 승인 목록과 이름을 비교하세요. '
     'unrestricted 인 자격을 먼저 지워도 그것으로 만든 자격은 사라지지 않습니다(따로 지워야 합니다). '
     '새 자격은 `openstack application credential create --role 역할 이름 -f json > /root/rotated.json` 입니다. `--unrestricted` 를 붙이지 않으면 restricted 입니다.',
     "openstack application credential list -c ID -c Name -c Unrestricted -c Roles\n"
     "cut -f1 /root/approved.txt > /tmp/ok.txt\n"
     "openstack application credential list -f value -c ID -c Name | while read id n; do\n"
     "  grep -qx \"$n\" /tmp/ok.txt || { echo \"승인 안 된 자격 지움: $n\"; openstack application credential delete $id; }\n"
     "done\n"
     "bad=$(openstack application credential list -f json | jq -r '.[] | select(.Unrestricted) | .Name')\n"
     "r=$(openstack application credential show $bad -f json | jq -r '[.Roles[].name | \"--role \" + .] | join(\" \")')\n"
     "openstack application credential delete $bad\n"
     "openstack application credential create $r $bad -f json > /root/rotated.json\n"
     "chmod 600 /root/rotated.json\n"
     "openstack application credential list -c Name -c Unrestricted -c Roles\n\n"
     "# 보통(restricted) 자격으로 자격을 더 만들려 하면 403 'not allowed for managing additional application credentials' 로 막힌다\n"
     "# unrestricted 자격은 그 제한이 없어서, 새면 공격자가 자기 자격을 만들어 둘 수 있다. 이 환경에서는 부모를 지워도 그 자격이 남아 인증되었다\n"
     "# 그래서 유출 대응은 '그 자격 지우기' 로 끝내지 않고, 승인 목록과 맞춰 모르는 자격을 모두 지운다. unrestricted 는 꼭 필요할 때만 쓴다",
     ospy(UNR),
     [chk('unrestricted 자격이 없고, 유출된 자격과 그것으로 만든 자격이 모두 지워졌다',
          ok('l = open("/var/tmp/.lab_unr").read().split("\\n")\n'
             'mine = {a.id: a for a in c.identity.application_credentials(user=c.current_user_id)}\n'
             'gone = [l[0].split()[1]] + l[2].split()\n'
             'print("ok" if not any(a.unrestricted for a in mine.values()) and not any(g in mine for g in gone) else "no")\n')),
      chk('rotated.json 의 새 자격이 같은 이름·같은 역할의 restricted 자격이고 인증된다',
          ok('import json, openstack.connection\n'
             'nm, old, roles = open("/var/tmp/.lab_unr").read().split("\\n")[0].split()\n'
             'j = json.load(open("/root/rotated.json"))\n'
             'cc = openstack.connection.Connection(auth_type="v3applicationcredential", auth={"auth_url": c.session.get_endpoint(service_type="identity", interface="public"), '
             '"application_credential_id": j["ID"], "application_credential_secret": j["Secret"]})\n'
             'cc.authorize()\n'
             'a = c.identity.get_application_credential(c.current_user_id, j["ID"])\n'
             'print("ok" if a.name == nm and a.id != old and not a.unrestricted and ",".join(sorted(r["name"] for r in a.roles)) == roles else "no")\n')),
      chk('승인 목록의 나머지 자격은 그대로다',
          ok('ids = open("/var/tmp/.lab_unr").read().split("\\n")[1].split()\n'
             'mine = {a.id for a in c.identity.application_credentials(user=c.current_user_id)}\n'
             'print("ok" if ids and all(i in mine for i in ids) else "no")\n'))])

# 3 청구에만 남은 서버
BILL = ('import random\n'
        'P = ["web", "api", "batch", "cache", "etl", "report"]\n'
        'for s in list(c.compute.servers()):\n'
        '    if s.name.split("-")[0] in P: c.compute.delete_server(s); c.compute.wait_for_delete(s, interval=1)\n'
        'for x in list(c.network.networks(name="bill-net")): c.network.delete_network(x)\n'
        'n = net("bill-net", "10.41.0.0/24")\n'
        'twin, gone, keep = [p + "-" + str(random.randint(10, 99)) for p in random.sample(P, 3)]\n'
        'ss = [srv(x, n) for x in (twin, gone, keep)]\n'
        'ss = [c.compute.wait_for_server(s, interval=0.5) for s in ss]\n'
        'for s in ss[:2]: c.compute.delete_server(s)\n'
        'for s in ss[:2]: c.compute.wait_for_delete(s, interval=1)\n'
        'nw = srv(twin, n)\n'
        'open("/var/tmp/.lab_bill", "w").write(ss[0].id + " " + ss[1].id + "\\n" + ss[2].id + " " + nw.id + "\\n")\n')

USAGE = ("T=$(openstack token issue -f value -c id) && P=$(openstack token issue -f value -c project_id) && "
         "N=$(openstack catalog show compute -f json | jq -r '.endpoints[] | select(.interface == \"public\") | .url') && "
         "curl -sf -H \"X-Auth-Token: $T\" \"$N/os-simple-tenant-usage/$P?start=$(date -u -d '-7 days' +%FT%T)&detailed=1\"")

b.nt('사용량 기록에는 있는데 지금은 없는 서버 찾기',
     '이 프로젝트의 최근 7일 사용량 보고서(Nova 사용량 기록)에 잡힌 서버 수가 `openstack server list` 에 보이는 서버 수보다 많습니다. '
     '청구를 맞춰 보려면 기록에만 있는 서버가 무엇인지 알아야 합니다.\n\n'
     '- 최근 7일 사용량 기록에는 있지만 **지금은 지워지고 없는** 서버의 **ID** 를 `/tmp/gone.txt` 에 한 줄에 하나씩 적으세요.\n'
     '- 지금 있는 서버는 그대로 둡니다.',
     '`openstack usage show` 는 대수와 합계만 보여 줍니다. 서버별 기록은 Compute API 에 직접 묻습니다: '
     '`curl -s -H "X-Auth-Token: 토큰" "컴퓨트주소/os-simple-tenant-usage/프로젝트ID?start=$(date -u -d "-7 days" +%FT%T)&detailed=1"` 의 '
     '`tenant_usage.server_usages[]` 에 `instance_id`·`name`·`state`·`ended_at` 이 있습니다(토큰·프로젝트 ID 는 `openstack token issue`, 주소는 `openstack catalog show compute`). '
     '이름이 같은 서버가 있을 수 있으니 이름 말고 ID 로 비교하세요.',
     "openstack usage show\nopenstack server list -c ID -c Name\n"
     "T=$(openstack token issue -f value -c id); P=$(openstack token issue -f value -c project_id)\n"
     "N=$(openstack catalog show compute -f json | jq -r '.endpoints[] | select(.interface == \"public\") | .url')\n"
     "curl -s -H \"X-Auth-Token: $T\" \"$N/os-simple-tenant-usage/$P?start=$(date -u -d '-7 days' +%FT%T)&detailed=1\" > /tmp/usage.json\n"
     "jq -r '.tenant_usage.server_usages[] | \"\\(.instance_id) \\(.name) \\(.state) \\(.ended_at)\"' /tmp/usage.json\n"
     "jq -r '.tenant_usage.server_usages[] | select(.state == \"terminated\") | .instance_id' /tmp/usage.json > /tmp/gone.txt\n"
     "cat /tmp/gone.txt\n"
     "# 지금 목록과 대조해 보기: 기록에 있는 ID 중 server list 에 없는 것\n"
     "openstack server list -f value -c ID | sort > /tmp/now.txt\n"
     "jq -r '.tenant_usage.server_usages[].instance_id' /tmp/usage.json | sort -u | comm -23 - /tmp/now.txt\n\n"
     "# Nova 사용량 기록은 기간 안에 살아 있던 서버를 지워진 것까지 셈한다(state terminated, ended_at 에 지운 시각). server list 는 지금 있는 것만 보여 준다\n"
     "# 지우고 같은 이름으로 다시 만든 서버는 이름으로 비교하면 놓친다. 청구·감사는 항상 ID 로 맞춘다",
     ospy(BILL),
     [chk('gone.txt 가 사용량 기록의 지워진 서버 ID 와 같다',
          'e=$(' + USAGE + " | jq -r '.tenant_usage.server_usages[] | select(.state == \"terminated\") | .instance_id' | sort -u) && [ -n \"$e\" ] && "
          '[ "$(tr -d "\\r " < /tmp/gone.txt 2>/dev/null | grep . | sort -u)" = "$e" ]'),
      chk('지금 있는 서버는 그대로다',
          'l=$(openstack server list -f value -c ID) && for i in $(sed -n 2p /var/tmp/.lab_bill); do echo "$l" | grep -qx "$i" || exit 1; done')])

# 4 기준 시각 전 자원 정리
CLEAN = ('import random, time, datetime\n'
         'P = ["alpha", "bravo", "delta", "echo", "kilo", "lima", "oscar", "tango"]\n'
         'for s in list(c.compute.servers()):\n'
         '    if s.name in P: c.compute.delete_server(s); c.compute.wait_for_delete(s, interval=1)\n'
         'for ip in list(c.network.ips()):\n'
         '    if ip.description == "lab1267": c.network.delete_ip(ip)\n'
         'for r in list(c.network.routers()):\n'
         '    if r.name in P:\n'
         '        for p in c.network.ports(device_id=r.id, device_owner="network:router_interface"): c.network.remove_interface_from_router(r, port_id=p.id)\n'
         '        c.network.delete_router(r)\n'
         'for x in list(c.network.networks()):\n'
         '    if x.name in P: c.network.delete_network(x)\n'
         'for g in list(c.network.security_groups()):\n'
         '    if g.name in P: c.network.delete_security_group(g)\n'
         'for k in list(c.compute.keypairs()):\n'
         '    if k.name in P: c.compute.delete_keypair(k)\n'
         'o = random.sample(P, 5); w = [x for x in P if x not in o]\n'
         'pub = c.network.find_network("public").id\n'
         'n1 = c.network.create_network(name=o[0]); s1 = c.network.create_subnet(network_id=n1.id, ip_version=4, cidr="10.51.0.0/24", name=o[0])\n'
         'r = c.network.create_router(name=o[1], external_gateway_info={"network_id": pub}); c.network.add_interface_to_router(r, subnet_id=s1.id)\n'
         'g1 = c.network.create_security_group(name=o[2]); k1 = c.compute.create_keypair(name=o[3])\n'
         'v1 = c.compute.wait_for_server(c.compute.create_server(name=o[4], flavor_id="m1.tiny", image_id=img, networks=[{"uuid": n1.id}]), interval=0.5)\n'
         'f = c.network.create_ip(floating_network_id=pub, port_id=list(c.network.ports(device_id=v1.id))[0].id, description="lab1267")\n'
         'time.sleep(2)\nT = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S")\ntime.sleep(2)\n'
         'n2 = c.network.create_network(name=w[0]); c.network.create_subnet(network_id=n2.id, ip_version=4, cidr="10.52.0.0/24", name=w[0])\n'
         'g2 = c.network.create_security_group(name=w[1]); k2 = c.compute.create_keypair(name=w[2])\n'
         'v2 = c.compute.create_server(name=w[0], flavor_id="m1.tiny", image_id=img, networks=[{"uuid": n2.id}])\n'
         'open("/root/ticket.txt", "w").write("시험 프로젝트 정리 요청\\n기준 시각(UTC): " + T + "\\n"\n'
         '    "- 기준 시각 전에 만든 자원(서버, 유동 IP, 라우터, 네트워크, 서브넷, 보안 그룹, 키페어)은 모두 지운다.\\n"\n'
         '    "- 기준 시각 뒤에 만든 자원은 다른 팀이 쓰기 시작했으니 남긴다.\\n")\n'
         'open("/var/tmp/.lab_clean", "w").write(" ".join([v1.id, f.id, r.id, n1.id, s1.id, g1.id, k1.name]) + "\\n" + " ".join([v2.id, n2.id, g2.id, k2.name]) + "\\n")\n')

CLEANCHK = ('l = open("/var/tmp/.lab_clean").read().split("\\n")\n'
            'have = {s.id for s in c.compute.servers()} | {x.id for x in c.network.ips()} | {x.id for x in c.network.routers()} | {x.id for x in c.network.networks()}'
            ' | {x.id for x in c.network.subnets()} | {x.id for x in c.network.security_groups()} | {k.name for k in c.compute.keypairs()}\n')

b.nt('기준 시각 전에 만든 자원만 정리하기',
     '`/root/ticket.txt` 의 정리 요청을 처리하세요. 기준 시각 **전에** 만든 이 프로젝트의 자원은 모두 지우고, 기준 시각 **뒤에** 만든 자원은 남겨야 합니다. '
     '자원 이름으로는 언제 만들었는지 알 수 없습니다.\n\n'
     '- 기준 시각 전에 만든 서버·유동 IP·라우터·네트워크·서브넷·보안 그룹·키페어를 모두 지우세요(`default` 보안 그룹은 지울 수 없으니 남습니다).\n'
     '- 기준 시각 뒤에 만든 자원은 그대로 둡니다.',
     '`openstack project cleanup --auth-project --created-before 시각 --dry-run` 은 그 시각 전에 만든 자원 목록을 보여 주기만 하고, `--dry-run` 대신 `--auto-approve` 를 주면 지웁니다. '
     '먼저 `--dry-run` 결과를 꼭 보세요. 이 명령이 다루지 않는 자원이 있는지도 목록과 요청서를 비교해 확인하세요. '
     '키페어는 프로젝트가 아니라 사용자에 속하고, 만든 시각은 `openstack keypair show 이름 -f value -c created_at` 으로 봅니다.',
     "cat /root/ticket.txt\n"
     "T=$(sed -n 's/^기준 시각(UTC): //p' /root/ticket.txt); echo $T\n"
     "openstack project cleanup --auth-project --created-before $T --dry-run\n"
     "openstack project cleanup --auth-project --created-before $T --auto-approve\n"
     "# 키페어는 project cleanup 목록에 없다. 만든 시각을 하나씩 보고 지운다\n"
     "for k in $(openstack keypair list -f value -c Name); do\n"
     "  t=$(openstack keypair show $k -f value -c created_at | cut -c1-19)\n"
     "  if awk -v a=\"$t\" -v b=\"$T\" 'BEGIN { exit !(a < b) }'; then echo \"키페어 지움: $k $t\"; openstack keypair delete $k; fi\n"
     "done\n"
     "openstack server list; openstack network list; openstack router list; openstack security group list -c Name; openstack keypair list\n\n"
     "# project cleanup 은 서로 얽힌 자원(서버에 붙은 유동 IP, 게이트웨이·인터페이스가 걸린 라우터, 그 서브넷)도 명령 하나로 지웠다\n"
     "# --created-before·--updated-before 로 시각을 거르고, --skip-resource 로 종류를 뺄 수 있다. 지우기 전에 늘 --dry-run 으로 목록부터 본다\n"
     "# 키페어처럼 사용자에 속한 것은 프로젝트 정리에 들어가지 않으니 따로 챙긴다(이 환경의 openstack 10.3.1 에서 확인)",
     ospy(CLEAN),
     [chk('기준 시각 전에 만든 자원이 모두 지워졌다', ok(CLEANCHK + 'print("ok" if not any(x in have for x in l[0].split()) else "no")\n')),
      chk('기준 시각 뒤에 만든 자원은 그대로다', ok(CLEANCHK + 'print("ok" if l[1].split() and all(x in have for x in l[1].split()) else "no")\n'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''date -u
openstack application credential list
cat /root/ci/clouds.yaml

# Expires At 이 14일 안인 자격은 report-bot 이다. 둘이면 아래를 자격마다 한 번씩 한다
# 새 자격은 역할을 옛것과 같게, 만료는 120일 뒤로 준다. list 의 Roles 가 reader 하나면 --role reader 만 쓴다
# 이때 나오는 Secret 은 다시 볼 수 없으니 화면에 둔 채로 이어서 한다
openstack application credential create --role reader --role member --expiration "$(date -u -d '+120 days' +%FT%T)" report-bot-v2

# clouds.yaml 의 report-bot 항목에서 두 줄을 새 ID 와 Secret 으로 바꾼다
```edit /root/ci/clouds.yaml
   report-bot:
     auth_type: v3applicationcredential
     auth:
       auth_url: http://10.250.0.1:5001/v3
-      application_credential_id: c3e05f78cb414753a6875b424d2f896f
-      application_credential_secret: 옛_secret
+      application_credential_id: 7d1f0a93b2c84e56a1d0c7e94b3f6a25
+      application_credential_secret: 새_secret
```

# 새 자격으로 인증되는 것을 본 뒤에 옛 자격을 지운다
OS_CLIENT_CONFIG_FILE=/root/ci/clouds.yaml openstack --os-cloud report-bot token issue -c expires
openstack application credential delete c3e05f78cb414753a6875b424d2f896f
openstack application credential list

# 애플리케이션 자격은 secret 을 바꿀 수 없다. 새로 만들고, 설정을 옮기고, 새 것으로 인증되는 것을 본 뒤에 옛 것을 지운다(끊김 없는 교체)
# 이 환경에서 10분 뒤 만료되는 자격으로 받은 토큰은 만료 시각이 자격 만료와 같았다. 만료가 가까운 자격은 긴 작업 도중에 끊길 수 있다
# 만료 없는 자격은 편하지만 새어도 스스로 끝나지 않는다. 정기 점검에서 만료가 가까운 것과 만료가 없는 것을 함께 본다''',
    2: EX + '''cat /root/approved.txt
openstack application credential list

# Unrestricted 가 True 인 자격과 승인 목록에 없는 자격을 지운다
openstack application credential delete mon-reader
openstack application credential delete ci-cache

# 지운 것 가운데 승인된 자격은 같은 이름과 역할로 다시 만든다. --unrestricted 를 붙이지 않는다
openstack application credential create --role reader mon-reader -f json > /root/rotated.json
chmod 600 /root/rotated.json
openstack application credential list

# 보통(restricted) 자격으로 자격을 더 만들려 하면 403 'not allowed for managing additional application credentials' 로 막힌다
# unrestricted 자격은 그 제한이 없어서, 새면 공격자가 자기 자격을 만들어 둘 수 있다. 이 환경에서는 부모를 지워도 그 자격이 남아 인증되었다
# 그래서 유출 대응은 '그 자격 지우기' 로 끝내지 않고, 승인 목록과 맞춰 모르는 자격을 모두 지운다. unrestricted 는 꼭 필요할 때만 쓴다''',
    3: EX + '''openstack usage show
openstack server list
openstack token issue -c project_id
openstack catalog show compute

# 서버별 기록은 Compute API 에 직접 묻는다. 주소와 프로젝트 ID 는 위에서 옮기고, start 에는 오늘에서 7일 전 날짜를 적는다
T=$(openstack token issue -f value -c id)
curl -s -H "X-Auth-Token: $T" "http://10.250.0.1:8774/v2.1/os-simple-tenant-usage/bc6de727600645e78c34feb3f2a2339f?start=2026-12-16T00:00:00&detailed=1" | jq '.tenant_usage.server_usages[] | {instance_id, name, state, ended_at}'

# state 가 terminated 이고 서버 목록에 없는 ID 를 적는다
```edit /tmp/gone.txt
+8b465cf3-6376-4312-ac1f-bd0c10760878
+cd829b01-26a7-4aeb-8376-1fad85a2f7d7
```

# Nova 사용량 기록은 기간 안에 살아 있던 서버를 지워진 것까지 셈한다(state terminated, ended_at 에 지운 시각). server list 는 지금 있는 것만 보여 준다
# 지우고 같은 이름으로 다시 만든 서버는 이름으로 비교하면 놓친다. 청구·감사는 항상 ID 로 맞춘다''',
    4: EX + '''cat /root/ticket.txt

# 먼저 지울 목록만 보고, 맞으면 지운다
openstack project cleanup --auth-project --created-before 2026-12-23T14:37:52 --dry-run
openstack project cleanup --auth-project --created-before 2026-12-23T14:37:52 --auto-approve

# 키페어는 목록에 없으니 만든 시각을 직접 보고 기준 시각보다 앞선 것을 지운다
openstack keypair list
for k in bravo tango; do openstack keypair show $k -c name -c created_at; done
openstack keypair delete bravo

# project cleanup 은 서로 얽힌 자원(서버에 붙은 유동 IP, 게이트웨이·인터페이스가 걸린 라우터, 그 서브넷)도 명령 하나로 지웠다
# --created-before·--updated-before 로 시각을 거르고, --skip-resource 로 종류를 뺄 수 있다. 지우기 전에 늘 --dry-run 으로 목록부터 본다
# 키페어처럼 사용자에 속한 것은 프로젝트 정리에 들어가지 않으니 따로 챙긴다(이 환경의 openstack 10.3.1 에서 확인)''',
}, no_run=[1])

if __name__ == '__main__':
    preview(b)
