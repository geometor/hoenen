# GEOMETOR • `hoenen` (`geometor/hoenen`)

Bilingual multi-track **Book Codex (`:layout: book`)** of Father Petrus H. J. Hoenen, S.J.'s *De Noetica Geometriae: Origine Theoriae Cognitionis* (Gregorian University, 1954) — uniting the complete Latin witness, first English translation, chapter summaries, notes, and cross-corpus epistemological apparatus.

## Structure & Standards

- **`docsrc/de_noetica_geometriae/`**: Synchronized multi-track Book Codex (`-la`, `-en`, `-summary`, `-notes`) with `:folio:` provenance badges and apparatus concordance (`euclid`, `aristotle`, `aquinas`, `hilbert`, `bertrand-russell`).
- **`resources/`**: 297 high-resolution 300 DPI folio scans, folio review data, transcriptions, and apparatus registries.
- **`src/geometor/hoenen/`**: Folio ingestion and codex compilation helpers.
- **Guardrails**: Follow `scriptorium-codex` (inspect 300 DPI scans directly via multimodal vision — never rely on OCR; keep primary `-la`/`-en` tracks in Hoenen's own voice with zero meta-commentary; zero `.. py_file::` blocks in historical text).

## Verification Gates (Offline Sandbox)

```bash
publish build
```
