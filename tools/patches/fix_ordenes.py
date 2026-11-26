"""Órdenes de servicio: la entregada sale del tablero y los ingresos no se cuentan dos veces.
Uso: python -I fix_ordenes.py <ruta a admin.html>   (se aplica una sola vez; falla si el texto ya cambió)

Regla de ingresos: una orden entregada se cuenta UNA vez, por su valor completo (servicio), desde S.services.
Su factura (venta type 'servicio', total = saldo) sigue en Facturas, caja y medios de pago, pero se excluye
de las sumas de ingresos que ya suman las órdenes. Si esa factura se anula, la orden deja de contar."""
import sys, pathlib

p = pathlib.Path(sys.argv[1]); a = p.read_text(encoding='utf-8')


def rep(old, new, n=1):
    global a
    c = a.count(old)
    if c != n: raise SystemExit(f'{old[:70]!r}: {c} coincidencias (esperadas {n})')
    a = a.replace(old, new)


# --- ingresos: las facturas de órdenes no se suman otra vez (ya cuentan como servicio)
rep("S.sales.filter(v => v.date >= from && v.date <= to && v.status !== 'anulada').forEach(v => { rev += v.total;",
    "S.sales.filter(v => v.date >= from && v.date <= to && v.status !== 'anulada' && v.type !== 'servicio').forEach(v => { rev += v.total;")
rep("const mesVentas = S.sales.filter(v => monthKey(v.date) === mk && v.status !== 'anulada')",
    "const mesVentas = S.sales.filter(v => monthKey(v.date) === mk && v.status !== 'anulada' && v.type !== 'servicio')")
rep("const serie = meses.map(m => S.sales.filter(v => monthKey(v.date) === m && v.status !== 'anulada')",
    "const serie = meses.map(m => S.sales.filter(v => monthKey(v.date) === m && v.status !== 'anulada' && v.type !== 'servicio')")
rep("S.sales.filter(v => v.status !== 'anulada' && v.date >= coF.from && v.date <= coF.to && v.seller",
    "S.sales.filter(v => v.status !== 'anulada' && v.type !== 'servicio' && v.date >= coF.from && v.date <= coF.to && v.seller")
rep("const ventas = S.sales.filter(v => v.status !== 'anulada' && v.date >= from && v.date <= to);",
    "const ventas = S.sales.filter(v => v.status !== 'anulada' && v.type !== 'servicio' && v.date >= from && v.date <= to);")
# --- una orden cuya factura se anuló deja de contar como ingreso
n = a.count("S.services.filter(s => s.deliveredAt && ")
rep("S.services.filter(s => s.deliveredAt && ", "S.services.filter(s => s.deliveredAt && !servAnul(s) && ", n)
rep("const EST_SERV = {", "const servAnul = s => !!(s.invoiceId && (S.sales.find(v => v.id === s.invoiceId) || {}).status === 'anulada');\nconst EST_SERV = {")

# --- tablero: "Entregado" es solo zona para soltar; las entregadas se ven en Lista → Entregadas
rep("const it = list.filter(s => s.status === k);", "const it = k === 'entregado' ? [] : list.filter(s => s.status === k);")
rep('<div class="col-b" data-status="${k}">${it.map(ticketHTML).join(\'\') || `<div class="tiny muted" style="padding:14px 4px;text-align:center">Sin órdenes</div>`}</div>',
    '<div class="col-b" data-status="${k}">${it.map(ticketHTML).join(\'\') || (k === \'entregado\' ? `<div class="tiny muted" style="padding:14px 4px;text-align:center">Suelta aquí la orden para entregarla y facturarla.<br>Las entregadas están en 📋 Lista → ✅ Entregadas.</div>` : `<div class="tiny muted" style="padding:14px 4px;text-align:center">Sin órdenes</div>`)}</div>')
rep("[['pipeline', '🔄 Pipeline'], ['lista', '📋 Lista'], ['cancel', '🚫 Canceladas']]",
    "[['pipeline', '🔄 Pipeline'], ['lista', '📋 Lista'], ['entregadas', '✅ Entregadas'], ['cancel', '🚫 Canceladas']]")
rep("(servVista === 'cancel' ? list.filter(s => s.status === 'cancelado') : list)",
    "(servVista === 'cancel' ? list.filter(s => s.status === 'cancelado') : servVista === 'entregadas' ? list.filter(s => s.status === 'entregado') : list.filter(s => !['entregado', 'cancelado'].includes(s.status)))")
# --- factura de orden anulada: la orden vuelve a "Listo" para entregarla y facturarla de nuevo
j = a.rindex('</script>')
a = a[:j] + """
/* ---- orden cuya factura se anuló: vuelve a Listo (se puede volver a entregar y facturar) ---- */
function servSync() {
  let n = 0;
  (S.services || []).forEach(s => { if (!servAnul(s)) return; const v = S.sales.find(x => x.id === s.invoiceId);
    (s.history = s.history || []).push({ at: nowISO(), t: 'Factura ' + (v.invoice || '') + ' anulada: la orden vuelve a Listo' });
    Object.assign(s, { status: 'listo', deliveredAt: null, invoiceId: null, invoiceNum: null, payMethod: null, payBank: null, payRef: null }); n++; });
  if (n) save('services');
}
(function () { const _r = render; render = function () { try { servSync(); } catch (e) { } return _r.apply(this, arguments); }; })();
""" + a[j:]
p.write_text(a, encoding='utf-8'); print('ok', p.name, 'órdenes filtradas:', n)
