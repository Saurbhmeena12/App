/* समसामयिकी 2026 — offline-first web app (mobile-first PWA).
   All data comes from book.json (same bundle the Android app ships). */
'use strict';

const COLORS = { red:'#B3261E', blue:'#1D4B87', green:'#1B6B3A', orange:'#C2571A', purple:'#5B2E91' };
const DIAG = ['#1D4B87','#C9A227','#1B6B3A','#C2571A','#5B2E91','#B3261E','#2A7F9E'];

const LS = {
  get(k, d){ try { const v = localStorage.getItem(k); return v === null ? d : JSON.parse(v); } catch { return d; } },
  set(k, v){ try { localStorage.setItem(k, JSON.stringify(v)); } catch {} },
  del(k){ try { localStorage.removeItem(k); } catch {} },
};

const S = {
  book: null,
  index: [],
  view: 'home',
  arg: null,
  settings: Object.assign(
    { apiKey:'', baseUrl:'https://generativelanguage.googleapis.com/v1beta/openai',
      model:'gemini-2.0-flash', newsQuery:'current affairs India 2026',
      autoUpdate:true, lastUpdateCheck:0, updateUrl:'' },
    LS.get('ca_settings', {})
  ),
  quiz: null,
  news: null,
  chat: LS.get('ca_chat', []),
};

const saveSettings = () => LS.set('ca_settings', S.settings);
const notes = () => LS.get('ca_notes', []);
const bookmarks = () => LS.get('ca_bookmarks', []);
const plan = () => LS.get('ca_plan', []);
const stats = () => LS.get('ca_stats', { attempted:0, correct:0, streak:0, last:'', read:[] });

const esc = (s) => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmtNum = (v) => (Number.isInteger(v) ? String(v) : v.toFixed(2));

function toast(t){
  const el = document.getElementById('toast');
  el.textContent = t; el.classList.add('on');
  clearTimeout(toast._t); toast._t = setTimeout(() => el.classList.remove('on'), 1800);
}

/* ---------------------------------------------------------------- data */

async function loadBook(){
  let data;
  if (window.__BOOK__){                 // single-file build (offline, no server)
    data = window.__BOOK__;
  } else {
    const res = await fetch('book.json', { cache: 'no-store' });
    if (!res.ok) throw new Error('book.json ' + res.status);
    data = await res.json();
  }
  S.book = data;
  S.index = [];
  for (const c of S.book.chapters){
    const head = `अध्याय ${c.num} — ${c.title}`;
    for (const sec of c.sections){
      for (const b of sec.blocks){
        const t = plain(b);
        if (t.trim()) S.index.push({ head, sec: sec.title, text: t, chapter: c.num });
      }
    }
  }
}

function plain(b){
  switch (b.type){
    case 'p': case 'b': case 'n': case 'note': return b.text || '';
    case 'box': return `${b.title || ''} — ${(b.body||[]).map(x => x.text).join(' ')}`;
    case 'table': return `${(b.hdr||[]).join(', ')} — ${(b.rows||[]).map(r => r.join(', ')).join(' ')}`;
    case 'mcq': return `${b.q} ${(b.opts||[]).join(' ')} उत्तर: ${b.ans} ${b.exp||''}`;
    case 'diagram': return `${b.title || ''} ${(b.rows||[]).map(r => r.join(' ')).join(' ')}`;
    case 'tl': return `${b.date} ${b.text}`;
    case 'kv': return `${b.k} ${b.v}`;
    case 'two': return `${b.head1} ${b.head2}`;
    default: return '';
  }
}

/* ---------------------------------------------------------------- blocks */

function renderBlock(b){
  switch (b.type){
    case 'p': case 'n': case 'note':
      return `<p class="par">${esc(b.text)}</p>`;
    case 'b':
      return `<ul class="bul"><li>${esc(b.text)}</li></ul>`;
    case 'box': {
      const k = COLORS[b.kind] ? b.kind : 'blue';
      const body = (b.body||[]).map(x => `<p class="b">${esc(x.text)}</p>`).join('');
      return `<div class="box ${k}"><b>${esc(b.title || '')}</b>${body}</div>`;
    }
    case 'table': {
      const head = `<tr>${(b.hdr||[]).map(h => `<th>${esc(h)}</th>`).join('')}</tr>`;
      const rows = (b.rows||[]).map(r => `<tr>${r.map(c => `<td>${esc(c)}</td>`).join('')}</tr>`).join('');
      return `<table class="tbl">${head}${rows}</table>`;
    }
    case 'tl': {
      const rows = (b.rows||[]).length ? b.rows : [[b.date, b.text]];
      return `<div class="tl">${rows.map(r => `<div class="it"><b>${esc(r[0])}</b>${esc(r[1]||'')}</div>`).join('')}</div>`;
    }
    case 'mcq': return renderMcq(b);
    case 'diagram': return renderDiagram(b);
    case 'kv': return `<div class="kv"><b>${esc(b.k)}</b> — ${esc(b.v)}</div>`;
    default: return b.text ? `<p class="par">${esc(b.text)}</p>` : '';
  }
}

function renderDiagram(b){
  const rows = b.rows || [];
  const nums = rows.map(r => parseFloat(String(r[1] ?? '').replace(/,/g, ''))).filter(v => !isNaN(v));
  const max = nums.length ? Math.max(...nums) : 1;
  let body = '';
  if (b.kind === 'bars' || b.kind === 'donut'){
    body = rows.map((r, i) => {
      const v = parseFloat(String(r[1] ?? '').replace(/,/g, '')) || 0;
      const pct = Math.max(3, Math.round(v / max * 100));
      return `<div class="bar"><span class="lab">${esc(r[0])}</span>
        <span class="track"><span class="fill" style="width:${pct}%;background:${DIAG[i % DIAG.length]}"></span></span>
        <span class="val">${esc(r[1] ?? '')}</span></div>`;
    }).join('');
  } else if (b.kind === 'stats'){
    body = `<div class="statgrid">${rows.map(r => `<div><b>${esc(r[0])}</b><span>${esc(r[1])}</span></div>`).join('')}</div>`;
  } else if (b.kind === 'timeline'){
    body = `<div class="tl">${rows.map(r => `<div class="it"><b>${esc(r[0])}</b>${esc(r[1] || '')}</div>`).join('')}</div>`;
  } else if (b.kind === 'flow'){
    body = `<div class="flow">${rows.map((r, i) => `<span class="step">${esc(r[0])}</span>${i < rows.length-1 ? '<span class="arrow">→</span>' : ''}`).join('')}</div>`;
  } else if (b.kind === 'mind'){
    body = rows.map(r => `<p class="par"><b>${esc(r[0])}</b> — ${esc(r[1] || '')}</p>`).join('');
  } else {
    body = rows.map(r => `<p class="par">${esc(r.join(' — '))}</p>`).join('');
  }
  return `<div class="diag"><h4>${esc(b.title || 'इन्फोग्राफ़िक')}</h4>${body}</div>`;
}

function renderMcq(b){
  const opts = (b.opts || []).map((o, i) => {
    const letter = String.fromCharCode(65 + i);
    return `<div class="opt" data-opt="${i}"><b>${letter}.</b><span>${esc(o)}</span></div>`;
  }).join('');
  return `<div class="mcq"><div class="q">${esc(b.q)}</div>${opts}
    <button class="btn ghost block" data-show="1">उत्तर देखें</button>
    <div class="ans" hidden><b>उत्तर: ${esc(b.ans)}</b><br>${esc(b.exp || '')}</div></div>`;
}

function wireMcqs(root){
  root.querySelectorAll('.mcq').forEach(card => {
    const show = card.querySelector('[data-show]');
    const ans = card.querySelector('.ans');
    if (show) show.onclick = () => { ans.hidden = !ans.hidden; show.textContent = ans.hidden ? 'उत्तर देखें' : 'उत्तर छुपाएँ'; };
    card.querySelectorAll('.opt').forEach(o => {
      o.onclick = () => {
        card.querySelectorAll('.opt').forEach(x => x.classList.remove('sel', 'right', 'wrong'));
        o.classList.add('sel');
        const letter = String.fromCharCode(65 + Number(o.dataset.opt));
        o.classList.add(letter === (b_answer(card) || '').trim() ? 'right' : 'wrong');
        ans.hidden = false; show.textContent = 'उत्तर छुपाएँ';
      };
    });
  });
  function b_answer(card){
    const a = card.querySelector('.ans b');
    return a ? a.textContent.replace('उत्तर:', '').trim() : '';
  }
}

/* ---------------------------------------------------------------- views */

function setHeader(title, sub, showBack){
  document.getElementById('title').innerHTML = `${esc(title)}${sub ? `<span class="sub" style="display:block">${esc(sub)}</span>` : ''}`;
  document.getElementById('backBtn').style.display = showBack ? 'grid' : 'none';
}

function render(){
  const v = document.getElementById('view');
  document.querySelectorAll('nav.bottom button').forEach(b => b.classList.toggle('on', b.dataset.view === S.view));
  switch (S.view){
    case 'home': setHeader('समसामयिकी 2026', 'वार्षिक समसामयिकी • हिंदी संस्करण', false); v.innerHTML = viewHome(); break;
    case 'chapters': setHeader('अध्याय', `${S.book.chapters.length} अध्याय • ${S.book.stats.sections} अनुभाग`, false); v.innerHTML = viewChapters(); break;
    case 'chapter': {
      const c = chapterByNum(S.arg);
      if (!c) { go('chapters'); return; }
      setHeader(`${c.num}. ${c.title}`, c.sub || '', true); v.innerHTML = viewChapter(c);
      break;
    }
    case 'search': setHeader('खोज', 'पुस्तक में कोई भी शब्द खोजें', false); v.innerHTML = viewSearch(); break;
    case 'quiz': {
      const c = chapterByNum(S.arg);
      if (!c) { go('chapters'); return; }
      setHeader(`MCQ अभ्यास — ${c.title}`, '', true); v.innerHTML = viewQuiz(c);
      break;
    }
    case 'ai': setHeader('AI सहायक', S.settings.apiKey ? 'AI मोड सक्रिय' : 'ऑफ़लाइन मोड — सेटिंग में key जोड़ें', false); v.innerHTML = viewAi(); break;
    case 'workspace': setHeader('वर्कस्पेस', 'नोट्स • बुकमार्क • प्लानर • आंकड़े', false); v.innerHTML = viewWorkspace(); break;
    case 'settings': setHeader('सेटिंग', '', true); v.innerHTML = viewSettings(); break;
    case 'news': setHeader('न्यूज़', 'Google News से ताज़ा सुर्खियाँ', true); v.innerHTML = viewNews(); break;
  }
  wireMcqs(v);
  if (S.view === 'home' || S.view === 'chapters' || S.view === 'workspace' || S.view === 'settings') bindCommon(v);
  window.scrollTo(0, 0);
}

const chapterByNum = (n) => S.book.chapters.find(c => String(c.num) === String(n));

function go(view, arg){
  const h = arg ? `${view}/${arg}` : view;
  if (location.hash.replace(/^#\/?/, '') === h){ S.view = view; S.arg = arg ?? null; render(); }
  else location.hash = h;   // hashchange handler renders
}

window.addEventListener('hashchange', () => {
  const [v, a] = decodeURIComponent(location.hash.replace(/^#\/?/, '')).split('/');
  S.view = v || 'home'; S.arg = a || null; render();
});

/* --- home --- */
function viewHome(){
  const st = stats(), total = S.book.chapters.length;
  const read = (st.read || []).length;
  const acc = st.attempted ? Math.round(st.correct * 100 / st.attempted) : 0;
  const today = new Date().toISOString().slice(0,10);
  if (st.last && st.last !== today){
    const y = new Date(Date.now() - 86400000).toISOString().slice(0,10);
    st.streak = st.last === y ? st.streak + 1 : 1; st.last = today; LS.set('ca_stats', st);
  } else if (!st.last){ st.streak = 1; st.last = today; LS.set('ca_stats', st); }
  const rnd = S.book.chapters[Math.floor(Math.random() * total)];
  const pl = plan();
  return `
  <div class="hero">
    <h2>समसामयिकी 2026</h2>
    <p>1 जनवरी – 31 दिसंबर 2026 • SSC • रेलवे • RPSC • UPSC • बैंकिंग • पुलिस • रक्षा</p>
    <div class="chips">
      <div class="chip"><b>${total}</b>अध्याय</div>
      <div class="chip"><b>${S.book.stats.mcq}</b>MCQ</div>
      <div class="chip"><b>${st.streak}</b>दिन स्ट्रीक</div>
    </div>
  </div>
  <div class="grid">
    <div class="stat"><b>${read}/${total}</b><span>अध्याय पढ़े</span></div>
    <div class="stat"><b>${acc}%</b><span>MCQ सटीकता</span></div>
    <div class="stat"><b>${notes().length}</b><span>नोट्स</span></div>
    <div class="stat"><b>${bookmarks().length}</b><span>बुकमार्क</span></div>
  </div>
  <div class="row">
    <button class="btn navy" data-go="chapters">📖 पढ़ें</button>
    <button class="btn gold" data-go="quiz/${rnd.num}">✔ MCQ</button>
    <button class="btn purple" data-go="ai">🤖 AI</button>
  </div>
  <h3 class="sec">आज का लक्ष्य</h3>
  <div class="card">
    ${pl.length ? pl.slice(0,6).map((p,i) => `
      <div style="display:flex;gap:8px;align-items:center;padding:4px 0;font-size:13.5px">
        <span data-plan="${i}" style="cursor:pointer;font-size:16px">${p.done ? '✅' : '⬜'}</span>
        <span style="${p.done ? 'color:#8A93A3;text-decoration:line-through' : ''}">${esc(p.text)}</span>
      </div>`).join('') : '<div class="muted">अभी कोई लक्ष्य नहीं — नीचे जोड़ें।</div>'}
    <div class="row" style="margin-top:8px">
      <input type="text" id="planIn" placeholder="नया लक्ष्य…">
      <button class="btn navy" id="planAdd" style="flex:none;width:44px">＋</button>
    </div>
  </div>
  <h3 class="sec">त्वरित पहुँच</h3>
  <div class="row">
    <button class="btn ghost" data-go="news">📰 न्यूज़</button>
    <button class="btn ghost" data-go="settings">⚙︎ सेटिंग</button>
  </div>
  <div class="card" style="margin-top:10px">
    <b style="color:var(--navy)">AI सहायक</b>
    <div class="muted" style="margin-top:2px">प्रश्न पूछें — पुस्तक से खोजकर उत्तर, या अपना Gemini/OpenAI key जोड़कर पूरा AI उत्तर।</div>
    <button class="btn purple block" style="margin-top:8px" data-go="ai">AI खोलें →</button>
  </div>
  <div class="muted" style="text-align:center;margin:14px 0 4px">
    संस्करण ${esc(S.book.version)} • ${S.book.stats.sections} अनुभाग • स्रोत: ${esc(S.source || 'बंडल')}</div>`;
}

/* --- chapters --- */
function viewChapters(){
  const st = stats();
  return S.book.chapters.map(c => {
    const mcq = c.sections.reduce((n, s) => n + s.blocks.filter(b => b.type === 'mcq').length, 0);
    const done = (st.read || []).includes(String(c.num));
    return `<div class="chapter ${done ? 'done' : ''}" data-open="chapter/${c.num}">
      <div class="num">${esc(c.num)}</div>
      <div class="t"><b>${esc(c.title)}</b><span>${c.sections.length} अनुभाग • ${mcq} प्रश्न</span></div>
      <button class="go" data-go="quiz/${c.num}" title="MCQ अभ्यास">✔</button>
    </div>`;
  }).join('');
}

/* --- reader --- */
function viewChapter(c){
  const st = stats();
  if (!(st.read || []).includes(String(c.num))){ st.read = (st.read || []).concat(String(c.num)); LS.set('ca_stats', st); }
  const body = c.sections.map(s => `
    <div class="sec-title">${esc(s.title || '')}</div>
    ${s.blocks.map(renderBlock).join('')}`).join('');
  return `<div class="muted" style="margin:2px 4px 8px">${esc(c.sub || '')}</div>
    ${c.intro ? `<div class="card" style="font-size:12.5px">इस अध्याय में: ${esc(c.intro)}</div>` : ''}
    <button class="btn gold block" style="margin-bottom:10px" data-go="quiz/${c.num}">इस अध्याय का MCQ अभ्यास</button>
    ${body}
    <div class="card" style="margin-top:16px">
      <b style="color:var(--navy)">इस अध्याय का नोट</b>
      <textarea id="noteBox" rows="3" placeholder="अपना नोट लिखें…" style="margin-top:6px"></textarea>
      <div class="row" style="margin-top:8px">
        <button class="btn navy" id="saveNote">नोट सेव करें</button>
        <button class="btn ghost" id="saveBm">बुकमार्क</button>
      </div>
      <div id="noteList" style="margin-top:8px"></div>
    </div>`;
}

/* --- search --- */
function viewSearch(){
  return `<input type="text" id="q" placeholder="खोजें: बजट, RBI, राजस्थान, ISRO…" autocomplete="off">
    <div id="res" class="muted" style="margin-top:10px"></div>`;
}

function runSearch(q){
  const box = document.getElementById('res');
  const words = q.toLowerCase().split(/[\s,।?!;:()"]+/).filter(w => w.length > 1);
  if (!words.length){ box.textContent = 'कुछ शब्द लिखें…'; return; }
  const hits = [];
  for (const row of S.index){
    const hay = (row.head + ' ' + row.sec + ' ' + row.text).toLowerCase();
    let score = 0; for (const w of words) if (hay.includes(w)) score += 3;
    if (score) hits.push([score, row]);
  }
  hits.sort((a, b) => b[0] - a[0]);
  const top = hits.slice(0, 40);
  box.innerHTML = top.length
    ? top.map(([, r]) => `<div class="card" data-open="chapter/${r.chapter}" style="cursor:pointer">
        <div class="pill">${esc(r.head)}</div><div class="muted" style="margin:2px 0 4px">${esc(r.sec)}</div>
        <div style="font-size:13px">${esc(r.text.slice(0, 260))}${r.text.length > 260 ? '…' : ''}</div></div>`).join('')
    : `<div class="center">“${esc(q)}” के लिए कुछ नहीं मिला।</div>`;
}

/* --- quiz --- */
function viewQuiz(c){
  if (!S.quiz || S.quiz.chapter !== String(c.num)) S.quiz = startQuiz(c);
  const qz = S.quiz;
  if (qz.done){
    const pct = qz.total ? Math.round(qz.score * 100 / qz.total) : 0;
    return `<div class="card" style="text-align:center">
      <div style="font-size:19px;font-weight:800;color:var(--navy)">अभ्यास पूरा!</div>
      <div style="font-size:15px;margin:8px 0">स्कोर: <b style="color:var(--green)">${qz.score} / ${qz.total}</b> (${pct}%)</div>
      <button class="btn navy" id="quizAgain">फिर से अभ्यास करें</button></div>`;
  }
  const item = qz.items[qz.idx];
  const opts = (item.opts || []).map((o, i) =>
    `<div class="opt" data-pick="${i}"><b>${String.fromCharCode(65 + i)}.</b><span>${esc(o)}</span></div>`).join('');
  return `<div class="card">
      <div class="muted" style="margin-bottom:6px">प्रश्न ${qz.idx + 1} / ${qz.total}</div>
      <div style="font-weight:700;font-size:14.5px;margin-bottom:10px">${esc(item.q)}</div>
      ${opts}
      <div id="fb" class="ans" hidden></div>
    </div>
    <div class="row"><button class="btn ghost" data-go="chapters">← अध्याय</button>
      <button class="btn navy" id="nextQ" disabled>अगला प्रश्न →</button></div>`;
}

function startQuiz(c){
  const pool = c.sections.flatMap(s => s.blocks).filter(b => b.type === 'mcq' && (b.opts || []).length >= 2);
  const items = pool.sort(() => Math.random() - 0.5).slice(0, 10);
  return { chapter: String(c.num), items, idx: 0, score: 0, total: items.length, done: items.length === 0, answered: false };
}

/* --- AI --- */
function viewAi(){
  const msgs = S.chat.length ? S.chat : [{ role:'ai', text:
    'नमस्ते! मैं आपका समसामयिकी सहायक हूँ।\n\nपूछें जैसे:\n• बजट 2026-27 के मुख्य आंकड़े क्या हैं?\n• 2026 में RBI ने दरें कब बदलीं?\n• राजस्थान बजट 2026-27 के मुख्य आंकड़े?' }];
  return `<div id="chat">
    ${msgs.map(m => `<div class="msg ${m.role === 'me' ? 'me' : 'ai'}">${esc(m.text)}</div>`).join('')}
  </div>
  <div class="row" style="position:sticky;bottom:70px;background:var(--paper);padding:6px 0">
    <input type="text" id="ask" placeholder="अपना प्रश्न लिखें…">
    <button class="btn navy" id="send" style="flex:none;width:52px">➤</button>
  </div>`;
}

function retrieve(q, limit = 6){
  const words = q.toLowerCase().split(/[\s,।?!;:()"]+/).filter(w => w.length > 1);
  if (!words.length) return [];
  const scored = [];
  for (const row of S.index){
    const hay = (row.head + ' ' + row.sec + ' ' + row.text).toLowerCase();
    let s = 0; for (const w of words) if (hay.includes(w)) s += 3;
    if (s) scored.push([s, row]);
  }
  return scored.sort((a, b) => b[0] - a[0]).slice(0, limit).map(x => x[1]);
}

function offlineAnswer(q, refs){
  if (!refs.length) return 'इस विषय पर पुस्तक में कोई मिलता-जुलता उत्तर नहीं मिला।\n\nसुझाव: प्रश्न को छोटे कीवर्ड में लिखें (जैसे \'बजट 2026\', \'RBI रेपो दर\', \'राजस्थान बजट\')।';
  let out = 'पुस्तक से मिले सबसे प्रासंगिक अंश (ऑफ़लाइन मोड):';
  refs.slice(0, 4).forEach((r, i) => {
    out += `\n\n${i + 1}. ${r.head} — ${r.sec}\n   ${r.text.slice(0, 420)}`;
  });
  out += '\n\nपरीक्षा टिप: AI उत्तर के लिए सेटिंग में API key जोड़ें।';
  return out;
}

async function ask(question){
  const refs = retrieve(question);
  const key = (S.settings.apiKey || '').trim();
  if (!key) return offlineAnswer(question, refs);
  const context = refs.map(r => `[${r.head} | ${r.sec}] ${r.text.slice(0, 700)}`).join('\n\n');
  try {
    const res = await fetch(S.settings.baseUrl.replace(/\/$/, '') + '/chat/completions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + key },
      body: JSON.stringify({
        model: S.settings.model || 'gpt-4o-mini', temperature: 0.2,
        messages: [
          { role: 'system', content: 'आप "समसामयिकी 2026" पुस्तक के सहायक हैं। केवल दिए गए संदर्भ के तथ्यों का उपयोग करें; यदि उत्तर संदर्भ में नहीं है तो स्पष्ट कहें "यह जानकारी पुस्तक में नहीं है"। उत्तर हिंदी में, 4-6 बुलेट में, अंत में परीक्षा टिप।' },
          { role: 'user', content: `संदर्भ:\n${context}\n\nप्रश्न: ${question}` }
        ]
      })
    });
    if (!res.ok) throw new Error('HTTP ' + res.status);
    const j = await res.json();
    return j.choices?.[0]?.message?.content || '(खाली उत्तर)';
  } catch (e){
    return offlineAnswer(question, refs) + `\n\n(AI सेवा उपलब्ध नहीं: ${e.message})`;
  }
}

/* --- workspace --- */
function viewWorkspace(){
  const st = stats();
  const acc = st.attempted ? Math.round(st.correct * 100 / st.attempted) : 0;
  const n = notes(), bm = bookmarks(), pl = plan();
  return `<div class="grid">
      <div class="stat"><b>${n.length}</b><span>नोट्स</span></div>
      <div class="stat"><b>${bm.length}</b><span>बुकमार्क</span></div>
      <div class="stat"><b>${st.streak}</b><span>स्ट्रीक</span></div>
      <div class="stat"><b>${acc}%</b><span>MCQ सटीकता</span></div>
    </div>
    <h3 class="sec">नोट्स</h3>
    ${n.length ? n.map((x, i) => `<div class="card">
        <div class="pill">अध्याय ${esc(x.chapter)}</div>
        <div style="font-size:13px;white-space:pre-wrap">${esc(x.text)}</div>
        <button class="btn ghost" data-del-note="${i}" style="margin-top:6px;padding:6px 10px;font-size:12px">हटाएँ</button>
      </div>`).join('') : '<div class="muted" style="padding:6px 4px">अभी कोई नोट नहीं। किसी अध्याय में जाकर नोट लिखें।</div>'}
    <h3 class="sec">बुकमार्क</h3>
    ${bm.length ? bm.map((x, i) => `<div class="card" data-open="chapter/${x.chapter}" style="cursor:pointer">
        <div class="pill">अध्याय ${esc(x.chapter)}</div><div style="font-size:13px">${esc(x.label)}</div>
        <button class="btn ghost" data-del-bm="${i}" style="margin-top:6px;padding:6px 10px;font-size:12px">हटाएँ</button></div>`).join('')
      : '<div class="muted" style="padding:6px 4px">कोई बुकमार्क नहीं।</div>'}
    <h3 class="sec">प्लानर</h3>
    <div class="card">
      ${pl.map((p, i) => `<div style="display:flex;gap:8px;align-items:center;padding:4px 0;font-size:13.5px">
        <span data-plan="${i}" style="cursor:pointer">${p.done ? '✅' : '⬜'}</span>
        <span style="${p.done ? 'color:#8A93A3;text-decoration:line-through' : ''}">${esc(p.text)}</span></div>`).join('')
        || '<div class="muted">कोई लक्ष्य नहीं।</div>'}
      <div class="row" style="margin-top:8px"><input type="text" id="planIn" placeholder="नया लक्ष्य…">
        <button class="btn navy" id="planAdd" style="flex:none;width:44px">＋</button></div>
    </div>
    <h3 class="sec">डेटा</h3>
    <div class="row">
      <button class="btn ghost" id="exportAll">एक्सपोर्ट</button>
      <button class="btn ghost" id="resetAll">सब रीसेट करें</button>
    </div>`;
}

/* --- settings --- */
function viewSettings(){
  return `<div class="card">
    <label class="fld">AI API key (Gemini / OpenAI / कोई भी compatible)</label>
    <input type="password" id="s_key" value="${esc(S.settings.apiKey)}" placeholder="sk-…">
    <label class="fld">Base URL</label>
    <input type="text" id="s_base" value="${esc(S.settings.baseUrl)}">
    <label class="fld">Model</label>
    <input type="text" id="s_model" value="${esc(S.settings.model)}">
    <label class="fld">न्यूज़ क्वेरी</label>
    <input type="text" id="s_news" value="${esc(S.settings.newsQuery)}">
    <label style="display:flex;gap:8px;align-items:center;margin-top:12px;font-size:13px">
      <input type="checkbox" id="s_auto" ${S.settings.autoUpdate ? 'checked' : ''} style="width:auto">
      डेटा अपने-आप अपडेट करें
    </label>
    <button class="btn navy block" id="s_save" style="margin-top:12px">सेव करें</button>
  </div>
  <div class="card">
    <b style="color:var(--navy)">डेटा अपडेट</b>
    <div class="muted" style="margin:4px 0 8px">संस्करण ${esc(S.book.version)} • ${S.book.stats.chapters} अध्याय • ${S.book.stats.mcq} प्रश्न</div>
    <button class="btn gold block" id="checkUpdate">अभी जाँचें</button>
    <div id="updMsg" class="muted" style="margin-top:8px"></div>
  </div>
  <div class="card">
    <b style="color:var(--navy)">ऑफ़लाइन ऐप</b>
    <div class="muted" style="margin:4px 0 8px">Chrome मेनू ⋯ → “Add to Home screen” / “Install app” — फिर बिना इंटरनेट के भी पढ़ सकते हैं।</div>
    <button class="btn ghost block" id="installBtn">इंस्टॉल करें</button>
  </div>
  <div class="muted" style="text-align:center;margin-top:14px">समसामयिकी 2026 • ${esc(S.book.title || '')}</div>`;
}

/* --- news --- */
function viewNews(){
  return `<div id="newsList"><div class="center">समाचार लोड हो रहे हैं…</div></div>`;
}

async function loadNews(){
  const box = document.getElementById('newsList');
  if (!box) return;
  const q = encodeURIComponent(S.settings.newsQuery || 'current affairs India 2026');
  const rss = `https://news.google.com/rss/search?q=${q}&hl=en-IN&gl=IN&ceid=IN:en`;
  const urls = [
    `https://api.rss2json.com/v1/api.json?rss_url=${encodeURIComponent(rss)}`,
    `https://api.allorigins.win/raw?url=${encodeURIComponent(rss)}`,
  ];
  for (const url of urls){
    try {
      const res = await fetch(url);
      if (!res.ok) continue;
      const txt = await res.text();
      let items = [];
      if (url.includes('rss2json')){
        const j = JSON.parse(txt);
        items = (j.items || []).map(i => ({ title: i.title, link: i.link, date: i.pubDate, src: i.author || '' }));
      } else {
        const doc = new DOMParser().parseFromString(txt, 'text/xml');
        items = [...doc.querySelectorAll('item')].slice(0, 30).map(it => ({
          title: it.querySelector('title')?.textContent || '',
          link: it.querySelector('link')?.textContent || '',
          date: it.querySelector('pubDate')?.textContent || '',
          src: it.querySelector('source')?.textContent || ''
        }));
      }
      if (!items.length) continue;
      box.innerHTML = items.slice(0, 30).map(i => `
        <div class="card"><a href="${esc(i.link)}" target="_blank" rel="noopener"
            style="text-decoration:none;color:var(--ink);font-size:13.5px;font-weight:600">${esc(i.title)}</a>
          <div class="muted" style="margin-top:3px">${esc(i.src)}${i.src ? ' • ' : ''}${esc(i.date)}</div></div>`).join('');
      return;
    } catch (e) { /* try next */ }
  }
  box.innerHTML = `<div class="card"><div class="center">समाचार लोड नहीं हो सके (नेटवर्क/CORS)।<br>
    <a href="https://news.google.com/search?q=${q}&hl=en-IN&gl=IN&ceid=IN:en" target="_blank" rel="noopener">Google News में खोलें →</a></div></div>`;
}

/* ---------------------------------------------------------------- binding */

function bindCommon(v){

  // plan
  const addPlan = () => {
    const inp = document.getElementById('planIn');
    if (!inp || !inp.value.trim()) return;
    LS.set('ca_plan', plan().concat([{ text: inp.value.trim(), done: false }]));
    render();
  };
  const pa = v.querySelector('#planAdd'); if (pa) pa.onclick = addPlan;
  const pin = v.querySelector('#planIn'); if (pin) pin.onkeydown = (e) => { if (e.key === 'Enter') addPlan(); };

  // notes / bookmarks
  const saveNote = v.querySelector('#saveNote');
  if (saveNote) saveNote.onclick = () => {
    const t = document.getElementById('noteBox').value.trim();
    if (!t) return toast('नोट खाली है');
    LS.set('ca_notes', notes().concat([{ chapter: S.arg, text: t, at: Date.now() }]));
    toast('नोट सेव हो गया'); render();
  };
  const saveBm = v.querySelector('#saveBm');
  if (saveBm) saveBm.onclick = () => {
    const c = chapterByNum(S.arg);
    LS.set('ca_bookmarks', bookmarks().concat([{ chapter: S.arg, label: c ? c.title : S.arg, at: Date.now() }]));
    toast('बुकमार्क जुड़ गया');
  };

  // export / reset
  const ex = v.querySelector('#exportAll');
  if (ex) ex.onclick = () => {
    const data = JSON.stringify({ settings: S.settings, notes: notes(), bookmarks: bookmarks(), plan: plan(), stats: stats() }, null, 2);
    const blob = new Blob([data], { type: 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob); a.download = 'samasyiki-workspace.json'; a.click();
    toast('डाउनलोड शुरू');
  };
  const rs = v.querySelector('#resetAll');
  if (rs) rs.onclick = () => {
    if (!confirm('सारा डेटा (नोट्स, बुकमार्क, प्लानर, आंकड़े, सेटिंग) मिट जाएगा। पक्का?')) return;
    ['ca_notes','ca_bookmarks','ca_plan','ca_stats','ca_settings','ca_chat'].forEach(LS.del);
    location.hash = '#home'; location.reload();
  };

  // settings
  const ss = v.querySelector('#s_save');
  if (ss) ss.onclick = () => {
    S.settings.apiKey = document.getElementById('s_key').value.trim();
    S.settings.baseUrl = document.getElementById('s_base').value.trim();
    S.settings.model = document.getElementById('s_model').value.trim();
    S.settings.newsQuery = document.getElementById('s_news').value.trim();
    S.settings.autoUpdate = document.getElementById('s_auto').checked;
    saveSettings(); toast('सेटिंग सेव हो गई');
  };
  const cu = v.querySelector('#checkUpdate');
  if (cu) cu.onclick = async () => {
    const msg = document.getElementById('updMsg');
    msg.textContent = 'जाँच हो रही है…';
    try {
      const res = await fetch('book.json', { cache: 'no-store' });
      const j = await res.json();
      if ((j.generatedAt || '') > (S.book.generatedAt || '')){ msg.textContent = 'नया डेटा मिला — पेज रीलोड करें…'; setTimeout(() => location.reload(), 900); }
      else msg.textContent = `आपका डेटा पहले से नवीनतम है (${S.book.version})`;
    } catch { msg.textContent = 'जाँच नहीं हो सकी (इंटरनेट चाहिए)'; }
  };
  const ib = v.querySelector('#installBtn');
  if (ib) ib.onclick = async () => {
    if (window.deferredPrompt){ window.deferredPrompt.prompt(); window.deferredPrompt = null; }
    else toast('Chrome मेनू ⋯ → “Add to Home screen”');
  };
}

/* ---------------------------------------------------------------- quiz logic */

function bindQuiz(v){
  const qz = S.quiz;
  if (!qz) return;
  const again = v.querySelector('#quizAgain');
  if (again) again.onclick = () => { S.quiz = startQuiz(chapterByNum(qz.chapter)); render(); return; };
  if (qz.done) return;
  const item = qz.items[qz.idx];
  const fb = v.querySelector('#fb');
  const next = v.querySelector('#nextQ');
  v.querySelectorAll('[data-pick]').forEach(el => el.onclick = () => {
    if (qz.answered) return;
    qz.answered = true;
    const pick = +el.dataset.pick;
    const correct = String.fromCharCode(65 + pick) === (item.ans || '').trim();
    v.querySelectorAll('[data-pick]').forEach(x => {
      const L = String.fromCharCode(65 + +x.dataset.pick);
      if (L === (item.ans || '').trim()) x.classList.add('right');
      else if (+x.dataset.pick === pick) x.classList.add('wrong');
    });
    if (correct) qz.score++;
    fb.hidden = false;
    fb.innerHTML = `<b>${correct ? 'सही!' : 'गलत।'} उत्तर: ${esc(item.ans)}</b><br>${esc(item.exp || '')}`;
    const st = stats(); st.attempted = (st.attempted || 0) + 1; st.correct = (st.correct || 0) + (correct ? 1 : 0);
    LS.set('ca_stats', st);
    next.disabled = false;
  });
  if (next) next.onclick = () => {
    qz.idx++; qz.answered = false;
    if (qz.idx >= qz.total) qz.done = true;
    render();
  };
}

/* ---------------------------------------------------------------- wiring */

document.getElementById('gearBtn').onclick = () => go('settings');
document.getElementById('backBtn').onclick = () => { history.length > 1 ? history.back() : go('home'); };
document.querySelectorAll('nav.bottom button').forEach(b => b.onclick = () => go(b.dataset.view));

document.addEventListener('click', (e) => {
  const delNote = e.target.closest('[data-del-note]');
  if (delNote){
    e.stopPropagation();
    const n = notes(); n.splice(+delNote.dataset.delNote, 1); LS.set('ca_notes', n); render(); return;
  }
  const delBm = e.target.closest('[data-del-bm]');
  if (delBm){
    e.stopPropagation();
    const b = bookmarks(); b.splice(+delBm.dataset.delBm, 1); LS.set('ca_bookmarks', b); render(); return;
  }
  const pl = e.target.closest('[data-plan]');
  if (pl){
    const p = plan(); p[+pl.dataset.plan].done = !p[+pl.dataset.plan].done; LS.set('ca_plan', p); render(); return;
  }
  const goEl = e.target.closest('[data-go]');
  if (goEl){ e.preventDefault(); go(...goEl.dataset.go.split('/')); return; }
  const openEl = e.target.closest('[data-open]');
  if (openEl){ go(...openEl.dataset.open.split('/')); }
});

const viewEl = document.getElementById('view');
viewEl.addEventListener('input', (e) => {
  if (e.target.id === 'q') runSearch(e.target.value);
});
viewEl.addEventListener('click', (e) => {
  if (e.target.id === 'send') sendChat();
});
viewEl.addEventListener('keydown', (e) => {
  if (e.target.id === 'ask' && e.key === 'Enter') sendChat();
});

async function sendChat(){
  const inp = document.getElementById('ask');
  const q = (inp.value || '').trim();
  if (!q) return;
  inp.value = '';
  S.chat.push({ role: 'me', text: q }); LS.set('ca_chat', S.chat);
  render();
  const box = document.getElementById('chat');
  const pending = document.createElement('div');
  pending.className = 'msg ai'; pending.textContent = 'सोच रहा है…';
  box.appendChild(pending); window.scrollTo(0, document.body.scrollHeight);
  const ans = await ask(q);
  pending.remove();
  S.chat.push({ role: 'ai', text: ans }); LS.set('ca_chat', S.chat.slice(-40));
  render();
}

/* patch render() to bind quiz + news */
const _render = render;
render = function(){
  _render();
  if (S.view === 'quiz') bindQuiz(document.getElementById('view'));
  if (S.view === 'news') loadNews();
};

/* ---------------------------------------------------------------- boot */

(async function boot(){
  try {
    await loadBook();
  } catch (e){
    document.getElementById('view').innerHTML =
      `<div class="card"><b>डेटा लोड नहीं हो सका</b>
       <div class="muted" style="margin:6px 0">${esc(e.message)}</div>
       <button class="btn navy" onclick="location.reload()">फिर कोशिश करें</button></div>`;
    return;
  }
  const [v, a] = decodeURIComponent(location.hash.replace(/^#\/?/, '')).split('/');
  S.view = v || 'home'; S.arg = a || null;
  render();
  // background auto-update (6 h)
  if (S.settings.autoUpdate && Date.now() - (S.settings.lastUpdateCheck || 0) > 6 * 3600000){
    S.settings.lastUpdateCheck = Date.now(); saveSettings();
    fetch('book.json', { cache: 'no-store' }).then(r => r.json()).then(j => {
      if ((j.generatedAt || '') > (S.book.generatedAt || '')) location.reload();
    }).catch(() => {});
  }
  if ('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js').catch(() => {});
})();

window.addEventListener('beforeinstallprompt', (e) => { e.preventDefault(); window.deferredPrompt = e; });