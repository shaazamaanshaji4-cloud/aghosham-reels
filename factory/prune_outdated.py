"""Delete retired scripts from the bank (9 Dec 2026, owner: a script that will never be posted should not take space).
For every id in bank/OUTDATED.json, removes its definition from the bank files: a top-level call like duo("id", ...) /
toon("id", ...) / lst("id", ...), or a {"id": "id", ...} entry inside a list. Each file must still parse and load after the
edit, or it is left untouched. The id stays in OUTDATED.json so an already-built copy is dropped and never posted.
Run by rules_watch.py after it retires scripts, and by the weekly review."""
import ast, os, glob, json, sys, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def first_str(node):
    if isinstance(node, ast.Call) and node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str): return node.args[0].value
    if isinstance(node, ast.Dict):
        for k, v in zip(node.keys, node.values):
            if isinstance(k, ast.Constant) and k.value == "id" and isinstance(v, ast.Constant): return v.value
    return None

def spans(tree, ids):
    out = []
    for st in tree.body:   # top-level statements: duo("x", ...)
        if isinstance(st, ast.Expr) and first_str(st.value) in ids: out.append((st.lineno, st.end_lineno, first_str(st.value)))
    for node in ast.walk(tree):   # list entries: {"id": "x", ...} or duo("x", ...) inside S = [...]
        if isinstance(node, (ast.List, ast.Tuple)):
            for el in node.elts:
                if first_str(el) in ids: out.append((el.lineno, el.end_lineno, first_str(el)))
    return out

def prune(dry=False):
    ids = set(json.load(open(f"{ROOT}/bank/OUTDATED.json"))["ids"]); gone = []
    for f in glob.glob(f"{ROOT}/bank/**/*.py", recursive=True):
        src = open(f, encoding="utf-8").read()
        if not any(i in src for i in ids): continue
        try: sp = spans(ast.parse(src), ids)
        except SyntaxError: continue
        if not sp: continue
        L = src.split("\n")
        for a, b, i in sorted(set(sp), reverse=True):
            # only whole lines that belong to this entry (an entry sharing a line with another is skipped)
            if (L[a - 1].lstrip().startswith(("duo(", "toon(", "lst(", "chat(", "{", "dict(")) or L[a - 1].lstrip()[:1].isalpha()):
                del L[a - 1:b]; gone.append(i)
        new = "\n".join(L)
        try: ast.parse(new)
        except SyntaxError: print("skip (would break)", f); gone = [g for g in gone if g not in {s[2] for s in sp}]; continue
        if not dry: open(f, "w", encoding="utf-8").write(new)
    if gone and not dry:   # the whole bank must still load
        r = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0,'factory'); import build; print(len(build.load_bank()))"], cwd=ROOT, capture_output=True, text=True)
        if r.returncode: subprocess.run(["git", "checkout", "--", "bank"], cwd=ROOT); print("bank failed to load, undone:", r.stderr[-300:]); return []
    print(f"deleted {len(gone)} retired script(s): {', '.join(sorted(set(gone)))}")
    return sorted(set(gone))

if __name__ == "__main__": prune("--dry" in sys.argv)
