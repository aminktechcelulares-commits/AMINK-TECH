"""Arranque con cambios sin subir: mezclar en vez de pisar.
1. Si este navegador tenía cambios sin subir (página cerrada sin red) y otro equipo también cambió la nube,
   antes se subía la copia local completa y se borraba lo del otro equipo. Ahora se mezclan registro por registro.
2. Si este navegador nunca sincronizó (equipo nuevo que arrancó sin red) y se trabajó así, antes se descartaba
   lo hecho al conectar. Ahora se suma a la nube (en lo que coincida, gana la nube).
3. Si el arranque falla por la red, se reintenta solo cada 20 s (antes quedaba desconectado hasta recargar).
Uso: python -I arranque_merge.py <ruta a admin.html>"""
import sys, pathlib
p = pathlib.Path(sys.argv[1]); a = p.read_text(encoding='utf-8')
assert 'amkRetryStart' not in a


def rep(old, new, n=1):
    global a
    c = a.count(old)
    if c != n: raise SystemExit(f'{old[:80]!r}: {c} (esperadas {n})')
    a = a.replace(old, new)


rep("""        if (SYN[k] !== undefined && lh !== SYN[k]) kept.push(k);      /* cambios locales sin subir: se conservan */
        else if (lh !== ch) take.push([k, r.data.v, ch]);             /* la nube trae algo distinto: se baja */""",
    """        const esDef = JSON.stringify(S[k]) === JSON.stringify(DEFAULTS[k]);
        if (lh !== ch && !esDef && (SYN[k] === undefined ? k !== 'config' : lh !== SYN[k])) {   /* cambios locales sin subir */
          if (SYN[k] !== undefined && ch === SYN[k]) kept.push(k);                           /* solo cambió este equipo: se sube */
          else { S[k] = SYN[k] !== undefined ? mrg3(undefined, S[k], r.data.v, null, k) : mrg3(undefined, r.data.v, S[k], null, k); kept.push(k); }   /* cambiaron los dos: se mezclan */
        }
        else if (lh !== ch) take.push([k, r.data.v, ch]);             /* la nube trae algo distinto: se baja */""")

# --- 4. el reinicio a cero (de la instalación inicial) ya se aplicó: se deja solo la marca. Si el navegador estaba
#        lleno, la marca no se guardaba y cada carga vaciaba los datos en memoria (podían subirse vacíos).
rep("""  if (localStorage.getItem('ep_reset_v') !== 'z7') {
    ['products',""", """  if (localStorage.getItem('ep_reset_v') !== 'z7') { try { localStorage.setItem('ep_reset_v', 'z7'); } catch (e) { } }
  if (false) {
    ['products',""")

# --- 5. cambio de sede durante una sincronía: no mezclar datos de una sede en otra
rep("""    const rows = await supaReq('GET', '?path=like.' + encodeURIComponent(NS()) + '*&select=path,data');
    for (const k in BASEV) delete BASEV[k];""",
    """    const sd0 = typeof SEDE === 'undefined' ? '' : SEDE;
    const rows = await supaReq('GET', '?path=like.' + encodeURIComponent(NS()) + '*&select=path,data');
    if ((typeof SEDE === 'undefined' ? '' : SEDE) !== sd0) return;   /* se cambió de sede mientras se descargaba */
    for (const k in BASEV) delete BASEV[k];""")
if 'async function amkConsolidar' in a:
    rep("""    const rows = await supaReq('GET', '?path=like.store%2F*&select=path,data');
    const M = JSON.parse(JSON.stringify(DEFAULTS));""", """    const rows = await supaReq('GET', '?path=like.store%2F*&select=path,data');
    if (SEDE !== 'todas') return;                                     /* se cambió de sede mientras se descargaba */
    const M = JSON.parse(JSON.stringify(DEFAULTS));""")

# --- 6. lo que está pendiente de subir nunca se reemplaza por la copia de la nube
rep("if (lh !== ch && !esDef && (SYN[k] === undefined ? k !== 'config' : lh !== SYN[k])) {",
    "if (lh !== ch && (dirty.has(k) || (!esDef && (SYN[k] === undefined ? (k !== 'config' && amkSinNube().has(k)) : lh !== SYN[k])))) {")

# --- 7. el catálogo se publica con el inventario ya bajado de la nube (antes podía salir vacío o de otra sede)
rep("    supaPushCatalog(); supaState = 'ok'; supaBadge(); render();", "    supaState = 'ok'; try { v8Sync(); } catch (e) { supaPushCatalog(); } supaBadge(); render();")

# --- 8. al volver a la ventana ya no se resincroniza todo (amkPull baja los cambios cada 30 s y al volver)
rep("  window.addEventListener('focus', () => { if (supaState === 'ok') supaStart(); });",
    "  /* focus: lo cubre amkPull (antes un supaStart completo podía pisar lo recién guardado) */")

# --- 9. archivo de kardex/auditoría que no se pudo subir: vuelve al arreglo vigente de la misma sede
if 'function amkArchivar' in a:
    rep("""function amkArchivar(key, arr, max) {
  if (!DBX || DBX !== SUPA_DB) return;""", """function amkArchivar(key, arr, max) {
  if (!DBX || DBX !== SUPA_DB) return; const sd = SEDE;""")
    rep("    arr.push(...L); save(key);                          /* no se pudo archivar: se devuelve para no perderlo */",
        "    if (SEDE === sd) { S[key].push(...L); save(key); } else { try { localStorage.setItem('yt_arch_pend_' + sd + '_' + key + '_' + m, JSON.stringify(L)); } catch (e) { } }   /* no se pudo archivar: se devuelve */")

rep("    window.__ytKept = kept;", "    window.__ytKept = kept; try { localStorage.removeItem('yt_sinnube_' + (typeof SEDE === 'undefined' ? '' : SEDE)); } catch (e) { }")

j = a.rindex('</script>')
a = a[:j] + r"""
/* ---- si el arranque con la nube falló (sin red), se reintenta solo ---- */
/* lo que se hizo con la nube caída en un navegador que nunca sincronizó: se suma al conectar */
function amkSinNube() { try { return new Set(JSON.parse(localStorage.getItem('yt_sinnube_' + (typeof SEDE === 'undefined' ? '' : SEDE)) || '[]')); } catch (e) { return new Set(); } }
(function () { const _sv = save; save = function (...ks) {
  if (!DBX && supaState === 'err') { const s = amkSinNube(); (ks.length ? ks : KEYS).forEach(k => s.add(k)); try { localStorage.setItem('yt_sinnube_' + (typeof SEDE === 'undefined' ? '' : SEDE), JSON.stringify([...s])); } catch (e) { } }
  return _sv.apply(this, ks);
}; })();
var amkRetryStart = setInterval(() => {
  try { if (supaState === 'err' && !DBX && SUPA_ON && (typeof SEDE === 'undefined' || SEDE !== 'todas') && navigator.onLine !== false && !document.hidden) supaStart(); } catch (e) { }
}, 20000);
""" + a[j:]
p.write_text(a, encoding='utf-8'); print('ok', p)
