"""A STEP, IFC or USD file without its optional package gives exit code 2 and names what to install, not "conversion failed"."""
import json, os, subprocess, sys, tempfile

d = tempfile.mkdtemp(); root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); glb = os.path.join(root, 'examples', '00_base.glb'); bad = 0
for module, extra, name, text in (('OCP', 'cad', 'a.step', 'ISO-10303-21;\nHEADER;\nENDSEC;\nDATA;\nENDSEC;\nEND-ISO-10303-21;\n'), ('ifcopenshell', 'ifc', 'a.ifc', 'ISO-10303-21;\nEND-ISO-10303-21;\n'), ('pxr', 'usd', 'a.usda', '#usda 1.0\n')):
    p = os.path.join(d, name)
    with open(p, 'w') as f: f.write(text)
    code = f'import sys; sys.modules[{module!r}] = None\nfrom omnimetric import cli\nsys.exit(cli.main({[p, glb, "--brief", "--norender"]!r}))'
    r = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, encoding='utf-8', errors='replace'); out = r.stdout.strip().splitlines()[-1:] or ['']
    ok = r.returncode == 2 and f'pip install "pm-omnimetric[{extra}]"' in json.loads(out[0] or '{}').get('msg', ''); bad += not ok
    print('ok  ' if ok else 'FAIL', f'{name} without {module}: exit {r.returncode}, {ascii(out[0][:200])}')
sys.exit(bool(bad))
