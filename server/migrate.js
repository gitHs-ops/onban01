'use strict';
/**
 * migrate.js — 기존 Food01 DB → 새 onban DB 데이터 이행 도구
 *
 * 사용 (PowerShell):
 *   # 1) 옛 스키마 확인 (읽기만, 안전)
 *   $env:SRC_URL="mysql://root:pw@old-proxy.rlwy.net:포트/railway"; node server/migrate.js --inspect
 *
 *   # 2) 실제 이행 (옛 SRC → 새 DST 로 복사)
 *   $env:SRC_URL="mysql://...(옛 Food01 공개 URL)"
 *   $env:DST_URL="mysql://...(새 onban 공개 URL)"
 *   node server/migrate.js --run
 *
 * 안전장치:
 *   - SRC(원본)은 SELECT만 — 절대 수정하지 않음
 *   - 양쪽 공통 컬럼만 복사(교집합) + 아래 ALIAS 로 이름 차이 흡수
 *   - PK 충돌 시 건너뜀(INSERT IGNORE). settings 는 덮어쓰기(UPSERT)
 */
const mysql = require('mysql2/promise');

const TABLES = ['settings', 'menus', 'daily_menus', 'customers', 'orders', 'access_log'];

// 옛 컬럼명(또는 변형) → 새 컬럼명. 양쪽 어느 쪽 이름이 와도 매칭되게 사용.
const ALIAS = {
  deviceid: 'device_id', deviceId: 'device_id',
  additionalrequest: 'additional_request', additionalRequest: 'additional_request',
  adminreply: 'admin_reply', adminReply: 'admin_reply',
  replyat: 'reply_at', replyAt: 'reply_at',
  addreqacked: 'addreq_acked', addreqAcked: 'addreq_acked',
  isreorder: 'is_reorder', isReorder: 'is_reorder',
  createdat: 'created_at', createdAt: 'created_at',
  imgurl: 'img_url', imgUrl: 'img_url',
  updatedat: 'updated_at', updatedAt: 'updated_at',
};

function connect(url, label) {
  if (!url) throw new Error(`${label} URL 미설정`);
  const u = new URL(url);
  return mysql.createConnection({
    host: u.hostname, port: Number(u.port || 3306),
    user: decodeURIComponent(u.username), password: decodeURIComponent(u.password),
    database: u.pathname.replace(/^\//, '') || 'railway',
    timezone: '+09:00', dateStrings: ['DATE'], charset: 'utf8mb4_general_ci',
    multipleStatements: false,
  });
}

async function columnsOf(conn, table) {
  try {
    const [rows] = await conn.query('SHOW COLUMNS FROM ??', [table]);
    return rows.map(r => r.Field);
  } catch (_) { return []; }   // 테이블 없으면 빈 배열
}

function norm(name) { return name.toLowerCase().replace(/_/g, ''); }

/* SRC 컬럼 → DST 컬럼 매핑 (이름 정규화 + ALIAS) */
function mapColumns(srcCols, dstCols) {
  const dstByNorm = {}; dstCols.forEach(c => { dstByNorm[norm(c)] = c; });
  const pairs = []; // {src, dst}
  for (const s of srcCols) {
    const aliased = ALIAS[s] || ALIAS[norm(s)] || s;
    const dst = dstByNorm[norm(aliased)] || dstByNorm[norm(s)];
    if (dst) pairs.push({ src: s, dst });
  }
  return pairs;
}

async function inspect() {
  const src = await connect(process.env.SRC_URL, 'SRC');
  const [tbls] = await src.query('SHOW TABLES');
  const key = Object.keys(tbls[0] || {})[0];
  console.log('=== SRC(Food01) 테이블 ===');
  for (const row of tbls) {
    const t = row[key];
    const cols = await columnsOf(src, t);
    const [[{ c }]] = await src.query(`SELECT COUNT(*) c FROM \`${t}\``);
    console.log(`\n[${t}] rows=${c}\n  columns: ${cols.join(', ')}`);
  }
  await src.end();
}

async function run() {
  const src = await connect(process.env.SRC_URL, 'SRC');
  const dst = await connect(process.env.DST_URL, 'DST');
  console.log('=== 이행 시작 (SRC 읽기 전용) ===');
  for (const t of TABLES) {
    const srcCols = await columnsOf(src, t);
    const dstCols = await columnsOf(dst, t);
    if (!srcCols.length) { console.log(`[${t}] SRC 없음 — 건너뜀`); continue; }
    if (!dstCols.length) { console.log(`[${t}] DST 없음 — 새 서버를 먼저 한 번 기동해 스키마 생성하세요`); continue; }

    const pairs = mapColumns(srcCols, dstCols);
    if (!pairs.length) { console.log(`[${t}] 매칭 컬럼 없음 — 건너뜀`); continue; }

    const [rows] = await src.query(`SELECT * FROM \`${t}\``);
    if (!rows.length) { console.log(`[${t}] 0건`); continue; }

    const dstColList = pairs.map(p => `\`${p.dst}\``).join(',');
    const place = pairs.map(() => '?').join(',');
    const verb = t === 'settings' ? 'INSERT' : 'INSERT IGNORE';
    const upsert = t === 'settings' ? ' ON DUPLICATE KEY UPDATE v=VALUES(v)' : '';

    let ok = 0;
    for (const r of rows) {
      const vals = pairs.map(p => {
        let v = r[p.src];
        if (v && typeof v === 'object' && !(v instanceof Date)) v = JSON.stringify(v); // JSON 컬럼
        return v;
      });
      try {
        await dst.query(`${verb} INTO \`${t}\` (${dstColList}) VALUES (${place})${upsert}`, vals);
        ok++;
      } catch (e) { console.log(`  ! ${t} 행 실패: ${e.message}`); }
    }
    console.log(`[${t}] ${ok}/${rows.length} 복사  (컬럼: ${pairs.map(p => p.src + '→' + p.dst).join(', ')})`);
  }
  await src.end(); await dst.end();
  console.log('=== 이행 완료 ===');
}

const mode = process.argv[2];
(mode === '--run' ? run() : inspect())
  .catch(e => { console.error('실패:', e.message); process.exit(1); });
