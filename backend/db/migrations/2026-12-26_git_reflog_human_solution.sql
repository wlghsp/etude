-- 세트 95 의 14번(지운 브랜치 되살리기) 화면 풀이를 사람이 하는 순서로 바꾼다. 검증용 정답은 backend/verify/set95.json 에 그대로 있다. 여러 번 실행해도 안전하다.
UPDATE quest SET solution = 'cd /tmp/lab/proj

# HEAD 가 움직인 기록에서 ''x work'' 커밋의 해시(맨 앞 글자)를 찾는다
git reflog

# 아래의 숫자와 이름은 예시다. 내 화면에 나온 값으로 바꿔서 친다
# 그 해시에 브랜치 이름을 다시 붙인다
git branch feature/x 3f2a1bc
git log --oneline feature/x

# 삭제한 브랜치의 커밋도 reflog 에 한동안 남아 있다 (가비지 컬렉션 전까지)'
WHERE quest_set_id = 95 AND order_index = 14;
