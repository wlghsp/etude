-- 일회성 읽기 전용 조회 (2026-12-07, 학습자 한 명 기록 분석). master 에는 올리지 않는다. 이메일은 내보내지 않는다. DB 시각은 UTC.
SET SESSION group_concat_max_len = 67108864;
SET SESSION TRANSACTION READ ONLY;
START TRANSACTION READ ONLY;
SET @uid := (SELECT MIN(id) FROM user WHERE name = '조준범');
SELECT JSON_ARRAY(JSON_OBJECT(
 'now', DATE_FORMAT(NOW(), '%Y-%m-%d %H:%i:%s'),
 'matches', (SELECT JSON_ARRAYAGG(JSON_OBJECT('id', id, 'name', name, 'role', role)) FROM user WHERE name LIKE '%준범%'),
 'user', (SELECT JSON_OBJECT('id', id, 'name', name, 'role', role, 'createdAt', created_at, 'pwChangedAt', password_changed_at) FROM user WHERE id = @uid),
 'logins', (SELECT JSON_ARRAYAGG(DATE_FORMAT(logged_in_at, '%Y-%m-%d %H:%i:%s')) FROM login_event WHERE user_id = @uid),
 'attemptTimes', (SELECT JSON_ARRAYAGG(JSON_ARRAY(DATE_FORMAT(a.attempted_at, '%Y-%m-%d %H:%i:%s'), a.quest_id, a.quest_set_id, a.passed, a.elapsed_sec, a.session_id, q.kind, a.hint_used, a.solution_used)) FROM quest_attempt a LEFT JOIN quest q ON q.id = a.quest_id WHERE a.user_id = @uid),
 'aids', (SELECT JSON_ARRAYAGG(JSON_ARRAY(DATE_FORMAT(used_at, '%Y-%m-%d %H:%i:%s'), quest_id, quest_set_id, kind, session_id)) FROM quest_aid WHERE user_id = @uid),
 'pastes', (SELECT JSON_ARRAYAGG(JSON_ARRAY(DATE_FORMAT(pasted_at, '%Y-%m-%d %H:%i:%s'), quest_id, quest_set_id, chars)) FROM terminal_paste WHERE user_id = @uid),
 'feedback', (SELECT JSON_ARRAYAGG(JSON_OBJECT('at', DATE_FORMAT(created_at, '%Y-%m-%d %H:%i:%s'), 'set', quest_set_id, 'body', body)) FROM feedback WHERE user_id = @uid),
 'comments', (SELECT COUNT(*) FROM feed_comment WHERE user_id = @uid),
 'likes', (SELECT COUNT(*) FROM feed_like WHERE user_id = @uid),
 'sets', (SELECT JSON_ARRAYAGG(JSON_OBJECT('id', s.id, 'title', s.title, 'cat', s.category, 'adv', s.is_advanced, 'n', (SELECT COUNT(*) FROM quest q WHERE q.quest_set_id = s.id),
            'term', (SELECT COUNT(*) FROM quest q WHERE q.quest_set_id = s.id AND q.kind = 'terminal'), 'choice', (SELECT COUNT(*) FROM quest q WHERE q.quest_set_id = s.id AND q.kind = 'choice')))
          FROM quest_set s WHERE s.id IN (SELECT quest_set_id FROM set_completion WHERE user_id = @uid UNION SELECT quest_set_id FROM quest_attempt WHERE user_id = @uid)),
 'completions', (SELECT JSON_ARRAYAGG(JSON_OBJECT(
     'uid', c.user_id, 'id', c.id, 'set', c.quest_set_id, 'at', DATE_FORMAT(c.completed_at, '%Y-%m-%d %H:%i:%s'),
     'day', DATE_FORMAT(c.completed_at + INTERVAL 9 HOUR, '%Y-%m-%d'), 'qc', c.quest_count, 'hf', c.hint_free_count, 'sf', c.solution_free_count, 'sec', c.total_seconds,
     'tc', COALESCE(c.terminal_count, LEAST(c.quest_count, (SELECT COUNT(*) FROM quest tq WHERE tq.quest_set_id = c.quest_set_id AND tq.kind = 'terminal'))),
     'cc', COALESCE(c.choice_count, LEAST(c.quest_count - COALESCE(c.terminal_count, LEAST(c.quest_count, (SELECT COUNT(*) FROM quest tq WHERE tq.quest_set_id = c.quest_set_id AND tq.kind = 'terminal'))), (SELECT COUNT(*) FROM quest cq WHERE cq.quest_set_id = c.quest_set_id AND cq.kind = 'choice'))),
     'w', COALESCE((SELECT w.xp_weight FROM quest_set ws JOIN category_xp_weight w ON w.category = ws.category WHERE ws.id = c.quest_set_id), 1),
     'adv', (SELECT aqs.is_advanced FROM quest_set aqs WHERE aqs.id = c.quest_set_id),
     'cat', (SELECT cs.category FROM quest_set cs WHERE cs.id = c.quest_set_id),
     'qs', (SELECT JSON_ARRAYAGG(JSON_OBJECT('k', COALESCE(d.kind, q.kind), 'w', IF(COALESCE(d.wrong, d.attempts > 1), 1, 0), 's', IF(COALESCE(d.h, 0) OR COALESCE(d.s, 0), 0, 1), 'x', IF(d.wrong IS NULL, 0, 1)))
       FROM JSON_TABLE(IF(JSON_VALID(c.detail), c.detail, '[]'), '$[*]' COLUMNS (qid INT PATH '$.questId', kind VARCHAR(10) PATH '$.kind', attempts INT PATH '$.attempts',
         wrong BOOLEAN PATH '$.wrong', h BOOLEAN PATH '$.hintUsed', s BOOLEAN PATH '$.solutionUsed')) AS d LEFT JOIN quest q ON q.id = d.qid),
     'ft', COALESCE(c.first_try_count, IF(JSON_VALID(c.detail), (SELECT COUNT(*) FROM JSON_TABLE(c.detail, '$[*]' COLUMNS (attempts INT PATH '$.attempts')) AS ft WHERE ft.attempts = 1), 0)),
     'firstAttempt', (SELECT DATE_FORMAT(MIN(a.attempted_at), '%Y-%m-%d %H:%i:%s') FROM quest_attempt a WHERE a.user_id = c.user_id AND a.quest_set_id = c.quest_set_id AND a.session_id = c.session_id),
     'detail', IF(c.user_id = @uid AND JSON_VALID(c.detail), JSON_EXTRACT(c.detail, '$'), NULL)
   ) ORDER BY c.id) FROM set_completion c JOIN user u ON u.id = c.user_id WHERE u.role = 'member'),
 'members', (SELECT JSON_ARRAYAGG(JSON_OBJECT('id', u.id, 'name', u.name,
     'attempts', (SELECT COUNT(*) FROM quest_attempt a WHERE a.user_id = u.id),
     'aids', (SELECT COUNT(*) FROM quest_aid d WHERE d.user_id = u.id),
     'sol', (SELECT COUNT(*) FROM quest_aid d WHERE d.user_id = u.id AND d.kind = 'solution'),
     'pastes', (SELECT COUNT(*) FROM terminal_paste p WHERE p.user_id = u.id),
     'logins', (SELECT COUNT(*) FROM login_event l WHERE l.user_id = u.id))) FROM user u WHERE u.role = 'member')
));
ROLLBACK;
