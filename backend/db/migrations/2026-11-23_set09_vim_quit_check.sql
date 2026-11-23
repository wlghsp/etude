-- 세트 9 의 2번(저장하지 않고 Vim 종료하기)은 정답 상태(파일이 비어 있음)가 초기 상태와 같아 아무것도 하지 않아도 통과했다.
-- Vim 은 :q! 로 끝내도 ~/.viminfo 에 연 파일을 기록하므로, 그 기록에 /tmp/test.txt 가 있는지도 확인한다(1번에서 다른 파일을 연 기록으로는 통과하지 않는다).
-- 채점은 컨테이너 기본 사용자(root)로 실행되어 $HOME 은 터미널과 같은 /root 다. 여러 번 실행해도 같은 결과다.
UPDATE quest SET grade_cmd = '["sh", "-c", "! grep -q . /tmp/test.txt && grep -qs /tmp/test.txt $HOME/.viminfo"]'
WHERE quest_set_id = 9 AND order_index = 2;
