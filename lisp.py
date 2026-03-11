#!/usr/bin/env python3
"""Tiny Lisp interpreter."""
import sys, math, operator as op
def tokenize(s): return s.replace('(',' ( ').replace(')',' ) ').split()
def parse(tokens):
    t=tokens.pop(0)
    if t=='(':
        L=[]
        while tokens[0]!=')': L.append(parse(tokens))
        tokens.pop(0); return L
    elif t==')': raise SyntaxError
    else:
        try: return int(t)
        except:
            try: return float(t)
            except: return t
def std_env():
    env={'+':op.add,'-':op.sub,'*':op.mul,'/':op.truediv,'=':op.eq,
         '<':op.lt,'>':op.gt,'not':op.not_,'min':min,'max':max,
         'abs':abs,'pi':math.pi,'sqrt':math.sqrt,'list':lambda *x:list(x),
         'car':lambda x:x[0],'cdr':lambda x:x[1:],'cons':lambda x,y:[x]+list(y),
         'null?':lambda x:x==[],'number?':lambda x:isinstance(x,(int,float)),
         'print':lambda x:print(x) or x,'begin':lambda *x:x[-1]}
    return env
class Env(dict):
    def __init__(self,params=(),args=(),outer=None):
        self.update(zip(params,args)); self.outer=outer
    def find(self,var): return self if var in self else self.outer.find(var) if self.outer else None
def eval_lisp(x,env):
    if isinstance(x,str): return env.find(x)[x]
    elif not isinstance(x,list): return x
    elif x[0]=='quote': return x[1]
    elif x[0]=='if': return eval_lisp(x[2] if eval_lisp(x[1],env) else x[3],env)
    elif x[0]=='define': env[x[1]]=eval_lisp(x[2],env); return env[x[1]]
    elif x[0]=='lambda': return lambda *a:eval_lisp(x[2],Env(x[1],a,env))
    else:
        proc=eval_lisp(x[0],env); args=[eval_lisp(a,env) for a in x[1:]]
        return proc(*args)
env=Env(outer=None); env.update(std_env())
if len(sys.argv)>1:
    for expr in sys.argv[1:]:
        tokens=tokenize(expr); result=parse(tokens); print(eval_lisp(result,env))
else:
    for line in sys.stdin:
        line=line.strip()
        if line:
            try: tokens=tokenize(line); result=parse(tokens); v=eval_lisp(result,env); print(f"=> {v}" if v is not None else "")
            except Exception as e: print(f"Error: {e}")
