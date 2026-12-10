import os, re, sys
text = open(sys.argv[1], encoding="utf-8", newline="").read()
pat = r"<!-- wf:file (\S+) -->\n(`{4,})[a-z]*\n(.*?)\2\n<!-- wf:end -->"
for path, fence, body in re.findall(pat, text, re.S):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    open(path, "w", encoding="utf-8", newline="").write(body)
    print("wrote", path)
