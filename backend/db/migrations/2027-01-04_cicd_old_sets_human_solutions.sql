-- 배포 파이프라인의 옛 세트 93, 116 실습 2문제의 화면 풀이를 사람이 하는 순서로 바꾼다. 채점과 준비는 그대로다. 여러 번 실행해도 안전하다.
UPDATE quest SET solution = '# 폴더마다 전체 크기를 본다. 가장 큰 숫자가 맨 아래에 온다
du -s /tmp/lab/jenkins_home/jobs/* | sort -n
echo batch > /tmp/lab/biggest.txt

# du -s : 폴더 전체 크기, sort -n : 숫자 크기순' WHERE quest_set_id = 93 AND order_index = 9;
UPDATE quest SET solution = '# 처음 나온 ERROR 줄과, 그 바로 앞의 stage 줄을 눈으로 찾는다
grep -n -E ''stage|ERROR'' /tmp/build.log

# -m1 은 처음 나온 한 줄에서 멈춘다
grep -m1 ERROR /tmp/build.log > /tmp/cause.txt
grep ''(Test)'' /tmp/build.log > /tmp/stage.txt
cat /tmp/cause.txt /tmp/stage.txt

# 뒤에 나온 ERROR 는 앞 실패의 결과인 경우가 많다. 가장 먼저 나온 ERROR 가 원인이다' WHERE quest_set_id = 116 AND order_index = 4;
