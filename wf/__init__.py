"""wf: a small kernel for agent-run analytical workflows.

Four verbs record what any analysis does:

    step(fn, *inputs, **params)    compute something        -> Handle
    decide(name, value, why=...)   fix a choice              -> Handle
    check(name, on, predicate)     assert a condition        -> bool
    claim(name, template, **h)     state a conclusion; its numbers are filled in from results

Run a `# %%` script with `python -m wf exec analysis.py` (or `python wf.py exec analysis.py`). Every run re-executes the
script from the top; results are cached by hash, so only new work runs. The ledger
(.wf/ledger.jsonl, append-only) is the single source of truth for the HTML monitor
and for the notebook export.

Standard library only. pandas / numpy are used when the analysis itself uses them.
"""
from .base import VERSION, WfError
from .kernel import (Handle, check, check_budget, check_confirmatory, check_lineage, check_reviewed, check_rows, claim,
                     decide, ref, register_digester, register_serializer, step, trials)

__version__ = VERSION
__all__ = ["step", "decide", "trials", "check", "check_rows", "check_budget", "check_lineage", "check_confirmatory",
           "check_reviewed", "claim", "ref", "register_digester", "register_serializer", "Handle", "WfError"]
