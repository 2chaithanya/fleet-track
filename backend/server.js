/**
 * FleetTrack Backend — Smart DB: SQLite locally, PostgreSQL on cloud
 * AUTO-DETECTS which DB to use:
 *   If DATABASE_URL env var is set → PostgreSQL (Render/Railway/Neon)
 *   Otherwise                      → SQLite file (local, zero setup)
 *
 * LOCAL: cd backend && npm install && node server.js  → http://localhost:3001
 * RENDER: Create free PostgreSQL, set DATABASE_URL, deploy — done!
 */

const express   = require('express');
const cors      = require('cors');
const path      = require('path');
const fs        = require('fs');
const { v4: uuidv4 } = require('uuid');

const app  = express();
const PORT = process.env.PORT || 3001;

app.use(cors());
app.use(express.json({ limit: '20mb' }));
app.use(express.urlencoded({ extended: true, limit: '20mb' }));

const FRONTEND = path.join(__dirname, '..', 'frontend', 'public');
app.use(express.static(FRONTEND));

// Night shift: 10 PM (22:00) to 5:59 AM
const NIGHT_START = 22, NIGHT_END = 6;

function detectNightShift(timeStr) {
  if (!timeStr) return false;
  try {
    const m = timeStr.trim().match(/(\d+):(\d+):\d+\s*(AM|PM)/i);
    if (!m) return false;
    let h = parseInt(m[1], 10);
    const ap = m[3].toUpperCase();
    if (ap === 'PM' && h !== 12) h += 12;
    if (ap === 'AM' && h === 12) h = 0;
    return h >= NIGHT_START || h < NIGHT_END;
  } catch (_) { return false; }
}

// ── DB setup ───────────────────────────────────────────────────────────────
const USE_PG = !!process.env.DATABASE_URL;
let pgPool, sqliteDb, SQLITE_DB_PATH;

async function dbInit() {
  if (USE_PG) {
    console.log('☁️  Using PostgreSQL (cloud mode)');
    const { Pool } = require('pg');
    pgPool = new Pool({
      connectionString: process.env.DATABASE_URL,
      ssl: process.env.DATABASE_URL.includes('localhost') ? false : { rejectUnauthorized: false }
    });
    const c = await pgPool.connect();
    try {
      await c.query(`
        CREATE TABLE IF NOT EXISTS drivers (
          id TEXT PRIMARY KEY, name TEXT NOT NULL,
          "empId" TEXT NOT NULL UNIQUE, "defaultRoute" TEXT DEFAULT '',
          phone TEXT DEFAULT '', photo TEXT DEFAULT '', "createdAt" TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS attendance (
          id TEXT PRIMARY KEY, "empId" TEXT NOT NULL, name TEXT NOT NULL,
          "dateISO" TEXT NOT NULL, "dateLabel" TEXT NOT NULL, timestamp TEXT NOT NULL,
          "loginTime" TEXT NOT NULL, "logoutTime" TEXT DEFAULT '',
          "logoutDate" TEXT DEFAULT '', "logoutLocation" TEXT DEFAULT '',
          "busNo" TEXT DEFAULT '', location TEXT DEFAULT '',
          lat TEXT DEFAULT '', lng TEXT DEFAULT '',
          status TEXT DEFAULT \'Present\', "nightShift" INTEGER DEFAULT 0,
          "formSubmittedAt" TEXT DEFAULT '', "formSubmittedBy" TEXT DEFAULT '',
          "signatureData" TEXT DEFAULT '', "signedAt" TEXT DEFAULT ''
        );
        ALTER TABLE attendance ADD COLUMN IF NOT EXISTS "formSubmittedAt" TEXT DEFAULT '';
        ALTER TABLE attendance ADD COLUMN IF NOT EXISTS "formSubmittedBy" TEXT DEFAULT '';
        ALTER TABLE attendance ADD COLUMN IF NOT EXISTS "signatureData" TEXT DEFAULT '';
        ALTER TABLE attendance ADD COLUMN IF NOT EXISTS "signedAt" TEXT DEFAULT '';
        ALTER TABLE attendance ADD COLUMN IF NOT EXISTS "quizAnswers" TEXT DEFAULT '';
        CREATE TABLE IF NOT EXISTS admins (
          id TEXT PRIMARY KEY,
          pass TEXT NOT NULL
        );
        INSERT INTO admins(id,pass) VALUES
          ('ADMIN-001','admin123'),('ADMIN-002','admin456'),
          ('ADMIN-003','admin789'),('ADMIN-004','admin012'),
          ('ADMIN-005','admin234')
        ON CONFLICT(id) DO NOTHING;
      `);
    } finally { c.release(); }
  } else {
    console.log('💾 Using SQLite (local mode)');
    const DATA_DIR = path.join(__dirname, 'data');
    if (!fs.existsSync(DATA_DIR)) fs.mkdirSync(DATA_DIR, { recursive: true });
    SQLITE_DB_PATH = path.join(DATA_DIR, 'fleettrack.db');
    const SQL = await require('sql.js')();
    sqliteDb = fs.existsSync(SQLITE_DB_PATH)
      ? new SQL.Database(fs.readFileSync(SQLITE_DB_PATH))
      : new SQL.Database();
    sqliteDb.run(`
      CREATE TABLE IF NOT EXISTS drivers (
        id TEXT PRIMARY KEY, name TEXT NOT NULL, empId TEXT NOT NULL UNIQUE,
        defaultRoute TEXT DEFAULT '', phone TEXT DEFAULT '',
        photo TEXT DEFAULT '', createdAt TEXT NOT NULL
      );
      CREATE TABLE IF NOT EXISTS attendance (
        id TEXT PRIMARY KEY, empId TEXT NOT NULL, name TEXT NOT NULL,
        dateISO TEXT NOT NULL, dateLabel TEXT NOT NULL, timestamp TEXT NOT NULL,
        loginTime TEXT NOT NULL, logoutTime TEXT DEFAULT '', logoutDate TEXT DEFAULT '',
        logoutLocation TEXT DEFAULT '', busNo TEXT DEFAULT '', location TEXT DEFAULT '',
        lat TEXT DEFAULT '', lng TEXT DEFAULT '',
        status TEXT DEFAULT \'Present\', nightShift INTEGER DEFAULT 0,
        formSubmittedAt TEXT DEFAULT '', formSubmittedBy TEXT DEFAULT '',
        signatureData TEXT DEFAULT '', signedAt TEXT DEFAULT '', quizAnswers TEXT DEFAULT ''
      );
      CREATE TABLE IF NOT EXISTS admins (
        id TEXT PRIMARY KEY,
        pass TEXT NOT NULL
      );
      INSERT OR IGNORE INTO admins(id,pass) VALUES
        ('ADMIN-001','admin123'),('ADMIN-002','admin456'),
        ('ADMIN-003','admin789'),('ADMIN-004','admin012'),
        ('ADMIN-005','admin234');
    `);
    saveSQLite();
    console.log('✅ SQLite ready at', SQLITE_DB_PATH);
  }
  console.log('📋 Tables ready');
  // Data retention: auto-purge attendance records older than 3 months (driver details are NOT deleted)
  await purgeOldAttendance();
  scheduleDaily(purgeOldAttendance);
}

function saveSQLite() {
  if (USE_PG || !sqliteDb) return;
  fs.writeFileSync(SQLITE_DB_PATH, Buffer.from(sqliteDb.export()));
}

async function dbAll(sql, params = []) {
  if (USE_PG) {
    return (await pgPool.query(sql, params)).rows;
  } else {
    const s = sql.replace(/\$\d+/g, '?').replace(/"(\w+)"/g, '$1');
    const stmt = sqliteDb.prepare(s);
    stmt.bind(params);
    const rows = [];
    while (stmt.step()) rows.push(stmt.getAsObject());
    stmt.free();
    return rows;
  }
}
async function dbOne(sql, p=[]) { return (await dbAll(sql,p))[0]||null; }
async function dbRun(sql, params=[]) {
  if (USE_PG) {
    await pgPool.query(sql, params);
  } else {
    const s = sql.replace(/\$\d+/g, '?').replace(/"(\w+)"/g, '$1');
    sqliteDb.run(s, params);
    saveSQLite();
  }
}

function normalise(r) {
  if (!r) return r;
  return {
    ...r,
    empId:          r.empId          || r.empid          || '',
    dateISO:        r.dateISO        || r.dateiso        || '',
    dateLabel:      r.dateLabel      || r.datelabel      || '',
    loginTime:      r.loginTime      || r.logintime      || '',
    logoutTime:     r.logoutTime     || r.logouttime     || '',
    logoutDate:     r.logoutDate     || r.logoutdate     || '',
    logoutLocation: r.logoutLocation || r.logoutlocation || '',
    busNo:          r.busNo          || r.busno          || '',
    defaultRoute:   r.defaultRoute   || r.defaultroute   || '',
    createdAt:      r.createdAt      || r.createdat      || '',
    nightShift:     !!(r.nightShift  || r.nightshift),
    formSubmittedAt: r.formSubmittedAt || r.formsubmittedat || '',
    formSubmittedBy: r.formSubmittedBy || r.formsubmittedby || '',
    signatureData:   r.signatureData   || r.signaturedata   || '',
    signedAt:        r.signedAt        || r.signedat        || '',
    quizAnswers:     r.quizAnswers     || r.quizanswers     || ''
  };
}

async function purgeOldAttendance() {
  const d = new Date(); d.setDate(d.getDate()-90);
  const cut = d.toISOString().substring(0,10);
  try { await dbRun(`DELETE FROM attendance WHERE "dateISO"<$1`,[cut]); console.log(`🗑️  Purged records older than ${cut}`); }
  catch(e){ console.error('Purge error:',e.message); }
}
function scheduleDaily(fn){
  const now=new Date(),next=new Date(now);
  next.setHours(0,5,0,0); if(next<=now) next.setDate(next.getDate()+1);
  setTimeout(()=>{fn();scheduleDaily(fn);},next-now);
}

// ── Routes ─────────────────────────────────────────────────────────────────
// ── Admin Auth Routes ──────────────────────────────────────────────────────
app.post('/api/admin/login', async(req,res)=>{
  try{
    const{id,pass}=req.body;
    if(!id||!pass) return res.status(400).json({error:'id and pass required'});
    const row=await dbOne('SELECT * FROM admins WHERE id=$1',[id.toUpperCase()]);
    if(!row||row.pass!==pass) return res.status(401).json({error:'Invalid credentials'});
    res.json({ok:true,id:row.id});
  }catch(e){res.status(500).json({error:e.message});}
});
app.post('/api/admin/reset-password', async(req,res)=>{
  try{
    const{id,newPass}=req.body;
    if(!id||!newPass) return res.status(400).json({error:'id and newPass required'});
    if(newPass.length<6) return res.status(400).json({error:'Password too short'});
    const row=await dbOne('SELECT id FROM admins WHERE id=$1',[id.toUpperCase()]);
    if(!row) return res.status(404).json({error:'Admin ID not found'});
    await dbRun('UPDATE admins SET pass=$1 WHERE id=$2',[newPass,id.toUpperCase()]);
    res.json({ok:true});
  }catch(e){res.status(500).json({error:e.message});}
});

app.get('/api/health', async(req,res)=>{
  try{ if(USE_PG) await pgPool.query('SELECT 1'); res.json({ok:true,db:USE_PG?'PostgreSQL':'SQLite'}); }
  catch(e){ res.status(500).json({ok:false,error:e.message}); }
});

// Drivers — persist forever
app.get('/api/drivers', async(req,res)=>{
  try{ res.json((await dbAll('SELECT * FROM drivers ORDER BY name')).map(normalise)); }
  catch(e){ res.status(500).json({error:e.message}); }
});
app.post('/api/drivers', async(req,res)=>{
  try{
    const{name,empId,defaultRoute='',phone='',photo=''}=req.body;
    if(!name||!empId) return res.status(400).json({error:'name and empId required'});
    if(await dbOne('SELECT id FROM drivers WHERE "empId"=$1',[empId]))
      return res.status(409).json({error:'Employee ID already exists'});
    const id=uuidv4();
    await dbRun(`INSERT INTO drivers(id,name,"empId","defaultRoute",phone,photo,"createdAt")VALUES($1,$2,$3,$4,$5,$6,$7)`,
      [id,name.trim(),empId.trim(),defaultRoute.trim(),phone.trim(),photo,new Date().toISOString()]);
    res.status(201).json(normalise({id,name,empId,defaultRoute,phone,photo}));
  }catch(e){res.status(500).json({error:e.message});}
});
app.put('/api/drivers/:id', async(req,res)=>{
  try{
    const d=normalise(await dbOne('SELECT * FROM drivers WHERE id=$1',[req.params.id]));
    if(!d) return res.status(404).json({error:'Not found'});
    const{name,defaultRoute,phone,photo}=req.body;
    await dbRun(`UPDATE drivers SET name=$1,"defaultRoute"=$2,phone=$3,photo=$4 WHERE id=$5`,
      [name??d.name,defaultRoute??d.defaultRoute,phone??d.phone,photo??d.photo,req.params.id]);
    res.json({updated:true});
  }catch(e){res.status(500).json({error:e.message});}
});
app.delete('/api/drivers/:id', async(req,res)=>{
  try{
    if(!await dbOne('SELECT id FROM drivers WHERE id=$1',[req.params.id]))
      return res.status(404).json({error:'Not found'});
    await dbRun('DELETE FROM drivers WHERE id=$1',[req.params.id]);
    res.json({deleted:true});
  }catch(e){res.status(500).json({error:e.message});}
});

// Attendance
// Check if a vehicle already has a form submitted today
app.get('/api/records/vehicle-check', async(req,res)=>{
  try{
    const { busNo, date } = req.query;
    if(!busNo || !date) return res.json({ formFilled: false });
    // busNo stored as "KA01AB1234 | Route: 21B", match on vehicle reg prefix
    const rows = await dbAll(
      `SELECT * FROM attendance WHERE ("busNo"=$1 OR "busNo" LIKE $2) AND "dateISO"=$3 AND "formSubmittedAt" IS NOT NULL AND "formSubmittedAt" != ''`,
      [busNo.trim(), busNo.trim() + ' |%', date]
    );
    if(rows.length > 0){
      const r = normalise(rows[0]);
      res.json({ formFilled: true, filledBy: r.name, filledAt: r.formSubmittedAt });
    } else {
      res.json({ formFilled: false });
    }
  }catch(e){ res.status(500).json({error:e.message}); }
});

app.get('/api/records', async(req,res)=>{
  try{
    let sql='SELECT * FROM attendance WHERE 1=1'; const args=[]; let idx=1;
    if(req.query.date){sql+=` AND "dateISO"=$${idx++}`;args.push(req.query.date);}
    if(req.query.empId){sql+=` AND "empId"=$${idx++}`;args.push(req.query.empId);}
    sql+=' ORDER BY timestamp DESC';
    res.json((await dbAll(sql,args)).map(normalise));
  }catch(e){res.status(500).json({error:e.message});}
});
app.post('/api/records', async(req,res)=>{
  try{
    const{empId,name,dateISO,dateLabel,timestamp,loginTime,busNo='',location='',lat='',lng='',formSubmittedAt='',formSubmittedBy='',signatureData='',signedAt='',quizAnswers=''}=req.body;
    if(!empId||!loginTime||!dateISO) return res.status(400).json({error:'Missing fields'});
    const ex=normalise(await dbOne(`SELECT id,"logoutTime" FROM attendance WHERE "empId"=$1 AND "dateISO"=$2`,[empId,dateISO]));
    if(ex){
      if(!ex.logoutTime) return res.status(409).json({error:'Already clocked in today',openId:ex.id});
      return res.status(409).json({error:'Shift already completed today. Only one login per day allowed.'});
    }
    const open=await dbOne(`SELECT id FROM attendance WHERE "empId"=$1 AND ("logoutTime" IS NULL OR "logoutTime"='')`,[empId]);
    if(open) return res.status(409).json({error:'Open shift from previous day',openId:open.id});
    const isNight=detectNightShift(loginTime)?1:0;
    const id=uuidv4();
    await dbRun(`INSERT INTO attendance(id,"empId",name,"dateISO","dateLabel",timestamp,"loginTime","busNo",location,lat,lng,status,"nightShift","formSubmittedAt","formSubmittedBy","signatureData","signedAt","quizAnswers")VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,'Present',$12,$13,$14,$15,$16,$17)`,
      [id,empId,name,dateISO,dateLabel,timestamp,loginTime,busNo,location,lat,lng,isNight,formSubmittedAt,formSubmittedBy,signatureData,signedAt,quizAnswers]);
    res.status(201).json({id,nightShift:!!isNight});
  }catch(e){res.status(500).json({error:e.message});}
});
app.patch('/api/records/:id', async(req,res)=>{
  try{
    const rec=normalise(await dbOne('SELECT * FROM attendance WHERE id=$1',[req.params.id]));
    if(!rec) return res.status(404).json({error:'Not found'});
    const loginTime     = req.body.loginTime     !== undefined ? req.body.loginTime     : rec.loginTime;
    const logoutTime    = req.body.logoutTime    !== undefined ? req.body.logoutTime    : rec.logoutTime;
    const logoutDate    = req.body.logoutDate    !== undefined ? req.body.logoutDate    : rec.logoutDate;
    const logoutLocation= req.body.logoutLocation!== undefined ? req.body.logoutLocation: rec.logoutLocation;
    const busNo         = req.body.busNo         !== undefined ? req.body.busNo         : rec.busNo;
    const location      = req.body.location      !== undefined ? req.body.location      : rec.location;
    const status        = req.body.status        !== undefined ? req.body.status        : rec.status;
    const isNight=(detectNightShift(loginTime)||detectNightShift(logoutTime)||(logoutDate&&rec.dateISO&&logoutDate!==rec.dateISO))?1:0;
    await dbRun(`UPDATE attendance SET "loginTime"=$1,"logoutTime"=$2,"logoutDate"=$3,"logoutLocation"=$4,"busNo"=$5,location=$6,status=$7,"nightShift"=$8 WHERE id=$9`,
      [loginTime,logoutTime||'',logoutDate||'',logoutLocation||'',busNo||'',location||'',status||'Present',isNight,req.params.id]);
    res.json({updated:true,nightShift:!!isNight});
  }catch(e){res.status(500).json({error:e.message});}
});
app.delete('/api/records/:id', async(req,res)=>{
  try{
    if(!await dbOne('SELECT id FROM attendance WHERE id=$1',[req.params.id]))
      return res.status(404).json({error:'Not found'});
    await dbRun('DELETE FROM attendance WHERE id=$1',[req.params.id]);
    res.json({deleted:true});
  }catch(e){res.status(500).json({error:e.message});}
});
app.delete('/api/records', async(req,res)=>{
  try{
    if(!req.query.date) return res.status(400).json({error:'date param required'});
    await dbRun(`DELETE FROM attendance WHERE "dateISO"=$1`,[req.query.date]);
    res.json({deleted:true});
  }catch(e){res.status(500).json({error:e.message});}
});

// ── Excel Export with embedded signature images (Node ExcelJS) ────────────
app.get('/api/export-excel', async(req,res)=>{
  let ExcelJS;
  try { ExcelJS = require('exceljs'); }
  catch(e){ return res.status(500).json({error:'exceljs not installed. Run: npm install exceljs'}); }
  try {
    const records = (await dbAll('SELECT * FROM attendance ORDER BY "dateISO" DESC, timestamp DESC', [])).map(normalise);

    const wb = new ExcelJS.Workbook();
    wb.creator = 'FleetTrack';
    wb.created = new Date();

    const headerStyle = (row) => {
      row.eachCell(cell => {
        cell.font      = { bold:true, color:{argb:'FFFFFFFF'} };
        cell.fill      = { type:'pattern', pattern:'solid', fgColor:{argb:'FF2C3E50'} };
        cell.alignment = { vertical:'middle', horizontal:'center', wrapText:true };
        cell.border    = { top:{style:'thin'}, bottom:{style:'thin'}, left:{style:'thin'}, right:{style:'thin'} };
      });
      row.height = 22;
    };
    const dataCell = (cell, stripe) => {
      cell.alignment = { vertical:'middle', wrapText:false };
      cell.border    = { top:{style:'hair'}, bottom:{style:'hair'}, left:{style:'hair'}, right:{style:'hair'} };
      cell.fill      = { type:'pattern', pattern:'solid', fgColor:{argb: stripe ? 'FFFAFAFA' : 'FFFFFFFF'} };
    };

    // ── Sheet 1: Attendance ─────────────────────────────────
    const ws1 = wb.addWorksheet('Attendance');
    ws1.columns = [
      {header:'Date',               key:'date',     width:14},
      {header:'Name',               key:'name',     width:20},
      {header:'Emp ID',             key:'empId',    width:12},
      {header:'Vehicle No',         key:'vehicle',  width:14},
      {header:'Route',              key:'route',    width:10},
      {header:'Shift Start',        key:'login',    width:16},
      {header:'Shift End',          key:'logout',   width:16},
      {header:'Duration',           key:'duration', width:12},
      {header:'Status',             key:'status',   width:12},
      {header:'Clock-In Location',  key:'locIn',    width:28},
      {header:'Clock-Out Location', key:'locOut',   width:28},
      {header:'Quiz Answers',       key:'quiz',     width:32},
      {header:'Form Submitted At',  key:'formAt',   width:24},
      {header:'Form Submitted By',  key:'formBy',   width:18},
      {header:'Signed At',          key:'signedAt', width:24},
    ];
    headerStyle(ws1.getRow(1));

    records.forEach((r,i)=>{
      const busParts = (r.busNo||'').split(' | Route: ');
      let duration='';
      if(r.loginTime && r.logoutTime){
        try{
          const parseTime = t => { const [h,m,s] = t.replace(/ (AM|PM)/i,'').split(':').map(Number); const isPM=/PM/i.test(t); return ((h===12?0:h)+(isPM?12:0))*3600+m*60+(s||0); };
          const diff = Math.abs(parseTime(r.logoutTime) - parseTime(r.loginTime));
          duration = Math.floor(diff/3600)+'h '+(Math.floor((diff%3600)/60))+'m';
        }catch(e){}
      }
      let quizText='';
      try{ const qa=r.quizAnswers?JSON.parse(r.quizAnswers):{}; quizText=Object.entries(qa).map(([k,v])=>k+': '+v).join(' | '); }
      catch(e){ quizText=r.quizAnswers||''; }
      const row = ws1.addRow({
        date:r.dateISO, name:r.name, empId:r.empId,
        vehicle:busParts[0]||'', route:busParts[1]||'',
        login:r.loginTime||'', logout:r.logoutTime||'',
        duration, status:r.status,
        locIn:r.location||'', locOut:r.logoutLocation||'',
        quiz:quizText, formAt:r.formSubmittedAt||'',
        formBy:r.formSubmittedBy||'', signedAt:r.signedAt||''
      });
      row.height = 18;
      const stripe = i%2===0;
      row.eachCell(cell=>dataCell(cell,stripe));
      const sc = row.getCell('status');
      if((r.status||'').toLowerCase()==='present') sc.font={color:{argb:'FF2D6A4F'},bold:true};
      else if((r.status||'').toLowerCase()==='absent') sc.font={color:{argb:'FFC0392B'},bold:true};
    });
    ws1.autoFilter={from:'A1',to:'O1'};
    ws1.views=[{state:'frozen',ySplit:1}];

    // ── Sheet 2: Signatures with real embedded images ───────
    const ws2 = wb.addWorksheet('Signatures');
    ws2.columns = [
      {header:'Date',               key:'date',     width:14},
      {header:'Name',               key:'name',     width:20},
      {header:'Emp ID',             key:'empId',    width:12},
      {header:'Clock-In Location',  key:'locIn',    width:28},
      {header:'Clock-Out Location', key:'locOut',   width:28},
      {header:'Form Submitted At',  key:'formAt',   width:24},
      {header:'Form Submitted By',  key:'formBy',   width:18},
      {header:'Signed At',          key:'signedAt', width:24},
      {header:'Signature',          key:'sig',      width:34},
    ];
    headerStyle(ws2.getRow(1));
    const SIG_COL = 9;
    const ROW_H   = 60; // pts

    for(let i=0; i<records.length; i++){
      const r = records[i];
      const excelRow = i+2;
      const row = ws2.addRow({
        date:r.dateISO, name:r.name, empId:r.empId,
        locIn:r.location||'', locOut:r.logoutLocation||'',
        formAt:r.formSubmittedAt||'', formBy:r.formSubmittedBy||'',
        signedAt:r.signedAt||'', sig:''
      });
      row.height = ROW_H;
      const stripe = i%2===0;
      row.eachCell(cell=>dataCell(cell,stripe));

      if(r.signatureData && r.signatureData.includes('base64,')){
        try{
          const b64 = r.signatureData.split('base64,')[1];
          const buf = Buffer.from(b64, 'base64');
          const imgId = wb.addImage({ buffer: buf, extension:'png' });
          ws2.addImage(imgId,{
            tl:{ col:SIG_COL-1, row:excelRow-1 },
            br:{ col:SIG_COL,   row:excelRow   },
            editAs:'oneCell'
          });
        }catch(e){ row.getCell(SIG_COL).value='⚠️ err:'+e.message; }
      } else {
        row.getCell(SIG_COL).value = '—';
      }
    }
    ws2.views=[{state:'frozen',ySplit:1}];

    res.setHeader('Content-Type','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet');
    const today = new Date().toISOString().slice(0,10);
    res.setHeader('Content-Disposition',`attachment; filename="attendance_${today}.xlsx"`);
    await wb.xlsx.write(res);
    res.end();
  }catch(e){ console.error('Export error:',e); res.status(500).json({error:e.message}); }
});

// ── TTS Proxy — avoids CORS when fetching Google TTS from browser ──
app.get('/api/tts', async (req, res) => {
  const text = req.query.text;
  const lang = req.query.lang || 'kn';
  if (!text) return res.status(400).send('Missing text');
  const allowed = ['kn','hi','en','ta','te','mr'];
  if (!allowed.includes(lang)) return res.status(400).send('Invalid lang');
  const url = `https://translate.google.com/translate_tts?ie=UTF-8&tl=${encodeURIComponent(lang)}&client=tw-ob&q=${encodeURIComponent(text)}`;
  try {
    const https = require('https');
    const proxyReq = https.get(url, {
      headers: {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36',
        'Referer': 'https://translate.google.com/',
        'Accept': 'audio/webm,audio/ogg,audio/wav,audio/*'
      }
    }, (proxyRes) => {
      res.setHeader('Content-Type', proxyRes.headers['content-type'] || 'audio/mpeg');
      res.setHeader('Cache-Control', 'public, max-age=86400');
      proxyRes.pipe(res);
    });
    proxyReq.on('error', (e) => {
      console.error('TTS proxy error:', e.message);
      res.status(500).send('TTS fetch failed');
    });
  } catch(e) {
    res.status(500).send('TTS error: ' + e.message);
  }
});

app.get('*',(req,res)=>{
  const idx=path.join(FRONTEND,'index.html');
  if(fs.existsSync(idx)) res.sendFile(idx); else res.send('FleetTrack API running.');
});


dbInit().then(()=>{
  app.listen(PORT,()=>{
    console.log(`\n🚌 FleetTrack → http://localhost:${PORT}`);
    console.log(`   DB: ${USE_PG?'PostgreSQL ☁️':'SQLite 💾'}`);
    console.log(`   Night shift: ${NIGHT_START}:00–0${NIGHT_END}:00\n`);
  });
}).catch(err=>{
  console.error('❌ Startup failed:',err.message);
  process.exit(1);
});
