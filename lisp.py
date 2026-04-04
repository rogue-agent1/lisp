#!/usr/bin/env python3
"""lisp - Minimal Lisp interpreter (s-expressions, lambdas, closures, macros)."""

import sys, math, operator

class Symbol(str): pass
class Env(dict):
    def __init__(self, params=(), args=(), outer=None):
        self.update(zip(params, args))
        self.outer = outer
    def find(self, var):
        if var in self: return self
        if self.outer: return self.outer.find(var)
        raise NameError(f"Undefined: {var}")

def tokenize(s):
    return s.replace('(', ' ( ').replace(')', ' ) ').split()

def parse(tokens):
    if not tokens: raise SyntaxError("Unexpected EOF")
    token = tokens.pop(0)
    if token == '(':
        L = []
        while tokens[0] != ')':
            L.append(parse(tokens))
        tokens.pop(0)  # )
        return L
    elif token == ')':
        raise SyntaxError("Unexpected )")
    else:
        try: return int(token)
        except ValueError:
            try: return float(token)
            except ValueError:
                return Symbol(token)

def standard_env():
    env = Env()
    env.update({
        '+': lambda *a: sum(a), '-': lambda a, *b: a - sum(b) if b else -a,
        '*': lambda *a: __import__('functools').reduce(operator.mul, a, 1),
        '/': operator.truediv,
        '%': operator.mod, '//': operator.floordiv,
        '>': operator.gt, '<': operator.lt, '>=': operator.ge, '<=': operator.le,
        '=': operator.eq, '!=': operator.ne,
        'abs': abs, 'max': max, 'min': min, 'round': round,
        'sin': math.sin, 'cos': math.cos, 'sqrt': math.sqrt, 'pow': pow,
        'pi': math.pi, 'e': math.e,
        'list': lambda *x: list(x), 'car': lambda x: x[0], 'cdr': lambda x: x[1:],
        'cons': lambda x, y: [x] + list(y), 'append': lambda x, y: list(x) + list(y),
        'length': len, 'null?': lambda x: x == [],
        'number?': lambda x: isinstance(x, (int, float)),
        'symbol?': lambda x: isinstance(x, Symbol),
        'list?': lambda x: isinstance(x, list),
        'not': operator.not_, 'and': lambda a, b: a and b, 'or': lambda a, b: a or b,
        'map': lambda f, L: list(map(f, L)),
        'filter': lambda f, L: list(filter(f, L)),
        'reduce': lambda f, L: __import__('functools').reduce(f, L),
        'apply': lambda f, args: f(*args),
        'range': lambda *a: list(range(*[int(x) for x in a])),
        'print': lambda *x: print(*x),
        '#t': True, '#f': False, 'nil': [],
    })
    return env

class Procedure:
    def __init__(self, params, body, env):
        self.params = params; self.body = body; self.env = env
    def __call__(self, *args):
        return evaluate(self.body, Env(self.params, args, self.env))

def evaluate(x, env):
    if isinstance(x, Symbol):
        return env.find(x)[x]
    elif not isinstance(x, list):
        return x
    elif len(x) == 0:
        return []
    op = x[0]
    if op == 'quote': return x[1]
    elif op == 'if':
        cond = evaluate(x[1], env)
        return evaluate(x[2] if cond else x[3], env)
    elif op == 'cond':
        for clause in x[1:]:
            if clause[0] == 'else' or evaluate(clause[0], env):
                return evaluate(clause[1], env)
    elif op == 'define':
        if isinstance(x[1], list):  # (define (f x) body)
            name = x[1][0]; params = x[1][1:]
            env[name] = Procedure(params, x[2], env)
        else:
            env[x[1]] = evaluate(x[2], env)
    elif op == 'set!':
        env.find(x[1])[x[1]] = evaluate(x[2], env)
    elif op == 'lambda':
        return Procedure(x[1], x[2], env)
    elif op == 'begin':
        result = None
        for expr in x[1:]:
            result = evaluate(expr, env)
        return result
    elif op == 'let':
        bindings = x[1]; body = x[2]
        params = [b[0] for b in bindings]
        args = [evaluate(b[1], env) for b in bindings]
        return evaluate(body, Env(params, args, env))
    elif op == 'do':
        result = None
        for expr in x[1:]:
            result = evaluate(expr, env)
        return result
    else:
        proc = evaluate(op, env)
        args = [evaluate(a, env) for a in x[1:]]
        return proc(*args)

def run(code, env=None):
    if env is None: env = standard_env()
    tokens = tokenize(code)
    results = []
    while tokens:
        expr = parse(tokens)
        result = evaluate(expr, env)
        if result is not None:
            results.append(result)
    return results, env

def cmd_eval(args):
    code = ' '.join(args)
    results, _ = run(code)
    for r in results:
        print(schemestr(r))

def cmd_run(args):
    with open(args[0]) as f:
        code = f.read()
    results, _ = run(code)
    for r in results:
        print(schemestr(r))

def cmd_repl(args):
    env = standard_env()
    print("Lisp REPL (Ctrl+D to exit)")
    for line in sys.stdin:
        line = line.strip()
        if not line: continue
        try:
            results, env = run(line, env)
            for r in results:
                print(f"=> {schemestr(r)}")
        except Exception as e:
            print(f"Error: {e}")

def cmd_demo(args):
    programs = [
        "(+ 1 2 3)",
        "(define (square x) (* x x))",
        "(square 7)",
        "(define (factorial n) (if (<= n 1) 1 (* n (factorial (- n 1)))))",
        "(factorial 10)",
        "(map (lambda (x) (* x x)) (range 1 6))",
        "(filter (lambda (x) (> x 3)) (list 1 2 3 4 5 6))",
        "(reduce + (range 1 101))",
        "(let ((x 10) (y 20)) (+ x y))",
    ]
    env = standard_env()
    for p in programs:
        print(f"> {p}")
        results, env = run(p, env)
        for r in results:
            print(f"  => {schemestr(r)}")

def schemestr(x):
    if isinstance(x, list): return '(' + ' '.join(map(schemestr, x)) + ')'
    elif isinstance(x, bool): return '#t' if x else '#f'
    elif isinstance(x, Procedure): return '<lambda>'
    else: return str(x)

CMDS = {
    'eval': (cmd_eval, 'EXPR — evaluate Lisp expression'),
    'run': (cmd_run, 'FILE — run Lisp file'),
    'repl': (cmd_repl, '— interactive REPL'),
    'demo': (cmd_demo, '— run demo programs'),
}

def main():
    if len(sys.argv) < 2 or sys.argv[1] in ('-h', '--help'):
        print("Usage: lisp <command> [args...]")
        for n, (_, d) in sorted(CMDS.items()):
            print(f"  {n:6s} {d}")
        sys.exit(0)
    cmd = sys.argv[1]
    if cmd not in CMDS: print(f"Unknown: {cmd}", file=sys.stderr); sys.exit(1)
    CMDS[cmd][0](sys.argv[2:])

if __name__ == '__main__':
    main()
