import mysql from 'mysql2/promise'

export const db = mysql.createPool({
    host: process.env.DB_HOST ?? 'localhost',
    port: Number(process.env.DB_PORT ?? 3306),
    user: process.env.DB_USER ?? 'root',
    password: process.env.DB_PASSWORD ?? 'root',
    database: process.env.DB_NAME ?? 'etude',
    // DB 의 DATETIME 은 UTC 로 기록된다(services/kst.ts). 백엔드 프로세스의 시간대(로컬 개발 PC 는 KST)와 상관없이 UTC 로 읽고 쓴다
    timezone: 'Z',
})