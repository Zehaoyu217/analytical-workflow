"""A small JSON Schema checker, standard library only (plan decision 7: no test dependencies).

Supports the subset the contracts use: type, enum, const, required, properties, additionalProperties,
items, minItems, maxItems, pattern, minimum, anyOf and local $ref. When an anyOf fails on an object with
a "t" field, the errors reported are those of the alternatives with that t, so a bad event says why.
"""
import re

_TYPES = {"object": dict, "array": list, "string": str, "boolean": bool, "null": type(None)}


def _is(v, t):
    if t == "integer":
        return isinstance(v, int) and not isinstance(v, bool)
    if t == "number":
        return isinstance(v, (int, float)) and not isinstance(v, bool)
    return isinstance(v, _TYPES[t])


def errors(v, s, root=None, path="$"):
    """A list of 'path: problem' strings; empty when v is valid."""
    root = s if root is None else root
    if "$ref" in s:
        target = root
        for part in s["$ref"].lstrip("#/").split("/"):
            target = target[part]
        return errors(v, target, root, path)
    out = []
    if "type" in s:
        ts = s["type"] if isinstance(s["type"], list) else [s["type"]]
        if not any(_is(v, t) for t in ts):
            return ["%s: expected %s, got %s" % (path, "/".join(ts), type(v).__name__)]
    if "const" in s and v != s["const"]:
        out.append("%s: expected %r" % (path, s["const"]))
    if "enum" in s and v not in s["enum"]:
        out.append("%s: %r not in %s" % (path, v, s["enum"]))
    if "anyOf" in s:
        alts = [errors(v, a, root, path) for a in s["anyOf"]]
        if all(alts):
            pick = [e for a, e in zip(s["anyOf"], alts) if isinstance(v, dict) and
                    a.get("properties", {}).get("t", {}).get("const") == v.get("t")] or alts
            out.append("%s: matches no alternative; nearest: %s" % (path, min(pick, key=len)[:4]))
    if isinstance(v, str):
        if "pattern" in s and not re.search(s["pattern"], v):
            out.append("%s: %r does not match %s" % (path, v[:40], s["pattern"]))
    if isinstance(v, (int, float)) and not isinstance(v, bool) and "minimum" in s and v < s["minimum"]:
        out.append("%s: %r below %r" % (path, v, s["minimum"]))
    if isinstance(v, dict):
        for r in s.get("required", []):
            if r not in v:
                out.append("%s: missing %s" % (path, r))
        props = s.get("properties", {})
        for k, x in v.items():
            if k in props:
                out += errors(x, props[k], root, path + "." + k)
            elif s.get("additionalProperties") is False:
                out.append("%s: unexpected field %s" % (path, k))
            elif isinstance(s.get("additionalProperties"), dict):
                out += errors(x, s["additionalProperties"], root, path + "." + k)
    if isinstance(v, list):
        if len(v) < s.get("minItems", 0) or len(v) > s.get("maxItems", 10 ** 12):
            out.append("%s: %d items" % (path, len(v)))
        if "items" in s:
            for i, x in enumerate(v):
                out += errors(x, s["items"], root, "%s[%d]" % (path, i))
    return out
