// 날짜 경계는 한국 시간(KST, UTC+9, 서머타임 없음)으로 센다. docs/specs/spec_progress_dashboard.md "오늘의 목표와 이달의 도전"
// DB 는 UTC 로 기록한다(운영 DB system_time_zone=UTC, 기록은 CURRENT_TIMESTAMP, 2026-11-24 확인). DB 시간대를 바꾸면 이 전제를 다시 본다.
// "오늘", 연속 학습일, 주간·월간, 시간대 배지의 날짜·시각은 모두 이 파일의 식을 쓴다.

/** 지금의 한국 시각 (SQL 식) */
export const KST_NOW = '(NOW() + INTERVAL 9 HOUR)'
/** 열 값의 한국 시각 (SQL 식) */
export const kst = (col: string) => `(${col} + INTERVAL 9 HOUR)`
/** 오늘의 한국 날짜 'YYYY-MM-DD' (SQL 식) */
export const KST_TODAY = `DATE_FORMAT(${KST_NOW}, '%Y-%m-%d')`
/** 열 값의 한국 날짜 'YYYY-MM-DD' (SQL 식) */
export const kstDay = (col: string) => `DATE_FORMAT(${kst(col)}, '%Y-%m-%d')`
