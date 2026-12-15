#!/usr/bin/env python3
"""Govnocode 0.1.0: a hostile syntax, a predictable language."""
import argparse
import json
import re
import sys
from pathlib import Path

VERSION = '0.1.0'
TYPES = {'#%#': 'int', '%#%': 'str', '%%%': 'bool'}
OPS = {'@+@', '@-@', '@*@', '@/@', '@%@', '@<@', '@<=@', '@>@', '@>=@', '?!?!', '!?!?', '@&@', '@|@'}
SYMBOLS = sorted(set(TYPES) | OPS | {'><><', '[[{{', '}}]]', ';;;', '>>>', '<<<', '??>', '<??', '~?~', '<!!<', '!!', '!?', '?!', '(', ')', '[', ']', ','}, key=len, reverse=True)
LEX = re.compile(r'(?P<space>\s+)|(?P<comment>//[^\n]*)|(?P<string>"(?:[^"\\\n]|\\.)*")|(?P<number>[0-9]+)|(?P<name>_+)|(?P<symbol>' + '|'.join(map(re.escape, SYMBOLS)) + r')')

class Fault(Exception):
    pass

def fail(pos, msg):
    raise Fault(f'Error: linea {pos[0]}, columna {pos[1]}: {msg}')

def lex(s):
    i = 0
    line = col = 1
    tokens = []
    while i < len(s):
        m = LEX.match(s, i)
        if not m:
            fail((line, col), f'Symbolum ignotum: {s[i]!r}')
        raw = m.group()
        if m.lastgroup not in ('space', 'comment'):
            tokens.append((raw, (line, col)))
        if '\n' in raw:
            line += raw.count('\n'); col = len(raw.rsplit('\n', 1)[-1]) + 1
        else:
            col += len(raw)
        i = m.end()
    return tokens + [('<EOF>', (line, col))]

class Parser:
    def __init__(self, source):
        self.ts = lex(source); self.i = 0
    def peek(self): return self.ts[self.i][0]
    def pos(self): return self.ts[self.i][1]
    def take(self, expected=None):
        v, p = self.ts[self.i]
        if expected is not None and v != expected:
            fail(p, f'Exspectatur {expected!r}; inventum {v!r}')
        if v == '<EOF>': fail(p, 'Finis improvisus')
        self.i += 1
        return v
    def accept(self, v):
        if self.peek() == v: self.take(); return True
        return False
    def name(self):
        p = self.pos(); n = self.take()
        if not re.fullmatch('_+', n): fail(p, 'Nomen invalidum')
        return n
    def typ(self):
        p = self.pos(); v = self.take()
        if v not in TYPES: fail(p, 'Typus ignotus')
        t = TYPES[v]
        while self.accept('['): self.take(']'); t = ('array', t)
        return t
    def block(self):
        self.take('[[{{'); b = []
        while self.peek() != '}}]]': b.append(self.stmt())
        self.take('}}]]'); return b
    def program(self):
        b = []
        while self.peek() != '<EOF>': b.append(self.stmt(top=True))
        return b
    def stmt(self, top=False):
        p = self.pos(); v = self.peek()
        if v in TYPES:
            t = self.typ(); n = self.name()
            if self.accept('('):
                if not top: fail(p, 'Functio intra functionem vetita')
                args = []
                if self.peek() != ')':
                    while True:
                        args.append((self.typ(), self.name()))
                        if not self.accept(','): break
                self.take(')'); return ('fn', p, t, n, args, self.block())
            self.take('><><'); e = self.expr(); self.take(';;;'); return ('decl', p, t, n, e)
        if v in ('??>', '~?~'):
            self.take(); self.take('('); e = self.expr(); self.take(')'); b = self.block()
            alt = self.block() if v == '??>' and self.accept('<??') else []
            return ('if' if v == '??>' else 'while', p, e, b, alt)
        if v in ('>>>', '<!!<'):
            self.take(); e = self.expr(); self.take(';;;'); return ('print' if v == '>>>' else 'return', p, e)
        n = self.name(); target = ('var', p, n)
        while self.accept('['):
            e = self.expr(); self.take(']'); target = ('index', p, target, e)
        self.take('><><'); e = self.expr(); self.take(';;;'); return ('set', p, target, e)
    def expr(self):
        a = self.atom(); op = None
        while self.peek() in OPS:
            p = self.pos(); new = self.take()
            if op is not None and new != op: fail(p, 'Parentheses necessariae')
            op = new; a = ('bin', p, op, a, self.atom())
        return a
    def atom(self):
        p = self.pos(); v = self.take()
        if v == '(':
            a = self.expr(); self.take(')')
        elif v == '[':
            items = []
            if self.peek() != ']':
                while True:
                    items.append(self.expr())
                    if not self.accept(','): break
            self.take(']'); a = ('array', p, items)
        elif v in ('!?', '?!'): a = ('lit', p, v == '!?')
        elif v in ('!!', '@-@'): a = ('un', p, v, self.atom())
        elif v == '<<<':
            self.take('('); t = self.typ(); self.take(')'); a = ('input', p, t)
        elif v.isdecimal(): a = ('lit', p, int(v))
        elif v.startswith('"'):
            try: a = ('lit', p, json.loads(v))
            except ValueError: fail(p, 'Textus invalidus')
        elif v in TYPES:
            self.take('('); e = self.expr(); self.take(')'); a = ('cast', p, TYPES[v], e)
        elif re.fullmatch('_+', v):
            if self.accept('('):
                args = []
                if self.peek() != ')':
                    while True:
                        args.append(self.expr())
                        if not self.accept(','): break
                self.take(')'); a = ('call', p, v, args)
            else: a = ('var', p, v)
        else: fail(p, f'Expressio invalida: {v!r}')
        while self.accept('['):
            i = self.expr(); self.take(']'); a = ('index', p, a, i)
        return a

class Env:
    def __init__(self, parent=None): self.parent = parent; self.d = {}
    def define(self, n, v, p):
        if n in self.d: fail(p, f'Nomen duplicatum: {n}')
        self.d[n] = v
    def owner(self, n, p):
        if n in self.d: return self
        if self.parent: return self.parent.owner(n, p)
        fail(p, f'Nomen ignotum: {n}')
    def get(self, n, p): return self.owner(n, p).d[n]

def require(actual, expected, p):
    if actual != expected: fail(p, f'Typus falsus: {actual!r}; exspectatur {expected!r}')

def is_array(t): return isinstance(t, tuple) and t[0] == 'array'

def value_type(v): return {int:'int', str:'str', bool:'bool'}[type(v)]

class Checker:
    def __init__(self, prog):
        self.prog = prog; self.fns = {}; self.global_env = Env()
        for k, p, *s in prog:
            if k == 'fn':
                t, n, args, body = s
                if n in self.fns: fail(p, f'Functio duplicata: {n}')
                self.fns[n] = (t, args, body)
    def check(self):
        # Functions see parameters/local variables only, not mutable global state.
        for t, args, b in self.fns.values():
            env = Env()
            for at, n in args: env.define(n, at, (1, 1))
            if not self.block(b, env, t): fail(b[-1][1] if b else (1,1), 'Reditus deest')
        self.block(self.prog, self.global_env, None)
    def block(self, b, env, ret):
        returns = False
        for k, p, *s in b:
            if k == 'fn': continue
            if k == 'decl':
                t, n, e = s; require(self.expr(e, env, t), t, p); env.define(n, t, p)
            elif k == 'set':
                a, e = s; t = self.expr(a, env); require(self.expr(e, env, t), t, p)
            elif k in ('if','while'):
                e, yes, no = s; require(self.expr(e, env), 'bool', p)
                r1 = self.block(yes, Env(env), ret); r2 = self.block(no, Env(env), ret)
                returns = returns or (k == 'if' and r1 and r2)
            elif k == 'print': self.expr(s[0], env)
            elif k == 'return':
                if ret is None: fail(p, 'Reditus extra functionem')
                require(self.expr(s[0], env, ret), ret, p); returns = True
        return returns
    def expr(self, a, env, hint=None):
        k, p, *s = a
        if k == 'lit': return value_type(s[0])
        if k == 'var': return env.get(s[0], p)
        if k == 'array':
            h = hint[1] if is_array(hint) else None; items = s[0]
            if not items and h is None: fail(p, 'Typus seriei vacuae ignotus')
            t = h if h is not None else self.expr(items[0], env)
            for item in items: require(self.expr(item, env, t), t, p)
            return ('array', t)
        if k == 'index':
            t = self.expr(s[0], env); require(self.expr(s[1], env), 'int', p)
            if not is_array(t): fail(p, 'Series necessaria')
            return t[1]
        if k == 'input':
            if is_array(s[0]): fail(p, 'Typus input invalidus')
            return s[0]
        if k == 'cast':
            if is_array(self.expr(s[1], env)): fail(p, 'Conversio seriei vetita')
            return s[0]
        if k == 'call':
            n, args = s
            if n not in self.fns: fail(p, f'Functio ignota: {n}')
            t, params, _ = self.fns[n]
            if len(args) != len(params): fail(p, 'Numerus argumentorum falsus')
            for e, (et, _) in zip(args, params): require(self.expr(e, env, et), et, p)
            return t
        if k == 'un':
            op, e = s; t = 'bool' if op == '!!' else 'int'; require(self.expr(e, env), t, p); return t
        if k == 'bin':
            op, l, r = s; t = self.expr(l, env); require(self.expr(r, env, t), t, p)
            if op in ('?!?!','!?!?'): return 'bool'
            if op in ('@&@','@|@'): require(t,'bool',p); return 'bool'
            if op == '@+@' and t == 'str': return 'str'
            require(t,'int',p)
            return 'bool' if op in ('@<@','@<=@','@>@','@>=@') else 'int'
        raise AssertionError(k)

class Return(Exception):
    def __init__(self, value): self.value = value

def display(v):
    if type(v) is bool: return '!?' if v else '?!'
    if isinstance(v, list): return '[' + ', '.join(map(display, v)) + ']'
    return str(v)

def convert(t, v, p):
    try:
        if t == 'str': return display(v)
        if t == 'int': return int(v)
        if t == 'bool':
            if isinstance(v, str):
                if v == '!?': return True
                if v == '?!': return False
                raise ValueError
            return bool(v)
    except (ValueError, TypeError): fail(p, 'Conversio impossibilis')

def checked_index(a, i, p):
    if not 0 <= i < len(a): fail(p, 'Index extra fines')
    return i

class Machine:
    def __init__(self, checker, stdin=input, stdout=print): self.c = checker; self.stdin = stdin; self.stdout = stdout
    def run(self): self.block(self.c.prog, Env())
    def block(self, b, env):
        for k, p, *s in b:
            if k == 'fn': continue
            if k == 'decl': _, n, e = s; env.define(n, self.expr(e, env), p)
            elif k == 'set':
                a, e = s; v = self.expr(e, env)
                if a[0] == 'var': env.owner(a[2], p).d[a[2]] = v
                else:
                    ar = self.expr(a[2], env); i = checked_index(ar, self.expr(a[3],env),p); ar[i] = v
            elif k == 'print': self.stdout(display(self.expr(s[0], env)))
            elif k == 'return': raise Return(self.expr(s[0], env))
            elif k == 'if': self.block(s[1] if self.expr(s[0], env) else s[2], Env(env))
            elif k == 'while':
                while self.expr(s[0], env): self.block(s[1], Env(env))
    def expr(self, a, env):
        k, p, *s = a
        if k == 'lit': return s[0]
        if k == 'var': return env.get(s[0], p)
        if k == 'array': return [self.expr(e,env) for e in s[0]]
        if k == 'index':
            ar = self.expr(s[0],env); return ar[checked_index(ar,self.expr(s[1],env),p)]
        if k == 'input':
            try: return convert(s[0], self.stdin(), p)
            except EOFError: fail(p, 'Finis input')
        if k == 'cast': return convert(s[0],self.expr(s[1],env),p)
        if k == 'call':
            n, args = s; _, params, body = self.c.fns[n]; frame = Env()
            for (_, pn), e in zip(params,args): frame.define(pn,self.expr(e,env),p)
            try: self.block(body,frame)
            except Return as r: return r.value
            fail(p, 'Reditus deest')
        if k == 'un': return not self.expr(s[1],env) if s[0]=='!!' else -self.expr(s[1],env)
        if k == 'bin':
            op, l, r = s; x = self.expr(l,env)
            if op == '@&@': return x and self.expr(r,env)
            if op == '@|@': return x or self.expr(r,env)
            y = self.expr(r,env)
            if op in ('@/@','@%@'):
                if y == 0: fail(p, 'Divisio per nihilum')
                q = (abs(x)//abs(y)) * (-1 if (x<0)!=(y<0) else 1)
                return q if op == '@/@' else x-q*y
            return {'@+@':lambda:x+y,'@-@':lambda:x-y,'@*@':lambda:x*y,'@<@':lambda:x<y,'@<=@':lambda:x<=y,'@>@':lambda:x>y,'@>=@':lambda:x>=y,'?!?!':lambda:x==y,'!?!?':lambda:x!=y}[op]()
        raise AssertionError(k)

def compile_source(source):
    c = Checker(Parser(source).program()); c.check(); return c

def main():
    ap = argparse.ArgumentParser(description=__doc__); ap.add_argument('file',nargs='?'); ap.add_argument('--check',action='store_true'); ap.add_argument('--version',action='version',version=VERSION); a=ap.parse_args()
    if not a.file: ap.error('a .govno source file is required')
    try:
        c=compile_source(Path(a.file).read_text(encoding='utf-8'))
        if not a.check: Machine(c).run()
    except (Fault, OSError, UnicodeError, RecursionError, ValueError) as e:
        print(e, file=sys.stderr); return 1
    return 0

if __name__ == '__main__': sys.exit(main())
