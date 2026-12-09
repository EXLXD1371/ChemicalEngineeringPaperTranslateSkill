#!/usr/bin/env python3
"""Preserve explicit mathematical alphabet variants in browser-native MathML."""
import argparse
from pathlib import Path
import unicodedata
import xml.etree.ElementTree as ET

ET.register_namespace('', 'http://www.w3.org/1998/Math/MathML')
PREFIX = {'bold': 'MATHEMATICAL BOLD ', 'bold-italic': 'MATHEMATICAL BOLD ITALIC ',
          'script': 'MATHEMATICAL SCRIPT ', 'bold-sans-serif': 'MATHEMATICAL SANS-SERIF BOLD '}
SPECIAL = {'CAPITAL THETA SYMBOL': 'ϴ', 'EPSILON SYMBOL': 'ϵ', 'THETA SYMBOL': 'ϑ',
           'KAPPA SYMBOL': 'ϰ', 'PHI SYMBOL': 'ϕ', 'RHO SYMBOL': 'ϱ', 'PI SYMBOL': 'ϖ'}
MAP = {key: {} for key in PREFIX}
for cp in range(0x1D400, 0x1D800):
    char = chr(cp)
    name = unicodedata.name(char, '')
    for variant, prefix in PREFIX.items():
        if not name.startswith(prefix):
            continue
        tail = name[len(prefix):]
        if tail.startswith(('CAPITAL ', 'SMALL ', 'DIGIT ')) or tail in SPECIAL or tail in ('NABLA', 'PARTIAL DIFFERENTIAL'):
            base = SPECIAL.get(tail, unicodedata.normalize('NFKD', char))
            if len(base) == 1:
                MAP[variant][base] = char
MAP['script'].update(dict(zip('BEFHILMRego', 'ℬℰℱℋℐℒℳℛℯℊℴ')))


def normalize_mathml(mml):
    root = ET.fromstring(mml)
    for node in root.iter():
        variant = node.get('mathvariant')
        if variant is None or variant == 'normal':
            continue
        if variant not in MAP:
            raise ValueError(f'Unsupported mathvariant: {variant}')
        if len(node):
            raise ValueError(f'Expand inherited container mathvariant before conversion: {variant}')
        text = node.text or ''
        converted = []
        needs_bold_operator = False
        for char in text:
            if char in MAP[variant]:
                converted.append(MAP[variant][char])
            elif char.isspace():
                converted.append(char)
            elif variant == 'bold' and char in '·⋅×+−-=()[]{}':
                converted.append(char)
                needs_bold_operator = True
            else:
                raise ValueError(f'Cannot preserve {variant} character {char!r}; use a verified renderer')
        if needs_bold_operator:
            node.set('style', (node.get('style', '').rstrip(';') + ';font-weight:bold').lstrip(';'))
        node.text = ''.join(converted)
        node.set('mathvariant', 'normal')
    return ET.tostring(root, encoding='unicode')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--input', type=Path, required=True)
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    if args.input.resolve() == args.output.resolve():
        ap.error('Use a separate output path to preserve the original math source')
    converted = normalize_mathml(args.input.read_text(encoding='utf-8-sig'))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(converted, encoding='utf8')


if __name__ == '__main__':
    main()
