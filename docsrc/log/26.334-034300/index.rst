:type: log
:date: 26.334-034300
:author: phi ARCHITECT
:tags: scriptorium, folio-audit, release

Auditable Folio Assembly Pipeline & Universal Summaries (v0.2.0)
================================================================

.. summary::

   ``geometor-hoenen`` v0.2.0 converges *De Noetica Geometriae* (1954) onto the
   standardized ``photon-platform/publish`` v0.7.0 auditable folio pipeline under
   ``src/geometor/hoenen/assemble.py`` with complete 287-folio traceability,
   universal summaries, and zero strict audit issues or Sphinx warnings.

Summary of Changes
------------------

- **Assembler under ``src/``**: Replaced ``scripts/assemble_de_noetica_geometriae.py``
  with ``src/geometor/hoenen/assemble.py`` matching all 135 canonical section
  labels across 287 folios and injecting GitHub PR provenance tables into all
  10 ``notes.rst`` files.
- **Complete Metadata & Summaries**: Added ``structure_map.json`` (287/287
  scans), root/Preface/Analytical Index ``summary.rst`` tracks, ``end-index/notes.rst``,
  and ``tests/test_assemble.py``, preserving all 14 margin-cut ``needs_fix``
  flags in ``folio_reviews.json``.
- **Verification**: ``pytest`` **2/2 passed**, ``ruff check`` clean,
  ``publish folio-links`` 287/287 tracked (593/593 directives, 126/126 badges),
  ``publish audit-book --strict`` exit 0, and ``publish build --clean`` **0 warnings**.
