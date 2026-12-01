"""Catálogo público: si una tanda de fotos falla (mala señal), se reintenta en 3, 6 y 12 s en vez de quedarse cargando.
Tandas de 12 fotos (antes 24, ~2 MB por petición) para que en el celular aparezcan antes.
Uso: python -I catalogo_fotos_reintento.py <ruta a index.html>"""
import sys, pathlib
p = pathlib.Path(sys.argv[1]); a = p.read_text(encoding='utf-8')
assert 'imgTry' not in a
def rep(old, new):
    global a
    if a.count(old) != 1: raise SystemExit(f'{old[:70]!r}: {a.count(old)}')
    a = a.replace(old, new)
rep("const ids = [...imgQ].slice(0, 24);", "const ids = [...imgQ].slice(0, 12);")
rep("  } catch (e) { /* sin conexión: se reintenta cuando la tarjeta vuelva a pintarse */ }\n  ids.forEach(i => inflight.delete(i));",
    "  } catch (e) {                                   /* sin conexión: se reintenta con espera creciente */\n    ids.forEach(i => inflight.delete(i)); const n = (imgTry[ids[0]] || 0) + 1;\n    if (n <= 3) { ids.forEach(i => imgTry[i] = n); setTimeout(() => { ids.forEach(i => { if (!(i in IMG)) imgQ.add(i); }); flushImgs(); }, 3000 * 2 ** (n - 1)); }\n    return;\n  }\n  ids.forEach(i => inflight.delete(i));")
rep("async function flushImgs() {", "const imgTry = {};\nasync function flushImgs() {")
p.write_text(a, encoding='utf-8'); print('ok', p)
