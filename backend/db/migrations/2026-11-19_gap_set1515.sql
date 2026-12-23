-- 세트 1515. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1515.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1515, 'Nginx 첫걸음: server 와 location, 정적 파일 내주기, 이름으로 사이트 나누기, 404 안내 페이지, 접근 로그 읽기', 'Nginx 설정을 처음 만져 봅니다. 요청 하나가 어느 server 와 어느 location 을 거쳐 응답이 되는지 익히고, 폴더의 파일을 내주고, 도메인 이름으로 사이트를 나누고, 없는 주소에 안내 페이지를 보여 주고, 접근 로그에서 깨진 링크를 찾습니다. 진짜 nginx 컨테이너에서 합니다.', 'docker', '로드밸런서'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1515);
UPDATE quest_set SET display_order = 90, unit_id = (SELECT id FROM unit WHERE id = 142), icon = '🌱' WHERE id = 1515;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '회사 소개 페이지나 관리 화면을 Nginx 로 직접 띄우고, 주소가 왜 404 인지 설정과 로그로 찾아낼 수 있어요.' WHERE id = 1515;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1515, 1, '요청 하나가 응답이 되기까지', '브라우저가 `http://shop.example.com/img/logo.png` 를 요청했습니다. Nginx 가 이 요청을 처리하는 순서로 카드를 놓으세요.', '포트로 받고, 이름으로 고르고, 경로로 고른 다음 파일을 찾습니다.', NULL, NULL, '[]', 'order', '["요청 경로 `/img/logo.png` 에 맞는 `location` 을 고른다", "`listen 80` 으로 열어 둔 포트에서 연결을 받는다", "고른 자리의 `root` 폴더에서 파일을 찾아 응답한다", "`Host` 헤더의 이름과 `server_name` 을 맞춰 `server` 를 고른다"]', NULL, 'Nginx 설정은 상자 안의 상자입니다. `server` 는 사이트 하나, 그 안의 `location` 은 주소 묶음 하나입니다. 포트(`listen`)로 받은 요청을 `Host` 헤더로 `server` 에 보내고, 경로로 `location` 을 고른 뒤, 그 자리에 적힌 대로 파일을 내주거나(`root`) 정해진 답을 주거나(`return`) 다른 서버로 넘깁니다(`proxy_pass`).', '[1, 3, 0, 2]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1515 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1515, 2, '폴더의 파일을 내주는 사이트 만들기', '도커 안에 nginx 컨테이너 `web` 과 확인용 `cli`(curl)가 떠 있습니다. 소개 페이지 파일은 호스트의 `/srv/web/html/site` 에 있고, 컨테이너 안에서는 `/srv/html/site` 로 보입니다.

지금 `web` 은 어떤 주소로 물어도 `준비 중` 이라고만 답합니다. 이렇게 바꾸세요.
- `http://web/` 는 `site` 폴더의 `index.html` 을, `http://web/about.html` 은 그 폴더의 `about.html` 을 내준다
- `http://web/healthz` 는 파일 없이 상태 코드 200 과 본문 `ok` 를 돌려준다

`web` 의 설정은 호스트의 `/srv/web/conf.d/default.conf` 입니다. 고친 뒤 `docker exec web nginx -t` 로 문법을 검사하고 `docker exec web nginx -s reload` 로 다시 읽힙니다(컨테이너는 지우거나 다시 시작하지 않습니다).

확인: `docker exec cli curl -si http://web/about.html`', '`root` 는 "이 폴더에서 파일을 찾아라" 입니다. 컨테이너 안에서 보이는 경로를 적습니다. 정해진 답은 지금 설정에 있는 `return 코드 "본문";` 을 `location` 하나에 넣으면 됩니다.', 'cat > /srv/web/conf.d/default.conf <<''EOF''
server {
    listen 80;
    root /srv/html/site;
    index index.html;

    location = /healthz {
        default_type text/plain;
        return 200 "ok\\n";
    }
}
EOF
docker exec web nginx -t && docker exec web nginx -s reload
sleep 1
docker exec cli curl -si http://web/about.html
docker exec cli curl -si http://web/healthz

# root 뒤에 요청 경로가 그대로 붙는다: /about.html → /srv/html/site/about.html. / 처럼 폴더를 물으면 index 에 적은 파일을 찾는다
# location = /healthz 의 = 는 "정확히 이 주소일 때만" 이다', '["sh", "-c", "docker rm -f $(docker ps -aq) >/dev/null 2>&1; docker network rm lab >/dev/null 2>&1; rm -rf /srv/web /var/lib/webstate /var/lib/.lab_*; rm -f /tmp/*.txt; docker image inspect nginx:alpine >/dev/null 2>&1 || docker pull -q nginx:alpine >/dev/null 2>&1; docker network create lab >/dev/null; mkdir -p /srv/web/conf.d /srv/web/html\\n\\nup() { docker run -d --name web --network lab -v /srv/web/conf.d:/etc/nginx/conf.d -v /srv/web/html:/srv/html:ro nginx:alpine >/dev/null; docker run -d --name cli --network lab --entrypoint sleep nginx:alpine 7200 >/dev/null; for i in $(seq 40); do docker exec cli curl -s -o /dev/null --max-time 1 http://web/ && break; sleep 0.25; done; docker inspect -f ''{{.State.StartedAt}}'' web > /var/lib/webstate; }\\nk=$(od -An -N4 -tx4 /dev/urandom | tr -d '' ''); mkdir -p /srv/web/html/site; echo \\"<h1>shop $k</h1>\\" > /srv/web/html/site/index.html; echo \\"<p>about $k</p>\\" > /srv/web/html/site/about.html\\ncat > /srv/web/conf.d/default.conf <<''EOF''\\nserver {\\n    listen 80;\\n    location / {\\n        default_type text/plain;\\n        return 200 \\"준비 중\\\\n\\";\\n    }\\n}\\nEOF\\nup; true"]', '["sh", "-c", "( docker exec web nginx -t >/dev/null 2>&1 && [ \\"$(docker inspect -f ''{{.State.StartedAt}}'' web)\\" = \\"$(cat /var/lib/webstate)\\" ] ) && ( G() { docker exec cli curl -s --max-time 5 \\"$@\\"; }; [ -s /srv/web/html/site/index.html ] && [ \\"$(G http://web/)\\" = \\"$(cat /srv/web/html/site/index.html)\\" ] && [ \\"$(G http://web/about.html)\\" = \\"$(cat /srv/web/html/site/about.html)\\" ] ) && ( G() { docker exec cli curl -s --max-time 5 \\"$@\\"; }; n=t$$x$(date +%s); echo $n > /srv/web/html/site/$n.txt; r=$(G http://web/$n.txt); rm -f /srv/web/html/site/$n.txt; [ \\"$r\\" = \\"$n\\" ] && [ \\"$(G -o /dev/null -w \\"%{http_code}\\" http://web/$n-none.txt)\\" = 404 ] ) && ( G() { docker exec cli curl -s --max-time 5 \\"$@\\"; }; [ ! -e /srv/web/html/site/healthz ] && [ \\"$(G -w \\" %{http_code}\\" http://web/healthz | tr -d \\"\\\\n\\" | tr -s \\" \\")\\" = \\"ok 200\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "설정 문법이 올바르고 web 컨테이너가 지워지거나 다시 시작되지 않았다", "cmd": ["sh", "-c", "docker exec web nginx -t >/dev/null 2>&1 && [ \\"$(docker inspect -f ''{{.State.StartedAt}}'' web)\\" = \\"$(cat /var/lib/webstate)\\" ]"]}, {"label": "첫 화면과 about.html 이 site 폴더의 파일 내용으로 나온다", "cmd": ["sh", "-c", "G() { docker exec cli curl -s --max-time 5 \\"$@\\"; }; [ -s /srv/web/html/site/index.html ] && [ \\"$(G http://web/)\\" = \\"$(cat /srv/web/html/site/index.html)\\" ] && [ \\"$(G http://web/about.html)\\" = \\"$(cat /srv/web/html/site/about.html)\\" ]"]}, {"label": "나중에 넣은 파일도 나오고, 없는 파일은 404 다", "cmd": ["sh", "-c", "G() { docker exec cli curl -s --max-time 5 \\"$@\\"; }; n=t$$x$(date +%s); echo $n > /srv/web/html/site/$n.txt; r=$(G http://web/$n.txt); rm -f /srv/web/html/site/$n.txt; [ \\"$r\\" = \\"$n\\" ] && [ \\"$(G -o /dev/null -w \\"%{http_code}\\" http://web/$n-none.txt)\\" = 404 ]"]}, {"label": "/healthz 는 파일 없이 200 과 ok 를 돌려준다", "cmd": ["sh", "-c", "G() { docker exec cli curl -s --max-time 5 \\"$@\\"; }; [ ! -e /srv/web/html/site/healthz ] && [ \\"$(G -w \\" %{http_code}\\" http://web/healthz | tr -d \\"\\\\n\\" | tr -s \\" \\")\\" = \\"ok 200\\" ]"]}]', '[{"title": "Nginx 초보자 안내서", "url": "https://nginx.org/en/docs/beginners_guide.html"}, {"title": "Nginx 가 요청을 처리하는 방법", "url": "https://nginx.org/en/docs/http/request_processing.html"}, {"title": "Nginx location", "url": "https://nginx.org/en/docs/http/ngx_http_core_module.html#location"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1515 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1515, 3, '도메인 이름으로 사이트 나누기', '`web` 한 대로 두 사이트를 서비스합니다. 파일은 컨테이너 안 `/srv/html/shop` 과 `/srv/html/admin` 에 있습니다. 지금은 `server` 가 하나뿐이라 어떤 이름으로 물어도 shop 이 나옵니다.

- `shop.example.com` 으로 오면 `shop` 폴더, `admin.example.com` 으로 오면 `admin` 폴더를 내준다
- 그 밖의 이름이나 IP 로 오면 **404** 를 준다(관리 화면이나 상점이 엉뚱한 이름으로 열리지 않게)

`web` 의 설정은 호스트의 `/srv/web/conf.d/default.conf` 입니다. 고친 뒤 `docker exec web nginx -t` 로 문법을 검사하고 `docker exec web nginx -s reload` 로 다시 읽힙니다(컨테이너는 지우거나 다시 시작하지 않습니다).

이름은 `Host` 헤더로 흉내 냅니다: `docker exec cli curl -s -H "Host: admin.example.com" http://web/`', '`server` 블록을 세 개 두고 `server_name` 을 다르게 적습니다. 맞는 이름이 없을 때 받을 `server` 는 `listen 80 default_server;` 로 정합니다.', 'cat > /srv/web/conf.d/default.conf <<''EOF''
server {
    listen 80;
    server_name shop.example.com;
    root /srv/html/shop;
}
server {
    listen 80;
    server_name admin.example.com;
    root /srv/html/admin;
}
server {
    listen 80 default_server;
    return 404;
}
EOF
docker exec web nginx -t && docker exec web nginx -s reload
sleep 1
for h in shop.example.com admin.example.com other.example.com; do echo "$h: $(docker exec cli curl -s -H "Host: $h" http://web/ | head -1)"; done

# default_server 를 정하지 않으면 그 포트에서 맨 처음 읽은 server 가 모르는 이름의 요청을 모두 받는다', '["sh", "-c", "docker rm -f $(docker ps -aq) >/dev/null 2>&1; docker network rm lab >/dev/null 2>&1; rm -rf /srv/web /var/lib/webstate /var/lib/.lab_*; rm -f /tmp/*.txt; docker image inspect nginx:alpine >/dev/null 2>&1 || docker pull -q nginx:alpine >/dev/null 2>&1; docker network create lab >/dev/null; mkdir -p /srv/web/conf.d /srv/web/html\\n\\nup() { docker run -d --name web --network lab -v /srv/web/conf.d:/etc/nginx/conf.d -v /srv/web/html:/srv/html:ro nginx:alpine >/dev/null; docker run -d --name cli --network lab --entrypoint sleep nginx:alpine 7200 >/dev/null; for i in $(seq 40); do docker exec cli curl -s -o /dev/null --max-time 1 http://web/ && break; sleep 0.25; done; docker inspect -f ''{{.State.StartedAt}}'' web > /var/lib/webstate; }\\nk=$(od -An -N4 -tx4 /dev/urandom | tr -d '' ''); mkdir -p /srv/web/html/shop /srv/web/html/admin; echo \\"shop $k\\" > /srv/web/html/shop/index.html; echo \\"admin $k\\" > /srv/web/html/admin/index.html\\ncat > /srv/web/conf.d/default.conf <<''EOF''\\nserver {\\n    listen 80;\\n    server_name shop.example.com;\\n    root /srv/html/shop;\\n}\\nEOF\\nup; true"]', '["sh", "-c", "( docker exec web nginx -t >/dev/null 2>&1 && [ \\"$(docker inspect -f ''{{.State.StartedAt}}'' web)\\" = \\"$(cat /var/lib/webstate)\\" ] ) && ( G() { docker exec cli curl -s --max-time 5 \\"$@\\"; }; [ \\"$(G -H \\"Host: shop.example.com\\" http://web/)\\" = \\"$(cat /srv/web/html/shop/index.html)\\" ] && [ \\"$(G -H \\"Host: admin.example.com\\" http://web/)\\" = \\"$(cat /srv/web/html/admin/index.html)\\" ] ) && ( G() { docker exec cli curl -s --max-time 5 \\"$@\\"; }; c() { G -o /dev/null -w \\"%{http_code}\\" \\"$@\\"; }; ip=$(docker inspect -f \\"{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}\\" web); [ \\"$(c -H \\"Host: x$$.example.com\\" http://web/)\\" = 404 ] && [ \\"$(c http://$ip/)\\" = 404 ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "설정 문법이 올바르고 web 컨테이너가 지워지거나 다시 시작되지 않았다", "cmd": ["sh", "-c", "docker exec web nginx -t >/dev/null 2>&1 && [ \\"$(docker inspect -f ''{{.State.StartedAt}}'' web)\\" = \\"$(cat /var/lib/webstate)\\" ]"]}, {"label": "shop.example.com 과 admin.example.com 이 각자의 폴더를 내준다", "cmd": ["sh", "-c", "G() { docker exec cli curl -s --max-time 5 \\"$@\\"; }; [ \\"$(G -H \\"Host: shop.example.com\\" http://web/)\\" = \\"$(cat /srv/web/html/shop/index.html)\\" ] && [ \\"$(G -H \\"Host: admin.example.com\\" http://web/)\\" = \\"$(cat /srv/web/html/admin/index.html)\\" ]"]}, {"label": "다른 이름과 IP 로 오면 404 다", "cmd": ["sh", "-c", "G() { docker exec cli curl -s --max-time 5 \\"$@\\"; }; c() { G -o /dev/null -w \\"%{http_code}\\" \\"$@\\"; }; ip=$(docker inspect -f \\"{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}\\" web); [ \\"$(c -H \\"Host: x$$.example.com\\" http://web/)\\" = 404 ] && [ \\"$(c http://$ip/)\\" = 404 ]"]}]', '[{"title": "Nginx 초보자 안내서", "url": "https://nginx.org/en/docs/beginners_guide.html"}, {"title": "Nginx 가 요청을 처리하는 방법", "url": "https://nginx.org/en/docs/http/request_processing.html"}, {"title": "Nginx location", "url": "https://nginx.org/en/docs/http/ngx_http_core_module.html#location"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1515 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1515, 4, '여러 location 이 맞을 때', '`/img/logo.png` 요청에 아래 세 `location` 이 모두 맞습니다. 어느 것이 이 요청을 처리할까요?

```
location /            { root /srv/a; }
location /img/        { root /srv/b; }
location ~ \\.png$     { root /srv/c; }
```', '`~` 는 정규식입니다. 앞부분이 맞는 것(접두사)과 정규식이 함께 맞으면 어느 쪽이 이기는지 location 문서를 보세요.', NULL, NULL, '[]', 'choice', '["`location /img/` (맞는 접두사 가운데 가장 길다)", "`location /` (설정 파일에서 맨 처음에 적혀 있다)", "셋 다 처리한다 (위에서부터 차례로 파일을 찾는다)", "`location ~ \\\\.png$` (맞는 정규식이 접두사보다 앞선다)"]', 3, 'Nginx 는 ① `=` 로 정확히 같은 것이 있으면 바로 쓰고, ② 접두사 가운데 **가장 긴 것**을 기억해 둔 뒤, ③ 정규식(`~`, `~*`)을 **적힌 순서대로** 보아 처음 맞는 것이 있으면 그것을 씁니다. ④ 맞는 정규식이 없으면 기억해 둔 접두사를 씁니다. 적힌 순서는 정규식끼리만 중요합니다. 접두사를 `^~ /img/` 로 적으면 그것이 가장 긴 접두사일 때 정규식을 보지 않습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1515 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1515, 5, '없는 주소에 안내 페이지 보여 주기', '`web` 은 컨테이너 안 `/srv/html/site` 의 파일을 내주고 있습니다. 주소를 잘못 치면 nginx 기본 404 화면(영어)이 나옵니다. 같은 폴더의 `/404.html` 안내 페이지를 대신 보여 주세요.

- 없는 주소의 응답 본문은 `404.html` 내용이다
- 상태 코드는 **404 그대로**다(200 이면 검색 엔진과 감시 도구가 정상 페이지로 안다)
- 있는 파일은 지금처럼 나온다

`web` 의 설정은 호스트의 `/srv/web/conf.d/default.conf` 입니다. 고친 뒤 `docker exec web nginx -t` 로 문법을 검사하고 `docker exec web nginx -s reload` 로 다시 읽힙니다(컨테이너는 지우거나 다시 시작하지 않습니다).

확인: `docker exec cli curl -si http://web/no-such-page`', '오류 코드마다 보여 줄 페이지를 정하는 `error_page` 지시어가 있습니다. `=200` 처럼 코드를 바꾸는 꼴은 쓰지 않습니다.', 'sed -i ''s#index index.html;#index index.html;\\n    error_page 404 /404.html;#'' /srv/web/conf.d/default.conf
cat /srv/web/conf.d/default.conf
docker exec web nginx -t && docker exec web nginx -s reload
sleep 1
docker exec cli curl -si http://web/no-such-page

# error_page 404 /404.html 은 안에서 /404.html 을 찾아 본문으로 쓰고 코드는 404 로 둔다. error_page 404 =200 /404.html 처럼 쓰면 코드가 200 으로 바뀐다', '["sh", "-c", "docker rm -f $(docker ps -aq) >/dev/null 2>&1; docker network rm lab >/dev/null 2>&1; rm -rf /srv/web /var/lib/webstate /var/lib/.lab_*; rm -f /tmp/*.txt; docker image inspect nginx:alpine >/dev/null 2>&1 || docker pull -q nginx:alpine >/dev/null 2>&1; docker network create lab >/dev/null; mkdir -p /srv/web/conf.d /srv/web/html\\n\\nup() { docker run -d --name web --network lab -v /srv/web/conf.d:/etc/nginx/conf.d -v /srv/web/html:/srv/html:ro nginx:alpine >/dev/null; docker run -d --name cli --network lab --entrypoint sleep nginx:alpine 7200 >/dev/null; for i in $(seq 40); do docker exec cli curl -s -o /dev/null --max-time 1 http://web/ && break; sleep 0.25; done; docker inspect -f ''{{.State.StartedAt}}'' web > /var/lib/webstate; }\\nk=$(od -An -N4 -tx4 /dev/urandom | tr -d '' ''); mkdir -p /srv/web/html/site; echo \\"home $k\\" > /srv/web/html/site/index.html; echo \\"<p>찾는 페이지가 없습니다. 첫 화면으로 가 주세요. ($k)</p>\\" > /srv/web/html/site/404.html\\ncat > /srv/web/conf.d/default.conf <<''EOF''\\nserver {\\n    listen 80;\\n    root /srv/html/site;\\n    index index.html;\\n}\\nEOF\\nup; true"]', '["sh", "-c", "( docker exec web nginx -t >/dev/null 2>&1 && [ \\"$(docker inspect -f ''{{.State.StartedAt}}'' web)\\" = \\"$(cat /var/lib/webstate)\\" ] ) && ( G() { docker exec cli curl -s --max-time 5 \\"$@\\"; }; for p in /none$$ /a/b/none$$.png; do [ \\"$(G http://web$p)\\" = \\"$(cat /srv/web/html/site/404.html)\\" ] && [ \\"$(G -o /dev/null -w \\"%{http_code}\\" http://web$p)\\" = 404 ] || exit 1; done ) && ( G() { docker exec cli curl -s --max-time 5 \\"$@\\"; }; [ \\"$(G http://web/)\\" = \\"$(cat /srv/web/html/site/index.html)\\" ] && [ \\"$(G -o /dev/null -w \\"%{http_code}\\" http://web/)\\" = 200 ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "설정 문법이 올바르고 web 컨테이너가 지워지거나 다시 시작되지 않았다", "cmd": ["sh", "-c", "docker exec web nginx -t >/dev/null 2>&1 && [ \\"$(docker inspect -f ''{{.State.StartedAt}}'' web)\\" = \\"$(cat /var/lib/webstate)\\" ]"]}, {"label": "없는 주소는 안내 페이지 내용과 404 코드로 답한다", "cmd": ["sh", "-c", "G() { docker exec cli curl -s --max-time 5 \\"$@\\"; }; for p in /none$$ /a/b/none$$.png; do [ \\"$(G http://web$p)\\" = \\"$(cat /srv/web/html/site/404.html)\\" ] && [ \\"$(G -o /dev/null -w \\"%{http_code}\\" http://web$p)\\" = 404 ] || exit 1; done"]}, {"label": "있는 파일은 200 으로 그대로 나온다", "cmd": ["sh", "-c", "G() { docker exec cli curl -s --max-time 5 \\"$@\\"; }; [ \\"$(G http://web/)\\" = \\"$(cat /srv/web/html/site/index.html)\\" ] && [ \\"$(G -o /dev/null -w \\"%{http_code}\\" http://web/)\\" = 200 ]"]}]', '[{"title": "Nginx 초보자 안내서", "url": "https://nginx.org/en/docs/beginners_guide.html"}, {"title": "Nginx 가 요청을 처리하는 방법", "url": "https://nginx.org/en/docs/http/request_processing.html"}, {"title": "Nginx location", "url": "https://nginx.org/en/docs/http/ngx_http_core_module.html#location"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1515 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1515, 6, '접근 로그에서 깨진 링크 찾기', '`web` 컨테이너의 접근 로그는 `docker logs web` 으로 봅니다. 한 줄이 요청 하나이고 이런 모양입니다.

```
172.18.0.3 - - [23/Dec/2026:01:02:03 +0000] "GET /about.html HTTP/1.1" 200 17 "http://web/" "curl/8.9"
클라이언트 주소    시각                        요청 줄                  코드 바이트 "직전 페이지"  "브라우저"
```

사이트를 새로 올린 뒤 "이미지가 안 보인다"는 문의가 왔습니다. 로그에서 **404 가 가장 많이 난 경로**를 `/tmp/broken.txt` 첫 줄에, 그 404 를 **가장 많이 만든 직전 페이지**(따옴표 안의 주소)를 둘째 줄에 쓰세요.', '공백으로 나누면 요청 경로는 7번째, 상태 코드는 9번째, 직전 페이지는 11번째 칸입니다. `awk` 로 고르고 `sort | uniq -c | sort -rn` 으로 셉니다.', 'docker logs web 2>/dev/null | awk ''$9 == 404 {print $7}'' | sort | uniq -c | sort -rn | head -3
p=$(docker logs web 2>/dev/null | awk ''$9 == 404 {print $7}'' | sort | uniq -c | sort -rn | awk ''NR == 1 {print $2}'')
echo "$p" > /tmp/broken.txt
docker logs web 2>/dev/null | awk -v p="$p" ''$9 == 404 && $7 == p {gsub(/"/, "", $11); print $11}'' | sort | uniq -c | sort -rn | awk ''NR == 1 {print $2}'' >> /tmp/broken.txt
cat /tmp/broken.txt

# 가장 많이 불린 경로가 아니라 404 만 골라 세야 한다. 직전 페이지(Referer)를 보면 어느 페이지의 링크를 고쳐야 하는지 바로 안다', '["sh", "-c", "docker rm -f $(docker ps -aq) >/dev/null 2>&1; docker network rm lab >/dev/null 2>&1; rm -rf /srv/web /var/lib/webstate /var/lib/.lab_*; rm -f /tmp/*.txt; docker image inspect nginx:alpine >/dev/null 2>&1 || docker pull -q nginx:alpine >/dev/null 2>&1; docker network create lab >/dev/null; mkdir -p /srv/web/conf.d /srv/web/html\\n\\nup() { docker run -d --name web --network lab -v /srv/web/conf.d:/etc/nginx/conf.d -v /srv/web/html:/srv/html:ro nginx:alpine >/dev/null; docker run -d --name cli --network lab --entrypoint sleep nginx:alpine 7200 >/dev/null; for i in $(seq 40); do docker exec cli curl -s -o /dev/null --max-time 1 http://web/ && break; sleep 0.25; done; docker inspect -f ''{{.State.StartedAt}}'' web > /var/lib/webstate; }\\nmkdir -p /srv/web/html/site; for f in index about cart event sale; do echo $f > /srv/web/html/site/$f.html; done\\ncat > /srv/web/conf.d/default.conf <<''EOF''\\nserver {\\n    listen 80;\\n    root /srv/html/site;\\n    index index.html;\\n}\\nEOF\\nup\\nr() { echo $(( $1 + $(od -An -N2 -tu2 /dev/urandom) % ($2 - $1 + 1) )); }; add() { i=0; while [ $i -lt $3 ]; do echo \\"curl -s -o /dev/null -e http://shop.example.com/$2.html http://web$1\\"; i=$((i+1)); done; }\\nset -- $(printf ''%s\\\\n'' /img/banner-$(r 10 99).png /img/logo-$(r 10 99).svg /css/old-$(r 10 99).css /img/icon-$(r 10 99).png | shuf) $(printf ''%s\\\\n'' event sale cart | shuf)\\n{ add /about.html index $(r 38 44); add / about $(r 30 36); add $1 $5 $(r 17 20); add $1 $6 $(r 3 5); add $2 $7 $(r 9 12); add $3 $6 $(r 6 9); add $4 index $(r 3 6); } | shuf | docker exec -i cli sh\\nprintf ''%s\\\\n'' $1 http://shop.example.com/$5.html > /var/lib/.lab_ans; true"]', '["sh", "-c", "( [ -s /var/lib/.lab_ans ] && [ \\"$(sed -n 1p /tmp/broken.txt | tr -d \\" \\\\r\\")\\" = \\"$(sed -n 1p /var/lib/.lab_ans)\\" ] ) && ( [ -s /var/lib/.lab_ans ] && [ \\"$(sed -n 2p /tmp/broken.txt | tr -d \\"\\\\\\" \\\\r\\")\\" = \\"$(sed -n 2p /var/lib/.lab_ans)\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "첫 줄이 404 가 가장 많은 경로다", "cmd": ["sh", "-c", "[ -s /var/lib/.lab_ans ] && [ \\"$(sed -n 1p /tmp/broken.txt | tr -d \\" \\\\r\\")\\" = \\"$(sed -n 1p /var/lib/.lab_ans)\\" ]"]}, {"label": "둘째 줄이 그 경로를 가장 많이 부른 직전 페이지다", "cmd": ["sh", "-c", "[ -s /var/lib/.lab_ans ] && [ \\"$(sed -n 2p /tmp/broken.txt | tr -d \\"\\\\\\" \\\\r\\")\\" = \\"$(sed -n 2p /var/lib/.lab_ans)\\" ]"]}]', '[{"title": "Nginx 초보자 안내서", "url": "https://nginx.org/en/docs/beginners_guide.html"}, {"title": "Nginx 가 요청을 처리하는 방법", "url": "https://nginx.org/en/docs/http/request_processing.html"}, {"title": "Nginx location", "url": "https://nginx.org/en/docs/http/ngx_http_core_module.html#location"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1515 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1515, 7, 'root 와 alias 의 차이', '내려받기 파일은 `/data/files/guide.pdf` 에 있습니다. 아래 설정에서 `http://web/files/guide.pdf` 를 요청하니 404 가 났습니다. 왜 그럴까요?

```
location /files/ {
    root /data/files;
}
```', '`root` 뒤에는 요청 경로가 처음부터 통째로 붙습니다. 실제로 찾는 경로를 이어 붙여 보세요.', NULL, NULL, '[]', 'choice', '["`/data/files/files/guide.pdf` 를 찾는다. `root /data;` 로 고친다", "`/files/guide.pdf` 를 찾는다. `root` 는 `server` 안에서만 쓸 수 있다", "`/data/files` 만 찾는다. `index guide.pdf;` 를 함께 적어야 한다", "경로는 맞다. `reload` 로는 `root` 가 바뀌지 않으니 다시 시작한다"]', 0, '`root` 는 그 폴더 뒤에 요청 경로 **전체**(`/files/guide.pdf`)를 붙입니다. 그래서 `root /data;` 가 맞습니다. 맞은 부분(`/files/`)을 다른 폴더로 **바꿔 끼우려면** `alias /data/files/;` 를 씁니다(끝 슬래시까지 맞춥니다). 어느 파일을 찾다 실패했는지는 오류 로그의 `open() "..." failed` 줄에 그대로 나옵니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1515 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1515, 8, '정규식보다 먼저 고르게 하기', '설정에 `location ~ \\.png$` 가 있습니다. `/static/` 아래 파일은 png 라도 **항상** `/srv/static-root` 에서 찾고, 첫 화면 주소 `/` **하나만** 따로 처리하려고 합니다. 빈칸을 채우세요.', '하나는 "정확히 이 주소", 하나는 "이 접두사가 맞으면 정규식은 보지 않는다" 는 기호입니다.', NULL, NULL, '[]', 'fill', '["=", "^~", "~", "~*", "!~", "=="]', NULL, '`=` 는 주소가 정확히 같을 때만 맞고 가장 먼저 쓰입니다. `^~` 는 가장 긴 접두사로 뽑히면 정규식을 건너뜁니다. `~` 는 대소문자를 가리는 정규식, `~*` 는 가리지 않는 정규식입니다. `!~` 와 `==` 는 location 에 쓰는 기호가 아닙니다.', '[0, 1]', 'location {0} / {
    return 302 /home.html;
}
location {1} /static/ {
    root /srv/static-root;
}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1515 AND order_index = 8);
