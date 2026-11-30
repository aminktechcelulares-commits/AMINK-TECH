"""Botón en Inventario para recuperar los productos que borró la lista de la tienda plantilla (YT_SEED_OLD),
leyéndolos de las copias locales del navegador (ef_gestion_v1_bak / _bak2). Solo agrega productos que falten.
Uso: python -I recuperar_productos.py <ruta a admin.html>"""
import sys, pathlib
p = pathlib.Path(sys.argv[1]); a = p.read_text(encoding='utf-8')
assert 'ytRecuperar' not in a
j = a.rindex('</script>')
a = a[:j] + r"""
/* ---- Recuperar productos borrados por la lista de códigos de la tienda plantilla (copias locales del navegador) ---- */
const ytRecRe = /^(ACC|AUD|CAR|CEL|FUN|HOG|JUG|REL)-\d{3}$/;   /* los códigos que borraba esa lista */
let ytRecMemo = { k: null, L: [] };
function ytRecCand() {
  if (SEDE === 'todas') return [];
  const k = (localStorage.getItem('ef_gestion_v1_bak_at') || '') + '|' + S.products.map(p => p.id).join();
  if (ytRecMemo.k === k) return ytRecMemo.L;
  const have = new Set(S.products.flatMap(p => [p.id, String(p.code || '').toUpperCase()])), L = [];
  ['ef_gestion_v1_bak', 'ef_gestion_v1_bak2'].forEach(key => {
    try { ((JSON.parse(localStorage.getItem(key) || 'null') || {}).products || []).forEach(p => {
      const c = String(p.code || '').toUpperCase();
      if (ytRecRe.test(c) && !have.has(p.id) && !have.has(c)) { have.add(p.id); have.add(c); L.push(p); }
    }); } catch (e) { }
  });
  return (ytRecMemo = { k, L }).L;
}
function ytRecuperar() {
  const L = ytRecCand(); if (!L.length) return toast('No hay productos para recuperar en este navegador', 'ℹ️');
  modal({ title: 'Recuperar productos borrados', em: '♻️', ok: 'Recuperar marcados', wide: true,
    body: `<p class="tiny muted" style="margin:0 0 10px">Estos productos están en la copia guardada en este navegador y ya no están en el inventario. Se agregan tal como estaban (precio, stock, modelos y colores); <b>las fotos hay que volver a subirlas</b>. No se cambia nada más.${typeof AMK_NOMBRE !== 'undefined' && Object.keys(AMK_NOMBRE).length > 1 ? ' <b>Revisa que sean de esta sede.</b>' : ''}</p>
      ${L.map((p, i) => `<label style="display:flex;gap:10px;align-items:center;padding:6px 0;border-bottom:1px solid var(--line,#e5e7eb)"><input type="checkbox" name="rec" value="${i}" checked><span style="flex:1"><b>${esc(p.name || '')}</b> <span class="tiny muted">${esc(p.code || '')} · ${esc(p.category || '')}</span></span><span class="tiny">${money(p.price || 0)} · stock ${Number(p.stock) || 0}</span></label>`).join('')}`,
    onSubmit: () => {
      const sel = [...document.querySelectorAll('#modalBody input[name=rec]:checked')].map(x => L[+x.value]);
      if (!sel.length) return toast('Marca al menos un producto', 'ℹ️');
      sel.forEach(p => { const q = JSON.parse(JSON.stringify(p)); q.img = false; q.nobg = false; q.updatedAt = nowISO(); v8Ensure(q); S.products.push(q); });
      try { audit('PRODUCTOS_RECUPERADOS', sel.map(p => p.code + ' ' + p.name).join(', ')); } catch (e) { }
      save('products'); v8Sync(); closeModal(); render(); toast(sel.length + ' productos recuperados', '♻️');
    } });
}
(function () {
  const _inv = VIEWS.inventario;
  VIEWS.inventario = function () {
    const n = ytRecCand().length;
    return (n ? `<div class="alertbox y" style="margin-bottom:14px;align-items:center"><span class="em">♻️</span><div style="flex:1"><b>${n} productos borrados por error</b> se pueden recuperar de la copia guardada en este navegador.</div><button class="btn primary sm" onclick="ytRecuperar()">♻️ Recuperar</button></div>` : '') + _inv.apply(this, arguments);
  };
})();
""" + a[j:]
p.write_text(a, encoding='utf-8'); print('ok', p)
