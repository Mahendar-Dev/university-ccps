/* Animated players for Memory, Paging, Files and Disk. Loaded after app.js. */
(() => {
'use strict';
const S = () => window.STMS, U = () => window.STMS_u;
let timers = [];

function player(host, n, draw, onReset) {
  let i = 0, t = null;
  host.innerHTML = `<button class="btn quiet" data-a="r" type="button">Reset</button><button class="btn quiet" data-a="b" type="button">Back</button><button class="btn" data-a="p" type="button">Play</button><button class="btn quiet" data-a="f" type="button">Next</button>
    <label>Speed <select data-a="s"><option value="1100">Slow</option><option value="650" selected>Normal</option><option value="280">Fast</option></select></label><span class="note" data-a="l"></span>`;
  const $p = host.querySelector('[data-a="p"]'), $s = host.querySelector('[data-a="s"]');
  const stop = () => { clearInterval(t); t = null; $p.textContent = 'Play'; };
  const go = k => { i = Math.max(0, Math.min(n, k)); draw(i); host.querySelector('[data-a="l"]').textContent = `Step ${i} of ${n}`; if (i >= n) stop(); };
  const start = () => { if (i >= n) go(0); $p.textContent = 'Pause'; t = setInterval(() => go(i + 1), Number($s.value)); };
  $s.onchange = () => { if (t) { stop(); start(); } };
  host.onclick = e => {
    const a = e.target.dataset && e.target.dataset.a;
    if (a === 'r') { stop(); go(0); } else if (a === 'b') { stop(); go(i - 1); } else if (a === 'f') { stop(); go(i + 1); } else if (a === 'p') { t ? stop() : start(); }
  };
  timers.push(stop);
  go(0);
  return { go, stop };
}

/* ---------------- memory ---------------- */
function memory() {
  const { esc, num, color } = U(), st = S(), m = st.res.memory, P = st.inputs.processes, idx = {};
  P.forEach((p, k) => idx[p[0]] = k);
  const tab = document.querySelector('#tab-memory'), box = document.createElement('div');
  box.className = 'panel';
  box.innerHTML = `<h3>Watch it allocate</h3><div class="controls"><label>Algorithm <select id="maAlgo">${Object.keys(m.algos).map(a => `<option ${a === m.best ? 'selected' : ''}>${a}</option>`).join('')}</select></label><span id="maCtl" class="controls" style="margin:0"></span></div>
    <div class="banner" id="maMsg"></div><div id="maView"></div><div class="waitbox" id="maWait"></div>`;
  tab.insertBefore(box, tab.children[2]);
  let pl;
  const start = () => {
    if (pl) pl.stop();
    const a = box.querySelector('#maAlgo').value, r = m.algos[a], maxH = Math.max(...r.rows.map(h => h.size));
    pl = player(box.querySelector('#maCtl'), P.length, i => {
      let where = null;
      box.querySelector('#maView').innerHTML = r.rows.map(h => {
        const segs = h.segments.filter(s => idx[s.name] < i), free = h.size - segs.reduce((x, s) => x + s.size, 0);
        const target = i > 0 && h.segments.some(s => idx[s.name] === i - 1);
        if (target) where = h.id;
        return `<div class="hrow ${target ? 'hit' : ''}"><span class="hid">${esc(h.id)}</span><div class="htrack"><div class="hbar" style="width:${h.size / maxH * 100}%">${segs.map(s => `<div class="seg ${idx[s.name] === i - 1 ? 'grow' : ''}" style="flex:${s.size};background:${color(s.name)}">${esc(s.name)}</div>`).join('')}${free > 0 ? `<div class="seg free" style="flex:${free}"></div>` : ''}</div></div><span class="hsz">${num(free)} KB free</span></div>`;
      }).join('');
      const p = P[i - 1];
      box.querySelector('#maMsg').innerHTML = i === 0 ? 'Press Play. Processes arrive in the order of your list.' : where ? `<strong>${esc(p[0])}</strong> (${num(p[1])} KB) goes into <strong>${where}</strong>` : `<strong>${esc(p[0])}</strong> (${num(p[1])} KB): no single hole is big enough, so it waits`;
      const w = r.waiting.map(x => x.name).filter(x => idx[x] < i);
      box.querySelector('#maWait').innerHTML = `<strong>Waiting: ${w.length}</strong><div class="chips">${w.map(x => `<span class="chip wait ${idx[x] === i - 1 ? 'shake' : ''}">${esc(x)}</span>`).join('')}</div>`;
    });
  };
  box.querySelector('#maAlgo').onchange = start;
  start();
}

/* ---------------- paging ---------------- */
function paging() {
  const st = S(), panel = document.querySelector('#traceBox').parentElement, host = document.createElement('div');
  host.className = 'controls'; host.id = 'pgCtl';
  const info = document.createElement('div'); info.className = 'note'; info.style.marginBottom = '.5rem';
  panel.insertBefore(host, document.querySelector('#traceBox')); panel.insertBefore(info, document.querySelector('#traceBox'));
  let cur = 0;
  const apply = () => {
    const { algo, frames } = st.trace, a = st.res.paging.algos[algo][frames], tr = a.trace;
    document.querySelectorAll('#traceBox tr').forEach(row => [...row.children].slice(1).forEach((c, k) => {
      c.classList.toggle('future', k >= cur); c.classList.toggle('now', cur > 0 && k === cur - 1);
    }));
    const f = tr.slice(0, cur).filter(s => s.fault).length;
    info.textContent = cur ? `Reference ${cur} is page ${tr[cur - 1].page}: ${tr[cur - 1].fault ? 'page fault' : 'hit'}. Faults so far ${f}, hit ratio ${((cur - f) / cur * 100).toFixed(1)}%.` : 'Press Play to run the reference string one step at a time.';
    const now = document.querySelector('#traceBox td.now'); if (now) now.scrollIntoView({ block: 'nearest', inline: 'center' });
  };
  const n = st.res.paging.refs.length; let pl;
  const start = () => { if (pl) pl.stop(); pl = player(host, n, i => { cur = i; apply(); }); };
  ['#trAlgo', '#trFrames'].forEach(s => document.querySelector(s).addEventListener('change', () => setTimeout(() => { start(); }, 0)));
  start();
}

/* ---------------- disk ---------------- */
function disk() {
  const { num } = U(), st = S(), d = st.res.disk, tab = document.querySelector('#tab-disk'), box = document.createElement('div');
  box.className = 'panel';
  box.innerHTML = `<h3>Watch the head move</h3><div class="controls"><label>Algorithm <select id="dkAlgo">${Object.keys(d.algos).map(a => `<option ${a === d.recommended ? 'selected' : ''}>${a}</option>`).join('')}</select></label><span id="dkCtl" class="controls" style="margin:0"></span></div>
    <div class="road" id="dkRoad"></div><div id="dkInfo" class="banner"></div>`;
  tab.insertBefore(box, tab.children[2]);
  const pos = c => c / (d.cylinders - 1) * 100; let pl;
  const start = () => {
    if (pl) pl.stop();
    const a = box.querySelector('#dkAlgo').value, r = d.algos[a], road = box.querySelector('#dkRoad');
    road.innerHTML = d.requests.map(c => `<i class="rq ${c === d.alert ? 'al' : ''}" data-c="${c}" style="left:${pos(c)}%" title="Cylinder ${c}"></i>`).join('') +
      `<b class="head" style="left:${pos(d.head)}%">HEAD</b><span class="end l">0</span><span class="end r">${d.cylinders - 1}</span>`;
    pl = player(box.querySelector('#dkCtl'), r.steps.length - 1, i => {
      const s = r.steps[i], done = new Set(r.steps.slice(0, i + 1).filter(x => x.req).map(x => x.cyl));
      road.querySelector('.head').style.left = pos(s.cyl) + '%';
      road.querySelectorAll('.rq').forEach(el => el.classList.toggle('done', done.has(Number(el.dataset.c))));
      const al = done.has(d.alert);
      box.querySelector('#dkInfo').innerHTML = `Head at cylinder <strong>${s.cyl}</strong>. Moved <strong>${num(s.cum)}</strong> of ${num(r.movement)} cylinders. Requests served: <strong>${done.size}</strong> of ${d.requests.length}. ` +
        (al ? '<span class="badge ok">Alert served</span>' : '<span class="badge bad">Alert still waiting</span>') + (s.jump ? ' <span class="badge warn">return jump</span>' : '');
    });
  };
  box.querySelector('#dkAlgo').onchange = start;
  start();
}

window.STMS_anim = () => { timers.forEach(f => f()); timers = []; memory(); paging(); disk(); };
if (window.STMS && window.STMS.res) window.STMS_anim();
})();
