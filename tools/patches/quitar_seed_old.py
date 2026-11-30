"""Quita la lista de códigos de la tienda plantilla (YT_SEED_OLD): al entrar borraba los productos con esos
códigos, p. ej. un "Cargador" nuevo recibe CAR-001 y desaparecía del inventario, la nube y el catálogo.
Uso: python -I quitar_seed_old.py <ruta a admin.html>"""
import sys, pathlib, re
p = pathlib.Path(sys.argv[1]); a = p.read_text(encoding='utf-8')
a, k = re.subn(r"window\.YT_SEED_OLD=new Set\(\[[^\]]*\]\);\n", "", a)
assert k == 1 and 'YT_SEED_OLD=new' not in a, k
p.write_text(a, encoding='utf-8'); print('ok', p)
