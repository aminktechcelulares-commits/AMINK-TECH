"""El catálogo público se arma en memoria. Antes se leía de localStorage ('ep_web_inv'); cuando el navegador
se llenaba con las fotos, esa copia dejaba de actualizarse y se seguía publicando la vieja (70 en inventario, 1 en la web).
Uso: python -I catalogo_memoria.py <ruta a admin.html>"""
import sys, pathlib
p = pathlib.Path(sys.argv[1]); a = p.read_text(encoding='utf-8')
def rep(old, new):
    global a
    assert a.count(old) == 1, (old[:60], a.count(old)); a = a.replace(old, new)
rep("    localStorage.setItem('ep_web_inv', JSON.stringify({ at: nowISO(), items: out }));",
    "    window.ytWebInv = { at: nowISO(), items: out };\n    try { localStorage.setItem('ep_web_inv', JSON.stringify(window.ytWebInv)); } catch (e) { }   /* el navegador puede estar lleno de fotos */")
rep("const d = JSON.parse(localStorage.getItem('ep_web_inv') || '{}'); d.site = ytPublicSite();",
    "const d = Object.assign({}, window.ytWebInv || JSON.parse(localStorage.getItem('ep_web_inv') || '{}')); d.site = ytPublicSite();")
p.write_text(a, encoding='utf-8'); print('ok', p)
