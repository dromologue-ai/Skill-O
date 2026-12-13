#!/usr/bin/env python3
"""Spec Kit traceability and the spec gate. Work domain: maintenance.

Two commands, both read their settings from `.specify/trace.json`:

  spec_trace.py trace [--write]
      Reads every requirement in `specs/NNN-name/spec.md` and every test that
      cites one, and writes the matrix (`specs/TRACEABILITY.md` by default).
      Without --write it checks instead: the matrix on disk must be current,
      and the requirements no test cites must be exactly those listed, with a
      reason, in the known-gaps file (`.specify/untraced.txt`). A new
      requirement with no test, or a listed gap that a test now closes, fails.

  spec_trace.py self-test
      Plants each defect the two commands must catch in a throwaway
      repository and fails if one is missed.

  spec_trace.py gate BASE HEAD
      Reads every commit after BASE up to HEAD. A commit that changes code
      must also change a specification and a test, in that same commit.
      Where a repository keeps each module's self-test inside the module
      (`"tests_beside_code": true`), a changed module counts as its own test.

A requirement is a line of a spec.md that starts with a list or table marker
and an identifier such as `W-12`, `SR-01` or `E2E-03`:

  - W-12: ...        | P-001 | ... |        - **E2E-01** ...

Identifiers repeat across specifications, so each is known by its
specification's number and its identifier (`022 W-12`). A test cites one by
writing the identifier where it can be placed:

  1. after `spec 022` (or `specs/022-...`) earlier on the same line or the
     line before, or within 200 characters before it;
  2. otherwise, where only one specification has that identifier;
  3. otherwise, in the specification the file cites most often.

`X-01 to X-05` and `X-01..X-05` cite the whole range. A requirement whose own
text names an existing test file, such as `tests/test_viewer_parity.py`, is
traced to it too. Only the Python standard library is used.
"""
from __future__ import annotations

import fnmatch
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ID = r'(?:[A-Z][A-Z0-9]{0,4}-\d{1,3}[a-z]?|R\d{1,2}\.\d{1,2})'
REQ_LINE = re.compile(r'^\s*(?:[-*]|\|)\s*(?:\*\*)?(' + ID + r')(?:\*\*)?(?=[\s:|(.,*])')
SPEC_REF = re.compile(r'\bspecs?[ /](\d{3})(?:-[a-z0-9-]+)?\b', re.I)
CITE = re.compile(r'(?<![A-Za-z0-9-])(' + ID + r')(?:\s*(?:to|\.\.|–|-)\s*(' + ID + r'))?(?![A-Za-z0-9])')
TEST_PATH = re.compile(r'((?:[\w.-]+/)*(?:tests?/)?test_[\w-]+\.(?:py|rb|js|ts|sh)|(?:[\w.-]+/)*tests?/[\w./-]+\.(?:py|rb|js|ts|sh))')


def load_config(root: Path = ROOT) -> dict:
    config = json.loads((root / '.specify' / 'trace.json').read_text())
    config.setdefault('specs', 'specs')
    config.setdefault('matrix', 'specs/TRACEABILITY.md')
    config.setdefault('untraced', '.specify/untraced.txt')
    config.setdefault('spec_paths', ['specs/**', '.specify/**'])
    config.setdefault('code_exclude', [])
    return config


def match(path: str, patterns: list[str]) -> bool:
    for pattern in patterns:
        if fnmatch.fnmatchcase(path, pattern):
            return True
        if pattern.endswith('/**') and path.startswith(pattern[:-2]):
            return True
    return False


def tracked(root: Path) -> list[str]:
    out = subprocess.run(['git', 'ls-files'], cwd=root, capture_output=True, text=True, check=True)
    return [line for line in out.stdout.splitlines() if (root / line).is_file()]


def requirements(root: Path, config: dict) -> dict[str, dict[str, str]]:
    """`{spec number: {identifier: its lines}}`, in file order: the requirement
    itself and any later line that starts with it, such as its acceptance row."""
    found: dict[str, dict[str, str]] = {}
    for spec in sorted((root / config['specs']).glob('[0-9][0-9][0-9]-*/spec.md')):
        number = spec.parent.name[:3]
        found[number] = {}
        for line in spec.read_text().splitlines():
            m = REQ_LINE.match(line)
            if m:
                found[number][m.group(1)] = (found[number].get(m.group(1), '') + '\n' + line.strip()).strip()
    return found


def expand(first: str, last: str | None) -> list[str]:
    if not last:
        return [first]
    a, b = re.match(r'(.*-)(\d+)[a-z]?$', first), re.match(r'(.*-)(\d+)[a-z]?$', last)
    if not (a and b) or a.group(1) != b.group(1) or int(b.group(2)) < int(a.group(2)) or int(b.group(2)) - int(a.group(2)) > 60:
        return [first, last]
    width = len(a.group(2))
    return [f'{a.group(1)}{n:0{width}d}' for n in range(int(a.group(2)), int(b.group(2)) + 1)]


def citations(text: str, reqs: dict[str, dict[str, str]]) -> set[tuple[str, str]]:
    owners: dict[str, list[str]] = defaultdict(list)
    for number, ids in reqs.items():
        for ident in ids:
            owners[ident].append(number)
    refs = [(m.start(), m.group(1)) for m in SPEC_REF.finditer(text)]
    common = Counter(n for _, n in refs)
    cited: set[tuple[str, str]] = set()
    for m in CITE.finditer(text):
        for ident in expand(m.group(1), m.group(2)):
            if ident not in owners:
                continue
            here = text.rfind('\n', 0, m.start())
            line_start = (text.rfind('\n', 0, here) if here > 0 else -1) + 1
            near = [n for pos, n in refs if pos < m.start() and (pos >= line_start or m.start() - pos <= 200)]
            if near and ident in reqs.get(near[-1], {}):
                cited.add((near[-1], ident))
            elif len(owners[ident]) == 1:
                cited.add((owners[ident][0], ident))
            else:
                for number, _ in common.most_common():
                    if ident in reqs[number]:
                        cited.add((number, ident))
                        break
    return cited


def trace(root: Path, config: dict) -> tuple[dict, dict[tuple[str, str], list[str]]]:
    reqs = requirements(root, config)
    by_req: dict[tuple[str, str], set[str]] = defaultdict(set)
    files = tracked(root)
    for path in files:
        if not match(path, config['tests']):
            continue
        try:
            text = (root / path).read_text()
        except (UnicodeDecodeError, OSError):
            continue
        for key in citations(text, reqs):
            by_req[key].add(path)
    present = set(files)
    for number, ids in reqs.items():
        for ident, line in ids.items():
            for m in TEST_PATH.finditer(line):
                candidate = m.group(1).lstrip('./')
                if candidate not in present:
                    ends = [p for p in present if p.endswith('/' + candidate)]
                    candidate = ends[0] if len(ends) == 1 else candidate
                if candidate in present and match(candidate, config['tests']):
                    by_req[(number, ident)].add(candidate)
    return reqs, {k: sorted(v) for k, v in by_req.items()}


def read_gaps(root: Path, config: dict) -> dict[tuple[str, str], str]:
    path = root / config['untraced']
    gaps: dict[tuple[str, str], str] = {}
    if not path.exists():
        return gaps
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        key, _, reason = line.partition('#')
        number, ident = key.split()
        gaps[(number, ident)] = reason.strip()
    return gaps


def render(root: Path, config: dict, reqs: dict, traced: dict, gaps: dict) -> str:
    names = {p.name[:3]: p.name for p in (root / config['specs']).glob('[0-9][0-9][0-9]-*') if p.is_dir()}
    total = sum(len(ids) for ids in reqs.values())
    covered = sum(1 for n, ids in reqs.items() for i in ids if (n, i) in traced)
    lines = [
        '# Traceability: every requirement and the tests that cite it',
        '',
        'GENERATED by `tools/spec_trace.py trace --write` from `specs/*/spec.md` and the tests; never edit it by hand.',
        f'A requirement no test cites is listed, with its reason, in `{config["untraced"]}`; the check fails on any other.',
        '',
        '| Specification | Requirements | Cited by a test | Known gaps |',
        '|---|---|---|---|',
    ]
    for number, ids in reqs.items():
        hit = sum(1 for i in ids if (number, i) in traced)
        lines.append(f'| [{names[number]}]({names[number]}/spec.md) | {len(ids)} | {hit} | {len(ids) - hit} |')
    lines += [f'| **All** | **{total}** | **{covered}** | **{total - covered}** |', '']
    for number, ids in reqs.items():
        if not ids:
            continue
        lines += [f'## {names[number]}', '', '| Requirement | Tests |', '|---|---|']
        for ident in ids:
            tests = traced.get((number, ident))
            if tests:
                cell = ', '.join(f'`{t}`' for t in tests)
            else:
                cell = 'none: ' + (gaps.get((number, ident)) or 'NOT LISTED AS A GAP')
            lines.append(f'| {ident} | {cell} |')
        lines.append('')
    return '\n'.join(lines)


def run_trace(root: Path, write: bool) -> int:
    config = load_config(root)
    reqs, traced = trace(root, config)
    gaps = read_gaps(root, config)
    text = render(root, config, reqs, traced, gaps)
    matrix = root / config['matrix']
    if write:
        matrix.write_text(text)
    problems = []
    every = {(n, i) for n, ids in reqs.items() for i in ids}
    for key in sorted(every):
        if key not in traced and key not in gaps:
            problems.append(f'spec {key[0]} {key[1]}: no test cites it; add one, or list it with a reason in {config["untraced"]}')
    for key in sorted(gaps):
        if key not in every:
            problems.append(f'{config["untraced"]}: spec {key[0]} {key[1]} is not a requirement; remove the line')
        elif key in traced:
            problems.append(f'{config["untraced"]}: spec {key[0]} {key[1]} is now cited by {", ".join(traced[key])}; remove the line')
        elif not gaps[key]:
            problems.append(f'{config["untraced"]}: spec {key[0]} {key[1]} gives no reason')
    if not write and (not matrix.exists() or matrix.read_text() != text):
        problems.append(f'{config["matrix"]} is out of date; run tools/spec_trace.py trace --write')
    covered = sum(1 for k in every if k in traced)
    print(f'{len(every)} requirements in {len(reqs)} specifications; {covered} cited by a test, {len(every) - covered} listed gaps')
    for problem in problems:
        print('FAIL', problem)
    return 1 if problems else 0


def commits(root: Path, base: str, head: str) -> list[str]:
    known = base and set(base) != {'0'} and subprocess.run(
        ['git', 'cat-file', '-e', f'{base}^{{commit}}'], cwd=root, capture_output=True).returncode == 0
    if not known:
        rev = [head, '-1']
    else:
        rev = [f'{base}..{head}']
    out = subprocess.run(['git', 'rev-list', '--no-merges', '--reverse', *rev], cwd=root, capture_output=True, text=True, check=True)
    return out.stdout.split()


def changed(root: Path, commit: str) -> list[str]:
    out = subprocess.run(['git', 'diff-tree', '--root', '--no-commit-id', '--name-only', '-r', commit],
                         cwd=root, capture_output=True, text=True, check=True)
    return out.stdout.split('\n')[:-1] if out.stdout.endswith('\n') else out.stdout.split('\n')


def judge(paths: list[str], config: dict) -> str | None:
    """Why a commit with these files breaks the rule, or None if it keeps it."""
    beside = config.get('tests_beside_code', False)
    code = [p for p in paths if match(p, config['code']) and not match(p, config['code_exclude'])
            and (beside or not match(p, config['tests']))]
    if not code:
        return None
    missing = []
    if not any(match(p, config['spec_paths']) for p in paths):
        missing.append('a specification (' + ', '.join(config['spec_paths']) + ')')
    if not any(match(p, config['tests']) for p in paths):
        missing.append('a test (' + ', '.join(config['tests']) + ')')
    if not missing:
        return None
    return f'changes code ({", ".join(code[:3])}{" ..." if len(code) > 3 else ""}) without ' + ' or '.join(missing)


def run_gate(root: Path, base: str, head: str) -> int:
    config = load_config(root)
    failures = []
    shas = commits(root, base, head)
    for sha in shas:
        why = judge(changed(root, sha), config)
        if why:
            subject = subprocess.run(['git', 'log', '-1', '--format=%s', sha], cwd=root, capture_output=True, text=True).stdout.strip()
            failures.append(f'{sha[:9]} "{subject}" {why}')
    print(f'{len(shas)} commits read; {len(failures)} change code without their specification and tests')
    for failure in failures:
        print('FAIL', failure)
    return 1 if failures else 0


def self_test() -> list[str]:
    """Plant one defect at a time in a throwaway repository; return what was missed."""
    import contextlib
    import io
    import tempfile
    missed = []
    env = ['-c', 'user.name=self-test', '-c', 'user.email=self-test@example.org']

    def git(repo: Path, *args: str) -> str:
        return subprocess.run(['git', *env, *args], cwd=repo, capture_output=True, text=True, check=True).stdout

    def put(repo: Path, files: dict[str, str]) -> str:
        for name, text in files.items():
            (repo / name).parent.mkdir(parents=True, exist_ok=True)
            (repo / name).write_text(text)
        git(repo, 'add', '-A')
        git(repo, 'commit', '-qm', 'change')
        return git(repo, 'rev-parse', 'HEAD').strip()

    def quiet(call, *args) -> int:
        with contextlib.redirect_stdout(io.StringIO()):
            return call(*args)

    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        git(repo, 'init', '-q')
        base = put(repo, {
            '.specify/trace.json': json.dumps({'tests': ['tests/**'], 'code': ['src/**']}),
            'specs/001-a/spec.md': '- AA-01: It works.\n- AA-02: It refuses.\n\n| AA-02 | `tests/test_b.py` |\n',
            'tests/test_a.py': 'spec 001 AA-01\n', 'tests/test_b.py': 'pass\n', 'src/a.py': 'X = 1\n'})
        quiet(run_trace, repo, True)
        if quiet(run_trace, repo, False):
            missed.append('a traced repository reads red')
        (repo / 'specs/TRACEABILITY.md').write_text('edited\n')
        if not quiet(run_trace, repo, False):
            missed.append('a hand-edited matrix passed')
        put(repo, {'specs/001-a/spec.md': (repo / 'specs/001-a/spec.md').read_text() + '- AA-03: New.\n'})
        quiet(run_trace, repo, True)
        if not quiet(run_trace, repo, False):
            missed.append('a requirement with no test and no listed reason passed')
        put(repo, {'.specify/untraced.txt': '001 AA-03  # not built\n'})
        quiet(run_trace, repo, True)
        if quiet(run_trace, repo, False):
            missed.append('a listed gap with its reason read red')
        put(repo, {'tests/test_c.py': 'spec 001 AA-03\n'})
        if not quiet(run_trace, repo, True):
            missed.append('a listed gap that a test now closes passed')
        head = git(repo, 'rev-parse', 'HEAD').strip()
        alone = put(repo, {'src/a.py': 'X = 2\n'})
        if not quiet(run_gate, repo, head, alone):
            missed.append('a commit changing code alone passed the gate')
        spec_only = put(repo, {'src/a.py': 'X = 3\n', 'specs/001-a/tasks.md': 'X is 3\n'})
        if not quiet(run_gate, repo, alone, spec_only):
            missed.append('a commit changing code and its spec but no test passed the gate')
        good = put(repo, {'src/a.py': 'X = 4\n', 'specs/001-a/tasks.md': 'X is 4\n', 'tests/test_a.py': 'spec 001 AA-01 X\n'})
        if quiet(run_gate, repo, spec_only, good):
            missed.append('a commit changing code, spec and test failed the gate')
    return missed


def main(argv: list[str]) -> int:
    if argv[:1] == ['trace']:
        return run_trace(ROOT, '--write' in argv)
    if argv[:1] == ['self-test']:
        missed = self_test()
        for what in missed:
            print('FAIL', what)
        print('spec_trace self-test: ' + (f'{len(missed)} missed' if missed else 'every rule can fail'))
        return 1 if missed else 0
    if argv[:1] == ['gate'] and len(argv) == 3:
        return run_gate(ROOT, argv[1], argv[2])
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
