(() => {
'use strict';

/* ------------------------------------------------------------------ helpers */
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const num = n => Number(n).toLocaleString('en-US');
const pct = x => (x * 100).toFixed(1) + '%';
const plural = (n, one, many) => n === 1 ? one : many;

const TABS = ['memory', 'paging', 'files', 'disk', 'summary', 'data'];
const state = { inputs: null, res: null, tab: 'memory', fileStep: 0, timer: null, trace: { algo: 'LRU', frames: null } };

const PALETTE = ['#4f9be0', '#e58a6c', '#7fc29a', '#e9c46a', '#a58be6', '#55bdb8', '#e8749f', '#9bc53d', '#dd9a55', '#6f98b3', '#c27ad8', '#76c77c', '#cfae3b', '#8a9bb2'];
const colorMap = new Map();
const color = name => {
  if (!colorMap.has(name)) colorMap.set(name, PALETTE[colorMap.size % PALETTE.length]);
  return colorMap.get(name);
};

window.STMS = state; window.STMS_u = { esc, num, color };

/* ------------------------------------------------------------------ svg charts */
function niceStep(v) {
  const p = Math.pow(10, Math.floor(Math.log10(v)));
  const f = v / p;
  return (f <= 1 ? 1 : f <= 2 ? 2 : f <= 5 ? 5 : 10) * p;
}

function barChart(groups, seriesNames, label) {
  const W = 640, H = 270, pl = 46, pr = 12, pt = 22, pb = 40;
  const maxV = Math.max(...groups.flatMap(g => g.values), 1);
  const step = niceStep(maxV / 4);
  const yMax = step * Math.ceil(maxV / step);
  const y = v => pt + (H - pt - pb) * (1 - v / yMax);
  const gw = (W - pl - pr) / groups.length;
  const bw = Math.min(46, gw / (seriesNames.length + 1.4));
  let out = `<svg class="chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(label)}">`;
  for (let v = 0; v <= yMax + 1e-9; v += step) {
    out += `<line class="grid" x1="${pl}" x2="${W - pr}" y1="${y(v)}" y2="${y(v)}"/><text x="${pl - 8}" y="${y(v) + 4}" text-anchor="end">${v}</text>`;
  }
  groups.forEach((g, gi) => {
    const cx = pl + gw * gi + gw / 2;
    g.values.forEach((v, si) => {
      const x = cx + (si - (seriesNames.length - 1) / 2) * (bw + 6) - bw / 2;
      out += `<rect class="c${si}" x="${x}" y="${y(v)}" width="${bw}" height="${y(0) - y(v)}" rx="3"><title>${esc(seriesNames[si])}: ${v}</title></rect>`;
      out += `<text class="val" x="${x + bw / 2}" y="${y(v) - 5}" text-anchor="middle">${v}</text>`;
    });
    out += `<text x="${cx}" y="${H - 14}" text-anchor="middle">${esc(g.label)}</text>`;
  });
  return out + '</svg>';
}

function pathChart(steps, cyl, alert, head) {
  const W = 300, top = 18, rowH = 9, H = top + steps.length * rowH + 22, pad = 14;
  const x = c => pad + (c / (cyl - 1)) * (W - 2 * pad);
  const y = i => top + i * rowH;
  let out = `<svg class="path" viewBox="0 0 ${W} ${H}" role="img" aria-label="Head path">`;
  out += `<line x1="${x(alert)}" x2="${x(alert)}" y1="${top - 6}" y2="${H - 18}" stroke="var(--red)" stroke-width="1" stroke-dasharray="2 3" opacity=".7"/>`;
  for (let i = 1; i < steps.length; i++) {
    const s = steps[i], p = steps[i - 1];
    out += `<line x1="${x(p.cyl)}" y1="${y(i - 1)}" x2="${x(s.cyl)}" y2="${y(i)}" stroke="${s.jump ? 'var(--amber-fill)' : 'var(--blue)'}" stroke-width="1.6" ${s.jump ? 'stroke-dasharray="4 3"' : ''}/>`;
  }
  steps.forEach((s, i) => {
    if (i === 0) out += `<circle cx="${x(s.cyl)}" cy="${y(i)}" r="4.5" fill="var(--green)"><title>Start at cylinder ${s.cyl}</title></circle>`;
    else if (s.req && s.cyl === alert) out += `<circle cx="${x(s.cyl)}" cy="${y(i)}" r="5.5" fill="var(--red)" stroke="var(--panel)" stroke-width="1.5"><title>Alert at cylinder ${s.cyl}, after ${num(s.cum)} cylinders</title></circle>`;
    else if (s.req) out += `<circle cx="${x(s.cyl)}" cy="${y(i)}" r="2.3" fill="var(--text)"><title>Cylinder ${s.cyl}</title></circle>`;
  });
  out += `<text x="${pad}" y="${H - 5}">0</text><text x="${W - pad}" y="${H - 5}" text-anchor="end">${cyl - 1}</text>`;
  out += `<text x="${W / 2}" y="${H - 5}" text-anchor="middle">cylinder</text>`;
  return out + '</svg>';
}

/* ------------------------------------------------------------------ memory */
function renderMemory() {
  const m = state.res.memory, algos = Object.keys(m.algos);
  const best = m.algos[m.best];
  const maxHole = Math.max(...best.rows.map(r => r.size));
  const procNames = state.inputs.processes.map(p => p[0]);
  procNames.forEach(color);

  const legend = state.inputs.processes.map(p => `<span class="chip"><i style="background:${color(p[0])}"></i>${esc(p[0])} ${num(p[1])} KB</span>`).join('');

  const cols = algos.map(a => {
    const r = m.algos[a];
    const rows = r.rows.map(h => {
      const segs = h.segments.map(s => `<div class="seg" style="flex:${s.size};background:${color(s.name)}" title="${esc(s.name)} ${s.size} KB">${esc(s.name)}</div>`).join('');
      const free = h.free > 0 ? `<div class="seg free" style="flex:${h.free}" title="${h.free} KB still free">${h.free >= maxHole * .12 ? h.free : ''}</div>` : '';
      return `<div class="hrow"><span class="hid">${esc(h.id)}</span><div class="htrack"><div class="hbar" style="width:${h.size / maxHole * 100}%">${segs}${free}</div></div><span class="hsz">${num(h.size)} KB</span></div>`;
    }).join('');
    const wait = r.waiting.length
      ? `<div class="waitbox"><strong>${r.waiting.length} waiting</strong> <span class="note">(no single hole was big enough)</span><div class="chips">${r.waiting.map(w => `<span class="chip wait">${esc(w.name)} ${num(w.size)} KB</span>`).join('')}</div></div>`
      : `<div class="waitbox"><strong>No process waiting</strong></div>`;
    return `<section class="panel"><h3>${a}</h3>${rows}${wait}</section>`;
  }).join('');

  const tbl = algos.map(a => {
    const r = m.algos[a];
    return `<tr class="${a === m.best ? 'pick' : ''}"><td>${a}${a === m.best ? ' <span class="badge pick">best</span>' : ''}</td><td>${r.placed}</td><td>${r.waiting.length}</td><td>${num(r.free)}</td><td>${num(r.largest)}</td><td class="l" style="text-align:right">${r.ext_frag ? '<span class="badge warn">yes</span>' : '<span class="badge ok">no</span>'}</td></tr>`;
  }).join('');

  $('#tab-memory').innerHTML = `
    <div><h2>Contiguous memory allocation</h2>
    <p class="lead">Each station process needs one unbroken block of memory. These are the free holes it can go into, and where each algorithm puts every process.</p></div>
    <div class="sign"><div class="label">Best for this data</div><div class="big">${m.best}</div>
      <div class="small">Leaves ${best.waiting.length} ${plural(best.waiting.length, 'process', 'processes')} waiting and ${num(best.free)} KB of memory unused, the best of the three.
      Holes total ${num(m.total_free)} KB; the processes ask for ${num(m.total_demand)} KB.</div></div>
    <div class="panel scroll"><table class="tbl"><thead><tr><th>Algorithm</th><th>Placed</th><th>Waiting</th><th>Free KB left</th><th>Largest hole</th><th>External fragmentation</th></tr></thead><tbody>${tbl}</tbody></table>
      <p class="note" style="margin-top:.6rem">External fragmentation means the leftover free memory could fit a waiting process if it were in one piece, but it is split across holes.</p></div>
    <div class="panel"><h3>Processes</h3><div class="chips">${legend}</div></div>
    <div class="cols c3">${cols}</div>`;
}

/* ------------------------------------------------------------------ paging */
function renderPaging() {
  const p = state.res.paging, algos = Object.keys(p.algos), fr = p.frames.map(String);
  if (!state.trace.frames || !fr.includes(state.trace.frames)) state.trace.frames = fr[0];
  const groups = fr.map(n => ({ label: `${n} frames`, values: algos.map(a => p.algos[a][n].faults) }));
  const chips = p.refs.map(r => `<span class="chip page">${r}</span>`).join('');

  const rows = algos.map(a => `<tr><td>${a}</td>${fr.map(n => `<td>${p.algos[a][n].faults} <span class="note">(${pct(p.algos[a][n].hit_ratio)})</span></td>`).join('')}</tr>`).join('');
  const notes = algos.map(a => {
    const m = p.monotone[a];
    return `<li><strong>${a}:</strong> ${m.faults.join(' → ')} faults. ${m.increased ? '<span class="badge warn">went up with more frames (Belady\'s anomaly)</span>' : 'Never increased as frames were added.'}</li>`;
  }).join('');
  const bestN = fr.map(n => `${n} frames: ${p.best_per_n[n]}`).join(', ');

  $('#tab-paging').innerHTML = `
    <div><h2>Paging and page replacement</h2>
    <p class="lead">${esc(p.process)} runs in ${p.page_kb} KB pages, loaded only when needed (pure demand paging). When memory is full, each algorithm picks a page to evict.</p></div>
    <div class="panel"><h3>Reference string</h3>
      <p class="note">${p.refs.length} references to ${p.distinct} different pages (${p.distinct * p.page_kb} KB). The first ${p.distinct} faults are unavoidable because every page must be loaded once.</p>
      <div class="refs">${chips}</div></div>
    <div class="cols c2">
      <div class="panel"><h3>Page faults</h3>${barChart(groups, algos, 'Page faults by algorithm and number of frames')}
        <div class="legend">${algos.map((a, i) => `<span><i class="c${i}"></i>${a}</span>`).join('')}</div></div>
      <div class="panel"><h3>Faults and hit ratio</h3>
        <table class="tbl"><thead><tr><th>Algorithm</th>${fr.map(n => `<th>${n} frames</th>`).join('')}</tr></thead><tbody>${rows}</tbody></table>
        <p class="note" style="margin-top:.7rem">Fewest faults: ${bestN}. Optimal needs to know the future, so it is the lower limit the others are measured against.</p></div>
    </div>
    <div class="panel"><h3>Do more frames always mean fewer faults?</h3>
      <ul style="margin:.2rem 0 .6rem;padding-left:1.2rem">${notes}</ul>
      <p class="note">FIFO can get worse with more frames; LRU and Optimal cannot. Classic example (${p.belady.string.join(' ')}): FIFO gives ${p.belady.f3} faults with 3 frames but ${p.belady.f4} with 4 frames${p.belady.f4 > p.belady.f3 ? ', so more frames caused more faults' : ''}.</p></div>
    <div class="panel"><h3>Step by step</h3>
      <div class="controls">
        <label>Algorithm <select id="trAlgo">${algos.map(a => `<option ${a === state.trace.algo ? 'selected' : ''}>${a}</option>`).join('')}</select></label>
        <label>Frames <select id="trFrames">${fr.map(n => `<option ${n === state.trace.frames ? 'selected' : ''}>${n}</option>`).join('')}</select></label>
        <span class="note">Shaded cells are pages just loaded. F marks a page fault.</span></div>
      <div class="trace" id="traceBox"></div></div>`;
  $('#trAlgo').onchange = e => { state.trace.algo = e.target.value; drawTrace(); };
  $('#trFrames').onchange = e => { state.trace.frames = e.target.value; drawTrace(); };
  drawTrace();
}

function drawTrace() {
  const { algo, frames } = state.trace, a = state.res.paging.algos[algo][frames], tr = a.trace, n = Number(frames);
  let h = `<table><tr><th class="stick">Reference</th>${tr.map(s => `<th>${s.page}</th>`).join('')}</tr>`;
  for (let j = 0; j < n; j++) {
    h += `<tr><th class="stick">Frame ${j + 1}</th>` + tr.map((s, i) => {
      const v = s.slots[j], prev = i ? tr[i - 1].slots[j] : null;
      return `<td class="${s.fault && v !== prev ? 'new' : ''}">${v === null ? '' : v}</td>`;
    }).join('') + '</tr>';
  }
  h += `<tr><th class="stick">Page fault</th>${tr.map(s => `<td class="${s.fault ? 'miss' : ''}">${s.fault ? 'F' : ''}</td>`).join('')}</tr></table>`;
  $('#traceBox').innerHTML = h;
}

/* ------------------------------------------------------------------ files */
const opLabel = r => `${r.op} ${r.name}${r.k ? ` (${r.k} ${plural(r.k, 'block', 'blocks')})` : ''}`;

function renderFiles() {
  const f = state.res.files, ms = Object.keys(f.methods), N = f.methods[ms[0]].rows.length;
  state.inputs.ops.forEach(o => color(o[1]));
  state.fileStep = Math.min(state.fileStep, N);

  const rows = f.methods[ms[0]].rows.map((r, i) => {
    const c = f.methods.Contiguous.rows[i], x = f.methods.Indexed.rows[i];
    const cell = z => `<span class="badge ${z.ok ? 'ok' : 'bad'}">${z.ok ? 'OK' : 'FAIL'}</span> <span class="note">${esc(z.msg)}</span>`;
    return `<tr class="clickable" data-step="${i + 1}"><td>${r.i}</td><td class="l"><strong>${esc(opLabel(r))}</strong></td><td class="l">${cell(c)}</td><td class="l">${cell(x)}</td></tr>`;
  }).join('');

  const C = f.methods.Contiguous, I = f.methods.Indexed;
  const metric = (label, a, b) => `<tr><td>${label}</td><td>${a}</td><td>${b}</td></tr>`;
  const fails = ms.map(m => f.methods[m].rows.filter(r => !r.ok).map(r => `<li><strong>${m}</strong>, operation ${r.i} (${esc(opLabel(r))}): ${esc(r.msg)}</li>`).join('')).join('');

  $('#tab-files').innerHTML = `
    <div><h2>File management</h2>
    <p class="lead">The same ${N} operations on the station's files, run on a ${f.blocks}-block disk with two allocation methods. Drag the slider to watch the blocks fill up, fragment and free again.</p></div>
    <div class="panel"><div class="stepper">
      <button class="btn quiet" id="fPlay" type="button">Play</button>
      <input type="range" id="fStep" min="0" max="${N}" value="${state.fileStep}" aria-label="Operation step">
      <strong id="fLabel"></strong></div></div>
    <div class="cols c2" id="fView"></div>
    <div class="panel scroll"><h3>Operations</h3><p class="note">Click a row to jump to that step.</p>
      <table class="tbl" id="opTable"><thead><tr><th>#</th><th class="l">Operation</th><th class="l">Contiguous</th><th class="l">Indexed</th></tr></thead><tbody>${rows}</tbody></table></div>
    <div class="cols c2">
      <div class="panel"><h3>Comparison</h3><table class="tbl"><thead><tr><th>Measure</th><th>Contiguous</th><th>Indexed</th></tr></thead><tbody>
        ${metric('Operations succeeded', C.ok, I.ok)}${metric('Operations failed', C.failed, I.failed)}
        ${metric('Failures caused by fragmentation', C.frag_failures, I.frag_failures)}
        ${metric('Free blocks at the end', C.free, I.free)}${metric('Largest free run at the end', C.largest_run, I.largest_run)}
        ${metric('Index blocks used', C.meta, I.meta)}${metric('Block accesses for all reads', C.reads, I.reads)}</tbody></table></div>
      <div class="panel"><h3>Why operations failed</h3>${fails ? `<ul style="margin:.2rem 0;padding-left:1.2rem">${fails}</ul>` : '<p class="empty">No operation failed.</p>'}
        <p class="note" style="margin-top:.7rem">Contiguous reads are one seek and fast, but a file cannot grow when the next block is taken and free space splits into small runs. Indexed files can use any free block, but each one costs an extra index block and an extra read.</p></div>
    </div>
    <div class="panel"><h3>Final bit vector and directory</h3>
      <div class="cols c2"><div><strong>Contiguous</strong> <span class="note">(0 = free, 1 = used)</span><div class="pre">${esc(C.bitvector)}</div><div class="pre">${esc(C.dir_table.join('\n') || 'No files')}</div></div>
      <div><strong>Indexed</strong> <span class="note">(0 = free, 1 = used)</span><div class="pre">${esc(I.bitvector)}</div><div class="pre">${esc(I.dir_table.join('\n') || 'No files')}</div></div></div></div>`;

  $('#fStep').oninput = e => { stopPlay(); setFileStep(Number(e.target.value)); };
  $('#fPlay').onclick = togglePlay;
  $$('#opTable tr.clickable').forEach(tr => tr.onclick = () => { stopPlay(); setFileStep(Number(tr.dataset.step)); });
  setFileStep(state.fileStep);
}

function setFileStep(s) {
  state.fileStep = s;
  const f = state.res.files, ms = Object.keys(f.methods), N = f.methods[ms[0]].rows.length;
  $('#fStep').value = s;
  const first = s ? f.methods[ms[0]].rows[s - 1] : null;
  $('#fLabel').textContent = s ? `After operation ${s} of ${N}: ${opLabel(first)}` : `Empty disk (before operation 1 of ${N})`;
  $('#fView').innerHTML = ms.map(m => {
    const d = f.methods[m], snap = d.snaps[s], row = s ? d.rows[s - 1] : null;
    const free = snap.filter(x => x === null).length;
    const names = [...new Set(snap.filter(x => x).map(x => x.replace(/^~/, '')))];
    const blocks = snap.map((o, i) => {
      if (o === null) return `<div class="blk free" title="Block ${i}: free">${i}</div>`;
      const idx = o[0] === '~', nm = idx ? o.slice(1) : o;
      return `<div class="blk ${idx ? 'idx' : ''} ${s > 0 && d.snaps[s - 1][i] !== o ? 'pop' : ''}" style="background-color:${color(nm)}" title="Block ${i}: ${idx ? 'index block of ' : ''}${esc(nm)}">${i}</div>`;
    }).join('');
    const legend = names.length ? names.map(n => `<span class="chip"><i style="background:${color(n)}"></i>${esc(n)}</span>`).join('') : '<span class="empty">All blocks are free</span>';
    const status = row ? `<span class="badge ${row.ok ? 'ok' : 'bad'}">${row.ok ? 'OK' : 'FAIL'}</span> ${esc(row.msg)}` : '<span class="note">No operation yet.</span>';
    return `<section class="panel"><h3>${m} allocation</h3><div class="opstate">${status}</div><div class="blocks">${blocks}</div>
      <div class="chips">${legend}</div><p class="note" style="margin-top:.6rem">${free} of ${f.blocks} blocks free${m === 'Indexed' ? '. Striped blocks are index blocks.' : '.'}</p></section>`;
  }).join('');
  $$('#opTable tbody tr').forEach((tr, i) => tr.classList.toggle('cur', i + 1 === s));
}

function stopPlay() {
  if (state.timer) { clearInterval(state.timer); state.timer = null; const b = $('#fPlay'); if (b) b.textContent = 'Play'; }
}
function togglePlay() {
  if (state.timer) return stopPlay();
  const N = state.res.files.methods.Contiguous.rows.length;
  if (state.fileStep >= N) setFileStep(0);
  $('#fPlay').textContent = 'Pause';
  state.timer = setInterval(() => {
    if (state.fileStep >= N) return stopPlay();
    setFileStep(state.fileStep + 1);
  }, 800);
}

/* ------------------------------------------------------------------ disk */
function renderDisk() {
  const d = state.res.disk, algos = Object.keys(d.algos), n = d.requests.length, rec = d.algos[d.recommended];
  const maxMv = Math.max(...algos.map(a => d.algos[a].movement));
  const late = rec.alert_order > n / 2;
  const rows = algos.map(a => {
    const r = d.algos[a];
    return `<tr class="${a === d.recommended ? 'pick' : ''}"><td>${a}${a === d.recommended ? ' <span class="badge pick">recommended</span>' : ''}</td>
      <td><div class="mv"><div class="mvtrack"><div class="mvbar" style="width:${r.movement / maxMv * 100}%"></div></div>${num(r.movement)}</div></td>
      <td>#${r.alert_order} of ${n}</td><td>${num(r.alert_move)}</td><td>${r.score.toFixed(3)}</td></tr>`;
  }).join('');
  const minis = algos.map(a => {
    const r = d.algos[a];
    return `<section class="panel ${a === d.recommended ? 'pick' : ''}"><h3>${a}</h3>
      <div class="meta">${num(r.movement)} cylinders moved. Alert served as #${r.alert_order}.</div>${pathChart(r.steps, d.cylinders, d.alert, d.head)}</section>`;
  }).join('');

  $('#tab-disk').innerHTML = `
    <div><h2>Disk scheduling</h2>
    <p class="lead">${n} requests are waiting for the disk, one of them an urgent alert at cylinder ${d.alert}. The head starts at cylinder ${d.head} on a disk of ${num(d.cylinders)} cylinders, moving ${d.direction}.</p></div>
    <div class="sign"><div class="label">Recommended for this data</div><div class="big">${d.recommended}</div>
      <div class="small">Moves the head ${num(rec.movement)} cylinders and reaches the alert as request #${rec.alert_order} of ${n}, after ${num(rec.alert_move)} cylinders.
      ${late ? 'Even so, the alert waits behind many other requests, so a real station should also serve alerts first.' : ''}</div></div>
    <div class="panel scroll"><table class="tbl"><thead><tr><th>Algorithm</th><th>Total head movement</th><th>Alert served as</th><th>Movement before alert</th><th>Score</th></tr></thead><tbody>${rows}</tbody></table>
      <p class="note" style="margin-top:.6rem">Score = ${d.w_move} × movement + ${d.w_alert} × alert wait, each divided by the best value, so lower is better and 1.000 is a perfect score. ${d.count_jump ? 'The return jump of C-SCAN and C-LOOK counts as head movement.' : 'The return jump of C-SCAN and C-LOOK is not counted.'}
      SSTF loses ties because it can starve far-away requests.</p></div>
    <div class="panel"><h3>Head paths</h3><p class="note">Time runs downwards. Each dot is a request served, green is the start, red is the alert, and dashed amber lines are return jumps.</p></div>
    <div class="mini">${minis}</div>`;
}

/* ------------------------------------------------------------------ summary */
function renderSummary() {
  const r = state.res, m = r.memory, p = r.paging, f = r.files, d = r.disk;
  const mid = String(p.frames[Math.floor(p.frames.length / 2)]);
  const bm = m.algos[m.best], rec = d.algos[d.recommended], n = d.requests.length;
  const anom = Object.values(p.monotone).some(x => x.increased);
  const kv = pairs => `<dl class="kv">${pairs.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join('')}</dl>`;
  const warnBox = r.warnings.length ? `<div class="banner"><strong>Check against the task statement</strong><ul>${r.warnings.map(w => `<li>${esc(w)}</li>`).join('')}</ul></div>` : '';

  const boards = `
    <section class="panel board"><h3><span class="dot ${bm.waiting.length ? 'warn' : 'ok'}"></span>Memory</h3><div class="main">${m.best}</div>
      ${kv([['Waiting processes', bm.waiting.length], ['Free memory left', num(bm.free) + ' KB'], ['External fragmentation', bm.ext_frag ? 'yes' : 'no']])}</section>
    <section class="panel board"><h3><span class="dot ${anom ? 'warn' : 'ok'}"></span>Paging</h3><div class="main">Faults at ${mid} frames</div>
      ${kv(Object.keys(p.algos).map(a => [a, `${p.algos[a][mid].faults} (${pct(p.algos[a][mid].hit_ratio)})`]))}</section>
    <section class="panel board"><h3><span class="dot ${f.methods.Contiguous.failed || f.methods.Indexed.failed ? 'warn' : 'ok'}"></span>Files</h3><div class="main">${f.blocks}-block disk</div>
      ${kv(Object.keys(f.methods).flatMap(k => [[k + ' failed', `${f.methods[k].failed} of ${f.methods[k].rows.length}`], [k + ' free blocks', f.methods[k].free]]))}</section>
    <section class="panel board"><h3><span class="dot ${rec.alert_order > n / 2 ? 'warn' : 'ok'}"></span>Disk</h3><div class="main">${d.recommended}</div>
      ${kv([['Head movement', num(rec.movement) + ' cylinders'], ['Alert served as', `#${rec.alert_order} of ${n}`], ['Alert wait', num(rec.alert_move) + ' cylinders']])}</section>`;

  const log = r.log.map(l => `<div class="row ${l.level}" data-sec="${l.section}"><span class="t">${l.time}</span><span class="s">${l.section}</span><span>${esc(l.text)}</span></div>`).join('');

  $('#tab-summary').innerHTML = `
    <div><h2>Monitoring summary</h2>
    <p class="lead">Fragmentation, page faults, file operations, free blocks and head movement from this run. Green dot: nothing went wrong. Amber dot: something waited, failed or got worse.</p></div>
    ${warnBox}
    <div class="boards">${boards}</div>
    <div class="panel"><div class="sp"><h3>Event log</h3><div class="controls" style="margin:0">
      <label>Show <select id="logFilter"><option value="">All sections</option>${['Memory', 'Paging', 'Files', 'Disk'].map(s => `<option>${s}</option>`).join('')}</select></label>
      <button class="btn quiet" id="logDl" type="button">Download log</button></div></div>
      <div class="log" id="logBox">${log}</div></div>`;

  $('#logFilter').onchange = e => $$('#logBox .row').forEach(row => row.hidden = e.target.value && row.dataset.sec !== e.target.value);
  $('#logDl').onclick = () => {
    const text = 'STMS Resource Manager - event log\n\n' + r.log.map(l => `[${l.time}] [${l.section}] ${l.text}`).join('\n') + '\n';
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([text], { type: 'text/plain' }));
    a.download = 'stms_log.txt';
    a.click();
    URL.revokeObjectURL(a.href);
  };
}

/* ------------------------------------------------------------------ input data form */
const lines = arr => arr.map(x => x.join(', ')).join('\n');

function renderData(errors = []) {
  const i = state.inputs;
  const warn = (state.res && state.res.warnings.length) ? `<div class="banner"><strong>Check against the task statement</strong><ul>${state.res.warnings.map(w => `<li>${esc(w)}</li>`).join('')}</ul></div>` : '';
  const err = errors.length ? `<div class="banner bad"><strong>Fix these and run again</strong><ul>${errors.map(w => `<li>${esc(w)}</li>`).join('')}</ul></div>` : '';
  $('#tab-data').innerHTML = `
    <div><h2>Input data</h2>
    <p class="lead">Change any of these and press Run. The task needs each group to use its own data, so replace the starting values with yours.</p></div>
    ${err}${warn}
    <div class="form">
      <div class="field"><label for="fHoles">Free memory holes</label><span class="hint">One per line: id, start address (KB), size (KB). At least 15.</span><textarea id="fHoles" spellcheck="false">${esc(lines(i.holes))}</textarea></div>
      <div class="field"><label for="fProcs">Station processes</label><span class="hint">One per line: name, size (KB). At least 15, with one that cannot fit.</span><textarea id="fProcs" spellcheck="false">${esc(lines(i.processes))}</textarea></div>
      <div class="field"><label for="fRefs">Page reference string</label><span class="hint">Page numbers separated by spaces. At least 50.</span><textarea id="fRefs" spellcheck="false">${esc(i.refs.join(' '))}</textarea>
        <label for="fPname" style="margin-top:.4rem">Process name</label><input type="text" id="fPname" value="${esc(i.process_name)}"></div>
      <div class="field"><label for="fOps">File operations</label><span class="hint">One per line: create, append, read or delete, then the file name and number of blocks. At least 10.</span><textarea id="fOps" spellcheck="false">${esc(i.ops.map(o => o.join(' ')).join('\n'))}</textarea>
        <label for="fBlocks" style="margin-top:.4rem">Disk size in blocks (32 to 64)</label><input type="number" id="fBlocks" value="${esc(i.disk_blocks)}"></div>
      <div class="field"><label for="fReqs">Disk requests (cylinders)</label><span class="hint">Distinct cylinder numbers separated by spaces. At least 30, including the alert.</span><textarea id="fReqs" spellcheck="false">${esc(i.requests.join(' '))}</textarea></div>
      <div class="field"><div class="field row2"><div class="field"><label for="fCyl">Cylinders (200 to 1,000)</label><input type="number" id="fCyl" value="${esc(i.cylinders)}"></div>
        <div class="field"><label for="fHead">Starting head position</label><input type="number" id="fHead" value="${esc(i.head)}"></div></div>
        <div class="field row2"><div class="field"><label for="fDir">Head direction</label><select id="fDir"><option value="up" ${i.direction === 'up' ? 'selected' : ''}>up (towards higher cylinders)</option><option value="down" ${i.direction === 'down' ? 'selected' : ''}>down (towards 0)</option></select></div>
        <div class="field"><label for="fAlert">Urgent alert cylinder</label><input type="number" id="fAlert" value="${esc(i.alert)}"></div></div></div>
    </div>
    <div class="actions"><button class="btn" id="fRun" type="button">Run simulation</button><button class="btn quiet" id="fReset" type="button">Reset to starting values</button></div>`;
  $('#fRun').onclick = applyForm;
  $('#fReset').onclick = async () => { state.inputs = await (await fetch('/api/defaults')).json(); await run(state.inputs); };
}

const words = t => t.split(/[\s,;]+/).filter(Boolean);
const rowsOf = t => t.split('\n').map(l => words(l)).filter(w => w.length);

async function applyForm() {
  const ops = rowsOf($('#fOps').value).map(w => w.length === 2 ? [w[0], w[1], 0] : w);
  const inp = {
    holes: rowsOf($('#fHoles').value), processes: rowsOf($('#fProcs').value),
    process_name: $('#fPname').value, refs: words($('#fRefs').value),
    disk_blocks: $('#fBlocks').value, ops,
    cylinders: $('#fCyl').value, head: $('#fHead').value, direction: $('#fDir').value,
    requests: words($('#fReqs').value), alert: $('#fAlert').value,
  };
  await run(inp, true);
}

/* ------------------------------------------------------------------ run + tabs */
async function run(inp, fromForm = false) {
  const status = $('#status');
  status.hidden = false; status.textContent = 'Running the simulation...';
  let data;
  try {
    const resp = await fetch('/api/run', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(inp) });
    data = await resp.json();
  } catch (e) {
    status.textContent = 'Could not reach the server. Check that app.py is still running in the terminal.';
    return;
  }
  if (data.errors && data.errors.length) {
    status.hidden = true;
    state.inputs = inp;
    if (!state.res) { status.hidden = false; status.textContent = data.errors.join(' '); return; }
    renderData(data.errors);
    showTab('data');
    return;
  }
  state.inputs = inp;
  state.res = data;
  state.fileStep = 0;
  stopPlay();
  colorMap.clear();
  status.hidden = true;
  state.inputs.ops = inp.ops.map(o => [o[0], o[1], Number(o[2])]);
  [renderMemory, renderPaging, renderFiles, renderDisk, renderSummary].forEach(fn => fn());
  renderData();
  if (window.STMS_anim) window.STMS_anim();
  showTab(fromForm ? 'summary' : state.tab);
}

function showTab(name) {
  if (!TABS.includes(name)) name = 'memory';
  if (name !== 'files') stopPlay();
  state.tab = name;
  TABS.forEach(t => {
    const on = t === name;
    $('#tab-' + t).hidden = !on;
    const b = $('#t-' + t);
    b.setAttribute('aria-selected', on);
    b.tabIndex = on ? 0 : -1;
  });
  if (location.hash !== '#' + name) history.replaceState(null, '', '#' + name);
}

function initTheme() {
  const set = t => {
    document.documentElement.dataset.theme = t;
    $$('[data-theme-set]').forEach(b => b.setAttribute('aria-pressed', b.dataset.themeSet === t));
    try { localStorage.setItem('stms-theme', t); } catch (e) { /* ignore */ }
  };
  $$('[data-theme-set]').forEach(b => b.onclick = () => set(b.dataset.themeSet));
  set(document.documentElement.dataset.theme);
}

async function init() {
  initTheme();
  $$('.tab').forEach(b => {
    b.onclick = () => showTab(b.dataset.tab);
    b.onkeydown = e => {
      const i = TABS.indexOf(b.dataset.tab);
      if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
        const nx = TABS[(i + (e.key === 'ArrowRight' ? 1 : TABS.length - 1)) % TABS.length];
        showTab(nx); $('#t-' + nx).focus();
      }
    };
  });
  const start = location.hash.slice(1);
  if (TABS.includes(start)) state.tab = start;
  try {
    state.inputs = await (await fetch('/api/defaults')).json();
  } catch (e) {
    $('#status').textContent = 'Could not reach the server. Start it with: python app.py';
    return;
  }
  await run(state.inputs);
}

init();
})();
