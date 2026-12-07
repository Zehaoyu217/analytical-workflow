#!/usr/bin/env python3
"""Run the code cells of a notebook in order, in one fresh namespace. No Jupyter needed; used to test exported notebooks."""
import json, sys
nb = json.load(open(sys.argv[1]))
ns = {"__name__": "__main__"}
for i, c in enumerate(nb["cells"]):
    if c["cell_type"] != "code":
        continue
    src = c["source"] if isinstance(c["source"], str) else "".join(c["source"])
    exec(compile(src, "<nb cell %d>" % i, "exec"), ns)
