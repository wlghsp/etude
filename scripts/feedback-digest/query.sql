-- 매일 아침 피드백 정리용 읽기 전용 조회 (.github/workflows/feedback-digest.yml 이 운영 DB 에 넣는다).
-- 시각은 DB 시간대와 상관없이 UTC 로 내보낸다(createdAtUtc). 최근 8일 글과 아직 완료(done)가 아닌 글. 작성자는 이름만 내보내고 이메일은 내보내지 않는다.
SET SESSION group_concat_max_len = 16777216;
SET SESSION TRANSACTION READ ONLY;
START TRANSACTION READ ONLY;
SELECT COALESCE(JSON_ARRAYAGG(JSON_OBJECT(
  'id', f.id,
  'createdAtUtc', DATE_FORMAT(f.created_at - INTERVAL TIMESTAMPDIFF(SECOND, UTC_TIMESTAMP(), NOW()) SECOND, '%Y-%m-%dT%H:%i:%sZ'),
  'page', f.page,
  'status', f.status,
  'questSetId', f.quest_set_id,
  'questSetTitle', qs.title,
  'questId', f.quest_id,
  'questTitle', q.title,
  'userName', u.name,
  'body', f.body,
  'attachments', (SELECT COUNT(*) FROM feedback_attachment a WHERE a.feedback_id = f.id)
) ORDER BY f.id), '[]')
FROM feedback f
LEFT JOIN user u ON u.id = f.user_id
LEFT JOIN quest_set qs ON qs.id = f.quest_set_id
LEFT JOIN quest q ON q.id = f.quest_id
WHERE f.created_at >= NOW() - INTERVAL 8 DAY OR f.status <> 'done';
ROLLBACK;
