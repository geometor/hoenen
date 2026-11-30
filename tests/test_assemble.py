"""Verification tests for the GEOMETOR Hoenen auditable folio pipeline."""

from __future__ import annotations

import re
from pathlib import Path

from geometor.hoenen.assemble import (
    CHAPTERS,
    PROVENANCE_BEGIN,
    PROVENANCE_END,
    assemble_edition,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_hoenen_structure_audit_and_dry_run_assembly() -> None:
    report = assemble_edition(PROJECT_ROOT, write=False)
    audit = report["audit"]

    assert audit["has_structure_map"] is True
    assert audit["total_scans"] == 287
    assert audit["content_folios"] == 287
    assert audit["non_content_folios"] == 0
    assert audit["unmapped_scans"] == []
    assert audit["missing_scans"] == []
    assert audit["missing_rst"] == []
    assert audit["missing_notes"] == []
    assert audit["total_graphics"] == 1
    assert audit["missing_crops"] == []
    assert audit["missing_svgs"] == []
    assert audit["ok"] is True

    assert len(report["units"]) == 10
    total_labels = sum(u["labels"] for u in report["units"])
    assert total_labels == 135


def test_hoenen_compiled_tracks_purity_and_provenance() -> None:
    book_dir = PROJECT_ROOT / "docsrc" / "de_noetica_geometriae"
    assert (book_dir / "summary.rst").is_file()

    split_word_re = re.compile(r"[A-Za-z]-\s*\n+\s*\.\.\s+folio::")
    for spec in CHAPTERS:
        unit_dir = book_dir / spec.unit_slug
        for fname in ("index.rst", "la.rst", "summary.rst", "notes.rst"):
            fpath = unit_dir / fname
            assert fpath.is_file(), f"Missing track file: {fpath}"
            txt = fpath.read_text(encoding="utf-8")
            assert ".. py_file::" not in txt
            if fname in ("index.rst", "la.rst"):
                assert not split_word_re.search(txt), f"Split word across folio break in {fpath}"

        notes_txt = (unit_dir / "notes.rst").read_text(encoding="utf-8")
        assert PROVENANCE_BEGIN in notes_txt and PROVENANCE_END in notes_txt
        assert "Primary-Source Folio Traceability" in notes_txt

    assert not (book_dir / "caput-5" / "0172.g1.png").exists()
    assert (book_dir / "caput-5" / "0172.g1.svg").is_file()
    assert (PROJECT_ROOT / "resources" / "de_noetica_geometriae" / "05_caput_5" / "0172.g1.png").is_file()
