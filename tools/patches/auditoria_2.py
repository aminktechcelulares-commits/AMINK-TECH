"""Auditoría lote 2: el anticipo de las órdenes de servicio entra al cierre de caja (Z) y las fechas de las órdenes
se toman en hora de Colombia (antes, con la fecha UTC, lo de después de las 7 p.m. caía al día siguiente).
Uso: python -I auditoria_2.py <ruta a admin.html>"""
import sys, pathlib
p = pathlib.Path(sys.argv[1]); a = p.read_text(encoding='utf-8')
def rep(old, new, n=1):
    global a
    c = a.count(old)
    if c != n: raise SystemExit(f'{old[:70]!r}: {c} (esperadas {n})')
    a = a.replace(old, new)
rep("const today = () => new Date().toLocaleDateString('en-CA');",
    "const today = () => new Date().toLocaleDateString('en-CA');\nconst diaLocal = iso => iso ? new Date(iso).toLocaleDateString('en-CA') : '';   /* fecha de Colombia de un nowISO() */")
n = a.count("String(s.deliveredAt).slice(0, 10)") + a.count("String(s.createdAt).slice(0, 10)")
a = a.replace("String(s.deliveredAt).slice(0, 10)", "diaLocal(s.deliveredAt)").replace("String(s.createdAt).slice(0, 10)", "diaLocal(s.createdAt)")
assert n >= 3, n
# cierre Z: anticipos de órdenes recibidos en el día
rep("  const abonos = S.credits.reduce((a, cr) => a + (cr.payments || []).filter(p => p.date === c.id && p.method === 'efectivo').reduce((b, p) => b + p.amount, 0), 0);",
    "  const antic = S.services.filter(s => s.advance > 0 && diaLocal(s.createdAt) === c.id);   /* anticipos de órdenes de servicio */\n"
    "  const abonos = S.credits.reduce((a, cr) => a + (cr.payments || []).filter(p => p.date === c.id && p.method === 'efectivo').reduce((b, p) => b + p.amount, 0), 0) + antic.filter(s => s.advMethod === 'efectivo').reduce((a, s) => a + s.advance, 0);")
rep("  const abonosTot = S.credits.reduce((a, cr) => a + (cr.payments || []).filter(p => p.date === c.id).reduce((b, p) => b + p.amount, 0), 0);",
    "  const abonosTot = S.credits.reduce((a, cr) => a + (cr.payments || []).filter(p => p.date === c.id).reduce((b, p) => b + p.amount, 0), 0) + antic.reduce((a, s) => a + s.advance, 0);")
p.write_text(a, encoding='utf-8'); print('ok', p, n, 'fechas')
