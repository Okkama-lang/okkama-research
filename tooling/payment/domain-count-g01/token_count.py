#!/usr/bin/env python3
"""Formatting-independent lexical counts for the pinned G01 source subset."""
import argparse
from collections import Counter
import json
import re
import subprocess
from count import CATS, HERE, count

LEX = re.compile(r'''(?P<space>\s+)|(?P<comment>//[^\n]*|/\*[\s\S]*?\*/)|(?P<literal>"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])'|\x60[^\x60]*\x60)|(?P<word>[A-Za-z_$]\w*|[0-9][0-9_]*)|(?P<sep>[{}\[\](),;.])|(?P<op>\.\.=|\.\.|::|->|=>|==|!=|<=|>=|&&|\|\||\+\+|--|\+=|-=|[?:@^%&|=<>!+\-*/#~])''')

def scan(source):
    i, line = 0, 1
    while i < len(source):
        m = LEX.match(source, i)
        if not m:
            raise ValueError(f'unrecognized lexical unit on {line}: {source[i:i+24]!r}')
        kind = m.lastgroup
        value = m.group()
        if kind == 'sep' and value == '.' and source[i:i+2] == '..':
            value = '..=' if source[i:i+3] == '..=' else '..'
            kind = 'op'
        if kind not in ('space', 'comment'):
            yield line, kind, value
        line += value.count('\n')
        i += len(value)

def recount(repo, manifest):
    verified = count(repo, manifest)
    result = {'commit':manifest['commit'], 'languages':{}}
    for lang in ('Okkama','Java'):
        totals = {k:Counter() for k in CATS}
        files={}
        for path, v in verified['languages'][lang]['files'].items():
            raw = subprocess.check_output(['git','-C',repo,'show',f"{manifest['commit']}:{path}"]).decode()
            by_line = {n:k for k, ls in v['code_lines'].items() for n in ls}
            sub = {k:Counter() for k in CATS}
            seen=set()
            for line, kind, _ in scan(raw):
                cat=by_line[line]
                seen.add(line)
                sub[cat][kind]+=1
                totals[cat][kind]+=1
            if seen != set(by_line):
                raise ValueError(f'lexer coverage differs in {path}')
            files[path]=sub
        result['languages'][lang]={'totals':totals,'files':files}
    return result

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('repo',nargs='?',default=HERE/'upstream')
    print(json.dumps(recount(a.parse_args().repo,json.loads((HERE/'manifest.json').read_text())),indent=2,sort_keys=True))
