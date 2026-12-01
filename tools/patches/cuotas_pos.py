"""Venta a crédito o fiada desde el POS: número de cuotas, frecuencia y fecha de la primera cuota.
- Crédito: el plan de cuotas queda en el crédito (antes, siempre 1 cuota a los días de crédito del cliente).
- Fiado: el plan queda en la venta; el cobro acepta abonos parciales y Cobros pendientes muestra la próxima cuota.
Uso: python -I cuotas_pos.py <ruta a admin.html>"""
import sys, pathlib
p = pathlib.Path(sys.argv[1]); a = p.read_text(encoding='utf-8')
assert 'function fiProx' not in a


def rep(old, new, n=1):
    global a
    c = a.count(old)
    if c != n: raise SystemExit(f'{old[:80]!r}: {c} (esperadas {n})')
    a = a.replace(old, new)


# --- POS: campos del plan bajo el medio Crédito o Fiado
rep("""      ${p.method === 'fiado' ? `<div class="pv-ref"><label class="pv-lab" style="margin:0">Se compromete a pagar el</label><input class="pv-in" type="date" value="${posHdr.fiadoDue || addDays(today(), 8)}" onchange="posHdr.fiadoDue=this.value"></div>` : ''}</div>`;""",
    """      ${['fiado', 'credito'].includes(p.method) ? planPosHTML(p, i) : ''}</div>`;""")

# --- cobrar fiado: abono parcial
rep("""      <label class="field" style="margin-top:12px"><span>Medio de pago</span><select name="method" onchange="document.getElementById('cfBank')""",
    """      ${fiPlanHTML(v)}<label class="field" style="margin-top:12px"><span>Valor que paga</span>${mnyInput('monto', Math.min(saldo, (fiProx(v) || {}).amount || saldo))}</label>
      <label class="field"><span>Medio de pago</span><select name="method" onchange="document.getElementById('cfBank')""")
rep("""      v.status = 'ok'; if (v.fiado) { v.fiado.paid = true; v.fiado.settledDate = today(); v.fiado.settledMethod = f.method; v.fiado.settledBank = f.banco || ''; }""",
    """      const pago = Math.round(Number(f.monto) || 0); if (pago <= 0) return toast('Escribe el valor que paga', '⚠️'); if (pago > saldo + 0.5) return toast('El pago supera el saldo (' + money(saldo) + ')', '🚫');
      const resta = Math.max(0, saldo - pago);
      if (v.fiado) { (v.fiado.abonos = v.fiado.abonos || []).push({ date: today(), at: nowISO(), sid: c.sid, amount: pago, method: f.method, bank: f.banco || '', ref: f.ref || '' }); v.fiado.amount = resta; fiMarcar(v); }
      if (resta > 0) { v.cobradoCon = f.method + (f.banco ? ' · ' + f.banco : ''); S.cashMoves.unshift({ id: uid('mc'), code: consec('MC'), sid: c.sid, date: today(), at: nowISO(), tipo: 'INGRESO', concepto: 'Abono fiado ' + (v.invoice || v.code), tercero: v.clientName, valor: pago, medio: f.method, banco: f.banco || '', soporte: f.ref || '', user: curUser()?.nombre || S.config.user }); audit('ABONO_FIADO', (v.invoice || v.code) + ' ' + money(pago) + ' · resta ' + money(resta), v.code); save('sales', 'cashMoves', 'counters'); closeModal(); render(); return toast('Abono registrado · resta ' + money(resta), '💵'); }
      saldo = pago;   /* el ingreso de caja es lo que paga ahora */
      v.status = 'ok'; if (v.fiado) { v.fiado.paid = true; v.fiado.settledDate = today(); v.fiado.settledMethod = f.method; v.fiado.settledBank = f.banco || ''; }""")
rep("  const saldo = v.fiado ? v.fiado.amount : ((v.payments || []).find(p => p.method === 'fiado')?.amount || v.total);\n  modal({\n    title: 'Cobrar fiado",
    "  let saldo = v.fiado ? v.fiado.amount : ((v.payments || []).find(p => p.method === 'fiado')?.amount || v.total);\n  modal({\n    title: 'Cobrar fiado")

# --- Cobros pendientes: la fecha es la de la próxima cuota
rep("saldo: v.fiado.amount || v.total, due: v.fiado.due, u: urg(v.fiado.due),",
    "saldo: v.fiado.amount || v.total, due: (fiProx(v) || {}).date || v.fiado.due, u: urg((fiProx(v) || {}).date || v.fiado.due),")

# --- al grabar: se arma el plan
rep("""    if (fp && S.sales.length > n0 && S.sales[0].docKind === 'FACTURA') { const v = S.sales[0]; v.status = 'pendiente'; v.fiado = { amount: amt, due, paid: false }; v.metodo = 'FIADO'; posHdr.fiadoDue = ''; save('sales'); if (route === 'pos') render(); }""",
    """    if (fp && S.sales.length > n0 && S.sales[0].docKind === 'FACTURA') { const v = S.sales[0], n = Math.max(1, Number(posHdr.fiN) || 1); v.status = 'pendiente'; v.fiado = { amount: amt, total: amt, due, paid: false, cuotas: n, freq: posHdr.fiFreq || 'mensual', schedule: buildPlan(amt, n, posHdr.fiFreq || 'mensual', due) }; v.metodo = 'FIADO'; posHdr.fiadoDue = ''; posHdr.fiN = 1; save('sales'); if (route === 'pos') render(); }
    if (S.sales.length > n0 && S.sales[0].creditId) { const cr = S.credits.find(x => x.id === S.sales[0].creditId), n = Math.max(1, Number(posHdr.crN) || 1);
      if (cr && (n > 1 || posHdr.crFirst)) { const first = posHdr.crFirst || cr.firstDue, fr = posHdr.crFreq || 'mensual'; Object.assign(cr, { installments: n, freq: fr, firstDue: first, schedule: buildPlan(cr.grandTotal, n, fr, first) }); save('credits'); }
      posHdr.crN = 1; posHdr.crFirst = ''; if (route === 'pos') render(); }""")

j = a.rindex('</script>')
a = a[:j] + r"""
/* ---- plan de cuotas al vender a crédito o fiado ---- */
function planPosHTML(p, i) {
  const k = p.method === 'fiado' ? 'fi' : 'cr', cli = posHdr.clientId && S.clients.find(x => x.id === posHdr.clientId);
  const first = k === 'fi' ? (posHdr.fiadoDue || addDays(today(), 8)) : (posHdr.crFirst || addDays(today(), (cli && cli.diasCredito) || 30));
  const n = Math.max(1, Number(posHdr[k + 'N']) || 1), fr = posHdr[k + 'Freq'] || 'mensual';
  const setF = k === 'fi' ? 'posHdr.fiadoDue=this.value' : 'posHdr.crFirst=this.value';
  return `<div class="pv-ref" style="flex-wrap:wrap;gap:6px">
    <label class="pv-lab" style="margin:0;width:100%">Cuotas · frecuencia · primera fecha</label>
    <input class="pv-in" type="number" min="1" max="60" value="${n}" style="width:70px" title="Número de cuotas" onchange="posHdr.${k}N=Math.max(1,Math.min(60,Number(this.value)||1));planPosTxt('${k}',${i})">
    <select class="pv-in" style="width:auto" onchange="posHdr.${k}Freq=this.value;planPosTxt('${k}',${i})">${[['semanal', 'Semanal'], ['quincenal', 'Quincenal'], ['mensual', 'Mensual']].map(([v, l]) => `<option value="${v}" ${v === fr ? 'selected' : ''}>${l}</option>`).join('')}</select>
    <input class="pv-in" type="date" value="${first}" style="width:auto" onchange="${setF};planPosTxt('${k}',${i})">
    <span class="tiny muted" id="pvplan${i}" style="width:100%">${planPosRes(k, p.amount)}</span></div>`;
}
function planPosRes(k, monto) {
  const n = Math.max(1, Number(posHdr[k + 'N']) || 1), fr = { semanal: 'semanales', quincenal: 'quincenales', mensual: 'mensuales' }[posHdr[k + 'Freq'] || 'mensual'];
  return n === 1 ? 'Un solo pago' : (monto > 0 ? n + ' cuotas ' + fr + ' de ' + money(Math.round(monto / n)) : n + ' cuotas ' + fr);
}
function planPosTxt(k, i) { const e = document.getElementById('pvplan' + i); if (e) e.textContent = planPosRes(k, (pays[i] || {}).amount || 0); }
/* fiado con cuotas: próxima cuota sin pagar y marcado de cuotas según lo abonado */
function fiProx(v) { return ((v.fiado && v.fiado.schedule) || []).find(q => !q.paid) || null; }
function fiMarcar(v) {
  const f = v.fiado; if (!f || !f.schedule) return;
  const pagado = (f.total || 0) - (f.amount || 0); let acc = 0;
  f.schedule.forEach(q => { acc += q.amount; q.paid = acc <= pagado + 0.5; });
  const nx = fiProx(v); if (nx) f.due = nx.date;
}
function fiPlanHTML(v) {
  const f = v.fiado; if (!f || !f.schedule || f.schedule.length < 2) return '';
  return `<table class="tbl" style="margin-top:10px"><thead><tr><th>#</th><th>Fecha</th><th class="num">Cuota</th><th></th></tr></thead><tbody>${f.schedule.map(q => `<tr><td>${q.n}</td><td>${dmy(q.date)}</td><td class="num">${money(q.amount)}</td><td>${q.paid ? '<span class="tag g">Pagada</span>' : q.date < today() ? '<span class="tag r">Vencida</span>' : ''}</td></tr>`).join('')}</tbody></table>`;
}
""" + a[j:]
p.write_text(a, encoding='utf-8'); print('ok', p)
