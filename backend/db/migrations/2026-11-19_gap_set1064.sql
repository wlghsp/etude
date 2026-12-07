-- 세트 1064. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1064.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1064, 'OpenStack 인증 손연습: 카탈로그에서 주소 찾기, 토큰으로 REST 부르기, 고장 난 openrc 고치기, CI 용 읽기 전용 자격, 유출된 자격 폐기', 'Keystone 이 하는 일, 곧 토큰을 주고 서비스 주소(카탈로그)를 알려 주는 일을 진짜 명령으로 다룹니다. 토큰으로 API 를 직접 부르고, 인증이 안 되는 openrc 를 고치고, 비밀번호 대신 CI 에 줄 읽기 전용 애플리케이션 자격 증명을 만들고, 유출된 자격을 찾아 폐기합니다.', 'openstack', 'OpenStack'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1064);
UPDATE quest_set SET display_order = 0, unit_id = (SELECT id FROM unit WHERE id = 40), icon = '🔑' WHERE id = 1064;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '인증 오류를 openrc 에서 바로 고치고, 비밀번호 대신 권한을 줄인 애플리케이션 자격을 CI 에 주고, 유출된 자격을 폐기할 수 있어요.' WHERE id = 1064;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1064, 1, '카탈로그에서 서비스 주소 찾기', '스크립트에서 Nova(compute) API 를 직접 부르려고 합니다. 이 클라우드의 카탈로그에서 **compute 서비스의 public 주소**를 찾아 `/tmp/compute_url.txt` 에 주소만 한 줄로 적으세요(예: `http://…:8774/v2.1`).', '`openstack catalog list` 는 서비스마다 public·internal·admin 주소를 보여 줍니다. `openstack catalog show compute -f json` 의 `endpoints` 에서 `interface` 가 `public` 인 것의 `url` 을 고릅니다.', 'openstack catalog list
openstack catalog show compute -f json | jq -r ''.endpoints[] | select(.interface == "public") | .url'' > /tmp/compute_url.txt
cat /tmp/compute_url.txt

# 카탈로그는 토큰을 받을 때 함께 온다. internal·admin 주소는 클라우드 안쪽용이라 바깥에서는 닿지 않는 경우가 많다
# openstack 명령도 같은 카탈로그에서 주소를 찾아 부른다(--debug 로 실제 URL 을 볼 수 있다)', '["sh", "-c", "true"]', '["sh", "-c", "( [ \\"$(tr -d \\" \\\\n\\" < /tmp/compute_url.txt)\\" = \\"$(openstack catalog show compute -f json | jq -r ''.endpoints[] | select(.interface == \\"public\\") | .url'')\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "적은 주소가 compute 의 public 주소다", "cmd": ["sh", "-c", "[ \\"$(tr -d \\" \\\\n\\" < /tmp/compute_url.txt)\\" = \\"$(openstack catalog show compute -f json | jq -r ''.endpoints[] | select(.interface == \\"public\\") | .url'')\\" ]"]}]', '[{"title": "openstack catalog·token 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/catalog.html"}, {"title": "애플리케이션 자격 증명", "url": "https://docs.openstack.org/keystone/latest/user/application_credentials.html"}, {"title": "Neutron 네트워크 API", "url": "https://docs.openstack.org/api-ref/network/v2/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1064 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1064, 2, '토큰으로 네트워크 API 직접 부르기', 'openstack 명령이 없는 서버에서 curl 로 API 를 부르는 연습입니다. `openstack` 명령은 토큰을 받고 주소를 찾는 데만 쓰고, 나머지는 `curl` 로 하세요.

1. Neutron(network) API 에 `POST` 로 네트워크 `rest-net` 을 만드세요.
2. 이어서 `GET` 으로 네트워크 목록을 받아 응답 JSON 을 그대로 `/tmp/networks.json` 에 저장하세요.', '`openstack token issue -f value -c id` 가 토큰입니다. 요청 머리글 `X-Auth-Token: 토큰` 을 붙이고, 주소는 `openstack catalog show network` 의 public url 뒤에 `/v2.0/networks` 를 붙입니다. 만들 때 본문은 `{"network": {"name": "rest-net"}}`, 머리글 `Content-Type: application/json` 입니다.', 'T=$(openstack token issue -f value -c id)
N=$(openstack catalog show network -f json | jq -r ''.endpoints[] | select(.interface == "public") | .url'')
curl -s -X POST -H "X-Auth-Token: $T" -H ''Content-Type: application/json'' -d ''{"network": {"name": "rest-net"}}'' $N/v2.0/networks | jq .network.status
curl -s -H "X-Auth-Token: $T" $N/v2.0/networks > /tmp/networks.json
jq -r ''.networks[].name'' /tmp/networks.json

# 토큰은 기본 1시간쯤 유효하다. 토큰이 만료되거나 틀리면 401 이 오고, 토큰은 맞지만 권한이 없으면 403 이 온다
# 목록에는 내 네트워크와 함께 공유된 외부 네트워크(public)도 보인다', '["sh", "-c", "true"]', '["sh", "-c", "( ids=$(openstack network list --name rest-net -f value -c ID) && [ -n \\"$ids\\" ] && f=$(jq -r ''.networks[] | select(.name == \\"rest-net\\") | .id'' /tmp/networks.json) && [ -n \\"$f\\" ] && for i in $f; do echo \\"$ids\\" | grep -qx \\"$i\\" || exit 1; done )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "rest-net 이 만들어졌고 /tmp/networks.json 이 그 네트워크를 담은 API 응답이다", "cmd": ["sh", "-c", "ids=$(openstack network list --name rest-net -f value -c ID) && [ -n \\"$ids\\" ] && f=$(jq -r ''.networks[] | select(.name == \\"rest-net\\") | .id'' /tmp/networks.json) && [ -n \\"$f\\" ] && for i in $f; do echo \\"$ids\\" | grep -qx \\"$i\\" || exit 1; done"]}]', '[{"title": "openstack catalog·token 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/catalog.html"}, {"title": "애플리케이션 자격 증명", "url": "https://docs.openstack.org/keystone/latest/user/application_credentials.html"}, {"title": "Neutron 네트워크 API", "url": "https://docs.openstack.org/api-ref/network/v2/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1064 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1064, 3, '인증이 안 되는 openrc 고치기', '동료가 쓰던 `/root/app-openrc.sh` 를 받았는데 불러온 뒤 명령을 치면 인증 오류가 납니다. 비밀번호는 맞습니다.

`/root/app-openrc.sh` 를 고쳐서, `OS_CLOUD` 없이 이 파일만 불러와도(`. /root/app-openrc.sh`) **이 터미널의 프로젝트**로 인증되게 하세요. 비밀번호 방식은 그대로 둡니다.', '`env -u OS_CLOUD sh -c ''. /root/app-openrc.sh; openstack token issue''` 로 시험합니다. 오류를 하나씩 읽으세요. "Cannot use v2 authentication" 은 인증 주소(`OS_AUTH_URL`)의 API 버전 문제이고, 401 은 사용자·비밀번호·프로젝트 중 하나가 틀렸다는 뜻입니다. 맞는 값은 `/root/openrc` 와 비교해 보세요.', 'env -u OS_CLOUD sh -c ''. /root/app-openrc.sh; openstack token issue''   # Cannot use v2 authentication with domain scope
diff /root/openrc /root/app-openrc.sh
sed -i ''s#/v2.0''"''"''$#/v3''"''"''#'' /root/app-openrc.sh
env -u OS_CLOUD sh -c ''. /root/app-openrc.sh; openstack token issue''   # 401: 프로젝트 이름이 틀림
sed -i "s/^export OS_PROJECT_NAME=.*/$(grep ''^export OS_PROJECT_NAME='' /root/openrc)/" /root/app-openrc.sh
env -u OS_CLOUD sh -c ''. /root/app-openrc.sh; openstack token issue -c project_id''

# Keystone v3 는 주소가 .../v3 로 끝난다. 401 은 어느 값이 틀렸는지 알려 주지 않는다(공격자에게 힌트를 주지 않으려고). 값 하나씩 확인한다
# OS_CLOUD 가 있으면 clouds.yaml 이 함께 쓰이니, openrc 를 시험할 때는 env -u OS_CLOUD 로 뺀다', '["sh", "-c", "sed -e \\"s#/v3''\\\\$#/v2.0''#\\" -e \\"s/^export OS_PROJECT_NAME=.*/export OS_PROJECT_NAME=''etude-app-old''/\\" /root/openrc > /root/app-openrc.sh && chmod 600 /root/app-openrc.sh"]', '["sh", "-c", "( grep -q \\"^export OS_PASSWORD=\\" /root/app-openrc.sh && ! grep -q \\"APPLICATION_CREDENTIAL\\\\|OS_CLOUD\\\\|OS_TOKEN\\" /root/app-openrc.sh && [ \\"$(env -i PATH=\\"$PATH\\" HOME=/nonexistent sh -c ''. /root/app-openrc.sh && openstack token issue -f value -c project_id'' 2>/dev/null)\\" = \\"$(openstack token issue -f value -c project_id)\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "파일만으로 이 프로젝트에 인증된다(비밀번호 방식)", "cmd": ["sh", "-c", "grep -q \\"^export OS_PASSWORD=\\" /root/app-openrc.sh && ! grep -q \\"APPLICATION_CREDENTIAL\\\\|OS_CLOUD\\\\|OS_TOKEN\\" /root/app-openrc.sh && [ \\"$(env -i PATH=\\"$PATH\\" HOME=/nonexistent sh -c ''. /root/app-openrc.sh && openstack token issue -f value -c project_id'' 2>/dev/null)\\" = \\"$(openstack token issue -f value -c project_id)\\" ]"]}]', '[{"title": "openstack catalog·token 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/catalog.html"}, {"title": "애플리케이션 자격 증명", "url": "https://docs.openstack.org/keystone/latest/user/application_credentials.html"}, {"title": "Neutron 네트워크 API", "url": "https://docs.openstack.org/api-ref/network/v2/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1064 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1064, 4, 'CI 에 줄 읽기 전용 애플리케이션 자격 증명 만들기', 'CI 가 서버 목록만 읽으면 되는데, 지금은 사람 계정 비밀번호를 쓰고 있습니다. 비밀번호 대신 쓸 **애플리케이션 자격 증명** `ci-ro` 를 만드세요. 조건은 다음과 같습니다.

- 역할은 `reader` 하나만(읽기만 가능)
- `2027-01-01T00:00:00` 에 만료

그리고 CI 가 불러올 `/root/ci.env` 를 만드세요. `OS_CLOUD` 없이 이 파일만 불러오면 `ci-ro` 로 인증되어야 하고, 비밀이 들어 있으니 권한은 `600` 입니다.', '`openstack application credential create --role reader --expiration 2027-01-01T00:00:00 ci-ro -f json` 이 ID 와 secret 을 한 번만 보여 줍니다. 환경 변수는 `OS_AUTH_TYPE=v3applicationcredential`, `OS_AUTH_URL`, `OS_APPLICATION_CREDENTIAL_ID`, `OS_APPLICATION_CREDENTIAL_SECRET` 입니다.', 'openstack application credential create --role reader --expiration 2027-01-01T00:00:00 ci-ro -f json > /tmp/ci-ro.json
cat > /root/ci.env <<EOF
export OS_AUTH_TYPE=v3applicationcredential
export OS_AUTH_URL=$(. /root/openrc; echo $OS_AUTH_URL)
export OS_APPLICATION_CREDENTIAL_ID=$(jq -r .ID /tmp/ci-ro.json)
export OS_APPLICATION_CREDENTIAL_SECRET=$(jq -r .Secret /tmp/ci-ro.json)
EOF
chmod 600 /root/ci.env; rm /tmp/ci-ro.json
env -u OS_CLOUD sh -c ''. /root/ci.env; openstack server list; openstack network create x 2>&1 | tail -1''   # 목록은 되고 만들기는 403

# 애플리케이션 자격은 프로젝트 하나에 묶이고, 역할을 줄일 수 있고, 만료가 있고, 사람 비밀번호가 바뀌어도 그대로 동작한다
# secret 은 만들 때만 보이니 바로 비밀 저장소에 옮긴다. 잃어버리면 지우고 새로 만든다', '["sh", "-c", "true"]', '["sh", "-c", "( [ \\"$(openstack application credential show ci-ro -f json | jq -r ''\\"\\\\([.Roles[].name] | sort | join(\\",\\")) \\\\(.\\"Expires At\\")\\"'')\\" = \\"reader 2027-01-01T00:00:00.000000\\" ] ) && ( [ \\"$(stat -c %a /root/ci.env)\\" = 600 ] && ! grep -q \\"OS_PASSWORD\\\\|OS_CLOUD\\" /root/ci.env && [ -n \\"$(env -i PATH=\\"$PATH\\" HOME=/nonexistent sh -c ''. /root/ci.env && openstack token issue -f value -c project_id'' 2>/dev/null)\\" ] && [ \\"$(env -i sh -c ''. /root/ci.env; echo \\"$OS_AUTH_TYPE $OS_APPLICATION_CREDENTIAL_ID\\"'')\\" = \\"v3applicationcredential $(openstack application credential show ci-ro -f value -c ID)\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "ci-ro 가 reader 하나만 갖고 2027-01-01 에 만료된다", "cmd": ["sh", "-c", "[ \\"$(openstack application credential show ci-ro -f json | jq -r ''\\"\\\\([.Roles[].name] | sort | join(\\",\\")) \\\\(.\\"Expires At\\")\\"'')\\" = \\"reader 2027-01-01T00:00:00.000000\\" ]"]}, {"label": "/root/ci.env 가 600 이고 이 파일만으로 ci-ro 로 인증된다", "cmd": ["sh", "-c", "[ \\"$(stat -c %a /root/ci.env)\\" = 600 ] && ! grep -q \\"OS_PASSWORD\\\\|OS_CLOUD\\" /root/ci.env && [ -n \\"$(env -i PATH=\\"$PATH\\" HOME=/nonexistent sh -c ''. /root/ci.env && openstack token issue -f value -c project_id'' 2>/dev/null)\\" ] && [ \\"$(env -i sh -c ''. /root/ci.env; echo \\"$OS_AUTH_TYPE $OS_APPLICATION_CREDENTIAL_ID\\"'')\\" = \\"v3applicationcredential $(openstack application credential show ci-ro -f value -c ID)\\" ]"]}]', '[{"title": "openstack catalog·token 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/catalog.html"}, {"title": "애플리케이션 자격 증명", "url": "https://docs.openstack.org/keystone/latest/user/application_credentials.html"}, {"title": "Neutron 네트워크 API", "url": "https://docs.openstack.org/api-ref/network/v2/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1064 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1064, 5, '유출된 애플리케이션 자격 찾아 폐기하기', '보안팀이 공개 저장소에 올라간 자격을 찾아 `/root/leak-report.txt` 로 알려 왔습니다. 이 프로젝트에는 애플리케이션 자격이 여러 개 있습니다.

보고서의 ID 에 해당하는 자격만 **지우고**, 다른 자격은 그대로 두세요. 그리고 지운 자격의 이름을 `/tmp/revoked.txt` 에 적으세요.', '`openstack application credential list` 로 ID 와 이름을 맞춰 봅니다. `openstack application credential delete 이름또는ID` 로 지우면 그 자격으로 받은 토큰도 함께 무효가 됩니다.', 'cat /root/leak-report.txt
id=$(grep -o ''ID=.*'' /root/leak-report.txt | cut -d= -f2)
openstack application credential list
openstack application credential show $id -f value -c Name > /tmp/revoked.txt
openstack application credential delete $id
openstack application credential list

# 비밀번호가 유출되면 사람 계정 전체가 위험하지만, 애플리케이션 자격은 그것 하나만 지우면 된다. 쓰던 곳에는 새 자격을 만들어 준다
# 지우기 전에 이름을 적어 두면 어느 시스템에 새 자격을 줘야 하는지 알 수 있다', '["sh", "-c", "/opt/osc/bin/python -c ''import openstack\\nc = openstack.connect()\\nimg = c.image.find_image(\\"cirros\\").id\\ndef net(name, cidr):\\n    n = c.network.create_network(name=name)\\n    c.network.create_subnet(network_id=n.id, ip_version=4, cidr=cidr, name=name.replace(\\"-net\\", \\"-sub\\"))\\n    return n\\ndef srv(name, n, flavor=\\"m1.tiny\\", wait=False):\\n    s = c.compute.create_server(name=name, flavor_id=flavor, image_id=img, networks=[{\\"uuid\\": n.id}])\\n    return c.compute.wait_for_server(s, interval=0.5) if wait else s\\nimport random\\nids = {}\\nfor n in (\\"deploy-bot\\", \\"backup-job\\", \\"laptop-mina\\"):\\n    ids[n] = c.identity.create_application_credential(user=c.current_user_id, name=n).id\\nleak = random.choice(sorted(ids))\\nopen(\\"/root/leak-report.txt\\", \\"w\\").write(\\"2026-12-07 공개 저장소에서 발견된 키\\\\nOS_APPLICATION_CREDENTIAL_ID=%s\\\\n\\" % ids[leak])\\n''"]', '["sh", "-c", "( id=$(grep -o \\"ID=.*\\" /root/leak-report.txt | cut -d= -f2) && l=$(openstack application credential list -f json) && [ \\"$(printf \\"%s\\\\n\\" \\"$l\\" | jq -r --arg i \\"$id\\" ''map(select(.ID == $i)) | length'')\\" = 0 ] && [ \\"$(printf \\"%s\\\\n\\" \\"$l\\" | jq -r ''map(.Name) | sort | join(\\" \\")'')\\" = \\"$(printf \\"deploy-bot\\\\nbackup-job\\\\nlaptop-mina\\\\n\\" | grep -vx \\"$(tr -d \\" \\\\n\\" < /tmp/revoked.txt)\\" | sort | tr \\"\\\\n\\" \\" \\" | sed \\"s/ $//\\")\\" ] && [ \\"$(printf \\"%s\\\\n\\" \\"$l\\" | jq length)\\" = 2 ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "유출된 자격만 지웠고 이름을 맞게 적었다", "cmd": ["sh", "-c", "id=$(grep -o \\"ID=.*\\" /root/leak-report.txt | cut -d= -f2) && l=$(openstack application credential list -f json) && [ \\"$(printf \\"%s\\\\n\\" \\"$l\\" | jq -r --arg i \\"$id\\" ''map(select(.ID == $i)) | length'')\\" = 0 ] && [ \\"$(printf \\"%s\\\\n\\" \\"$l\\" | jq -r ''map(.Name) | sort | join(\\" \\")'')\\" = \\"$(printf \\"deploy-bot\\\\nbackup-job\\\\nlaptop-mina\\\\n\\" | grep -vx \\"$(tr -d \\" \\\\n\\" < /tmp/revoked.txt)\\" | sort | tr \\"\\\\n\\" \\" \\" | sed \\"s/ $//\\")\\" ] && [ \\"$(printf \\"%s\\\\n\\" \\"$l\\" | jq length)\\" = 2 ]"]}]', '[{"title": "openstack catalog·token 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/catalog.html"}, {"title": "애플리케이션 자격 증명", "url": "https://docs.openstack.org/keystone/latest/user/application_credentials.html"}, {"title": "Neutron 네트워크 API", "url": "https://docs.openstack.org/api-ref/network/v2/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1064 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1064, 6, 'CI 에 무엇을 줄까', 'CI 파이프라인이 OpenStack 에 서버 목록을 조회해야 합니다. 가장 안전한 인증 방법은?', '권한을 줄이고, 유출되면 그것만 끊을 수 있는 방법입니다.', NULL, NULL, '[]', 'choice', '["관리자 계정 비밀번호를 CI 비밀로 저장", "사람 계정의 openrc 를 그대로 복사", "reader 역할만 담은 만료 있는 애플리케이션 자격 증명", "토큰을 한 번 받아 CI 설정에 영구히 적어 둠"]', 2, '애플리케이션 자격 증명은 프로젝트 하나에 묶이고 역할을 줄이고 만료를 걸 수 있으며, 유출되면 그것만 지우면 됩니다. 사람 비밀번호는 바뀌면 CI 가 멈추고 유출되면 계정 전체가 위험합니다. 토큰은 금방 만료되어 영구히 쓸 수 없습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1064 AND order_index = 6);
