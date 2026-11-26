"""Quita el aviso heredado "Limpiar Supabase": borraba el catálogo publicado, el logo y TODAS las fotos images/*.
Uso: python -I quitar_limpiar.py <ruta a admin.html>"""
import sys, pathlib, re
p = pathlib.Path(sys.argv[1]); a = p.read_text(encoding='utf-8')
n0 = len(a)
a, k1 = re.subn(r"\n    const clearBtn = [^\n]*", "", a)
a, k2 = re.subn(r"\n    const supaBtn = [^\n]*", "", a)
a = a.replace("return supaBtn + banner + _inv.apply(this, arguments);", "return banner + _inv.apply(this, arguments);")
a, k3 = re.subn(r"\n/\* ---- V14: Borrar catálogo publicado.*?\n}\n", "\n", a, flags=re.S)
assert (k1, k2, k3) == (1, 1, 1) and 'ytClearPublishedCatalog' not in a and 'supaBtn' not in a, (k1, k2, k3)
p.write_text(a, encoding='utf-8'); print('ok', p, n0 - len(a), 'caracteres menos')
