#!/usr/bin/env python3
"""Inventory or structurally audit PDFs; visual and semantic review remain necessary."""
import argparse
import json
from pathlib import Path
import re
import sys

try:
    import pymupdf as fitz
except ImportError:
    try:
        import fitz
    except ImportError:
        raise SystemExit('PyMuPDF is required. Reuse an available Python environment or install it with the current environment permissions.')
if not hasattr(fitz, 'open') or not hasattr(fitz, 'LINK_GOTO'):
    raise SystemExit('The imported fitz module is not PyMuPDF.')


def inventory(path, render_dir=None, dpi=110):
    with fitz.open(path) as doc:
        if doc.needs_pass:
            raise ValueError('PDF requires a password; unlock an authorized copy first')
        uris, fonts = set(), {}
        invalid_links, text_counts, suspicious = [], [], []
        total_links = 0
        replacement_characters = 0
        if render_dir:
            render_dir.mkdir(parents=True, exist_ok=True)
        for n, page in enumerate(doc, 1):
            text = page.get_text()
            text_counts.append(len(text))
            replacement_characters += text.count('\ufffd')
            for pattern in (r'\\(?:frac|sqrt|begin|boldsymbol)\s*\{', r'\{\{\d+\}\}'):
                if re.search(pattern, text):
                    suspicious.append({'page': n, 'pattern': pattern})
            for f in page.get_fonts():
                xref = f[0]
                if xref not in fonts:
                    try:
                        embedded = bool(doc.extract_font(xref)[3])
                    except (ValueError, RuntimeError):
                        embedded = False
                    fonts[xref] = {'xref': xref, 'name': f[3], 'type': f[2], 'embedded': embedded}
            for link in page.get_links():
                total_links += 1
                if link.get('uri'):
                    uris.add(link['uri'])
                if link['kind'] == fitz.LINK_GOTO:
                    destination = link.get('page', -1)
                    if not isinstance(destination, int) or not 0 <= destination < len(doc):
                        invalid_links.append({'source_page': n, 'destination_zero_based': destination})
            if render_dir:
                page.get_pixmap(matrix=fitz.Matrix(dpi / 72, dpi / 72), alpha=False).save(render_dir / f'page_{n:04d}.png')
        toc = doc.get_toc()
        invalid_bookmarks = [entry for entry in toc if not 1 <= entry[2] <= len(doc)]
        return {'file': str(Path(path).resolve()), 'pages': len(doc),
                'bookmarks': toc, 'bookmark_count': len(toc), 'invalid_bookmarks': invalid_bookmarks,
                'link_annotations': total_links, 'external_uris': sorted(uris), 'invalid_internal_links': invalid_links,
                'fonts': list(fonts.values()), 'characters_by_page': text_counts,
                'replacement_characters': replacement_characters, 'potential_raw_markup': suspicious,
                'rendered_pages': len(doc) if render_dir else 0}


def font_key(value):
    return re.sub(r'[^a-z0-9]', '', value.casefold())


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest='command', required=True)
    inv = sub.add_parser('inventory')
    inv.add_argument('--pdf', type=Path, required=True)
    aud = sub.add_parser('audit')
    aud.add_argument('--source', type=Path, required=True)
    aud.add_argument('--target', type=Path, required=True)
    aud.add_argument('--require-font', action='append', default=[])
    aud.add_argument('--expected-pages', type=int)
    aud.add_argument('--expected-bookmarks', type=int)
    for command in (inv, aud):
        command.add_argument('--report', type=Path, required=True)
        command.add_argument('--render-dir', type=Path)
        command.add_argument('--dpi', type=int, default=110)
    args = ap.parse_args()
    inputs = [args.pdf] if args.command == 'inventory' else [args.source, args.target]
    if args.report.resolve() in {p.resolve() for p in inputs}:
        ap.error('Report must not overwrite an input PDF')
    if args.dpi < 36 or args.dpi > 600:
        ap.error('--dpi must be between 36 and 600')
    if args.command == 'inventory':
        report = inventory(args.pdf, args.render_dir, args.dpi)
        passed = True
    else:
        source = inventory(args.source)
        target = inventory(args.target, args.render_dir, args.dpi)
        errors = []
        missing_urls = sorted(set(source['external_uris']) - set(target['external_uris']))
        if missing_urls:
            errors.append({'missing_source_urls': missing_urls})
        for key in ('invalid_internal_links', 'invalid_bookmarks', 'replacement_characters', 'potential_raw_markup'):
            if target[key]:
                errors.append({key: target[key]})
        unembedded = [f['name'] for f in target['fonts'] if not f['embedded']]
        if unembedded:
            errors.append({'unembedded_fonts': unembedded})
        missing_fonts = [required for required in args.require_font
                         if not any(font_key(required) in font_key(f['name']) for f in target['fonts'])]
        if missing_fonts:
            errors.append({'missing_required_fonts': missing_fonts})
        if not target['bookmark_count']:
            errors.append('Target PDF has no bookmarks')
        for option, key in ((args.expected_pages, 'pages'), (args.expected_bookmarks, 'bookmark_count')):
            if option is not None and target[key] != option:
                errors.append({key: {'expected': option, 'actual': target[key]}})
        passed = not errors
        report = {'passed': passed, 'scope': 'Structural checks only; verify context, math, layout and semantic destinations separately.',
                  'source': source, 'target': target, 'errors': errors}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf8')
    data = report.get('target', report)
    print(json.dumps({'report': str(args.report), 'passed': passed, 'pages': data['pages'],
                      'bookmarks': data['bookmark_count'], 'links': data['link_annotations'],
                      'errors': report.get('errors', [])}, ensure_ascii=False))
    return 0 if passed else 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, RuntimeError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        sys.exit(1)
