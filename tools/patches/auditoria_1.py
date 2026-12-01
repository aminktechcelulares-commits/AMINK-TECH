"""Correcciones verificadas de la auditoría (lote 1).
 - Topes de descuento y egreso: aplicaban solo al perfil 'comercial', que en AMINK ya no existe ('sede').
 - Copia previa del navegador por sede (antes una sola para las dos: "Recuperar" podía meter Chapinero en Modelia).
 - Tras grabar, el tipo de documento vuelve a FACTURA (después de una cotización las ventas seguían como cotización).
 - Anular crédito, borrar gasto y eliminar producto: solo gerencia, con confirmación y registro en auditoría.
 - Entrada de stock respeta el stock negativo; los productos inactivos no salen en el catálogo web.
Uso: python -I auditoria_1.py <ruta a admin.html>"""
import sys, pathlib, re
p = pathlib.Path(sys.argv[1]); a = p.read_text(encoding='utf-8')
def rep(old, new, n=1):
    global a
    c = a.count(old)
    if c != n: raise SystemExit(f'{old[:70]!r}: {c} (esperadas {n})')
    a = a.replace(old, new)
rep("if (perfil() === 'comercial' && f.valor > S.config.fiscal.topeEgresoComercial)", "if (perfil() !== 'gerencia' && f.valor > S.config.fiscal.topeEgresoComercial)")
rep("if (perfil() === 'comercial' && pct > S.config.fiscal.topeDescComercial)", "if (perfil() !== 'gerencia' && pct > S.config.fiscal.topeDescComercial)")
# copia previa por sede (ytRecCand sigue leyendo también las copias viejas compartidas)
rep("['ef_gestion_v1_bak', 'ef_gestion_v1_bak2'].forEach(key => {", "['ef_gestion_v1_bak_' + SEDE, 'ef_gestion_v1_bak2_' + SEDE, 'ef_gestion_v1_bak', 'ef_gestion_v1_bak2'].forEach(key => {")
rep("(localStorage.getItem('ef_gestion_v1_bak_at') || '') + '|' + S.products", "(localStorage.getItem('ef_gestion_v1_bak_at_' + SEDE) || '') + '|' + S.products")
n0 = a.count("'ef_gestion_v1_bak")
a = re.sub(r"'ef_gestion_v1_bak(2|_at)?'(?! \+ SEDE)(?!, 'ef_gestion_v1_bak2'\])", lambda m: f"'ef_gestion_v1_bak{m.group(1) or ''}_' + SEDE", a)
a = a.replace("'ef_gestion_v1_bak_' + SEDE, 'ef_gestion_v1_bak2_' + SEDE, 'ef_gestion_v1_bak_' + SEDE, 'ef_gestion_v1_bak2_' + SEDE]",
              "'ef_gestion_v1_bak_' + SEDE, 'ef_gestion_v1_bak2_' + SEDE, 'ef_gestion_v1_bak', 'ef_gestion_v1_bak2']")
# tipo de documento vuelve a FACTURA
rep("posHdr = { ...posHdr, nit: '', clientName: 'CONSUMIDOR FINAL', clientId: null, dctoEf: 0,", "posHdr = { ...posHdr, docKind: 'FACTURA', nit: '', clientName: 'CONSUMIDOR FINAL', clientId: null, dctoEf: 0,", n=2)
rep("cart = []; pays = []; posHdr = { ...posHdr, nit: '', clientName: 'Consumidor final'", "cart = []; pays = []; posHdr = { ...posHdr, docKind: 'FACTURA', nit: '', clientName: 'Consumidor final'")
# acciones destructivas: solo gerencia, con confirmación y auditoría
G = "if (perfil() !== 'gerencia') return toast('Solo gerencia puede hacer esto', '🔐'); "
rep("function anularCredito(id) { const c = S.credits.find(x => x.id === id); c.status = 'cancelado';",
    "function anularCredito(id) { " + G + "const c = S.credits.find(x => x.id === id); if (!c || !confirm('¿Anular este crédito? La deuda deja de figurar en cartera.')) return; try { audit('CREDITO_ANULADO', (c.clientName || '') + ' · ' + money(c.total || 0)); } catch (e) { } c.status = 'cancelado';")
rep("function borrarGasto(id) { S.expenses = S.expenses.filter(g => g.id !== id);",
    "function borrarGasto(id) { " + G + "const g0 = S.expenses.find(g => g.id === id); if (!g0 || !confirm('¿Eliminar este gasto? Cambia los reportes de ese día.')) return; try { audit('GASTO_ELIMINADO', (g0.desc || g0.concept || '') + ' · ' + money(g0.amount || g0.valor || 0)); } catch (e) { } S.expenses = S.expenses.filter(g => g.id !== id);")
rep("function v8Borrar(id) {\n  const p = S.products.find(x => x.id === id); if (!p) return;",
    "function v8Borrar(id) {\n  " + G + "\n  const p = S.products.find(x => x.id === id); if (!p) return;")
# stock negativo en entradas y catálogo sin inactivos
rep("p.stock = prevStock + q; p.cost = newCost;", "p.stock = (Number(p.stock) || 0) + q; p.cost = newCost;")
rep("hidden: !!p.webHidden, agotado", "hidden: !!(p.webHidden || p.inactive), agotado")
a = a.replace("'ef_gestion_v1_bak', 'ef_gestion_v1_bak2_' + SEDE]", "'ef_gestion_v1_bak', 'ef_gestion_v1_bak2']")
assert "'ef_gestion_v1_bak'" in a and "'ef_gestion_v1_bak_' + SEDE" in a
p.write_text(a, encoding='utf-8'); print('ok', p)
