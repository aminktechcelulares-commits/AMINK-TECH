"""Varios equipos en la misma sede + fotos que no se guardaban.

1. Antes de subir una sección se lee la nube; si otro equipo la cambió desde la última sincronía se mezcla
   en 3 vías (base = lo último sincronizado): registros con id uno a uno, campos uno a uno, el stock se suma
   y los consecutivos toman el mayor. Antes, el último en guardar pisaba lo del otro (productos que desaparecían).
2. Cada 30 s (y al volver a la pestaña) se bajan los cambios de los otros equipos.
3. Fotos: al editar se cargan antes las fotos de colores (antes se borraban al guardar); la subida se reintenta,
   avisa si falla y queda pendiente hasta que suba; un error de red ya no deja la foto marcada como "sin foto".
Uso: python -I sync_multi.py <ruta a admin.html>"""
import sys, pathlib, re
p = pathlib.Path(sys.argv[1]); a = p.read_text(encoding='utf-8')
assert 'function mrg3' not in a


def rep(old, new, n=1):
    global a
    c = a.count(old)
    if c != n: raise SystemExit(f'{old[:70]!r}: {c} (esperadas {n})')
    a = a.replace(old, new)


# --- flush: con candado y mezcla
i = a.index('async function flush() {'); j = a.index('\n}\n', i) + 3
a = a[:i] + """let flushP = null, flushAgain = false;
async function flush() {                       /* una sola subida a la vez; si llegan cambios mientras sube, repite */
  if (flushP) { flushAgain = true; return flushP; }
  flushP = (async () => { try { do { flushAgain = false; await flushOnce(); } while (flushAgain && dirty.size); } finally { flushP = null; } })();
  return flushP;
}
async function flushOnce() {
  if (!DBX || !dirty.size) { dirty.clear(); return; }
  const ks = [...dirty]; dirty.clear();
  let failed = false; const merged = [];
  for (const k of ks) { try {
    if (DBX === SUPA_DB && await amkMergeKey(k)) merged.push(k);
    const v = S[k], js = JSON.stringify(v);
    await DBX.doc(NS() + k).set({ v, at: nowISO() });
    if (DBX === SUPA_DB) BASEV[k] = js;
    if (!lsBad) SYN[k] = hashStr(js);
  } catch (e) { failed = true; dirty.add(k); } }
  synSave();
  if (merged.length) amkAfterMerge(merged);
  try {
    if (DBX === SUPA_DB) {
      if (failed) { supaState = 'err'; supaBadge(); clearTimeout(saveTimer); saveTimer = setTimeout(flush, 8000); }
      else if (supaState === 'err') { supaState = 'ok'; supaBadge(); }
      imgRetry();
    }
  } catch (e) { }
}
""" + a[j:]

# --- supaStart: guarda la base de la mezcla
rep("    const rows = await supaReq('GET', '?path=like.' + encodeURIComponent(NS()) + '*&select=path,data');\n",
    "    const rows = await supaReq('GET', '?path=like.' + encodeURIComponent(NS()) + '*&select=path,data');\n    for (const k in BASEV) delete BASEV[k];\n")
rep("take.forEach(([k, v, ch]) => { S[k] = v; SYN[k] = ch; });",
    "take.forEach(([k, v, ch]) => { S[k] = v; SYN[k] = ch; });\n      rows.forEach(r => { const k = r.path.slice(NS().length); if (KEYS.includes(k) && r.data && 'v' in r.data) BASEV[k] = JSON.stringify(r.data.v); });")

# --- fotos
rep("  if (!v && DBX) { try { const s = await DBX.doc('images/' + id).get(); if (s.exists) v = s.data().v; } catch (e) { } }\n  IMG[id] = v || null; return IMG[id];",
    "  if (!v && DBX) { try { const s = await DBX.doc('images/' + id).get(); if (s.exists) v = s.data().v; } catch (e) { return null; } }   /* error de red: no se guarda como \"sin foto\" */\n  IMG[id] = v || null; return IMG[id];")
rep("""  try { localStorage.setItem('efimg_' + id, data); } catch (e) { }
  if (DBX) { try { await DBX.doc('images/' + id).set({ v: data }); } catch (e) { } }
}""", """  try { localStorage.setItem('efimg_' + id, data); } catch (e) { }
  imgPend(id, true);
  if (!DBX) return;                                  /* sin nube: queda pendiente y sube al conectar */
  for (let i = 0; i < 3; i++) {
    try { await DBX.doc('images/' + id).set({ v: data }); imgPend(id, false); return; } catch (e) { await new Promise(r => setTimeout(r, 1500 * (i + 1))); }
  }
  toast('Una foto no se pudo subir a la nube. Se reintenta sola; no borres los datos de este navegador.', '⚠️');
}""")
rep("Object.keys(localStorage).filter(x => /^efimg_/.test(x)).forEach(x => localStorage.removeItem(x));",
    "Object.keys(localStorage).filter(x => /^efimg_/.test(x) && !imgPendList().includes(x.slice(6))).forEach(x => localStorage.removeItem(x));")
rep("const c = v8Colors[i]; if (!c.img) continue;",
    "const c = v8Colors[i]; if (!c.img) { if (c.k && !c.url) { t.colores.push({ n: (c.n || 'Color ' + (i + 1)).trim(), k: c.k, off: !!c.off }); keep.push(c.k); } continue; }   /* foto que no cargó: se conserva */")

j = a.rindex('</script>')
a = a[:j] + r"""
/* ================= Varios equipos en la misma sede: mezcla antes de subir y actualización periódica ================= */
var BASEV = {};                                     /* sección -> JSON de lo último sincronizado con la nube */
const _J = x => JSON.stringify(x);
function mrg3(b, m, t, key, top) {                  /* b = base común, m = este equipo, t = el otro equipo */
  const jm = _J(m), jt = _J(t), jb = _J(b);
  if (jm === jt) return m;
  if (jm === jb) return t;                          /* solo cambió el otro equipo */
  if (jt === jb) return m;                          /* solo cambió este equipo */
  if (typeof m === 'number' && typeof t === 'number') {
    if ((key === 'stock' || key === 'sold') && typeof b === 'number') return b + (m - b) + (t - b);   /* los dos vendieron: se suman */
    if (top === 'counters' || key === 'actual') return Math.max(m, t);                              /* consecutivos */
    return m;
  }
  const isList = x => Array.isArray(x) && x.every(y => y && typeof y === 'object' && 'id' in y);
  if (isList(m) && isList(t) && (m.length || t.length)) return mrgList(isList(b) ? b : [], m, t, top);
  const isObj = x => x && typeof x === 'object' && !Array.isArray(x);
  if (isObj(m) && isObj(t)) {
    const bo = isObj(b) ? b : {}, o = {};
    new Set([...Object.keys(m), ...Object.keys(t)]).forEach(k => { const v = mrg3(bo[k], m[k], t[k], k, top); if (v !== undefined) o[k] = v; });
    return o;
  }
  return m;
}
function mrgList(b, m, t, top) {
  const bm = new Map(b.map(x => [x.id, x])), mm = new Map(m.map(x => [x.id, x])), tm = new Map(t.map(x => [x.id, x]));
  const out = [];
  m.forEach(x => {
    if (tm.has(x.id)) out.push(mrg3(bm.get(x.id), x, tm.get(x.id), null, top));
    else if (!(bm.has(x.id) && _J(x) === _J(bm.get(x.id)))) out.push(x);      /* si no lo borró el otro equipo */
  });
  t.forEach((x, i) => {
    if (mm.has(x.id) || (bm.has(x.id) && _J(x) === _J(bm.get(x.id)))) return;   /* ya está, o lo borró este equipo */
    out.splice(Math.min(i, out.length), 0, x);                                    /* nuevo del otro equipo */
  });
  return out;
}
/* lee la nube antes de subir; si otro equipo cambió la sección, mezcla. Devuelve true si hubo mezcla. */
async function amkMergeKey(k) {
  const s = await SUPA_DB.doc(NS() + k).get(); if (!s.exists) return false;
  const r = s.data() && s.data().v; if (r === undefined) return false;
  const rj = _J(r);
  if (rj === BASEV[k]) return false;                /* nadie más escribió */
  if (rj === _J(S[k])) { BASEV[k] = rj; return false; }
  const b = BASEV[k] !== undefined ? JSON.parse(BASEV[k]) : undefined;
  S[k] = mrg3(b, S[k], r, null, k);
  return true;
}
function amkAfterMerge(keys) {
  try { S.config = Object.assign({}, DEFAULTS.config, S.config || {}); S.products.forEach(v8Ensure); } catch (e) { }
  try { lsPut(JSON.stringify(S)); } catch (e) { }
  if (keys.includes('products') || keys.includes('config')) { try { v8Sync(); } catch (e) { } preloadImgs().catch(() => { }); }
  if (!document.querySelector('#modals .modal')) { try { render(); } catch (e) { } }
}
/* baja los cambios de los otros equipos cada 30 s (no interrumpe si hay una ventana abierta o cambios por subir) */
async function amkPull() {
  if (DBX !== SUPA_DB || document.hidden || flushP || dirty.size || supaState !== 'ok' || document.querySelector('#modals .modal')) return;
  const sede = SEDE;
  try {
    const rows = await supaReq('GET', '?path=like.' + encodeURIComponent(NS()) + '*&select=path,data');
    if (sede !== SEDE || DBX !== SUPA_DB || flushP || dirty.size) return;
    const ch = [], up = [];
    rows.forEach(r => {
      const k = r.path.slice(NS().length); if (!KEYS.includes(k) || !r.data || !('v' in r.data)) return;
      const rj = _J(r.data.v); if (rj === BASEV[k]) return;
      const b = BASEV[k] !== undefined ? JSON.parse(BASEV[k]) : undefined;
      S[k] = mrg3(b, S[k], r.data.v, null, k); BASEV[k] = rj; ch.push(k);
      if (_J(S[k]) === rj) { if (!lsBad) SYN[k] = hashStr(rj); } else up.push(k);   /* había cambios locales: se suben ya mezclados */
    });
    if (!ch.length) return;
    synSave(); amkAfterMerge(ch);
    if (up.length) save(...up);
  } catch (e) { }
}
setInterval(amkPull, 30000);
document.addEventListener('visibilitychange', () => { if (!document.hidden) setTimeout(amkPull, 500); });

/* ---- fotos pendientes de subir (sobreviven a recargar la página) ---- */
function imgPendList() { try { return JSON.parse(localStorage.getItem('yt_img_pend') || '[]'); } catch (e) { return []; } }
function imgPend(id, on) {
  const L = imgPendList().filter(x => x !== id); if (on) L.push(id);
  try { localStorage.setItem('yt_img_pend', JSON.stringify(L)); } catch (e) { }
}
let imgRetrying = false;
async function imgRetry() {
  if (imgRetrying || !DBX) return; const L = imgPendList(); if (!L.length) return;
  imgRetrying = true;
  try {
    for (const id of L) {
      let v = IMG[id]; if (!v) { try { v = localStorage.getItem('efimg_' + id); } catch (e) { } }
      if (!v) { imgPend(id, false); continue; }
      try { await DBX.doc('images/' + id).set({ v }); imgPend(id, false); } catch (e) { }
    }
  } finally { imgRetrying = false; }
}
/* ---- editar producto: primero se cargan sus fotos (la principal y las de cada color) ---- */
(function () {
  const _ed = editarProducto;
  editarProducto = async function (id) {
    const p = id ? S.products.find(x => x.id === id) : null;
    if (p) { try { await Promise.all([p.id, ...(p.colores || []).map(c => c && c.k).filter(Boolean)].map(imgGet)); } catch (e) { } }
    return _ed(id);
  };
})();
""" + a[j:]
p.write_text(a, encoding='utf-8'); print('ok', p)
