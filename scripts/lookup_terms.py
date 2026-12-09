#!/usr/bin/env python3
"""Offline candidate retrieval; never downloads data or chooses a translation."""
import argparse
import csv
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'assets' / 'terminology'
DEFAULT_CSV = DATA / '01_化工及相关领域_中英总表.csv'
FIELDS = ('英文术语', '中文参考译名', '中文原文', '原表大陆译名')


def search_text(value):
    value = value.strip()
    if len(value) > 1 and value[0] == "'" and value[1] in '=+-@':
        value = value[1:]
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFC', value)).strip()


def verify_bundle(all_files=False):
    manifest = json.loads((DATA / 'manifest.json').read_text(encoding='utf8'))
    for record in manifest['files']:
        if not all_files and record['file'] != DEFAULT_CSV.name:
            continue
        path = DATA / record['file']
        if not path.is_file():
            raise ValueError(f'Bundled resource missing: {path}')
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != record['sha256']:
            raise ValueError(f'Bundled resource checksum mismatch: {path}')
    return manifest


def lookup(path, queries, mode='exact', scope='all', aliases=False, limit=20):
    queries = list(dict.fromkeys(q.strip() for q in queries if q.strip()))
    norms = {q: search_text(q).casefold() for q in queries}
    index = {}
    for q, norm in norms.items():
        index.setdefault(norm, []).append(q)
    found = {q: [] for q in queries}
    with Path(path).open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        required = set(FIELDS) | {'记录ID', '分科', '范围', '译名依据', '来源链接'}
        if not required <= set(reader.fieldnames or []):
            raise ValueError('CSV is missing expected terminology columns')
        for row in reader:
            if scope == 'core' and row['范围'] != '核心':
                continue
            hits = {}
            for field in FIELDS:
                raw = search_text(row[field])
                if not raw:
                    continue
                candidates = [(raw, False)]
                if aliases:
                    candidates += [(s.strip(), True) for s in re.split('[;；]', raw) if s.strip() != raw and s.strip()]
                for candidate, alias in candidates:
                    folded = candidate.casefold()
                    matched = index.get(folded, []) if mode == 'exact' else [q for q in queries if norms[q] in folded]
                    for q in matched:
                        kind = 'alias' if alias else ('literal' if candidate == search_text(q) else 'case-insensitive')
                        if mode == 'contains' and norms[q] != folded:
                            kind = 'substring'
                        rank = ({'literal': 0, 'case-insensitive': 1, 'alias': 2, 'substring': 3}[kind], field != '英文术语')
                        if q not in hits or rank < hits[q][0]:
                            hits[q] = (rank, field, kind)
            for q, (_, field, kind) in hits.items():
                found[q].append(dict(row, _match={'field': field, 'kind': kind}))
    results = []
    for q in queries:
        rows = found[q]
        rows.sort(key=lambda r: (not bool(r['原表大陆译名']), r['范围'] != '核心', r['记录ID']))
        results.append({'query': q, 'match_count': len(rows), 'returned': min(limit, len(rows)),
                        'truncated': len(rows) > limit, 'candidates': rows[:limit]})
    return {'schema': 'chepaper-term-candidates-v1', 'mode': mode, 'scope': scope,
            'note': 'Candidates require contextual review; case-insensitive matching does not establish chemical identity.',
            'results': results}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--terms', nargs='+', default=[])
    ap.add_argument('--terms-file', type=Path, help='UTF-8 file, one query per line')
    ap.add_argument('--csv', type=Path, default=DEFAULT_CSV)
    ap.add_argument('--mode', choices=['exact', 'contains'], default='exact')
    ap.add_argument('--scope', choices=['all', 'core'], default='all')
    ap.add_argument('--aliases', action='store_true', help='Consider semicolon-separated aliases as candidates')
    ap.add_argument('--limit', type=int, default=20)
    ap.add_argument('--verify-bundle', action='store_true')
    ap.add_argument('--out', type=Path)
    args = ap.parse_args()
    if args.out and (args.out.resolve() == args.csv.resolve() or DATA.resolve() in args.out.resolve().parents):
        ap.error('Output must not overwrite the source CSV or bundled terminology resources')
    if args.limit < 1:
        ap.error('--limit must be positive')
    manifest = None
    if args.csv.resolve() == DEFAULT_CSV.resolve() or args.verify_bundle:
        manifest = verify_bundle(args.verify_bundle)
    queries = args.terms[:]
    if args.terms_file:
        queries += args.terms_file.read_text(encoding='utf-8-sig').splitlines()
    if not any(q.strip() for q in queries) and not args.verify_bundle:
        ap.error('Provide --terms, --terms-file, or --verify-bundle')
    result = lookup(args.csv, queries, args.mode, args.scope, args.aliases, args.limit) if queries else {'verified': True}
    if manifest:
        result['snapshot_date'] = manifest['snapshot_date']
        result['bundled_records'] = manifest['records']
    data = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(data, encoding='utf8')
        print(json.dumps({'output': str(args.out), 'queries': len(result.get('results', []))}, ensure_ascii=False))
    else:
        print(data)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        sys.exit(1)
