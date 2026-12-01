"""AMINK: si cambia el PIN de un perfil (Consolidado tiene PIN propio), se guarda la configuración en la nube.
Uso: python -I pin_guardar.py <ruta a admin.html>"""
import sys, pathlib
p = pathlib.Path(sys.argv[1]); a = p.read_text(encoding='utf-8')
if 'var AMK_PIN' not in a or 'amkPinGuardado' in a: raise SystemExit('no aplica')
j = a.rindex('</script>')
a = a[:j] + """
/* PIN por perfil: si amkPrepSede cambió algún PIN, se guarda la configuración (amkPinGuardado) */
(function () { const _p = amkPrepSede; amkPrepSede = function () { const pins = () => JSON.stringify(((S.config || {}).users || []).map(u => u.id + ':' + u.pin)); const a = pins(); const r = _p.apply(this, arguments); if (pins() !== a) save('config'); return r; }; })();
""" + a[j:]
p.write_text(a, encoding='utf-8'); print('ok', p)
