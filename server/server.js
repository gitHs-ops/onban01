'use strict';
/**
 * 온반(Onban) 주문 시스템 — API 서버
 * Express REST API + SSE 브로드캐스트 + MySQL 풀 + 스키마 자동생성/마이그레이션
 * 설계서 §4 (DB), §5 (REST API), §8 (비기능) 기준.
 */
require('dotenv').config();
const path = require('path');
const express = require('express');
const cors = require('cors');
const mysql = require('mysql2/promise');

const PORT = process.env.PORT || 3000;
const ROOT = path.join(__dirname, '..');

/* ───────────────────────── MySQL 풀 ───────────────────────── */
// MYSQL_URL(Railway 등) 우선, 없으면 개별 변수. 옵션은 항상 동일하게 적용.
function buildDbConfig() {
  const base = {
    waitForConnections: true,
    connectionLimit: 10,            // §8 성능: 풀 limit 10
    queueLimit: 0,
    timezone: '+09:00',             // §5.2 KST 보정
    dateStrings: ['DATE'],
    charset: 'utf8mb4_general_ci',
  };
  // MYSQL_URL(표준) 또는 MYSQLURL(구 Food01 호환) 둘 다 허용
  const dbUrl = process.env.MYSQL_URL || process.env.MYSQLURL;
  if (dbUrl) {
    const u = new URL(dbUrl);
    return {
      ...base,
      host: u.hostname,
      port: Number(u.port || 3306),
      user: decodeURIComponent(u.username),
      password: decodeURIComponent(u.password),
      database: u.pathname.replace(/^\//, '') || 'railway',
    };
  }
  return {
    ...base,
    host: process.env.DB_HOST || 'localhost',
    port: Number(process.env.DB_PORT || 3306),
    user: process.env.DB_USER || 'root',
    password: process.env.DB_PASSWORD || '',
    database: process.env.DB_NAME || 'onban',
  };
}

const pool = mysql.createPool(buildDbConfig());

/* KST(+9h) 보정 타임스탬프 — DATETIME 저장용 */
function toTS(d = new Date()) {
  const k = new Date(d.getTime() + 9 * 3600 * 1000);
  return k.toISOString().slice(0, 19).replace('T', ' ');
}

/* 멱등 ALTER — 이미 존재하면 무시 (catch noop) */
async function addColumn(table, ddl) {
  try { await pool.query(`ALTER TABLE ${table} ADD COLUMN ${ddl}`); }
  catch (e) { /* noop: Duplicate column */ }
}

async function initDB() {
  await pool.query(`CREATE TABLE IF NOT EXISTS orders (
    id VARCHAR(100) PRIMARY KEY,
    date DATE,
    time VARCHAR(20),
    name VARCHAR(100),
    phone VARCHAR(40),
    addr VARCHAR(500),
    memo VARCHAR(1000),
    items JSON,
    total INT,
    status VARCHAR(30) DEFAULT 'pending',
    admin_reply TEXT,
    reply_at DATETIME,
    additional_request TEXT,
    addreq_acked TINYINT(1) DEFAULT 0,
    is_reorder TINYINT(1) DEFAULT 0,
    device_id VARCHAR(64),
    created_at DATETIME
  ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4`);

  await pool.query(`CREATE TABLE IF NOT EXISTS daily_menus (
    id INT PRIMARY KEY AUTO_INCREMENT,
    date DATE,
    name VARCHAR(200),
    cat VARCHAR(50),
    price DECIMAL(6,1),
    stock INT DEFAULT 0,
    child TINYINT(1) DEFAULT 0,
    img_url VARCHAR(1000),
    INDEX idx_date (date)
  ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4`);

  await pool.query(`CREATE TABLE IF NOT EXISTS menus (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(200) UNIQUE,
    cat VARCHAR(50),
    price DECIMAL(6,1),
    stock INT DEFAULT 0,
    child TINYINT(1) DEFAULT 0,
    img_url VARCHAR(1000),
    count INT DEFAULT 0,
    updated_at BIGINT
  ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4`);

  await pool.query(`CREATE TABLE IF NOT EXISTS customers (
    id INT PRIMARY KEY AUTO_INCREMENT,
    date DATE,
    name VARCHAR(100),
    phone VARCHAR(40),
    addr VARCHAR(500),
    memo VARCHAR(1000),
    created_at DATETIME
  ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4`);

  await pool.query(`CREATE TABLE IF NOT EXISTS settings (
    k VARCHAR(100) PRIMARY KEY,
    v TEXT
  ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4`);

  await pool.query(`CREATE TABLE IF NOT EXISTS access_log (
    id INT PRIMARY KEY AUTO_INCREMENT,
    created_at DATETIME,
    ip VARCHAR(64),
    ref VARCHAR(500),
    page VARCHAR(200)
  ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4`);

  // 멱등 마이그레이션 (신규 컬럼 추가 시 여기에 누적)
  await addColumn('orders', 'addreq_acked TINYINT(1) DEFAULT 0');
  await addColumn('orders', 'is_reorder TINYINT(1) DEFAULT 0');
  await addColumn('orders', 'device_id VARCHAR(64)');

  // 기본 설정 시드
  const defaults = {
    smsEnabled: 'true',
    alimtalkEnabled: 'true',
    banks: JSON.stringify([{ bank: '国民銀行', holder: 'オンバン', account: '000000-00-000000' }]),
    adminPhone: process.env.ADMIN_PHONE || '',
  };
  for (const [k, v] of Object.entries(defaults)) {
    await pool.query('INSERT IGNORE INTO settings (k, v) VALUES (?, ?)', [k, v]);
  }
  console.log('[DB] schema ready');
}

/* ───────────────────────── SSE ───────────────────────── */
const sseClients = new Set();
function broadcast(type, payload = {}) {
  const data = `data: ${JSON.stringify({ type, payload, ts: Date.now() })}\n\n`;
  for (const res of sseClients) {
    try { res.write(data); } catch (_) { /* dropped */ }
  }
}

/* ───────────────────────── App ───────────────────────── */
const app = express();
app.use(cors());
app.use(express.json({ limit: '10mb' }));
app.use(express.static(ROOT));

const ok = (res, data = {}) => res.json({ success: true, ...data });
const fail = (res, error, code = 500) => res.status(code).json({ success: false, error: String(error) });

/* SSE 구독 */
app.get('/api/events', (req, res) => {
  res.set({
    'Content-Type': 'text/event-stream',
    'Cache-Control': 'no-cache',
    Connection: 'keep-alive',
    'X-Accel-Buffering': 'no',
  });
  res.flushHeaders?.();
  res.write('retry: 5000\n\n');           // §8 SSE 자동재접속 5s
  sseClients.add(res);
  const ping = setInterval(() => { try { res.write(': ping\n\n'); } catch (_) {} }, 25000);
  req.on('close', () => { clearInterval(ping); sseClients.delete(res); });
});

app.get('/health', (req, res) => ok(res, { time: toTS(), clients: sseClients.size }));

/* ───────── 메뉴 (마스터) ───────── */
app.get('/api/menu/all', async (req, res) => {
  try {
    const [rows] = await pool.query('SELECT * FROM menus ORDER BY count DESC, name ASC');
    ok(res, { menus: rows });
  } catch (e) { fail(res, e); }
});

app.post('/api/menu/all', async (req, res) => {
  const list = Array.isArray(req.body.menus) ? req.body.menus : [];
  const conn = await pool.getConnection();
  try {
    await conn.beginTransaction();
    for (const m of list) {
      await conn.query(
        `INSERT INTO menus (name, cat, price, stock, child, img_url, count, updated_at)
         VALUES (?,?,?,?,?,?,?,?)
         ON DUPLICATE KEY UPDATE cat=VALUES(cat), price=VALUES(price), child=VALUES(child),
           img_url=VALUES(img_url), count=VALUES(count), updated_at=VALUES(updated_at)`,
        [m.name, m.cat || '', m.price || 0, m.stock || 0, m.child ? 1 : 0,
         m.img_url || '', m.count || 0, Date.now()]
      );
    }
    await conn.commit();
    broadcast('menu', { scope: 'all' });
    ok(res);
  } catch (e) { await conn.rollback(); fail(res, e); }
  finally { conn.release(); }
});

/* ───────── 날짜 / 일별 메뉴 ───────── */
app.get('/api/dates', async (req, res) => {
  try {
    const [rows] = await pool.query('SELECT DISTINCT date FROM daily_menus ORDER BY date DESC');
    ok(res, { dates: rows.map(r => r.date) });
  } catch (e) { fail(res, e); }
});

app.get('/api/menu/:date', async (req, res) => {
  try {
    const [rows] = await pool.query(
      'SELECT * FROM daily_menus WHERE date=? ORDER BY cat ASC, name ASC', [req.params.date]);
    ok(res, { date: req.params.date, menus: rows });
  } catch (e) { fail(res, e); }
});

app.post('/api/menu/daily', async (req, res) => {
  const { date, menus } = req.body;
  if (!date) return fail(res, 'date required', 400);
  const list = Array.isArray(menus) ? menus : [];
  const conn = await pool.getConnection();
  try {
    await conn.beginTransaction();
    await conn.query('DELETE FROM daily_menus WHERE date=?', [date]);
    for (const m of list) {
      await conn.query(
        `INSERT INTO daily_menus (date, name, cat, price, stock, child, img_url)
         VALUES (?,?,?,?,?,?,?)`,
        [date, m.name, m.cat || '', m.price || 0, m.stock || 0, m.child ? 1 : 0, m.img_url || '']);
      // 마스터 사전에도 반영
      await conn.query(
        `INSERT INTO menus (name, cat, price, stock, child, img_url, count, updated_at)
         VALUES (?,?,?,?,?,?,1,?)
         ON DUPLICATE KEY UPDATE cat=VALUES(cat), price=VALUES(price), child=VALUES(child),
           img_url=VALUES(img_url), count=count+1, updated_at=VALUES(updated_at)`,
        [m.name, m.cat || '', m.price || 0, m.stock || 0, m.child ? 1 : 0, m.img_url || '', Date.now()]);
    }
    await conn.commit();
    broadcast('menu', { scope: 'daily', date });
    ok(res);
  } catch (e) { await conn.rollback(); fail(res, e); }
  finally { conn.release(); }
});

app.put('/api/menu/:date/stock', async (req, res) => {
  const { name, stock } = req.body;
  try {
    await pool.query('UPDATE daily_menus SET stock=? WHERE date=? AND name=?',
      [stock, req.params.date, name]);
    broadcast('menu', { scope: 'stock', date: req.params.date });
    ok(res);
  } catch (e) { fail(res, e); }
});

app.post('/api/menu/:date/stock-adjust', async (req, res) => {
  const { name, delta } = req.body;
  try {
    await pool.query('UPDATE daily_menus SET stock = GREATEST(0, stock + ?) WHERE date=? AND name=?',
      [Number(delta) || 0, req.params.date, name]);
    const [[row]] = await pool.query('SELECT stock FROM daily_menus WHERE date=? AND name=?',
      [req.params.date, name]);
    broadcast('menu', { scope: 'stock', date: req.params.date });
    ok(res, { stock: row ? row.stock : null });
  } catch (e) { fail(res, e); }
});

/* ───────── 주문 ───────── */
app.get('/api/orders', async (req, res) => {
  const { date, phone, name, deviceId } = req.query;
  const where = [], params = [];
  if (date) { where.push('date=?'); params.push(date); }
  if (phone) { where.push('phone=?'); params.push(phone); }
  if (name) { where.push('name=?'); params.push(name); }
  if (deviceId) { where.push('device_id=?'); params.push(deviceId); }
  const sql = 'SELECT * FROM orders' +
    (where.length ? ' WHERE ' + where.join(' AND ') : '') +
    ' ORDER BY created_at DESC';
  try {
    const [rows] = await pool.query(sql, params);
    for (const r of rows) { if (typeof r.items === 'string') { try { r.items = JSON.parse(r.items); } catch (_) {} } }
    ok(res, { orders: rows });
  } catch (e) { fail(res, e); }
});

app.post('/api/orders', async (req, res) => {
  const b = req.body || {};
  const items = Array.isArray(b.items) ? b.items : [];
  if (!items.length) return fail(res, 'items required', 400);

  const conn = await pool.getConnection();
  try {
    await conn.beginTransaction();
    const date = b.date;
    const soldOut = [];

    // 트랜잭션 재고 引当 (오버셀 방지) — 행 잠금
    for (const it of items) {
      const [[m]] = await conn.query(
        'SELECT stock FROM daily_menus WHERE date=? AND name=? FOR UPDATE', [date, it.name]);
      if (!m || m.stock < it.qty) { soldOut.push(it.name); }
    }
    if (soldOut.length) {
      await conn.rollback();
      return res.json({ success: false, soldOut });   // §3.1 예외: 품절 모달
    }
    for (const it of items) {
      await conn.query('UPDATE daily_menus SET stock = stock - ? WHERE date=? AND name=?',
        [it.qty, date, it.name]);
    }

    const id = b.id || ('ORD' + Date.now());
    const now = toTS();
    await conn.query(
      `INSERT INTO orders (id, date, time, name, phone, addr, memo, items, total,
         status, additional_request, addreq_acked, is_reorder, device_id, created_at)
       VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)`,
      [id, date, b.time || now.slice(11, 16), b.name || '', b.phone || '', b.addr || '',
       b.memo || '', JSON.stringify(items), b.total || 0, 'pending',
       b.additionalRequest || '', 0, b.isReorder ? 1 : 0, b.deviceId || '', now]);

    await conn.commit();
    broadcast('order_new', { id });
    ok(res, { id });
  } catch (e) { await conn.rollback(); fail(res, e); }
  finally { conn.release(); }
});

app.put('/api/orders/:id/status', async (req, res) => {
  const { status } = req.body;
  const conn = await pool.getConnection();
  try {
    await conn.beginTransaction();
    // 취소 시 재고 복원
    if (status === 'cancelled') {
      const [[o]] = await conn.query('SELECT date, items, status FROM orders WHERE id=? FOR UPDATE',
        [req.params.id]);
      if (o && o.status !== 'cancelled') {
        let items = o.items; if (typeof items === 'string') { try { items = JSON.parse(items); } catch (_) { items = []; } }
        for (const it of (items || [])) {
          await conn.query('UPDATE daily_menus SET stock = stock + ? WHERE date=? AND name=?',
            [it.qty, o.date, it.name]);
        }
      }
    }
    await conn.query('UPDATE orders SET status=? WHERE id=?', [status, req.params.id]);
    await conn.commit();
    broadcast('order_status', { id: req.params.id, status });
    ok(res);
  } catch (e) { await conn.rollback(); fail(res, e); }
  finally { conn.release(); }
});

app.put('/api/orders/:id/request', async (req, res) => {
  try {
    await pool.query('UPDATE orders SET additional_request=?, addreq_acked=0 WHERE id=?',
      [req.body.additionalRequest || '', req.params.id]);
    broadcast('order_memo', { id: req.params.id, kind: 'request' });
    ok(res);
  } catch (e) { fail(res, e); }
});

app.put('/api/orders/:id/memo', async (req, res) => {
  try {
    await pool.query('UPDATE orders SET memo=? WHERE id=?', [req.body.memo || '', req.params.id]);
    broadcast('order_memo', { id: req.params.id, kind: 'memo' });
    ok(res);
  } catch (e) { fail(res, e); }
});

app.put('/api/orders/:id/addreq-ack', async (req, res) => {
  try {
    await pool.query('UPDATE orders SET addreq_acked=1 WHERE id=?', [req.params.id]);
    broadcast('order_memo', { id: req.params.id, kind: 'ack' });
    ok(res);
  } catch (e) { fail(res, e); }
});

app.put('/api/orders/:id/reply', async (req, res) => {
  try {
    await pool.query('UPDATE orders SET admin_reply=?, reply_at=?, addreq_acked=1 WHERE id=?',
      [req.body.reply || '', toTS(), req.params.id]);
    broadcast('order_reply', { id: req.params.id });
    ok(res);
  } catch (e) { fail(res, e); }
});

app.delete('/api/orders/:id', async (req, res) => {
  try {
    await pool.query('DELETE FROM orders WHERE id=?', [req.params.id]);
    broadcast('order_status', { id: req.params.id, status: 'deleted' });
    ok(res);
  } catch (e) { fail(res, e); }
});

/* ───────── 고객 정보 ───────── */
app.post('/api/customers', async (req, res) => {
  const b = req.body || {};
  try {
    await pool.query(
      'INSERT INTO customers (date, name, phone, addr, memo, created_at) VALUES (?,?,?,?,?,?)',
      [b.date || null, b.name || '', b.phone || '', b.addr || '', b.memo || '', toTS()]);
    ok(res);
  } catch (e) { fail(res, e); }
});

/* ───────── 설정 ───────── */
app.get('/api/settings', async (req, res) => {
  try {
    const [rows] = await pool.query('SELECT k, v FROM settings');
    const out = {};
    for (const r of rows) { try { out[r.k] = JSON.parse(r.v); } catch (_) { out[r.k] = r.v; } }
    ok(res, { settings: out });
  } catch (e) { fail(res, e); }
});

app.post('/api/settings', async (req, res) => {
  const s = req.body.settings || req.body || {};
  try {
    for (const [k, v] of Object.entries(s)) {
      const val = typeof v === 'string' ? v : JSON.stringify(v);
      await pool.query('INSERT INTO settings (k, v) VALUES (?, ?) ON DUPLICATE KEY UPDATE v=VALUES(v)',
        [k, val]);
    }
    broadcast('settings', {});
    ok(res);
  } catch (e) { fail(res, e); }
});

/* ───────── 접근 로그 ───────── */
app.post('/api/log', async (req, res) => {
  const b = req.body || {};
  try {
    const ip = (req.headers['x-forwarded-for'] || req.socket.remoteAddress || '').toString().split(',')[0].trim();
    await pool.query('INSERT INTO access_log (created_at, ip, ref, page) VALUES (?,?,?,?)',
      [toTS(), ip, b.ref || '', b.page || '']);
    ok(res);
  } catch (e) { fail(res, e); }
});

/* 관리자 PW 확인 (포털 게이트용) */
app.post('/api/admin/auth', (req, res) => {
  const pw = (req.body && req.body.pw) || '';
  if (pw && pw === (process.env.ADMIN_PW || 'onban1234')) return ok(res);
  return fail(res, 'invalid', 401);
});

/* ───────────────────────── 부팅 ───────────────────────── */
initDB()
  .then(() => app.listen(PORT, () => console.log(`[온반] http://localhost:${PORT}`)))
  .catch(err => { console.error('[DB] init failed:', err.message); process.exit(1); });
