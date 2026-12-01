"""Auditoría: pendientes A–L.
A  PIN propio para Consolidado (las sedes conservan el suyo).                      [solo AMINK]
B  Cuota inicial de separados/créditos con medio de pago y turno: entra al Z. Al entregar se puede descontar el producto.
C  Nota crédito sobre venta a crédito o fiada: rebaja la deuda.
D  No se anula una factura que ya tiene notas crédito.
E  Abonos, gastos y anticipos se asignan al turno de caja (sid): cerrar y reabrir el mismo día no duplica.
F  IVA calculado después del descuento en efectivo.
G  Sedes: sin costos a la vista; precios y costos de productos existentes solo los cambia Consolidado.
H  Compras a proveedor con costo promedio ponderado y lote.
I  Capturador: aplica el conteo descontando lo vendido entre el conteo y la aplicación.
J  Abono limitado al saldo; en efectivo exige caja abierta.
K  Kardex y auditoría: lo viejo se archiva en la nube (archive/<sede>/...) en vez de borrarse.
L  Antes de numerar una factura se consulta el último número en la nube.
Uso: python -I pendientes.py <ruta a admin.html>"""
import sys, pathlib
p = pathlib.Path(sys.argv[1]); a = p.read_text(encoding='utf-8')
AMINK = 'var AMK_PIN' in a
assert 'function amkSyncNum' not in a


def rep(old, new, n=1, opt=False):
    global a
    c = a.count(old)
    if opt and c == 0: return
    if c != n: raise SystemExit(f'{old[:80]!r}: {c} (esperadas {n})')
    a = a.replace(old, new)


# ---------------- A: PIN de Consolidado
if AMINK:
    rep("nombre: 'Consolidado', perfil: 'gerencia', sede: 'todas', pin: '3sdthmiu',", "nombre: 'Consolidado', perfil: 'gerencia', sede: 'todas', pin: 'iz95bowa',")
    rep("nombre: 'Consolidado', perfil: 'gerencia', sede: 'todas', desc:", "nombre: 'Consolidado', perfil: 'gerencia', sede: 'todas', pin: 'iz95bowa', desc:")
    rep("Object.assign(x, { nombre: u.nombre, perfil: u.perfil, sede: u.sede, pin: AMK_PIN }); else c.users.push({ id: u.id, nombre: u.nombre, perfil: u.perfil, sede: u.sede, pin: AMK_PIN,",
        "Object.assign(x, { nombre: u.nombre, perfil: u.perfil, sede: u.sede, pin: u.pin || AMK_PIN }); else c.users.push({ id: u.id, nombre: u.nombre, perfil: u.perfil, sede: u.sede, pin: u.pin || AMK_PIN,")
    rep("    if (c !== AMK_PIN) {", "    if (c !== String((AMK_USERS.find(x => x.id === u.id) || {}).pin || AMK_PIN)) {   /* Consolidado tiene PIN propio */")
    rep("  const GER_PIN_EXTRA = '3sdthmiu';", "  const GER_PIN_EXTRA = '';   /* sin PIN alterno: Consolidado usa el suyo */")

# ---------------- B: cuota inicial con medio y turno
rep("<label class=\"field\"><span>Cuota inicial <span class=\"hint\">(opcional)</span></span>${mnyInput('initial')}</label>",
    "<label class=\"field\"><span>Cuota inicial <span class=\"hint\">(opcional)</span></span>${mnyInput('initial')}</label><label class=\"field\"><span>Medio de la cuota inicial</span><select name=\"initMethod\"><option value=\"efectivo\">Efectivo</option><option value=\"transferencia\">Transferencia</option><option value=\"tarjeta\">Tarjeta</option></select></label>")
rep("      if (!f.total) return toast('Escribe el valor total', '⚠️');\n      const cli = ensureClient(f.clientName, f.phone, f.doc);",
    "      if (!f.total) return toast('Escribe el valor total', '⚠️');\n      if (f.initial > 0 && f.initMethod === 'efectivo' && !openCash()) return toast('Abre la caja para recibir la cuota inicial en efectivo', '⚠️');\n      const cli = ensureClient(f.clientName, f.phone, f.doc);")
rep("desc: f.desc, total: f.total, interes, grandTotal, initial: f.initial,",
    "desc: f.desc, total: f.total, interes, grandTotal, initial: f.initial, initMethod: f.initMethod || 'efectivo', initDate: today(), initSid: f.initial > 0 ? (openCash() || {}).sid || null : null,")
rep("function entregarCredito(id) { const c = S.credits.find(x => x.id === id); c.status = 'entregado'; c.deliveredAt = nowISO(); save('credits'); closeModal(); render(); toast('Entregado', '🤝'); }",
    """function entregarCredito(id) {
  const c = S.credits.find(x => x.id === id); if (!c) return;
  const opts = S.products.filter(p => !p.inactive).map(p => `<option value="${p.id}">${esc(p.code + ' · ' + p.name)} (stock ${nfmt(p.stock || 0)})</option>`).join('');
  modal({ title: 'Entregar ' + c.code, em: '🤝', ok: 'Entregar',
    body: `<p class="tiny muted" style="margin:0 0 10px">${esc(c.desc || '')}</p><div class="row c2"><label class="field"><span>Producto que se entrega <span class="hint">(para descontar del inventario)</span></span><select name="pid"><option value="">— No descontar —</option>${opts}</select></label><label class="field"><span>Cantidad</span><input type="number" name="qty" value="1" min="1"></label></div>`,
    onSubmit: f => {
      const p = f.pid && S.products.find(x => x.id === f.pid), q = Math.max(1, Number(f.qty) || 1);
      if (p) { p.stock = (Number(p.stock) || 0) - q; kardexLog(p.id, 'salida', -q, c.code, 'Entrega de ' + (c.type === 'credito' ? 'crédito' : 'separado') + ' ' + c.code, p.cost); c.entregaPid = p.id; c.entregaQty = q; }
      c.status = 'entregado'; c.deliveredAt = nowISO(); try { audit('CREDITO_ENTREGADO', c.code + (p ? ' · ' + p.code + ' x' + q : '')); } catch (e) { }
      save('credits', 'products', 'kardex'); closeModal(); render(); toast('Entregado', '🤝');
    } });
}""")

# ---------------- C: nota crédito contra crédito o fiado
rep("<select name=\"reintegro\"><option value=\"efectivo\">💵 Efectivo (egreso de caja)</option><option value=\"saldo\">📒 Saldo a favor en cartera</option></select>",
    "<select name=\"reintegro\">${(v.creditId && (S.credits.find(x => x.id === v.creditId) || {}).status !== 'cancelado') || (v.fiado && !v.fiado.paid) ? '<option value=\"deuda\">📉 Rebajar la deuda del cliente (venta a crédito)</option>' : ''}<option value=\"efectivo\">💵 Efectivo (egreso de caja)</option><option value=\"saldo\">📒 Saldo a favor en cartera</option></select>")
rep("      else { const cli = S.clients.find(x => x.id === v.clientId); if (cli) cli.saldoFavor = (cli.saldoFavor || 0) + total; }",
    """      else if (f.reintegro === 'deuda') {
        const cr = v.creditId && S.credits.find(x => x.id === v.creditId);
        if (cr) { (cr.payments = cr.payments || []).push({ date: today(), at: nowISO(), amount: total, method: 'notacredito', ref: n.code }); refreshCreditStatus(cr); save('credits'); }
        else if (v.fiado) { v.fiado.amount = Math.max(0, (v.fiado.amount || v.total) - total); if (!v.fiado.amount) { v.fiado.paid = true; v.status = 'ok'; } save('sales'); }
      }
      else { const cli = S.clients.find(x => x.id === v.clientId); if (cli) cli.saldoFavor = (cli.saldoFavor || 0) + total; }""")

# ---------------- D: no anular con notas crédito
rep("    if (!can('cancelar_factura') && perfil() !== 'gerencia') return toast('Solo Gerencia puede anular facturas', '🔐');\n    _anularFactura(id);",
    "    if (!can('cancelar_factura') && perfil() !== 'gerencia') return toast('Solo Gerencia puede anular facturas', '🔐');\n    if ((S.notes || []).some(n => n.saleId === id && n.type === 'NC')) return toast('Esta factura ya tiene notas crédito: haz otra nota crédito por lo que falta', '🚫');\n    _anularFactura(id);")

# ---------------- E + B + J: cierre por turno (sid)
rep("  const antic = S.services.filter(s => s.advance > 0 && diaLocal(s.createdAt) === c.id);",
    "  const enTurno = x => x.sid ? x.sid === c.sid : x.date === c.id;   /* registros viejos sin turno: por fecha */\n"
    "  const antic = S.services.filter(s => s.advance > 0 && (s.advSid ? s.advSid === c.sid : diaLocal(s.createdAt) === c.id))\n"
    "    .concat(S.credits.filter(cr => cr.initial > 0 && (cr.initSid ? cr.initSid === c.sid : cr.initDate === c.id)).map(cr => ({ advance: cr.initial, advMethod: cr.initMethod || 'efectivo' })));   /* + cuotas iniciales */")
rep(".filter(p => p.date === c.id && p.method === 'efectivo').reduce((b, p) => b + p.amount, 0), 0) + antic", ".filter(p => enTurno(p) && p.method === 'efectivo').reduce((b, p) => b + p.amount, 0), 0) + antic")
rep(".filter(p => p.date === c.id).reduce((b, p) => b + p.amount, 0), 0) + antic", ".filter(p => enTurno(p) && p.method !== 'notacredito').reduce((b, p) => b + p.amount, 0), 0) + antic")
rep("  const gastosEf = S.expenses.filter(g => g.date === c.id && g.method === 'efectivo' && !g.mcId)", "  const gastosEf = S.expenses.filter(g => enTurno(g) && g.method === 'efectivo' && !g.mcId)")
rep("        priority: f.priority, promise: f.promise, advance: f.advance, advMethod: f.advMethod,",
    "        priority: f.priority, promise: f.promise, advance: f.advance, advMethod: f.advMethod, advSid: f.advance > 0 ? (openCash() || {}).sid || null : null,")
rep("      S.expenses.unshift({ id: uid('gt'), code: consec('GT'), date: f.date, at: nowISO(),",
    "      if (f.method === 'efectivo' && !openCash()) return toast('Abre la caja para pagar un gasto en efectivo', '⚠️');\n      S.expenses.unshift({ id: uid('gt'), code: consec('GT'), sid: f.method === 'efectivo' ? openCash().sid : null, date: f.date, at: nowISO(),")
rep("      if (!f.amount) return toast('Valor inválido', '⚠️');\n      (c.payments = c.payments || []).push({ date: today(), at: nowISO(), amount: f.amount, method: f.method, bank: f.banco, ref: f.ref });",
    "      if (!f.amount) return toast('Valor inválido', '⚠️');\n      if (f.amount > bal + 0.5) return toast('El abono supera el saldo (' + money(bal) + ')', '🚫');\n      if (f.method === 'efectivo' && !openCash()) return toast('Abre la caja para recibir el abono en efectivo', '⚠️');\n      (c.payments = c.payments || []).push({ date: today(), at: nowISO(), sid: (openCash() || {}).sid || null, amount: f.amount, method: f.method, bank: f.banco, ref: f.ref });")

# ---------------- F: IVA después del descuento
rep("const impuestosDoc = items => {", "const conDcto = (items, d) => { const s = items.reduce((a, i) => a + i.qty * i.price, 0); if (!d || !s) return items; const k = Math.max(0, s - d) / s; return items.map(i => ({ ...i, price: i.price * k })); };   /* reparte el descuento en efectivo */\nconst impuestosDoc = items => {")
rep("tx = impuestosDoc(cart)", "tx = impuestosDoc(conDcto(cart, posHdr.dctoEf || 0))", n=3)
rep("const tx = impuestosDoc(v.items || []);", "const tx = impuestosDoc(conDcto(v.items || [], v.dctoEfectivo || 0));")

# ---------------- G: costos fuera de la vista de las sedes
rep("${kpi('💼', 'Inventario a costo', money(vCost), 'costo promedio × stock')}${kpi('💎', 'Inventario a precio público', money(vPrice), 'utilidad potencial ' + money(vPrice - vCost))}",
    "${can('ver_costos') ? kpi('💼', 'Inventario a costo', money(vCost), 'costo promedio × stock') : ''}${kpi('💎', 'Inventario a precio público', money(vPrice), can('ver_costos') ? 'utilidad potencial ' + money(vPrice - vCost) : 'valor de venta del stock')}")
rep("  const util = k => p.cost && p[k] ?", "  const util = k => can('ver_costos') && p.cost && p[k] ?")
rep("          <tr><td class=\"muted\">Costo promedio</td><td><b>${money(p.cost)}</b></td></tr>",
    "          ${can('ver_costos') ? `<tr><td class=\"muted\">Costo promedio</td><td><b>${money(p.cost)}</b></td></tr>` : ''}")
rep("<td>${money((p.stock || 0) * (p.cost || 0))} a costo · ${money((p.stock || 0) * (p.price || 0))} a precio público</td>",
    "<td>${can('ver_costos') ? money((p.stock || 0) * (p.cost || 0)) + ' a costo · ' : ''}${money((p.stock || 0) * (p.price || 0))} a precio público</td>")
rep("<small>${money(A.lots.filter(l => l.fondo === k).reduce((a, l) => a + l.rem * (l.unit || 0), 0))} a costo de compra</small>",
    "${can('ver_costos') ? `<small>${money(A.lots.filter(l => l.fondo === k).reduce((a, l) => a + l.rem * (l.unit || 0), 0))} a costo de compra</small>` : ''}")
rep(" · costo promedio actual: <b>${money(p.cost)}</b></div></div>", "${can('ver_costos') ? ` · costo promedio actual: <b>${money(p.cost)}</b>` : ''}</div></div>")
rep("      let t;\n      if (p) {\n        ['cost', 'price', 'price2', 'price3'].forEach(k =>",
    "      if (p && !can('kardex_precios') && ['cost', 'price', 'price2', 'price3'].some(k => (p[k] || 0) !== (data[k] || 0))) { Object.assign(data, { cost: p.cost, price: p.price, price2: p.price2, price3: p.price3 }); toast('Los precios y el costo solo los cambia Consolidado: se guardó lo demás', 'ℹ️'); }\n      let t;\n      if (p) {\n        ['cost', 'price', 'price2', 'price3'].forEach(k =>")

# ---------------- H: compras con costo promedio
rep("if (p) { p.stock += i.qty; p.cost = i.cost || p.cost; p.lastRestock = f.date;",
    "if (p) { v8Ensure(p); const ps = Math.max(0, Number(p.stock) || 0), q = Number(i.qty) || 0, uc = Number(i.cost) || p.cost || 0, nc = ps + q > 0 ? Math.round((ps * (p.cost || 0) + q * uc) / (ps + q)) : uc; (p.lots = p.lots || []).push({ id: uid('lt'), at: nowISO(), qty: q, unit: uc, fondo: f.fondo || 'inventario', supplier: sup.name, ref: c.code, prevCost: p.cost || 0, newCost: nc }); p.stock = (Number(p.stock) || 0) + q; p.cost = nc; p.lastRestock = f.date;")

# ---------------- I: capturador con lo vendido entre conteo y aplicación
rep("const before = p.stock; p.stock = mode === 'sumar' ? p.stock + cnt : cnt;",
    "const before = p.stock; p.stock = mode === 'sumar' ? p.stock + cnt : cnt + (c.base && pid in c.base ? p.stock - c.base[pid] : 0);   /* + lo vendido/entrado desde que se contó */")

# ---------------- K: archivo en vez de recorte
rep("  if (S.kardex.length > 4000) S.kardex.length = 4000;", "  if (S.kardex.length > 4000) amkArchivar('kardex', S.kardex, 4000);")
rep("if (S.audit.length > 5000) S.audit.length = 5000;", "if (S.audit.length > 5000) amkArchivar('audit', S.audit, 5000);", opt=True)

j = a.rindex('</script>')
a = a[:j] + r"""
/* ---- I: el capturador recuerda el stock que había al contar cada referencia ---- */
(function () {
  ['setCount', 'capScan'].forEach(name => {
    const f = window[name]; if (typeof f !== 'function') return;
    window[name] = function () {
      const r = f.apply(this, arguments), c = window._cap;
      if (c && c.counts) { c.base = c.base || {}; Object.keys(c.counts).forEach(pid => { if (!(pid in c.base)) { const p = S.products.find(x => x.id === pid); if (p) c.base[pid] = Number(p.stock) || 0; } }); }
      return r;
    };
  });
})();
/* ---- K: lo que sobra del kardex o la auditoría se guarda por mes en archive/<sede>/<sección>_AAAAMM ---- */
function amkArchivar(key, arr, max) {
  if (!DBX || DBX !== SUPA_DB) return;                 /* sin nube no se recorta: no se pierde nada */
  const old = arr.splice(max), byM = {};
  old.forEach(x => { const m = String(x.date || x.at || '').slice(0, 7).replace('-', '') || 'sinfecha'; (byM[m] = byM[m] || []).push(x); });
  Object.entries(byM).forEach(async ([m, L]) => {
    const path = 'archive/' + SEDE + '/' + key + '_' + m;
    for (let i = 0; i < 3; i++) {
      try { const s = await SUPA_DB.doc(path).get(); const prev = (s.exists && s.data() && s.data().v) || []; const ids = new Set(prev.map(x => x.id)); await SUPA_DB.doc(path).set({ v: prev.concat(L.filter(x => !ids.has(x.id))), at: nowISO() }); return; }
      catch (e) { await new Promise(r => setTimeout(r, 2000 * (i + 1))); }
    }
    arr.push(...L); save(key);                          /* no se pudo archivar: se devuelve para no perderlo */
  });
}
/* ---- L: antes de numerar una factura se toma el último número de la nube (dos equipos en la misma sede) ---- */
async function amkSyncNum() {
  if (DBX !== SUPA_DB) return;
  try {
    const s = await Promise.race([SUPA_DB.doc(NS() + 'config').get(), new Promise((_, r) => setTimeout(() => r(new Error('lento')), 2500))]);
    const rc = s.exists && s.data() && s.data().v; if (!rc || !rc.res) return;
    Object.keys(S.config.res || {}).forEach(k => { const ra = (rc.res[k] || {}).actual || 0; if (ra > (S.config.res[k].actual || 0)) S.config.res[k].actual = ra; });
  } catch (e) { }
}
(function () { const _g = grabarVenta; grabarVenta = async function () { if (!grabando) await amkSyncNum(); return _g.apply(this, arguments); }; })();
""" + a[j:]
p.write_text(a, encoding='utf-8'); print('ok', p, 'AMINK' if AMINK else 'MM')
