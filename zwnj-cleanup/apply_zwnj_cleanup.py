"""Remove every ZWNJ (U+200C) from the KTC text files, following the rules in zwnj-cleanup/README.md.

Usage (Python 3.9+, no packages needed), from the repository root of an UNMODIFIED KTC checkout (commit eae59c7):
    python -X utf8 zwnj-cleanup/apply_zwnj_cleanup.py            # rewrites the .txt files in place
    python -X utf8 zwnj-cleanup/apply_zwnj_cleanup.py --check    # only counts, writes nothing

Only ZWNJs are touched: each is removed or replaced by one space; for the hand-reviewed rows marked 'sep' a space
is also inserted after the و. Byte-order marks, CRLF line endings and every other character are kept.
The log of every change is written to zwnj-cleanup/zwnj_changes.csv.
"""
import csv, sys, unicodedata
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent; REPO = HERE.parent
ZW = '‌'; W = 'و'
NONJOIN = set('ادرڕزژوۆەأإآؤة')            # letters that never join the next letter
DASH = set('-‐‑–—')
R5P = {',': 'comma ,', '،': 'Arabic comma ،', '.': 'full stop .'}
isl = lambda c: bool(c) and unicodedata.name(c, '').startswith('ARABIC LETTER')
M = lambda s: s.replace(ZW, '<ZWNJ>')

def pending_cat(p, q):
    if p == 'ـ' or q == 'ـ': return 'next to tatweel'
    if not isl(p) or not isl(q): return 'next to punctuation / digit / other'
    if p in NONJOIN: return 'after non-joining letter (not next to و)'
    return 'inside word (between joining letters)'

def base_rules(line, j):
    """R1-R3 for a single ZWNJ at line[j]. Returns (action, rule, detail); action 'keep' = no rule matched."""
    p = line[j-1] if j else ''; q = line[j+1] if j + 1 < len(line) else ''
    if p == ZW or q == ZW: return 'keep', 'PENDING', 'repeated ZWNJ (run of 2+)'
    edge = [n for n, v in (('preceded by space', p != '' and p.isspace()), ('followed by space', q != '' and q.isspace()),
                           ('start of line', p == ''), ('end of line', q == '')) if v]
    if edge: return 'remove', 'R1 REMOVE (space/line edge)', ' + '.join(edge)
    if q == W:
        r = line[j+2] if j + 2 < len(line) else ''
        if not isl(r):
            return 'space', 'R2 SPACE (و stands alone)', 'X<ZWNJ>و' + (' after non-joining letter' if p in NONJOIN else '')
        return 'remove', 'R3 REMOVE (و inside a longer word)', 'X<ZWNJ>و+letters'
    if p == W:
        return 'remove', 'R3 REMOVE (و inside a longer word)', 'و<ZWNJ>X'
    return 'keep', 'PENDING', pending_cat(p, q)

def extra_rules(line, j):
    """R4, R5 for a ZWNJ that R1-R3 did not handle."""
    p = line[j-1] if j else ''; q = line[j+1] if j + 1 < len(line) else ''
    if p == ZW or q == ZW: return None
    pp = line[j-2] if j >= 2 else ''
    if q in DASH and p.isalpha() and (pp == '' or not (pp.isalpha() or pp == 'ـ' or pp.isdigit())):
        return 'space', 'R4 SPACE (single letter + dash)', f'letter {p} + ZWNJ + {q!r}'
    if q in R5P and p.isalpha():
        return 'remove', 'R5 REMOVE (word end before , ، .)', R5P[q]
    return None

def decide_single(line, j):
    a, rule, det = base_rules(line, j)
    if rule == 'PENDING':
        nr = extra_rules(line, j)
        if nr: a, rule, det = nr
    if a == 'keep': a, rule = 'remove', 'R6 REMOVE (all remaining)'
    return a, rule, det

def ctx(line, j, w=25):
    a = max(0, j - w); b = min(len(line), j + w + 1)
    return line[a:b].replace('\t', ' '), j - a

def main(check=False):
    over = {}
    with open(HERE / 'r3_reviewed_decisions.csv', encoding='utf-8-sig') as fh:
        for r in csv.DictReader(fh): over[(r['file'], int(r['line']), int(r['column']))] = r['code']
    used = set(); changes = []; ct = Counter(); files_changed = 0
    for f in sorted(REPO.rglob('*.txt')):
        if HERE in f.parents or '.git' in f.parts: continue
        rel = f.relative_to(REPO).as_posix(); t = f.read_bytes().decode('utf-8'); out = []
        for ln, seg in enumerate(t.split('\n'), 1):
            cr = seg.endswith('\r'); body = seg[:-1] if cr else seg
            line = body.lstrip('﻿') if ln == 1 else body; bom = body[:len(body) - len(line)]
            if ZW not in line: out.append(seg); continue
            acts = {}
            for j, c in enumerate(line):
                if c != ZW: continue
                k = (rel, ln, j + 1); rs = j
                while rs > 0 and line[rs-1] == ZW: rs -= 1
                re_ = j
                while re_ < len(line) and line[re_] == ZW: re_ += 1
                if re_ - rs > 1:                       # a run: treat as one ZWNJ, remove the rest
                    if j != rs: acts[j] = ('remove', 'RUN extra ZWNJ removed', f'run of {re_-rs}'); continue
                    a, rule, det = decide_single(line[:rs+1] + line[re_:], rs)
                    acts[j] = (a, 'RUN→' + rule, f'run of {re_-rs}; ' + det); continue
                if k in over:                          # hand-reviewed R3 cases
                    assert base_rules(line, j)[1].startswith('R3'), k
                    used.add(k); code = over[k]
                    a = code
                    rule = {'remove': 'R3 REMOVE (و inside a longer word)', 'space': 'R3r SPACE (reviewed by hand)',
                            'sep': 'R3r SPACE + space after و (reviewed by hand)'}[code]
                    det = base_rules(line, j)[2] + ' | reviewed by hand'
                    if a == 'sep': assert line[j+1] == W and j + 2 < len(line) and not line[j+2].isspace(), k
                else:
                    a, rule, det = decide_single(line, j)
                acts[j] = (a, rule, det)
            new = []
            for j, c in enumerate(line):
                if j in acts: new.append(' ' if acts[j][0] in ('space', 'sep') else '')
                elif j - 2 in acts and acts[j-2][0] == 'sep': new.append(' ' + c)
                else: new.append(c)
            for j, (a, rule, det) in acts.items():
                ct[rule] += 1; before, k = ctx(line, j)
                after = before[:k] + ' ' + before[k+1:k+2] + ' ' + before[k+2:] if a == 'sep' else before[:k] + (' ' if a == 'space' else '') + before[k+1:]
                changes.append([rel, ln, j + 1, rule, det, M(before), M(after)])
            out.append(bom + ''.join(new) + ('\r' if cr else ''))
        nt = '\n'.join(out)
        if nt != t:
            files_changed += 1
            assert ZW not in nt, rel
            if not check: f.write_bytes(nt.encode('utf-8'))
    assert used == set(over), sorted(set(over) - used)[:5]
    if not check:
        with open(HERE / 'zwnj_changes.csv', 'w', newline='', encoding='utf-8-sig') as fh:
            w = csv.writer(fh); w.writerow(['file', 'line', 'column', 'rule', 'detail', 'before', 'after']); w.writerows(changes)
    print(f'{len(changes)} ZWNJs in {files_changed} files' + (' (check only, nothing written)' if check else ''))
    for k, v in sorted(ct.items()): print(f'  {k}: {v}')

if __name__ == '__main__':
    main(check='--check' in sys.argv)
