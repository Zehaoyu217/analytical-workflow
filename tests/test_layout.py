"""The packaging rules of contracts/README.md, checked on every module of wf/ (so phase 5 can concatenate them).

1. Siblings are imported only as top-level `from .module import names` or `from . import modules`.
2. No two modules define the same top-level name.
3. Module-level imports are standard library only (I9).
"""
import ast, os, sys, unittest

from tests.helpers import ROOT

PKG = os.path.join(ROOT, "wf")
ORDER_FREE = {"__all__", "__version__"}


def modules():
    for f in sorted(os.listdir(PKG)):
        if f.endswith(".py"):
            with open(os.path.join(PKG, f), encoding="utf-8") as fh:
                yield f, ast.parse(fh.read(), f)


def top_names(tree):
    out = set()
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out.add(n.name)
        elif isinstance(n, (ast.Assign, ast.AnnAssign)):
            for t in (n.targets if isinstance(n, ast.Assign) else [n.target]):
                for x in ast.walk(t):
                    if isinstance(x, ast.Name):
                        out.add(x.id)
    return out - ORDER_FREE


class Layout(unittest.TestCase):
    def test_sibling_imports_are_top_level_and_relative(self):
        for f, tree in modules():
            top = set(map(id, tree.body))
            for n in ast.walk(tree):
                if isinstance(n, ast.ImportFrom) and n.level:
                    self.assertIn(id(n), top, "%s:%d relative import inside a block" % (f, n.lineno))
                    self.assertEqual(n.level, 1, "%s:%d" % (f, n.lineno))
                if isinstance(n, ast.Import) and any(a.name == "wf" or a.name.startswith("wf.") for a in n.names):
                    self.fail("%s:%d imports wf by absolute name" % (f, n.lineno))
                if isinstance(n, ast.ImportFrom) and not n.level and (n.module or "").split(".")[0] == "wf":
                    self.fail("%s:%d imports from wf by absolute name" % (f, n.lineno))

    def test_no_duplicate_top_level_names(self):
        seen = {}
        for f, tree in modules():
            for name in top_names(tree):
                self.assertNotIn(name, seen, "%s defines %s, already defined in %s" % (f, name, seen.get(name)))
                seen[name] = f

    def test_module_level_imports_are_stdlib(self):
        std = set(sys.stdlib_module_names)
        for f, tree in modules():
            for n in tree.body:
                if isinstance(n, ast.Import):
                    for a in n.names:
                        self.assertIn(a.name.split(".")[0], std, "%s:%d imports %s at module level" % (f, n.lineno, a.name))
                elif isinstance(n, ast.ImportFrom) and not n.level:
                    self.assertIn(n.module.split(".")[0], std, "%s:%d imports %s at module level" % (f, n.lineno, n.module))


if __name__ == "__main__":
    unittest.main()
