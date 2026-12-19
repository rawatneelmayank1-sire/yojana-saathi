"""Rules DSL with three-valued (Kleene) logic: True / False / None(=UNKNOWN).

Grammar:
  expr  := or ;  or := and ('or' and)* ;  and := not ('and' not)*
  not   := 'not' not | atom
  atom  := '(' expr ')' | IDENT [ OP value | 'in' '[' value,... ']' ]
A bare IDENT is a boolean fact.
"""
import re

TOKEN = re.compile(r'\s*(?:(>=|<=|==|!=|>|<)|(\()|(\))|(\[)|(\])|(,)|("[^"]*")|(\d+(?:\.\d+)?)|([A-Za-z_][A-Za-z_0-9]*))')


def tokenize(src):
    pos, out = 0, []
    src = src.strip()
    while pos < len(src):
        m = TOKEN.match(src, pos)
        if not m or m.end() == pos:
            raise SyntaxError(f"bad token at {pos}: {src[pos:pos+10]!r}")
        pos = m.end()
        kinds = ["op", "(", ")", "[", "]", ",", "str", "num", "id"]
        for k, v in zip(kinds, m.groups()):
            if v is not None:
                out.append((k, v))
                break
    return out


class Parser:
    def __init__(self, src):
        self.src, self.t, self.i = src, tokenize(src), 0

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else (None, None)

    def eat(self, kind=None, val=None):
        k, v = self.peek()
        if k is None or (kind and k != kind) or (val and v != val):
            raise SyntaxError(f"expected {kind or val} got {v!r} in {self.src!r}")
        self.i += 1
        return v

    def parse(self):
        n = self.or_()
        if self.i != len(self.t):
            raise SyntaxError(f"trailing input in {self.src!r}")
        return n

    def or_(self):
        kids = [self.and_()]
        while self.peek() == ("id", "or"):
            self.eat(); kids.append(self.and_())
        return kids[0] if len(kids) == 1 else ("or", kids)

    def and_(self):
        kids = [self.not_()]
        while self.peek() == ("id", "and"):
            self.eat(); kids.append(self.not_())
        return kids[0] if len(kids) == 1 else ("and", kids)

    def not_(self):
        if self.peek() == ("id", "not"):
            self.eat(); return ("not", self.not_())
        return self.atom()

    def value(self):
        k, v = self.peek()
        if k == "num":
            self.eat(); return float(v)
        if k == "str":
            self.eat(); return v[1:-1]
        raise SyntaxError(f"expected value, got {v!r}")

    def atom(self):
        if self.peek()[0] == "(":
            self.eat("("); n = self.or_(); self.eat(")"); return n
        name = self.eat("id")
        k, v = self.peek()
        if k == "op":
            self.eat(); return ("cmp", name, v, self.value())
        if (k, v) == ("id", "in"):
            self.eat(); self.eat("["); vals = [self.value()]
            while self.peek()[0] == ",":
                self.eat(","); vals.append(self.value())
            self.eat("]"); return ("in", name, vals)
        return ("bool", name)


def parse(src):
    return Parser(src).parse()


def k_and(vals):
    if any(v is False for v in vals): return False
    if any(v is None for v in vals): return None
    return True


def k_or(vals):
    if any(v is True for v in vals): return True
    if any(v is None for v in vals): return None
    return False


def fmt(n):
    t = n[0]
    if t == "bool": return n[1]
    if t == "cmp": return f"{n[1]} {n[2]} {n[3]:g}" if isinstance(n[3], float) else f'{n[1]} {n[2]} "{n[3]}"'
    if t == "in": return f"{n[1]} in {n[2]}"
    if t == "not": return f"not ({fmt(n[1])})"
    return "(" + (" and " if t == "and" else " or ").join(fmt(c) for c in n[1]) + ")"


def evaluate(n, facts, trace=None, pol=True):
    """Return True/False/None. trace (list) collects (leaf_text, value, fact_name, polarity);
    polarity is False for leaves under an odd number of NOTs."""
    t = n[0]
    if t in ("bool", "cmp", "in"):
        name = n[1]
        if name not in facts or facts[name] is None:
            r = None
        else:
            f = facts[name]
            if t == "bool": r = bool(f)
            elif t == "in": r = f in n[2]
            else:
                op, rhs = n[2], n[3]
                try:
                    r = {">=": f >= rhs, "<=": f <= rhs, ">": f > rhs, "<": f < rhs,
                         "==": f == rhs, "!=": f != rhs}[op]
                except TypeError:
                    r = None
        if trace is not None: trace.append((fmt(n), r, name, pol))
        return r
    if t == "not":
        v = evaluate(n[1], facts, trace, not pol)
        return None if v is None else (not v)
    vals = [evaluate(c, facts, trace, pol) for c in n[1]]
    return k_and(vals) if t == "and" else k_or(vals)


def facts_used(n):
    t = n[0]
    if t in ("bool", "cmp", "in"): return {n[1]}
    if t == "not": return facts_used(n[1])
    s = set()
    for c in n[1]: s |= facts_used(c)
    return s


def thresholds(n):
    t = n[0]
    if t == "cmp" and isinstance(n[3], float): return {n[1]: {n[3]}}
    if t == "not": return thresholds(n[1])
    if t in ("and", "or"):
        d = {}
        for c in n[1]:
            for k, v in thresholds(c).items(): d.setdefault(k, set()).update(v)
        return d
    return {}
