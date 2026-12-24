#!/usr/bin/env python3
"""
kicad_sexp.py - minimal S-expression parser for KiCad files.

Reads an S-expression stream into nested lists, and can re-emit a subset
(such as one symbol definition) as canonical text. Deterministic.
"""

import re


class SexpError(Exception):
    pass


_TOKEN = re.compile(r'"(?:[^"\\]|\\.)*"|\(|\)|[^\s()"]+')


def tokenize(text):
    return _TOKEN.findall(text)


def parse(text):
    """-> list of nodes. A node is a list (for (...) forms) or a string token."""
    toks = tokenize(text)
    stack = [[]]
    for t in toks:
        if t == "(":
            stack.append([])
        elif t == ")":
            if len(stack) == 1:
                raise SexpError("unbalanced )")
            node = stack.pop()
            stack[-1].append(node)
        else:
            stack[-1].append(t)
    if len(stack) != 1:
        raise SexpError("unbalanced (")
    return stack[0]


def unquote(s):
    if s.startswith('"') and s.endswith('"'):
        return s[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    return s


def atom_text(node):
    """Text of a leaf node (string token, with quotes stripped for display)."""
    if isinstance(node, list):
        return ""
    return unquote(node)


def write_sexp(node, indent=1, out=None):
    """Canonical pretty printer. Deterministic ordering of children."""
    if out is None:
        out = []
    if not isinstance(node, list):
        out.append(str(node))
        return out
    out.append("(")
    # a one-line form stays on one line
    if all(not isinstance(n, list) for n in node):
        out.append(" ".join(str(n) for n in node))
        out.append(")")
        return out
    pad = "\t" * indent
    first = True
    for child in node:
        if isinstance(child, list):
            out.append("\n" + pad)
            write_sexp(child, indent + 1, out)
        else:
            out.append((" " if not first else "") + str(child))
        first = False
    out.append(")")
    return out


def to_string(node):
    return "".join(write_sexp(node))
