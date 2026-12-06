"""Auditable source-first folio-to-codex assembly pipeline for GEOMETOR Hoenen.

Compiles 100% of ``docsrc/de_noetica_geometriae/`` strictly from canonical
source assets under ``resources/de_noetica_geometriae/``:

- ``folios/`` — 287 visually verified 300-DPI scans, Latin ``<NNNN>.rst``
  transcriptions, ``<NNNN>.notes.rst`` decision logs, and ``<NNNN>.json`` /
  ``.g<k>.{png,svg}`` calibrated graphics manifests.
- ``en/`` — Direct-voice English translations per unit.
- ``summaries/`` — Book-root and per-unit summaries.
- ``notes/`` — Clean editorial & philological notes per unit (without generated
  provenance blocks).
- ``frontmatter/`` — Native title page (``title-la.rst``), curated analytical
  index Latin track (``end-index/la.rst``), comparative Model 3.1 benchmarks,
  and embedded book apparatus (``glossary.rst``, ``people/``,
  ``agent-chronicle.rst``, ``scan-inventory.rst``).
- ``structure_map.json`` — Complete manifest of all 287 folios, 10 unit specs
  (preambles and 135 section anchors), and declarative Book Root collection.

Usage::

    python -m geometor.hoenen.assemble --check
    python -m geometor.hoenen.assemble --notes-only
    python -m geometor.hoenen.assemble
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

try:
    from photon_platform.publish.folio_assemble import (
        FolioRecord,
        assemble_collection_containers,
        audit_edition_structure,
        is_blockquote,
        is_heading_block,
        join_across_folio_boundary,
        load_structure_map,
        migrate_inline_folios_to_frontmatter,
        parse_folio_rst,
        render_provenance_colophon,
        strip_superseded_png_pictures,
        sync_unit_graphics,
    )
except ModuleNotFoundError:  # Fallback to sibling photon-platform/publish checkout in monorepo
    _publish_src = Path(__file__).resolve().parents[5] / "photon-platform" / "publish" / "src"
    if _publish_src.is_dir() and str(_publish_src) not in sys.path:
        sys.path.insert(0, str(_publish_src))
    from photon_platform.publish.folio_assemble import (
        FolioRecord,
        assemble_collection_containers,
        audit_edition_structure,
        is_blockquote,
        is_heading_block,
        join_across_folio_boundary,
        load_structure_map,
        migrate_inline_folios_to_frontmatter,
        parse_folio_rst,
        render_provenance_colophon,
        strip_superseded_png_pictures,
        sync_unit_graphics,
    )


PROVENANCE_BEGIN = ".. BEGIN_FOLIO_PROVENANCE"
PROVENANCE_END = ".. END_FOLIO_PROVENANCE"
EDITION_SLUG = "de_noetica_geometriae"
FOLIOS_SUBDIR = "folios"
GH_ORG = "geometor"
GH_REPO = "hoenen"
GH_BRANCH = "main"


@dataclass(frozen=True)
class ChapterSpec:
    """Canonical Book Codex unit specification under ``docsrc/de_noetica_geometriae/<unit_slug>/``."""

    unit_slug: str
    assemble_la: bool = True


CHAPTERS: tuple[ChapterSpec, ...] = (
    ChapterSpec("preface"),
    ChapterSpec("caput-1"),
    ChapterSpec("caput-2"),
    ChapterSpec("caput-3"),
    ChapterSpec("caput-4"),
    ChapterSpec("caput-5"),
    ChapterSpec("caput-6"),
    ChapterSpec("caput-7"),
    ChapterSpec("appendix"),
    ChapterSpec("end-index", assemble_la=False),
)


def default_repo_root() -> Path:
    """Return the root directory of the ``geometor/hoenen`` repository."""
    return Path(__file__).resolve().parents[3]


def norm_alnum(text: str) -> str:
    """Normalize text to lowercase alphanumerics, stripping RST roles and footnote refs."""
    text = re.sub(r":(?:cite|term|person|g|eq|just):`([^`<]+?)(?:\s*<[^>]+>)?`", r"\1", text)
    text = re.sub(r"\[#[^\]]+\]_", "", text)
    text = re.sub(r"\[\^[^\]]+\]", "", text)
    return re.sub(r"[^a-zA-Z0-9\u00C0-\u017F\u0370-\u03ff\u1f00-\u1fff]", "", text).lower()


def _edition_folios_dir(edition_dir: Path, smap: dict[str, Any]) -> Path:
    """Return the flat folios directory declared in ``structure_map.json``."""
    return edition_dir / str(smap.get("folios_dir") or FOLIOS_SUBDIR)


def load_chapter_folios(
    repo_root: Path,
    unit_slug: str | ChapterSpec,
    *,
    structure_map: dict[str, Any] | None = None,
) -> list[FolioRecord]:
    """Load and parse all ordered ``folios/<NNNN>.rst`` folio records belonging to ``unit_slug``."""
    slug = unit_slug.unit_slug if isinstance(unit_slug, ChapterSpec) else unit_slug
    edition_dir = repo_root / "resources" / EDITION_SLUG
    smap = structure_map if structure_map is not None else load_structure_map(edition_dir)
    folios_dir = _edition_folios_dir(edition_dir, smap)
    unit_id = f"{EDITION_SLUG}/{slug}"

    folios_table = smap.get("folios") or {}
    records: list[FolioRecord] = []
    for fid in sorted(folios_table):
        entry = folios_table[fid]
        if not isinstance(entry, dict):
            continue
        if entry.get("unit") != unit_id and entry.get("section") != slug:
            continue
        rst_path = folios_dir / f"{fid}.rst"
        if rst_path.is_file():
            records.append(parse_folio_rst(rst_path, structure_entry=entry))
    return records


def build_structure_map(repo_root: Path | None = None, *, write: bool = True) -> dict[str, Any]:
    """Refresh ``resources/de_noetica_geometriae/structure_map.json`` over flat ``folios/``."""
    root = (repo_root or default_repo_root()).resolve()
    edition_dir = root / "resources" / EDITION_SLUG
    existing = load_structure_map(edition_dir)
    folios_dir = _edition_folios_dir(edition_dir, existing)
    existing_folios = existing.get("folios") if isinstance(existing.get("folios"), dict) else {}

    folios_map: dict[str, dict[str, Any]] = {}
    for rst_path in sorted(
        p for p in folios_dir.glob("[0-9][0-9][0-9][0-9].rst") if not p.name.endswith(".notes.rst")
    ):
        fid = rst_path.stem
        prev = existing_folios.get(fid, {}) if isinstance(existing_folios.get(fid), dict) else {}
        rec = parse_folio_rst(rst_path, structure_entry=prev)
        unit_slug = str(prev.get("section") or (prev.get("unit", "").split("/")[-1]) or rec.section)
        unit_id = str(prev.get("unit") or f"{EDITION_SLUG}/{unit_slug}")
        kind = str(
            prev.get("kind")
            or ("index" if unit_slug == "end-index" else ("frontmatter" if unit_slug == "preface" else "body"))
        )
        entry: dict[str, Any] = {
            "kind": kind,
            "page": rec.page or str(int(fid)),
            "section": unit_slug,
            "unit": unit_id,
            "path": f"{FOLIOS_SUBDIR}/{fid}.png",
            "title": rec.title,
        }
        if prev.get("continues_paragraph"):
            entry["continues_paragraph"] = True
        folios_map[fid] = entry

    payload: dict[str, Any] = {
        "edition": EDITION_SLUG,
        "title": existing.get("title") or "De Noetica Geometriae — Origine Theoriae Cognitionis (Rome, 1954)",
        "author": existing.get("author") or "Petrus Hubertus Jacobus Hoenen, S.J.",
        "year": existing.get("year") or 1954,
        "source": existing.get("source")
        or "Analecta Gregoriana, Vol. LXIII, Pontifical Gregorian University Press",
        "folios_dir": FOLIOS_SUBDIR,
        "total_scans": len(folios_map),
        "units": existing.get("units", []),
        "folios": dict(sorted(folios_map.items())),
        "collections": existing.get("collections", []),
    }

    if write:
        out_path = edition_dir / "structure_map.json"
        out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    return payload


def build_chapter_preamble(unit_spec: dict[str, Any], folios: list[FolioRecord]) -> str:
    """Build the canonical Latin chapter frontmatter, anchor, heading, rubric, and TOC from ``unit_spec``."""
    slug = str(unit_spec["slug"])
    folio_ids = [r.folio_id for r in folios]
    first_folio = folio_ids[0]
    first_page = folios[0].page or str(int(first_folio))
    title_la = str(unit_spec.get("title_la") or slug)
    breadcrumb_title_la = str(unit_spec.get("breadcrumb_title_la") or "").strip()
    anchor_la = str(unit_spec.get("anchor_la") or f"{slug}-la")
    heading_la = str(unit_spec.get("heading_la") or title_la)
    rubric_la = str(unit_spec.get("rubric_la") or "").strip()
    include_contents = bool(unit_spec.get("include_contents_la", slug != "preface"))

    meta_lines = [
        ":type: la",
        ":layout: book",
        f":title: {title_la}",
    ]
    if breadcrumb_title_la:
        meta_lines.append(f":breadcrumb_title: {breadcrumb_title_la}")
    meta_lines.extend(
        [
            ":lang: la",
            f":folio: {first_folio}",
            f":folios: {', '.join(folio_ids)}",
            f":page: {first_page}",
        ]
    )

    parts: list[str] = [
        "\n".join(meta_lines),
        f".. _{anchor_la}:",
        f"{heading_la}\n{'=' * max(3, len(heading_la))}",
    ]
    if rubric_la:
        parts.append(f".. rubric:: {rubric_la}")
    if include_contents:
        parts.append(
            ".. contents:: Conspectus Capitis\n"
            "   :local:\n"
            "   :depth: 3\n"
            "   :backlinks: none"
        )
    return "\n\n".join(parts)


def should_merge_hoenen_boundary(
    prev_block: str,
    next_block: str,
    label_norms: set[str],
    *,
    continues_paragraph: bool = False,
) -> bool:
    """Return True if ``prev_block`` continues directly into ``next_block`` across a folio break."""
    if is_heading_block(prev_block) or is_heading_block(next_block):
        return False
    if prev_block.strip() == "* * *" or next_block.strip() == "* * *":
        return False
    if prev_block.lstrip().startswith(("| ", ".. ")) or next_block.lstrip().startswith(("| ", ".. ")):
        return False
    if norm_alnum(prev_block) in label_norms or norm_alnum(next_block) in label_norms:
        return False

    for lead in (
        "A). *Methodus Leibnizii.*",
        "B). *Methodus Mercier.*",
        "C). Notamus breviter.",
        "*Conspectus.*",
        "*Nota.* In neo-positivismo",
        "Ad has breves animadversiones restringere",
    ):
        if next_block.strip().startswith(lead):
            return False

    if is_blockquote(prev_block) != is_blockquote(next_block):
        return False

    if re.search(r"-\*?\s*$", prev_block):
        return True

    tail_check = re.sub(r"(\s*\[#[^\]]+\]_|\*|\)|\]|»|\")+\s*$", "", prev_block.strip())
    if not re.search(r"[.?!:]$", tail_check):
        return True

    return continues_paragraph


def expand_inline_lead_in_headings(blocks: list[str]) -> list[str]:
    """Split the 6 inline lead-in headings into standalone heading blocks to match the Analytical Index."""
    expanded: list[str] = []
    for block in blocks:
        s = block.strip()
        if s.startswith("A). *Methodus Leibnizii.* "):
            expanded.append("A) *Methodus Leibnizii.*\n^^^^^^^^^^^^^^^^^^^^^^^^")
            expanded.append(s[len("A). *Methodus Leibnizii.* ") :].strip())
        elif s.startswith("B). *Methodus Mercier.* "):
            expanded.append("B) *Methodus Mercier.*\n^^^^^^^^^^^^^^^^^^^^^^")
            expanded.append(s[len("B). *Methodus Mercier.* ") :].strip())
        elif s.startswith("C). Notamus breviter. Nec deductio *logistica*"):
            expanded.append("C) *Deductio logistica.*\n^^^^^^^^^^^^^^^^^^^^^^^^")
            expanded.append("Notamus breviter: " + s[len("C). Notamus breviter. ") :].strip())
        elif s.startswith("*Conspectus.* In hisce igitur"):
            expanded.append("*Conspectus.*\n^^^^^^^^^^^^^")
            expanded.append(s[len("*Conspectus.* ") :].strip())
        elif s.startswith("*Nota.* In neo-positivismo moderno"):
            expanded.append("*Nota de neo-positivismo.*\n^^^^^^^^^^^^^^^^^^^^^^^^^^")
            expanded.append(s[len("*Nota.* ") :].strip())
        elif s.startswith("Ad has breves animadversiones restringere debebamus"):
            expanded.append("Additiones\n~~~~~~~~~~")
            expanded.append(block)
        else:
            expanded.append(block)
    return expanded


def render_chapter_la(
    unit_spec: dict[str, Any],
    folios: list[FolioRecord],
    smap_folios: dict[str, Any],
) -> tuple[str, int, int]:
    """Compile a chapter's complete ``la.rst`` purely from its folios and ``structure_map.json`` spec."""
    slug = str(unit_spec["slug"])
    preamble = build_chapter_preamble(unit_spec, folios)
    raw_labels = unit_spec.get("labels_la") or []
    labels: list[tuple[str, str, str, str]] = [
        (
            str(item["anchor"]),
            str(item["title"]),
            norm_alnum(str(item["title"])),
            str(item["underline"])[0],
        )
        for item in raw_labels
    ]
    label_norms = {nt for _, _, nt, _ in labels}

    accumulated: list[str] = []
    all_footnotes: list[str] = []

    for f_idx, rec in enumerate(folios):
        f_blocks = list(rec.body_blocks)
        all_footnotes.extend(rec.footnote_blocks)

        if f_idx == 0:
            while f_blocks and is_heading_block(f_blocks[0]):
                h_norm = norm_alnum(f_blocks[0].splitlines()[0])
                if h_norm in label_norms:
                    break
                f_blocks.pop(0)

        if not f_blocks:
            continue

        folio_meta = smap_folios.get(rec.folio_id) or {}
        continues = bool(folio_meta.get("continues_paragraph"))
        if accumulated and should_merge_hoenen_boundary(
            accumulated[-1],
            f_blocks[0],
            label_norms,
            continues_paragraph=continues,
        ):
            accumulated[-1] = join_across_folio_boundary(accumulated[-1], f_blocks[0])
            f_blocks = f_blocks[1:]

        accumulated.extend(f_blocks)

    accumulated = expand_inline_lead_in_headings(accumulated)

    label_idx = 0
    final_blocks: list[str] = [preamble]
    for block in accumulated:
        if block == ".." or block.startswith(".. folio::"):
            continue
        lines = block.strip().splitlines()
        title_line = lines[0].strip() if is_heading_block(block) else block.strip()
        b_norm = norm_alnum(title_line)

        if label_idx < len(labels) and b_norm == labels[label_idx][2]:
            lbl, _orig_title, _nt, uline_char = labels[label_idx]
            label_idx += 1
            uline = uline_char * max(3, len(title_line))
            final_blocks.append(f".. _{lbl}:\n\n{title_line}\n{uline}")
        elif is_heading_block(block):
            u_char = lines[1].strip()[0]
            uline = u_char * max(3, len(title_line))
            final_blocks.append(f"{title_line}\n{uline}")
        else:
            final_blocks.append(block)

    if label_idx != len(labels):
        raise AssertionError(
            f"Unit {slug}: matched {label_idx}/{len(labels)} labels! "
            f"Next unmatched: {labels[label_idx]}"
        )

    if all_footnotes:
        final_blocks.append("----")
        final_blocks.extend(all_footnotes)

    folio_ids = [r.folio_id for r in folios]
    out_text = strip_superseded_png_pictures("\n\n".join(final_blocks) + "\n", folios)
    out_text = migrate_inline_folios_to_frontmatter(out_text, explicit_folios=folio_ids)
    return out_text, len(labels), len(all_footnotes)


def render_unit_notes(
    clean_notes_text: str,
    folios: list[FolioRecord],
    *,
    repo_root: Path,
    unit_rel_docsrc: str,
) -> str:
    """Append the generated GitHub scholar-audit provenance colophon to clean editorial notes."""
    colophon_rst = render_provenance_colophon(
        folios,
        repo_root=repo_root,
        gh_org=GH_ORG,
        gh_repo=GH_REPO,
        gh_branch=GH_BRANCH,
        unit_rel_docsrc=unit_rel_docsrc,
    ).strip()
    block = f"{PROVENANCE_BEGIN}\n\n{colophon_rst}\n\n{PROVENANCE_END}\n"

    if PROVENANCE_BEGIN in clean_notes_text and PROVENANCE_END in clean_notes_text:
        pattern = re.compile(
            re.escape(PROVENANCE_BEGIN) + r".*?" + re.escape(PROVENANCE_END) + r"\n?",
            re.DOTALL,
        )
        return pattern.sub(block, clean_notes_text, count=1)

    sep = "\n\n----\n\n" if clean_notes_text.strip() else ""
    return clean_notes_text.rstrip() + sep + block


def _sync_text_target(
    target_path: Path,
    rendered: str,
    *,
    repo_root: Path,
    write: bool,
    diffs: list[str],
    written: list[str],
) -> None:
    """Write or diff-check ``target_path`` against ``rendered``."""
    existing = target_path.read_text(encoding="utf-8") if target_path.is_file() else None
    if existing != rendered:
        rel = target_path.relative_to(repo_root).as_posix()
        if write:
            target_path.parent.mkdir(parents=True, exist_ok=True)
            target_path.write_text(rendered, encoding="utf-8")
            written.append(rel)
        else:
            diffs.append(rel)


def _check_unit_graphics(
    folios: list[FolioRecord],
    unit_dir: Path,
    *,
    repo_root: Path,
    diffs: list[str],
) -> list[str]:
    """Verify unit graphics parity in ``--check`` mode without mutating disk."""
    expected: list[str] = []
    for rec in folios:
        if not rec.json_path:
            continue
        src_dir = rec.json_path.parent
        for gfx in rec.graphics:
            if gfx.svg_file and (src_dir / gfx.svg_file).is_file():
                dst_svg = unit_dir / gfx.svg_file
                expected.append(gfx.svg_file)
                if not dst_svg.is_file() or dst_svg.read_bytes() != (src_dir / gfx.svg_file).read_bytes():
                    diffs.append(dst_svg.relative_to(repo_root).as_posix())
            dst_png = unit_dir / gfx.file
            if gfx.publish_png:
                expected.append(gfx.file)
                if not dst_png.is_file():
                    diffs.append(dst_png.relative_to(repo_root).as_posix())
            elif dst_png.is_file():
                diffs.append(dst_png.relative_to(repo_root).as_posix())
    return expected


def assemble_chapter(
    repo_root: Path,
    unit_spec: dict[str, Any] | ChapterSpec,
    *,
    structure_map: dict[str, Any] | None = None,
    write: bool = True,
    write_la: bool = True,
    write_notes: bool = True,
    diffs: list[str] | None = None,
    written: list[str] | None = None,
) -> dict[str, Any]:
    """Assemble a single Book Codex unit strictly from ``resources/de_noetica_geometriae/``."""
    edition_dir = repo_root / "resources" / EDITION_SLUG
    smap = structure_map if structure_map is not None else load_structure_map(edition_dir)
    smap_folios = smap.get("folios") or {}

    if isinstance(unit_spec, ChapterSpec):
        slug = unit_spec.unit_slug
        spec_dict = next(
            (u for u in (smap.get("units") or []) if u.get("slug") == slug),
            {"slug": slug, "assemble_la": unit_spec.assemble_la},
        )
    else:
        spec_dict = unit_spec
        slug = str(spec_dict["slug"])

    assemble_la = bool(spec_dict.get("assemble_la", True))
    unit_dir = repo_root / "docsrc" / EDITION_SLUG / slug
    folios = load_chapter_folios(repo_root, slug, structure_map=smap)
    folio_ids = [r.folio_id for r in folios]

    diff_list = diffs if diffs is not None else []
    written_list = written if written is not None else []
    matched_labels = 0
    total_footnotes = 0
    synced_graphics: list[str] = []

    if write_la:
        # 1. Latin track (`la.rst`)
        if assemble_la:
            la_text, matched_labels, total_footnotes = render_chapter_la(spec_dict, folios, smap_folios)
        else:
            la_src = edition_dir / "frontmatter" / slug / "la.rst"
            if not la_src.is_file():
                raise FileNotFoundError(f"Missing curated Latin source for {slug}: {la_src}")
            la_text = migrate_inline_folios_to_frontmatter(
                strip_superseded_png_pictures(la_src.read_text(encoding="utf-8"), folios),
                explicit_folios=folio_ids,
            )
        _sync_text_target(
            unit_dir / "la.rst",
            la_text,
            repo_root=repo_root,
            write=write,
            diffs=diff_list,
            written=written_list,
        )

        # 2. English primary track (`index.rst`)
        en_src = edition_dir / "en" / f"{slug}.rst"
        if not en_src.is_file():
            raise FileNotFoundError(f"Missing English source for {slug}: {en_src}")
        en_text = migrate_inline_folios_to_frontmatter(
            strip_superseded_png_pictures(en_src.read_text(encoding="utf-8"), folios),
            explicit_folios=folio_ids,
        )
        _sync_text_target(
            unit_dir / "index.rst",
            en_text,
            repo_root=repo_root,
            write=write,
            diffs=diff_list,
            written=written_list,
        )

        # 3. Unit summary (`summary.rst`)
        sum_src = edition_dir / "summaries" / f"{slug}.rst"
        if not sum_src.is_file():
            raise FileNotFoundError(f"Missing summary source for {slug}: {sum_src}")
        _sync_text_target(
            unit_dir / "summary.rst",
            sum_src.read_text(encoding="utf-8"),
            repo_root=repo_root,
            write=write,
            diffs=diff_list,
            written=written_list,
        )

        # 4. Unit graphics (`*.g*.svg`, pruning superseded routine diagram PNGs)
        if write:
            synced = sync_unit_graphics(folios, unit_dir, invert_art_pngs=True, prune_superseded_pngs=True)
            synced_graphics = synced["copied"]
        else:
            synced_graphics = _check_unit_graphics(folios, unit_dir, repo_root=repo_root, diffs=diff_list)

    if write_notes:
        # 5. Unit notes + live GitHub provenance table (`notes.rst`)
        notes_src = edition_dir / "notes" / f"{slug}.rst"
        if not notes_src.is_file():
            raise FileNotFoundError(f"Missing clean notes source for {slug}: {notes_src}")
        notes_text = render_unit_notes(
            notes_src.read_text(encoding="utf-8"),
            folios,
            repo_root=repo_root,
            unit_rel_docsrc=f"{EDITION_SLUG}/{slug}",
        )
        _sync_text_target(
            unit_dir / "notes.rst",
            notes_text,
            repo_root=repo_root,
            write=write,
            diffs=diff_list,
            written=written_list,
        )

    return {
        "unit_id": f"{EDITION_SLUG}/{slug}",
        "section": slug,
        "folios": folio_ids,
        "labels": matched_labels,
        "footnotes": total_footnotes,
        "synced_graphics": synced_graphics,
    }


def _sync_book_editorial_sources(
    repo_root: Path,
    edition_dir: Path,
    book_dir: Path,
    unit_specs: list[dict[str, Any]],
    *,
    write: bool,
    diffs: list[str],
    written: list[str],
) -> None:
    """Sync book-root summary and all ``frontmatter/`` sources into ``docsrc/de_noetica_geometriae/``."""
    # Book-root summary.rst
    root_sum = edition_dir / "summaries" / "index.rst"
    if not root_sum.is_file():
        raise FileNotFoundError(f"Missing book-root summary source: {root_sum}")
    _sync_text_target(
        book_dir / "summary.rst",
        root_sum.read_text(encoding="utf-8"),
        repo_root=repo_root,
        write=write,
        diffs=diffs,
        written=written,
    )

    # Frontmatter & embedded apparatus (excluding curated unit la.rst handled per unit)
    curated_unit_la = {
        f"{u['slug']}/la.rst" for u in unit_specs if not bool(u.get("assemble_la", True))
    }
    fm_dir = edition_dir / "frontmatter"
    if fm_dir.is_dir():
        for src in sorted(fm_dir.rglob("*")):
            if not src.is_file():
                continue
            rel = src.relative_to(fm_dir).as_posix()
            if rel in curated_unit_la:
                continue
            _sync_text_target(
                book_dir / rel,
                src.read_text(encoding="utf-8"),
                repo_root=repo_root,
                write=write,
                diffs=diffs,
                written=written,
            )


def assemble_edition(
    repo_root: Path | None = None,
    *,
    write: bool = True,
    write_la: bool = True,
    write_notes: bool = True,
    refresh_structure_map: bool = False,
) -> dict[str, Any]:
    """Audit and compile 100% of *De Noetica Geometriae* (1954) from ``resources/de_noetica_geometriae/``."""
    root = (repo_root or default_repo_root()).resolve()
    edition_dir = root / "resources" / EDITION_SLUG
    book_dir = root / "docsrc" / EDITION_SLUG

    if refresh_structure_map:
        build_structure_map(root, write=write)

    smap = load_structure_map(edition_dir)
    audit = audit_edition_structure(edition_dir)
    unit_specs: list[dict[str, Any]] = list(smap.get("units") or [])
    if not unit_specs:
        unit_specs = [{"slug": c.unit_slug, "assemble_la": c.assemble_la} for c in CHAPTERS]

    diffs: list[str] = []
    written: list[str] = []

    collections_res: list[dict[str, Any]] = []
    if write_la:
        collections_res = assemble_collection_containers(edition_dir, book_dir, write=write)
        if not write:
            for item in collections_res:
                if item.get("changed"):
                    diffs.append(Path(item["target"]).relative_to(root).as_posix())
        else:
            for item in collections_res:
                if item.get("written"):
                    written.append(Path(item["target"]).relative_to(root).as_posix())

        _sync_book_editorial_sources(
            root,
            edition_dir,
            book_dir,
            unit_specs,
            write=write,
            diffs=diffs,
            written=written,
        )

    units = [
        assemble_chapter(
            root,
            u_spec,
            structure_map=smap,
            write=write,
            write_la=write_la,
            write_notes=write_notes,
            diffs=diffs,
            written=written,
        )
        for u_spec in unit_specs
    ]

    ok = bool(audit.get("ok")) and (not diffs)
    return {
        "edition": EDITION_SLUG,
        "ok": ok,
        "audit": audit,
        "diffs": diffs,
        "written": written,
        "collections": collections_res,
        "collections_count": len(collections_res),
        "units": units,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="GEOMETOR Hoenen source-first folio-to-codex assembler")
    parser.add_argument("--repo", type=Path, default=default_repo_root(), help="Path to hoenen repository root")
    parser.add_argument("--check", action="store_true", help="Dry-run audit and assembly without writing files")
    parser.add_argument("--notes-only", action="store_true", help="Refresh provenance tables only without rewriting tracks")
    parser.add_argument("--write-structure-map", action="store_true", help="Regenerate structure_map.json from folio RSTs")
    args = parser.parse_args(argv)

    report = assemble_edition(
        args.repo,
        write=not args.check,
        write_la=not args.notes_only,
        write_notes=True,
        refresh_structure_map=args.write_structure_map,
    )
    audit = report["audit"]
    mode = "DRY-RUN" if args.check else "ASSEMBLED"
    print(
        f"[{mode}] {report['edition']}: {audit['content_folios']}/{audit['total_scans']} content folios, "
        f"graphics={audit['total_graphics']}, audit_ok={audit['ok']}, diffs={len(report['diffs'])}"
    )
    for unit in report["units"]:
        print(
            f"  - {unit['unit_id']} ({len(unit['folios'])} folios, "
            f"labels={unit['labels']}, footnotes={unit['footnotes']})"
        )
    if report["diffs"]:
        print("Diffs detected:")
        for d in report["diffs"]:
            print(f"  ! {d}")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
