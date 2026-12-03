# GEOMETOR • `hoenen` (`geometor/hoenen`)

Bilingual multi-track **Book Codex (`:layout: book`)** of Father Petrus H. J. Hoenen, S.J.'s *De Noetica Geometriae: Origine Theoriae Cognitionis* (Gregorian University, 1954) — uniting the complete Latin witness, first English translation, chapter summaries, notes, and cross-corpus epistemological apparatus.

## Structure & Standards

- **`resources/de_noetica_geometriae/`** *(100% Single Source of Truth)*:
  - `folios/`: Flat canonical directory of all 287 visually verified 300-DPI scans (`<NNNN>.png`), diplomatic Latin transcriptions (`<NNNN>.rst`), philological decision logs (`<NNNN>.notes.rst`), and calibrated graphics (`0172.json`, `0172.g1.{png,svg}`).
  - `en/`: Direct-voice English translations per unit (`preface.rst`, `caput-1.rst`..`caput-7.rst`, `appendix.rst`, `end-index.rst`).
  - `summaries/`: Book-root (`index.rst`) and per-unit summaries.
  - `notes/`: Clean editorial and philological notes per unit (stripped of generated provenance tables).
  - `frontmatter/`: Native Latin title page (`title-la.rst`), curated analytical index Latin witness (`end-index/la.rst`), comparative Model 3.1 benchmarks, and embedded apparatus (`glossary.rst`, `people/`, `agent-chronicle.rst`, `scan-inventory.rst`).
  - `reference_scans/`: Preserved archival partial/photo comparison scans.
  - `structure_map.json` & `folio_map.json`: Canonical flat-path folio index, declarative unit/label specs, and Book Root collection container manifest.
- **`docsrc/de_noetica_geometriae/`**: 100% deterministically compiled Book Codex (`-en`, `-la`, `-summary`, `-notes`) with `:folio:`/`:folios:` bottom-bar provenance badges and live GitHub PR provenance tables pointing to `resources/de_noetica_geometriae/folios/<NNNN>.*`.
- **`src/geometor/hoenen/assemble.py`**: Source-first codex assembler backed by `photon_platform.publish.folio_assemble`; supports 100% cold rebuild from `resources/de_noetica_geometriae/` alone (`publish assemble --check` verifies `diffs == []`).
- **Guardrails**: Follow `scriptorium-codex` (inspect 300-DPI scans directly via multimodal vision — never rely on OCR; keep primary `-la`/`-en` tracks in Hoenen's own voice with zero meta-commentary; zero `.. py_file::` blocks in historical text).

## Verification Gates (Offline Sandbox)

```bash
publish assemble --repo /home/phi/PROJECTS/geometor/hoenen --check
publish audit-book --repo /home/phi/PROJECTS/geometor/hoenen --strict
publish folio-links --repo /home/phi/PROJECTS/geometor/hoenen
/home/phi/PROJECTS/geometor/.venv/bin/pytest /home/phi/PROJECTS/geometor/hoenen/tests
ruff check --no-cache /home/phi/PROJECTS/geometor/hoenen/src /home/phi/PROJECTS/geometor/hoenen/tests
publish build --clean --repo /home/phi/PROJECTS/geometor/hoenen
```
