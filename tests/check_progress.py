"""Progress lines go to stderr only: stdout and the exit code are the same with and without them."""
import os, re, subprocess, sys

root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
code = 'import sys\nfrom omnimetric import progress, cli\nprogress.FIRST = progress.EVERY = 0.2\nsys.exit(cli.main())'
out = []
for on in ('1', '0'):
    r = subprocess.run([sys.executable, '-c', code, 'examples/00_base.glb', 'examples/08_missing_bolts.glb', '--brief', '--norender', '--fail-on', 'fail'],
                       cwd=root, capture_output=True, env=dict(os.environ, OMNIMETRIC_PROGRESS=on), timeout=1200)
    out.append((r.returncode, re.sub(rb'[|] [0-9.]+ s', b'', r.stdout), r.stderr.decode('utf-8', 'replace').count('omnimetric: ')))
checks = [('exit code 1 (the verdict is fail) both times', out[0][0] == out[1][0] == 1), ('same stdout (without the running time)', out[0][1] == out[1][1] and len(out[0][1]) > 0),
          ('lines on stderr', out[0][2] > 1), ('no lines with OMNIMETRIC_PROGRESS=0', out[1][2] == 0)]
for label, ok in checks: print('ok  ' if ok else 'FAIL', label)
sys.exit(not all(ok for _, ok in checks))
