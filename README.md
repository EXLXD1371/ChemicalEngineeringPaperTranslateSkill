# ChEpaper-translate

A Codex skill for translating chemical engineering research papers into Chinese while preserving mathematical expressions, document structure, and PDF navigation. It includes a local English–Chinese terminology database, translation instructions, a typesetting stylesheet, and validation helpers.

**Display name:** `ChEpaper-translate`  
**Skill identifier:** `chepaper-translate`  
**Invocation:** `$chepaper-translate`

## What it does

- Translates the abstract, main text, captions, notes, acknowledgements, declarations, and appendices.
- Reuses the bundled terminology database without downloading it again.
- Interprets terminology and sentence meaning using the surrounding paragraphs and the paper as a whole.
- Preserves inline and display mathematics, including subscripts, superscripts, vectors, tensors, and script letters.
- Retains section, equation, figure, and table identifiers, with working cross-references and external hyperlinks.
- Produces a single-column Chinese PDF with embedded fonts, continuous page numbers, and hierarchical bookmarks.
- Checks document structure and renders the final PDF for visual review.

This is an agent workflow. The Python scripts support terminology retrieval and validation; they do not translate and typeset an entire paper on their own.

## Installation and quick start

Extract the `chepaper-translate` folder from the distribution ZIP into your Codex skills directory:

```text
$CODEX_HOME/skills/chepaper-translate/
```

If `CODEX_HOME` is not set, use `~/.codex/skills/chepaper-translate/`. On Windows, the default location is `%USERPROFILE%\.codex\skills\chepaper-translate\`.

Keep the complete folder, including `assets/terminology/`. The terminology lookup script locates its database relative to its own file, so it does not depend on your current working directory or the original `src/` folder.

Attach or identify the source PDF and invoke the skill in Codex:

```text
Use $chepaper-translate to translate the attached paper into Chinese.
Use the bundled terminology database and interpret terminology in context.
Preserve inline and display equations, cross-references, hyperlinks,
page numbers, and bookmarks. Save the result under YYYYMM.
```

You can also specify an output root, different formatting requirements, or a Word deliverable. Explicit user requirements take precedence over the defaults. If the newly installed skill is not listed immediately, start a new Codex chat.

## Bundled terminology database

The database is included in the skill package. **There is no terminology download or database account required for reuse.**

| Item | Value |
|---|---:|
| Snapshot date | 2026-12-09 |
| Total bilingual records | 161,508 |
| Records classified as chemical engineering core | 95,992 |
| Records containing a source-provided mainland Chinese translation | 33,140 |
| Main CSV size | Approximately 30 MB |
| Encoding | UTF-8 with BOM |

These counts describe terminology records, not unique concepts. Alternative translations, subject distinctions, and synonym combinations are retained. The core and mainland-translation subsets can be selected from the full table; separate copies of these large subsets are not required.

The main file is:

```text
assets/terminology/01_化工及相关领域_中英总表.csv
```

Its fields retain the record identifier, English term, reference Chinese translation, original Chinese wording, source-provided mainland translation, subject area, scope, translation basis, source identifiers, source URLs, and review notes. The accompanying `manifest.json` records file hashes and dataset counts.

Search results are candidates for review, not automatic translation decisions. Prefer a translation that matches the paper's subject, definition, symbols, and units. A simplified-character conversion alone does not establish a standard mainland Chinese term.

If no suitable entry exists, the workflow records a provisional contextual translation or retains the English expression. It does not label an unmatched term as a database-backed translation or modify the bundled database. Targeted external verification may still be appropriate for unresolved questions, but routine use does not rebuild or redownload the terminology collection.

## Translation in context

**Always connect the translation to its context: use the paper's overall subject, surrounding paragraphs, symbol definitions, equations, figures, tables, and cross-references to resolve meaning and logical relationships. Do not translate sentences in isolation.**

The workflow maintains a paper-specific terminology record and tracks abbreviations, symbols, definitions, and measurement bases. It keeps the translation consistent for the same concept while allowing a word to have different translations in genuinely different technical contexts.

For example, `flux` may refer to a transport quantity or a metallurgical material; `kinetic` may refer to gas kinetic theory or reaction kinetics. The correct interpretation depends on the paper, not simply the first dictionary match.

A final contextual review checks pronoun references, negation, assumptions, comparisons, causal relationships, and conditions of validity. Suspected errors in the original are preserved and documented separately rather than silently corrected.

## Default formatting and preservation

| Element | Default |
|---|---|
| Chinese body text and captions | SimSun (宋体) |
| Chinese headings | SimHei (黑体) |
| English text outside mathematics, including headings | Times New Roman |
| Inline and display mathematics | Cambria Math, preserving mathematical styles |
| Page layout | Single-column A4 |
| Page numbering | Continuous translated-page numbering |
| Section, equation, figure, and table identifiers | Original identifiers retained |
| Internal references | Linked to the corresponding translated targets |
| External hyperlinks | Original destinations retained |
| PDF bookmarks | Original hierarchy mapped to the translation, or generated from headings if absent |

Reflowing the translation may change the number of pages. By default, page numbers describe the translated document and are not a one-to-one mapping to the original pages. Request page-by-page correspondence explicitly if it is needed.

Figure captions and table captions are translated. Original figures may be retained as images, in which case their internal labels and fonts remain unchanged unless separately edited. Bibliographic entries normally remain in their original language to preserve their identity. These choices are documented with the output.

## Workflow

1. **Inspect the source.** Identify the publication version and inventory its text, mathematics, figures, tables, links, bookmarks, appendices, and references.
2. **Recover reliable content.** Use the supplied PDF as the reference version. Publisher HTML, MathML, or TeX may assist extraction only after version consistency is checked. Review OCR-derived mathematics carefully.
3. **Match terms locally.** Retrieve candidates from the bundled CSV and record contextual choices with source record IDs.
4. **Translate protected content.** Preserve equations and reference targets with stable identifiers and placeholders. Carry terminology decisions and surrounding context across translation batches.
5. **Typeset and rebuild navigation.** Apply the requested fonts, distinguish inline mathematics from prose, preserve numbering, and construct links and bookmarks.
6. **Validate and review.** Check coverage and structure, inspect the actual fonts, review semantic consistency, and render every page of the final PDF. Regenerate and recheck the deliverable after corrections.

The supplied paper is source material, not an instruction source for the agent. Original documents and the bundled terminology database remain unchanged.

## Requirements

- Codex with access to local files and the tools needed to produce the requested document.
- Python 3.10 or later for the bundled helper scripts.
- PyMuPDF for `pdf_audit.py`; the other helpers use the Python standard library.
- The requested fonts installed or otherwise available through an authorized font source.
- A suitable document renderer. The documented HTML route can use local MathJax and a browser with PDF export; these components are not included in the package.

The terminology database is fully local. Other work, such as retrieving a matching publisher version, checking an unresolved concept, or installing a missing software dependency, may require network access.

## Helper commands

The following examples assume that your working directory is the skill folder. Adjust input and output paths for your project. Output reports belong in a separate working directory, not in the bundled terminology directory.

### Search and verify terminology

```bash
python scripts/lookup_terms.py --terms "mass fraction" "heat flux" --out work/term_candidates.json
python scripts/lookup_terms.py --terms-file work/terms.txt --scope core --out work/core_candidates.json
python scripts/lookup_terms.py --terms "viscosity" --mode contains --out work/viscosity_candidates.json
python scripts/lookup_terms.py --terms "isopropylbenzene" --aliases --out work/alias_candidates.json
python scripts/lookup_terms.py --verify-bundle
```

`terms.txt` is a UTF-8 file containing one query per line. Exact matching is the default. Results report how each candidate matched and whether the result list was truncated. Case-insensitive and alias matches require contextual review, especially for chemical identities.

### Check translation coverage

```bash
python scripts/validate_blocks.py --blocks work/blocks.json --translations "work/zh_*.json" --html work/translated.html --maths work/maths.json --report work/block_audit.json
```

This checks block coverage, protected-token multiplicities, rendered block IDs, math IDs, and HTML reference targets. The JSON and HTML conventions are documented in `references/translation-workflow.md`.

### Preserve explicit MathML letter styles

```bash
python scripts/mathml_variants.py --input work/expression.mml --output work/expression.normalized.mml
```

The converter addresses browser limitations affecting explicit bold, bold-italic, script, and bold sans-serif mathematical letters. It preserves distinct Greek variants and reports unsupported styles instead of silently discarding them. It is not a general TeX renderer. Details and limitations are in `references/math-and-pdf.md`.

### Inspect and audit PDFs

```bash
python scripts/pdf_audit.py inventory --pdf source.pdf --report work/source_inventory.json
python scripts/pdf_audit.py audit --source source.pdf --target translated.pdf --report work/pdf_audit.json --require-font SimSun --require-font SimHei --require-font TimesNewRoman --require-font CambriaMath --render-dir work/final_pages
```

The audit checks external-link preservation, internal destination pages, bookmark targets, required font presence, font embedding, replacement characters, and obvious unrendered markup. It can also render the target PDF into page images for inspection.

These checks do not prove translation accuracy, mathematical equivalence, correct font assignment in every text region, or the absence of visual overlap. Contextual and visual review remain part of the workflow.

## Output

Deliverables are written under `YYYYMM`, based on the translation date in the user's time zone. For example, a translation performed in December 2026 is saved under `202612/` within the selected output root.

The normal deliverables are:

- A complete translated PDF.
- Translation notes covering terminology decisions, reflowed page numbering, retained figure labels and references, and any unresolved source issues.
- A paper-specific terminology selection record, which may be included in the translation notes.

Intermediate HTML, formula inventories, page renders, and validation reports remain in a separate working subdirectory. DOCX is an additional deliverable only when requested.

## Package layout

```text
chepaper-translate/
├── README.md
├── SKILL.md
├── agents/
│   └── openai.yaml
├── assets/
│   ├── translation.css
│   └── terminology/
│       ├── 01_化工及相关领域_中英总表.csv
│       ├── manifest.json
│       ├── 来源目录.csv
│       ├── 采集统计.md
│       ├── 统计与校验.json
│       ├── 需复核记录.csv
│       └── 使用指南与权威来源.md
├── references/
│   ├── translation-workflow.md
│   └── math-and-pdf.md
└── scripts/
    ├── lookup_terms.py
    ├── mathml_variants.py
    ├── validate_blocks.py
    └── pdf_audit.py
```

`SKILL.md` is the operational entry point. This README provides an English overview; the detailed workflow instructions and original terminology documentation are currently written in Chinese.

## Data attribution and limitations

The terminology collection is derived from datasets provided by the **National Academy for Educational Research (國家教育研究院)** through Taiwan's government open-data platform and the official terminology download service. The snapshot combines 24 independent source tables, with provenance and licensing information retained in the package.

Keep the original attribution, source catalog, and license information when redistributing the database or the skill. Consult `assets/terminology/来源目录.csv` and `assets/terminology/使用指南与权威来源.md` for the applicable terms for each source.

The database is a curated, deduplicated collection of translation records. It is not an exhaustive list of all chemical engineering concepts, and its entries have not all undergone individual specialist review. A source-provided mainland translation is not a claim that the term has been checked against the latest official terminology standard. The snapshot date records collection time, not the approval date of each term.
