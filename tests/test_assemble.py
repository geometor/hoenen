"""Verification tests for the GEOMETOR Hoenen source-first folio pipeline."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from geometor.hoenen.assemble import (
    CHAPTERS,
    EDITION_SLUG,
    PROVENANCE_BEGIN,
    PROVENANCE_END,
    assemble_edition,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
LEGACY_SECTION_RE = re.compile(
    r"/(?:00_preface|01_caput_1|02_caput_2|03_caput_3|04_caput_4|05_caput_5|06_caput_6|07_caput_7|08_appendix|09_index)/"
)


def test_hoenen_structure_audit_and_dry_run_assembly() -> None:
    report = assemble_edition(PROJECT_ROOT, write=False)
    audit = report["audit"]

    assert report["ok"] is True
    assert report["diffs"] == []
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


def test_hoenen_flat_folios_and_manifests() -> None:
    edition_dir = PROJECT_ROOT / "resources" / EDITION_SLUG
    folios_dir = edition_dir / "folios"
    assert folios_dir.is_dir()

    # Legacy nested chapter directories must be fully retired
    for child in edition_dir.iterdir():
        assert not (child.is_dir() and child.name[0].isdigit()), f"Stale chapter folder: {child}"

    assert (folios_dir / "0172.g1.png").is_file()
    assert (folios_dir / "0172.g1.svg").is_file()
    assert (folios_dir / "0172.json").is_file()

    # folio_map.json URLs must point to canonical flat raw GitHub folios/
    fmap = json.loads((edition_dir / "folio_map.json").read_text(encoding="utf-8"))
    fmap_folios = fmap["folios"]
    assert len(fmap_folios) == 287 * 3
    for key, url in fmap_folios.items():
        assert url.startswith(
            "https://raw.githubusercontent.com/geometor/hoenen/main/resources/de_noetica_geometriae/folios/"
        ), f"Non-canonical URL for {key}: {url}"
        assert not LEGACY_SECTION_RE.search(url)

    # structure_map.json paths must point to flat folios/<NNNN>.png with zero stale paths
    smap_text = (edition_dir / "structure_map.json").read_text(encoding="utf-8")
    assert not LEGACY_SECTION_RE.search(smap_text)
    smap = json.loads(smap_text)
    assert smap["folios_dir"] == "folios"
    assert smap["total_scans"] == 287
    assert len(smap["units"]) == 10
    assert len(smap["collections"]) == 1
    for fid, entry in smap["folios"].items():
        assert entry["path"] == f"folios/{fid}.png"
        assert entry["unit"] == f"{EDITION_SLUG}/{entry['section']}"


def test_hoenen_compiled_tracks_purity_and_provenance() -> None:
    book_dir = PROJECT_ROOT / "docsrc" / EDITION_SLUG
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
        assert ".. container:: provenance-colophon" in notes_txt
        assert "**Archival Provenance:**" in notes_txt
        assert "/resources/de_noetica_geometriae/folios" in notes_txt
        assert not LEGACY_SECTION_RE.search(notes_txt)

        en_txt = (unit_dir / "index.rst").read_text(encoding="utf-8")
        la_txt = (unit_dir / "la.rst").read_text(encoding="utf-8")
        sum_txt = (unit_dir / "summary.rst").read_text(encoding="utf-8")
        assert ":breadcrumb_title:" in en_txt, f"Missing :breadcrumb_title: in {unit_dir / 'index.rst'}"
        assert ":breadcrumb_title:" in la_txt, f"Missing :breadcrumb_title: in {unit_dir / 'la.rst'}"
        assert not re.search(
            r"^(?:CAPUT\s+[IVX]+|APPENDIX|PRAEFATIO|INDEX ANALYTICUS)\n=+$",
            la_txt,
            re.MULTILINE,
        ), f"Stripped or all-caps Latin H1 in {unit_dir / 'la.rst'}"
        assert "AI SUMMARY" not in sum_txt, f"Legacy AI SUMMARY header in {unit_dir / 'summary.rst'}"
        assert "TRANSLATION NOTES —" not in notes_txt, f"Legacy ALL-CAPS notes header in {unit_dir / 'notes.rst'}"

        clean_notes_src = (
            PROJECT_ROOT / "resources" / EDITION_SLUG / "notes" / f"{spec.unit_slug}.rst"
        ).read_text(encoding="utf-8")
        assert PROVENANCE_BEGIN not in clean_notes_src
        assert PROVENANCE_END not in clean_notes_src

    assert not (book_dir / "caput-5" / "0172.g1.png").exists()
    assert (book_dir / "caput-5" / "0172.g1.svg").is_file()
    assert (PROJECT_ROOT / "resources" / EDITION_SLUG / "folios" / "0172.g1.png").is_file()


def test_hoenen_cold_rebuild_from_resources_matches_docsrc_byte_for_byte(tmp_path: Path) -> None:
    """Rebuilding from resources/de_noetica_geometriae/ alone reproduces docsrc/de_noetica_geometriae/ byte-for-byte."""
    src_res = PROJECT_ROOT / "resources" / EDITION_SLUG
    dst_res = tmp_path / "resources" / EDITION_SLUG
    shutil.copytree(src_res, dst_res)

    assert not (tmp_path / "docsrc").exists()

    report = assemble_edition(tmp_path, write=True)
    assert report["ok"] is True
    assert report["audit"]["ok"] is True
    assert report["diffs"] == []

    check_report = assemble_edition(tmp_path, write=False)
    assert check_report["ok"] is True
    assert check_report["diffs"] == []

    expected_dir = PROJECT_ROOT / "docsrc" / EDITION_SLUG
    rebuilt_dir = tmp_path / "docsrc" / EDITION_SLUG

    expected_files = sorted(p.relative_to(expected_dir).as_posix() for p in expected_dir.rglob("*") if p.is_file())
    rebuilt_files = sorted(p.relative_to(rebuilt_dir).as_posix() for p in rebuilt_dir.rglob("*") if p.is_file())
    assert rebuilt_files == expected_files

    for rel in expected_files:
        assert (rebuilt_dir / rel).read_bytes() == (expected_dir / rel).read_bytes(), (
            f"Byte mismatch on cold rebuild for {rel}"
        )
