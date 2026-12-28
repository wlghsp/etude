-- 세트 1981. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1981.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1981, '경계를 기록에서 찾기: 함께 바뀌는 것, 표의 진짜 주인, 직원에게만 먼저 열기', '서비스를 나누는 회의에서는 의견이 많지만, 답은 이미 **기록** 안에 있습니다. 커밋에서 함께 바뀌는 짝을 찾고, 쿼리에서 표를 쓰는 서비스를 찾고, 진짜 HAProxy 로 새 서비스를 조금만 열어 봅니다.', 'linux', '시스템 설계'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1981);
UPDATE quest_set SET display_order = 0, unit_id = (SELECT id FROM unit WHERE id = 255), icon = '🪚' WHERE id = 1981;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '서비스를 나누자는 논의에서 커밋과 쿼리 기록을 근거로 어디를 자르고 무엇을 먼저 떼어 낼지 제안할 수 있어요.' WHERE id = 1981;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1981, 1, '함께 바뀌는 짝 찾기', '`/srv/lab/commits.txt` 는 한 해의 커밋입니다. 줄마다 `커밋 모듈 [모듈]` 이고, 모듈이 둘이면 **한 커밋에서 함께 고친** 것입니다.

```
c001 search
c002 member review
```

가장 자주 함께 바뀐 짝을 찾아 `/tmp/pair.txt` 에 `모듈 모듈` 모양으로 한 줄 적으세요(순서는 상관없음). 그 둘은 나누면 안 되는 곳입니다.', '모듈이 둘인 줄만 골라 짝마다 셉니다. `awk ''NF == 3''` 은 칸이 셋인 줄만 고릅니다.', 'awk ''NF == 3 {print $2, $3}'' /srv/lab/commits.txt | sort | uniq -c | sort -rn

# 맨 위의 짝을 적는다
echo ''coupon order'' > /tmp/pair.txt

# 쿠폰과 주문이 46번 함께 바뀌었다. 둘을 나누면 한 해에 46번을 두 서비스의 배포로 맞춰야 한다.
# 검색은 63번 바뀌었지만 60번은 혼자 바뀌었다. 떼어 내기 좋은 것은 이런 모듈이다', '["sh", "-c", "rm -rf /srv/lab /tmp/pair.txt; mkdir -p /srv/lab; mkdir -p /srv/lab; echo H4sIAAAAAAAC/2VWW44bMQz77ynmCBYt2/Jx2nSALordFNk+rt8E3Zis9SfYssyhaI4updhxO3+/nH8+XUrBcb19PW+PsB6v5+uX8ya7fryfn2+Xb4+4He8/r5fvj7B/ZD7i8a8AN4MVJ0tZOd6uP18u5yM2njdITj0u118/rm+rgrlkNoKxLvFgekixuSChsApsvwOCAFVil7hJBbkbQ3KCX4jJnFoWkGqyjA8gj7jKunBe2w62dl5Yh2QGL5n7IS8fiSvHpQMOievWTXeGCYwLEy5gXJhwtqEVYm/CRANTKkNnkdbkpFzaxg6phezy6l6StrutQ52PoFeS0UV8XRD0notRg1002FMrRkkrxu8cZGKIJIYocYgSR0/FhhQTIGM+IT8zozAkEwGeD3kLQRlEkkF0KjnkQYT0IhITs3B32ia7KW9yChPTeT7hmImOOUjW5AuZ8//rrBCLFT4NK2DK7k1W2BWjOdrdHFfGkLKxSLKyk2FWGFIPZpC4bi00W00x4/1ijWYjXURR2N0hV3UskzIIAGAvgM0h7G6TewolamKWdjfLdSiYvUvT6v5GrEpPKiSuhFp9A1b5v7Da980hVUISU2uczLilTfCoJ4XQPC2Zpzmd3Dz1yaVPtFBrItTG37jRQq1VWU69ESe1tpPShJQW6WiipguanrjpxNSrJPre796235N1UU2XR9SDKZNYR5FYWBnSnbGez1LMcIlFLIMvWPzURuwwx1yJkTQbm6dZCJoQ4YbLepJJ9LQihITIJFmsTf5w7W6xTyCTk4eJudoUIFP4mBz3bMrlM0lkcuBDYVNQNi5Qdl9BIRAUl6NNSqYfL8pIhSKtrDbBqFiYSby0ijSEgj4La2mzp5UhdYNfYnt/AEEDQQNILLyAQNBkmU4CDFYPSVkWgiqXVlo9KimQcRQyjuLuqM/iNX22OCoqZYnKURgumkhmCk+icAHinnZTM5yTCJKnQsZSODUhngoZS9E4g6Btfz00oeXuqatuEwRNhCBzKdrcrQjipOBgio4k+L4j6c+R6C9p1VP72Q0AAA== | base64 -d | gzip -d > /srv/lab/commits.txt"]', '["sh", "-c", "( [ \\"$(tr -s \\" \\\\t,\\" \\"\\\\n\\" < /tmp/pair.txt 2>/dev/null | grep -v \\"^$\\" | sort | paste -sd,)\\" = \\"coupon,order\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "가장 자주 함께 바뀐 짝을 적었다", "cmd": ["sh", "-c", "[ \\"$(tr -s \\" \\\\t,\\" \\"\\\\n\\" < /tmp/pair.txt 2>/dev/null | grep -v \\"^$\\" | sort | paste -sd,)\\" = \\"coupon,order\\" ]"]}]', '[{"title": "HAProxy Configuration Manual: use_backend", "url": "https://docs.haproxy.org/2.4/configuration.html#4.2-use_backend"}, {"title": "Martin Fowler: StranglerFigApplication", "url": "https://martinfowler.com/bliki/StranglerFigApplication.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1981 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1981, 2, '주인이 둘인 표', '`/srv/lab/queries.txt` 는 하루 동안 서비스들이 DB 에 보낸 쿼리의 모양입니다. 줄마다 `서비스 횟수 쿼리` 입니다.

표를 떼어 놓으려면 먼저 **쓰는 서비스가 둘 이상인 표**를 알아야 합니다(읽기만 하는 것은 빼고, `INSERT` 와 `UPDATE` 만 봅니다). 그런 표의 이름을 `/tmp/shared.txt` 에 한 줄에 하나씩 적으세요.', '`INSERT INTO 표`, `UPDATE 표` 에서 표의 이름은 몇 번째 칸인가요? 눈으로 찾아도 되는 양입니다.', 'grep -E ''INSERT|UPDATE'' /srv/lab/queries.txt | sort -k3

# 표마다 쓰는 서비스를 모아, 둘 이상인 표를 고른다
awk ''$3 == "INSERT" {print $5, $1} $3 == "UPDATE" {print $4, $1}'' /srv/lab/queries.txt | sort -u | cut -d'' '' -f1 | uniq -d > /tmp/shared.txt
cat /tmp/shared.txt

# orders 는 주문과 정산이, stock 은 재고와 주문이 함께 쓴다.
# 정산이 고치는 것은 settled 열 하나뿐이다. "정산됨" 을 정산 서비스의 표로 옮기면 orders 의 주인은 주문 하나가 된다.
# 재고 줄이기는 주문이 직접 쓰지 말고 재고 서비스에 부탁하게 바꾼다. 읽기만 하는 곳은 그다음에 다룬다', '["sh", "-c", "rm -rf /srv/lab /tmp/shared.txt; mkdir -p /srv/lab; mkdir -p /srv/lab; echo H4sIAAAAAAAC/3WRUU/CMBSF3/kV53EkMykKYT7AQrRGExSzDXwkhTam0VLdLg/8e+laBpv60qb3ni/n5NQos1ElhgzL1/tZwWH8IOcF3kshFSZI8fbIMw4t3aNXKaJPhWTcMLaUqqxqxi+dcNCmag1uGcPTS86z4ngVixMZaRkH57WWfaxm8yXPEaUx0n5vZ0lvFcYdNoyjhouxsfLQpUPc6+Ex35zfFXBCYex+R3jIFs+nDD7tl9ByLQjTVuRA+kJqKNTULobs9gM3rOnFD1wt33S4LJKUuSBG7GzhhLWBX3X0PlGS/Ovgzqtz9W1uMGJ/fhkJ2le///kHWH4hFBsCAAA= | base64 -d | gzip -d > /srv/lab/queries.txt"]', '["sh", "-c", "( [ \\"$(tr -d \\" \\\\t\\" < /tmp/shared.txt 2>/dev/null | grep -v \\"^$\\" | sort -u | paste -sd,)\\" = \\"orders,stock\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "쓰는 서비스가 둘 이상인 표를 모두, 그것만 적었다", "cmd": ["sh", "-c", "[ \\"$(tr -d \\" \\\\t\\" < /tmp/shared.txt 2>/dev/null | grep -v \\"^$\\" | sort -u | paste -sd,)\\" = \\"orders,stock\\" ]"]}]', '[{"title": "HAProxy Configuration Manual: use_backend", "url": "https://docs.haproxy.org/2.4/configuration.html#4.2-use_backend"}, {"title": "Martin Fowler: StranglerFigApplication", "url": "https://martinfowler.com/bliki/StranglerFigApplication.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1981 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1981, 3, '직원에게만 먼저, 넘어지면 옛것으로', '알림 기능을 새 서비스로 떼어 냈습니다. 손님에게 보이기 전에 **직원에게만** 열려고 합니다. `sh /srv/lab/run.sh` 는 옛 앱(9001)과 새 서비스(9002)를 띄우고 HAProxy 를 다시 시작합니다.

`/srv/lab/shop.cfg` 를 고쳐 이렇게 되게 하세요.

- `/notice` 로 시작하고 `x-user: staff-…` 인 요청만 새 서비스로
- 나머지는 모두 옛 앱으로
- 새 서비스가 멈추면 직원의 요청도 옛 앱이 받는다

아래처럼 확인합니다. 새 서비스를 멈춰 보기도 하세요.

```
curl -H "x-user: staff-1" 127.0.0.1:8080/notice
pkill -f "fake.py new"; sleep 2; curl -H "x-user: staff-1" 127.0.0.1:8080/notice
```

`/srv/lab/shop.cfg` 에 뼈대가 있습니다. `TODO` 라고 적힌 두 곳만 채우면 됩니다.', '`use_backend 이름 if 조건` 에서 조건을 나란히 적으면 모두 맞을 때입니다. `server` 줄 끝에 `backup` 을 붙이면 앞의 서버가 모두 멈췄을 때만 쓰입니다. 옛 앱의 주소는 `old_app` 에 있습니다.', '# 조건 두 개를 나란히 적으면 "그리고" 다. 직원에게만 먼저 새 서비스를 보여 준다
```edit /srv/lab/shop.cfg
     acl is_staff req.hdr(x-user) -m beg staff-
-    # TODO 1: 알림 경로이면서(is_notice) 직원인(is_staff) 요청만 new_notice 로 보낸다
+    use_backend new_notice if is_notice is_staff
     default_backend old_app
```

# backup 은 앞의 서버가 모두 멈췄을 때만 쓰인다. 새 서비스가 넘어져도 손님은 옛 답을 받는다
```edit /srv/lab/shop.cfg
     server new 127.0.0.1:9002 check inter 500
-    # TODO 2: 새 서비스가 멈췄을 때 옛 앱이 받도록 server 줄을 하나 더 적는다. 평소에는 쓰이지 않는 예비여야 한다
+    server old 127.0.0.1:9001 check inter 500 backup
```

sh /srv/lab/run.sh
curl -s -H "x-user: staff-1" 127.0.0.1:8080/notice
curl -s -H "x-user: kim" 127.0.0.1:8080/notice

# 직원의 /notice 만 new 가 답하고, 새 서비스를 멈춘 뒤에는 old 가 답한다.
# 다음에는 직원 조건을 "손님의 1%" 로 바꾸고, 10%, 100% 로 넓힌다. 앱을 다시 배포하지 않고 이 파일만 바꾸면 되고, 되돌리는 것도 한 줄이다', '["sh", "-c", "rm -rf /srv/lab ; mkdir -p /srv/lab; mkdir -p /srv/lab; echo H4sIAAAAAAAC/01Qy07DMBC85yv2FhuFKMkFqYgLCJEDBwS5QRW59eYhuXbwmlYV6r9jJ03I7m12ZzQz/WEw1kHn3JAS2iPaBOhMCbjOopC9bqO9EkRQstVP+igIy6p6e8fvHyRXCi0VWr6JwI/EBqSpX54rRqiaKxpmZ+QZHqCJf8NhFlNih+oCEzYI112+dJyi3huJjC/kK0XL2iINRhOyIsv4/erQectoWfxktEPtbl9Rt66LfSRnmULNggHOZ84/hdiMnZpeYXqyvcPpe4mkTFsfkEi0OOZK4EbwDQy+nYh8qnU/1dxeKOljxBiL8+Iuzfzm3lGvHfNFp8K2x89iy3kCZfAwteHllmO+DfAoXDfGYtDi0R8USfJnuQEAAA== | base64 -d | gzip -d > /srv/lab/fake.py; mkdir -p /srv/lab; echo H4sIAAAAAAAC/02QPUvDQBjH9/sUf9MQ2iGvIuILBcHB0V0c0uTihcZcTNKaQjc7lHZyqIhWcai7UhyEfqLm/A5erKXl4HieH3f/391T2zFbYWxmjNQgHp8hJp/L+QLibggxmJbfAzGale8LlC8D8fSxnL/h7OQ85UUPFa2X45kYTxuQm3i9/5lMJSCeDzNLu2bktkjAUxQIYyg88nFgWbYCJaa3VekoR/A5ATKaQ9ehFrL2OmkEPYPOYfq0a8adSPbXsGE7+4Yll32oOiajbpQz9PvV5Sz0kfRyxuNdBG6bGkkPqg3VQXOT4TQ1G8dboRrxeUxJFlGawCbMTf7+pXvQb6AHyBhPDC+4qiS0CHN55qLizDUSKbyEpqEdyiC17rn5P25Iz5ZCwyreMvY2glPoyTply7N+ieEQ6jEOZTXc9WwfhmL0VY6HkirkF5drFQS3AQAA | base64 -d | gzip -d > /srv/lab/run.sh\\nmkdir -p /srv/lab; cat > /srv/lab/shop.cfg <<''SKELETON''\\n# 손님은 8080 으로 온다. 옛 앱은 9001, 새 알림 서비스는 9002 (둘 다 이 파일 아래에서 흉내 낸다)\\nglobal\\n    maxconn 100\\ndefaults\\n    mode http\\n    timeout connect 1s\\n    timeout client 5s\\n    timeout server 5s\\n\\nfrontend shop\\n    bind :8080\\n    acl is_notice path_beg /notice\\n    acl is_staff req.hdr(x-user) -m beg staff-\\n    # TODO 1: 알림 경로이면서(is_notice) 직원인(is_staff) 요청만 new_notice 로 보낸다\\n    default_backend old_app\\n\\nbackend old_app\\n    option httpchk GET /health\\n    server old 127.0.0.1:9001 check inter 500\\n\\nbackend new_notice\\n    option httpchk GET /health\\n    server new 127.0.0.1:9002 check inter 500\\n    # TODO 2: 새 서비스가 멈췄을 때 옛 앱이 받도록 server 줄을 하나 더 적는다. 평소에는 쓰이지 않는 예비여야 한다\\nSKELETON\\nchmod +x /srv/lab/shop.cfg"]', '["sh", "-c", "( cd /srv/lab; sh run.sh >/dev/null 2>&1 || exit 1\\nq() { curl -s -m 3 -H \\"x-user: $1\\" 127.0.0.1:8080$2; }\\n[ \\"$(for i in 1 2 3 4; do q staff-7 /notice/3; done | sort | uniq -c | tr -s \\" \\")\\" = \\" 4 new /notice/3\\" ] && [ \\"$(q kim /notice/3)\\" = \\"old /notice/3\\" ] && [ \\"$(q staff-7 /order/3)\\" = \\"old /order/3\\" ] && [ \\"$(q kim /)\\" = \\"old /\\" ] ) && ( cd /srv/lab; sh run.sh >/dev/null 2>&1 || exit 1\\nq() { curl -s -m 3 -H \\"x-user: $1\\" 127.0.0.1:8080$2; }\\npkill -f \\"fake.p[y] new\\"; sleep 2.5; r=\\"$(q staff-7 /notice/4)\\"; sh run.sh >/dev/null 2>&1; [ \\"$r\\" = \\"old /notice/4\\" ] )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "직원의 알림 요청만 새 서비스가 받는다", "cmd": ["sh", "-c", "cd /srv/lab; sh run.sh >/dev/null 2>&1 || exit 1\\nq() { curl -s -m 3 -H \\"x-user: $1\\" 127.0.0.1:8080$2; }\\n[ \\"$(for i in 1 2 3 4; do q staff-7 /notice/3; done | sort | uniq -c | tr -s \\" \\")\\" = \\" 4 new /notice/3\\" ] && [ \\"$(q kim /notice/3)\\" = \\"old /notice/3\\" ] && [ \\"$(q staff-7 /order/3)\\" = \\"old /order/3\\" ] && [ \\"$(q kim /)\\" = \\"old /\\" ]"]}, {"label": "새 서비스가 멈추면 옛 앱이 받는다", "cmd": ["sh", "-c", "cd /srv/lab; sh run.sh >/dev/null 2>&1 || exit 1\\nq() { curl -s -m 3 -H \\"x-user: $1\\" 127.0.0.1:8080$2; }\\npkill -f \\"fake.p[y] new\\"; sleep 2.5; r=\\"$(q staff-7 /notice/4)\\"; sh run.sh >/dev/null 2>&1; [ \\"$r\\" = \\"old /notice/4\\" ]"]}]', '[{"title": "HAProxy Configuration Manual: use_backend", "url": "https://docs.haproxy.org/2.4/configuration.html#4.2-use_backend"}, {"title": "Martin Fowler: StranglerFigApplication", "url": "https://martinfowler.com/bliki/StranglerFigApplication.html"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1981 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1981, 4, '견주기에서 0.5% 가 다르다', '손님에게 열기 전에, 같은 요청을 새 서비스에도 보내 옛 답과 견줬습니다. 0.5% 가 다릅니다. 살펴보니 **옛 앱의 버그**를 새 서비스가 고친 것이었습니다(보낸 시각이 9시간 어긋나 보이던 것). 어떻게 할까요?', '서비스를 옮기는 일과 동작을 바꾸는 일을 한꺼번에 하면, 문제가 생겼을 때 무엇 때문인지 알 수 있을까요?', NULL, NULL, '[]', 'choice', '["새 서비스가 맞으니 그대로 연다. 더 좋아지는 것이니 손님에게 따로 알릴 필요도 없고, 옮기는 김에 다른 버그도 함께 고친다", "옮기는 동안은 옛 동작에 맞추고, 다 옮긴 뒤에 버그 고치기를 따로 내보낸다", "옛 앱의 버그까지 똑같이 만들어 영원히 유지한다", "견주기를 끄고 연다. 0.5% 는 작은 차이다"]', 1, '한 번에 **하나만** 바꿉니다. 옮기는 동안 답이 같아야 "다르면 문제" 라는 신호를 믿을 수 있습니다. 버그 고치기는 옮긴 뒤에 따로 하면, 그 시각을 이미 9시간 빼서 쓰고 있던 앱이 있는지도 차분히 확인할 수 있습니다.

- 함께 바꾸면 신고가 들어왔을 때 옮긴 탓인지 고친 탓인지 가려야 합니다.
- 영원히 유지할 까닭은 없습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1981 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1981, 5, '떼어 낼 순서 정하기', '한 덩어리 앱에서 처음으로 하나를 떼어 냅니다. 첫 번째로 고르기 좋은 것의 조건을 채우세요.', '처음은 배우는 자리입니다. 실패해도 괜찮고, 묶인 것이 적은 것이 좋습니다.', NULL, NULL, '[]', 'fill', '["드물고", "잦고", "손님이 주문은 할 수 있고", "아무것도 할 수 없고", "따로 늘리거나 따로 배포하는 이득이 분명한", "코드가 가장 많이 줄어드는"]', NULL, '첫 서비스를 떼면서 배포, 감시, 호출 실패 다루기 같은 **바탕**을 처음 만들게 됩니다. 그래서 주문이나 결제처럼 중요한 것보다 알림이나 사진 변환이 좋습니다. 코드가 많이 줄어드는 것은 듣기 좋지만, 큰 것일수록 묶인 것도 많습니다.', '[0, 2, 4]', '다른 모듈과 함께 바뀌는 일이 {0}, 멈춰도 {1}, 떼어 냈을 때 {2} 것을 먼저 고른다.', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1981 AND order_index = 5);

ALTER TABLE quest ADD COLUMN IF NOT EXISTS code_editor JSON NULL;
UPDATE quest SET code_editor = '{"kind": "file", "files": ["/srv/lab/shop.cfg"], "runs": ["sh /srv/lab/run.sh", "curl -s -H \\"x-user: staff-1\\" 127.0.0.1:8080/notice", "curl -s -H \\"x-user: kim\\" 127.0.0.1:8080/notice"]}' WHERE quest_set_id = 1981 AND order_index = 3;
