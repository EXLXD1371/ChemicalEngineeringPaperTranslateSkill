#!/usr/bin/env python3
"""Check translation block coverage, protected tokens and HTML targets/math IDs."""
import argparse
from collections import Counter
import glob
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote

TOKEN = re.compile(r'\{\{\d+\}\}')


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f'Duplicate JSON key: {key}')
        obj[key] = value
    return obj


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'), object_pairs_hook=unique_object)


class Markup(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = Counter()
        self.maths = Counter()
        self.blocks = Counter()
        self.refs = []
        self.text = []
        self.math_errors = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get('id'):
            self.ids[attrs['id']] += 1
        if attrs.get('data-math-id'):
            self.maths[attrs['data-math-id']] += 1
        if attrs.get('data-block-id'):
            self.blocks[attrs['data-block-id']] += 1
        if tag == 'a' and attrs.get('href', '').startswith('#'):
            self.refs.append(unquote(attrs['href'][1:]))
        if tag.split(':')[-1] == 'merror':
            self.math_errors += 1

    def handle_data(self, data):
        self.text.append(data)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--blocks', type=Path, required=True)
    ap.add_argument('--translations', nargs='+', required=True, help='Paths or glob patterns; expanded by the script')
    ap.add_argument('--html', type=Path)
    ap.add_argument('--maths', type=Path)
    ap.add_argument('--report', type=Path)
    args = ap.parse_args()
    if args.maths and not args.html:
        ap.error('--maths requires --html')
    blocks = read_json(args.blocks)
    errors = []
    ids = [b['id'] for b in blocks]
    if len(set(ids)) != len(ids):
        errors.append('Duplicate source block IDs')
    paths = []
    for pattern in args.translations:
        matches = sorted(glob.glob(pattern))
        if not matches:
            errors.append(f'No translation files match: {pattern}')
        paths.extend(matches)
    input_paths = {args.blocks.resolve(), *(Path(p).resolve() for p in paths)}
    input_paths.update(p.resolve() for p in (args.html, args.maths) if p)
    if args.report and args.report.resolve() in input_paths:
        ap.error('Report must not overwrite source, translation, HTML or math input files')
    translated = {}
    for path in dict.fromkeys(paths):
        data = read_json(path)
        duplicates = sorted(set(data) & set(translated))
        if duplicates:
            errors.append(f'Duplicate translated block IDs: {duplicates}')
        translated.update(data)
    missing, extra = sorted(set(ids) - set(translated)), sorted(set(translated) - set(ids))
    if missing or extra:
        errors.append({'missing_blocks': missing, 'extra_blocks': extra})
    for block in blocks:
        bid = block['id']
        if bid not in translated:
            continue
        value = translated[bid]
        if not isinstance(value, str):
            errors.append(f'{bid}: translation is not text')
            continue
        wanted = Counter(p['token'] for p in block.get('protected', []))
        if wanted != Counter(TOKEN.findall(value)):
            errors.append(f'{bid}: protected token multiplicities differ')
        if block.get('text', '').strip() and not value.strip():
            errors.append(f'{bid}: nonempty source has empty translation')
    details = {}
    if args.html:
        parsed = Markup()
        parsed.feed(args.html.read_text(encoding='utf-8-sig'))
        duplicates = sorted(k for k, n in parsed.ids.items() if n > 1)
        missing_refs = sorted(set(r for r in parsed.refs if r and r not in parsed.ids))
        if duplicates or missing_refs:
            errors.append({'duplicate_html_ids': duplicates, 'missing_targets': missing_refs})
        if parsed.math_errors or TOKEN.search(''.join(parsed.text)):
            errors.append('HTML contains math errors or unreplaced placeholders')
        required_blocks = {bid for bid, value in translated.items() if isinstance(value, str) and value.strip()}
        missing_rendered = sorted(required_blocks - set(parsed.blocks))
        extra_rendered = sorted(set(parsed.blocks) - set(ids))
        repeated_rendered = sorted(bid for bid, count in parsed.blocks.items() if count > 1)
        if missing_rendered or extra_rendered or repeated_rendered:
            errors.append({'missing_rendered_blocks': missing_rendered, 'extra_rendered_blocks': extra_rendered,
                           'repeated_rendered_blocks': repeated_rendered})
        if args.maths:
            expected = Counter(m['id'] for m in read_json(args.maths))
            if expected != parsed.maths:
                errors.append({'missing_math': list((expected - parsed.maths).elements()),
                               'extra_math': list((parsed.maths - expected).elements())})
        details = {'html_math_instances': sum(parsed.maths.values()), 'internal_references': len(parsed.refs),
                   'rendered_translated_blocks': sum(parsed.blocks.values())}
    report = {'passed': not errors, 'source_blocks': len(blocks), 'translated_blocks': len(translated),
              **details, 'errors': errors, 'scope': 'Structural checks only; contextual translation and math need review.'}
    encoded = json.dumps(report, ensure_ascii=False, indent=2)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(encoded, encoding='utf8')
    print(encoded)
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        sys.exit(1)
