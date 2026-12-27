"""Every command must print its help and exit with 0."""
import subprocess, sys

bad = 0
for cmd in (['cli'], ['cli', 'gate'], ['cli', 'batch'], ['cli', 'mcp-config'], ['compare'], ['verify'], ['mcp_server']):
    for h in ('--help', '-h'):
        r = subprocess.run([sys.executable, '-m', 'omnimetric.' + cmd[0], *cmd[1:], h], stdin=subprocess.DEVNULL, capture_output=True, timeout=300)
        ok = r.returncode == 0 and len(r.stdout) > 100 and b'Traceback' not in r.stderr; bad += not ok
        print('ok  ' if ok else 'FAIL', *cmd, h, '->', r.returncode)
sys.exit(bool(bad))
