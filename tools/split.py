import os, re, sys
text = open(sys.argv[1], encoding="utf-8").read()
pat = r"<!-- wf:file (\S+) -->\n````[a-z]*\n(.*?)\n````\n<!-- wf:end -->"
for path, body in re.findall(pat, text, re.S):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    open(path, "w", encoding="utf-8").write(body + "\n")
    print("wrote", path)
