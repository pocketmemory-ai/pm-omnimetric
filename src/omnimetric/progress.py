"""Progress lines for long checks. They go to stderr only, so stdout (the verdict or the JSON) and the exit code stay the same.

The first line comes after 5 seconds, then one every 15 seconds. OMNIMETRIC_PROGRESS=0 turns them off."""
import os, sys, threading, time

FIRST, EVERY = 5.0, 15.0
_now = None


class show:
    """with progress.show(): ...  (library calls without it print nothing)"""
    def __enter__(self):
        global _now
        self.t0 = time.time(); self.stage = 'reading the files'; self.done = threading.Event()
        if os.environ.get('OMNIMETRIC_PROGRESS', '1') != '0':
            _now = self; threading.Thread(target=self._run, daemon=True).start()
        return self

    def __exit__(self, *_):
        global _now
        self.done.set(); _now = None

    def _run(self):
        wait = FIRST
        while not self.done.wait(wait):
            try: sys.stderr.write(f'omnimetric: {self.stage} ... {time.time() - self.t0:.0f} s\n'); sys.stderr.flush()
            except Exception: return   # stderr is closed: the check itself goes on
            wait = EVERY


def stage(name):
    if _now is not None: _now.stage = name
