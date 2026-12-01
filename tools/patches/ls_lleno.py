"""Navegador lleno (fotos en localStorage): la copia local quedaba vieja mientras el registro de sincronía (SYN)
seguía avanzando; al volver a entrar la copia vieja se tomaba como "cambios sin subir" y PISABA la nube (80 -> 70).
Regla nueva: SYN solo se guarda cuando la copia local también se guardó. Si no cabe:
 - con nube conectada se borra la caché de fotos (ya están en la nube) y se reintenta; si sigue sin caber se borra la copia vieja;
 - se olvida SYN, así al entrar manda siempre la nube.
Uso: python -I ls_lleno.py <ruta a admin.html>"""
import sys, pathlib, re
p = pathlib.Path(sys.argv[1]); a = p.read_text(encoding='utf-8')
n = 0
def sub(m):
    global n; n += 1; return f"lsPut({m.group(1)});"
a = re.sub(r"try \{ localStorage\.setItem\(LS, (JSON\.stringify\([SM]\))\); \} catch \(e\) \{ \}", sub, a)
assert n >= 3, n
def rep(old, new):
    global a
    assert a.count(old) == 1, old[:60]; a = a.replace(old, new)
rep("const synSave = () => { try {", """let lsBad = false;   /* true: la copia local no se pudo guardar y no se compara con la nube */
function lsPut(v) {
  try { localStorage.setItem(LS, v); lsBad = false; return; } catch (e) { }
  if (DBX && DBX === SUPA_DB) {
    try { Object.keys(localStorage).filter(x => /^efimg_/.test(x)).forEach(x => localStorage.removeItem(x)); localStorage.setItem(LS, v); lsBad = false; return; } catch (e) { }
    try { localStorage.removeItem(LS); } catch (e) { }
  }
  lsBad = true; SYN = {}; try { localStorage.removeItem('yt_syn_' + SEDE); } catch (e) { }
}
const synSave = () => { if (lsBad) return; try {""")
rep("await DBX.doc(NS() + k).set({ v: S[k], at: nowISO() }); SYN[k] = h;", "await DBX.doc(NS() + k).set({ v: S[k], at: nowISO() }); if (!lsBad) SYN[k] = h;")
p.write_text(a, encoding='utf-8'); print('ok', p, n, 'escrituras')
