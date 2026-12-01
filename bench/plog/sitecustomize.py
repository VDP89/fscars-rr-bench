"""Process log for Python invocations: argv and cwd appended to $BENCH_PLOG (portable fallback of strace)."""
import json
import os
import sys
import time

_path = os.environ.get("BENCH_PLOG")
if _path:
    try:
        with open(_path, "a", encoding="utf-8") as _fh:
            _fh.write(json.dumps({"argv": list(getattr(sys, "orig_argv", sys.argv)), "cwd": os.getcwd(),
                                  "t": time.time()}) + "\n")
    except OSError:
        pass
