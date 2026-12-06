=========
changelog
=========

0.2.5 (2026-12-06)
------------------

- **Publication-Grade Title & Track-Language Parity**: Verified all 10 codex units against the 1954 Gregorian University archival scans (``0005``–``0293``), restoring Peter Hoenen's authentic Latin chapter subtitles on ``la.rst`` (including printed two-level subtitles on *Caput III* and *Caput IV*), aligning English ``index.rst`` titles strictly to faithful direct translations without parenthetical editorial glosses, and replacing legacy ALL-CAPS ``AI SUMMARY & ANALYSIS`` / ``TRANSLATION NOTES —`` headings on ``summary.rst`` and ``notes.rst``.
- **Provenance Colophon & Hygiene**: Upgraded ``src/geometor/hoenen/assemble.py`` to emit compact ``.. container:: provenance-colophon`` blocks via ``render_provenance_colophon`` and preserve clean ``docsrc/sources/`` indexes without ``_stats.rst.inc``.
- **Verification**: Passed ``publish assemble --check`` (``diffs=[]``), ``publish audit-book --strict`` (``0`` errors/warnings), ``publish folio-links`` (680/680 resolved), ``pytest``, ``ruff``, title-parity validation (``0`` issues), and ``publish build --clean`` (``0`` warnings).

0.2.4 (2026-12-03)
------------------

- **Canonical Flat ``folios/`` & Source-First Assembly**: Flattened legacy nested chapter directories (``00_preface``..``09_index``) into canonical ``resources/de_noetica_geometriae/folios/`` (preserving 11 partial/photo archival reference scans under ``reference_scans/``), updated ``folio_map.json`` to canonical ``raw.githubusercontent.com/.../folios/<NNNN>.png`` URLs, upgraded ``structure_map.json`` with flat ``folios/<NNNN>.png`` paths, declarative unit/label specs, and preserved ``collections``.
- **100% Cold-Rebuild Source Architecture**: Migrated all non-folio editorial tracks (``en/``, ``summaries/``, stripped ``notes/``, and ``frontmatter/``) into ``resources/de_noetica_geometriae/``, upgraded ``src/geometor/hoenen/assemble.py`` so ``publish assemble`` compiles 100% of ``docsrc/de_noetica_geometriae/`` strictly from ``resources/de_noetica_geometriae/`` with ``0`` diffs under ``--check``, refreshed GitHub provenance URLs in all 10 ``notes.rst`` files to ``folios/<NNNN>.*``, and added a cold-rebuild byte-for-byte parity test in ``tests/test_assemble.py``.

0.2.3 (2026-12-01)
------------------

- **Declarative Collection Container Assembly**: Wired all 1 Book Codex ``.. collection::`` container pages into ``structure_map.json["collections"]`` so ``publish assemble`` deterministically builds every book/chapter container and live ``docsrc/sources/_stats.rst.inc`` coverage stats from source (0 diffs under ``--check``).

0.2.2 (2026-12-01)
------------------

- **changed**: Refine Book Codex collection navigation (removing contrived manual TOCs while preserving authentic historical printed tables of contents), enrich collection cards with curated plain-text ``:excerpt:`` descriptions and representative ``:card_image:`` graphics, and wire Euclid references to canonical ``geometor/euclid`` InterSphinx records via ``publish v0.11.0``.

0.2.1 (2026-11-30)
------------------

- **changed**: Adopted ``photon-platform/publish`` ``v0.9.0``–``v0.10.0`` across ``src/geometor/hoenen/assemble.py`` and ``docsrc/de_noetica_geometriae/``: replaced the superseded ``0172.g1.png`` diagram bitmap in ``docsrc/`` with the calibrated ``.euclid-graphic`` vector ``0172.g1.svg`` (preserving the original crop untouched in ``resources/``), removed inline ``.. folio::`` body milestones to restore unbroken reading prose, and moved all source-folio links into ``:folios:`` frontmatter for the bottom navigation bar.

0.2.0 (2026-11-30)
------------------

- **added**: Migrated folio-to-codex compilation from ``scripts/`` into ``src/geometor/hoenen/assemble.py`` (backed by ``photon_platform.publish.folio_assemble``), generated ``resources/de_noetica_geometriae/structure_map.json`` covering all 287 scans across ``00_preface..09_index``, injected GitHub PR provenance tables into all 10 chapter ``notes.rst`` files, added universal summaries for the root book, Preface, and Analytical Index, added ``tests/test_assemble.py``, and marked all 273 verified folios in ``folio_reviews.json`` while preserving all 14 margin-cut ``needs_fix`` flags.
- **changed**: Synced interactive ``:g:`` graphic roles and captions onto ``resources/de_noetica_geometriae/05_caput_5/{0171,0172}.rst`` and passed ``publish audit-book --strict`` (0 issues/advisories) and ``publish build --clean`` (0 warnings).

0.1.3 (2026-11-15)
------------------

- Ensure canonical GEOMETOR ``logo.png`` and ``favicon.ico`` brand assets are provisioned in ``docsrc/_static/`` and rendered in site headers and browser tabs.

0.1.2 (2026-11-14)
------------------

- Standardized top-level ``About`` page (``docsrc/about/index.rst`` promoted to top header ``:order: 10``) with the three-pillar GEOMETOR semantic-extraction mission and archival provenance; retired ``docsrc/mission/`` stubs cleanly into Home and ``About``.

0.1.1 (2026-11-14)
------------------

- Standardized Book Title Page, top-level header navigation (``Liber``, ``Index Nominum``, ``Bibliographia``, ``Usage``), and Reader's Guide (``docsrc/usage/``).
- Preserved Latin book terminology across codex headings with ``:toc_label:`` and ``:persons_label:`` EPUB overrides while featuring author and scholar profiles.

0.1.0 (2026-10-29)
------------------

- Completed full 299-page Latin transcription and scholarly English translation of Peter Hoenen's *De Noetica Geometriae: Origine Theoriae Cognitionis* (1954).
- Compiled the synchronized 2-track (**English** / **Latin (1954)**) Book Codex across the Preface, Chapters I–VII, and Index of Names with ``.. folio::`` facsimile markers and scholarly apparatus (``bibliography.rst``, ``persons.rst``, ``glossary.rst``).
