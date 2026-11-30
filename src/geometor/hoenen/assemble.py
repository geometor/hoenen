"""Auditable folio-to-codex assembly pipeline for GEOMETOR Hoenen.

Compiles the 287 visually verified Latin folio transcriptions under
``resources/de_noetica_geometriae/{00_preface..09_index}/`` into the
Book Codex units under ``docsrc/de_noetica_geometriae/``, maintains
``resources/de_noetica_geometriae/structure_map.json``, synchronizes
archival graphics (e.g. ``0172.g1.{png,svg}``), and injects live GitHub
scholar-audit provenance tables into every chapter's ``notes.rst``.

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
        audit_edition_structure,
        is_blockquote,
        is_heading_block,
        join_across_folio_boundary,
        migrate_inline_folios_to_frontmatter,
        parse_folio_rst,
        render_provenance_table,
        strip_superseded_png_pictures,
        sync_unit_graphics,
    )
except ModuleNotFoundError:  # Fallback to sibling photon-platform/publish checkout in monorepo
    _publish_src = Path(__file__).resolve().parents[5] / "photon-platform" / "publish" / "src"
    if _publish_src.is_dir() and str(_publish_src) not in sys.path:
        sys.path.insert(0, str(_publish_src))
    from photon_platform.publish.folio_assemble import (
        FolioRecord,
        audit_edition_structure,
        is_blockquote,
        is_heading_block,
        join_across_folio_boundary,
        migrate_inline_folios_to_frontmatter,
        parse_folio_rst,
        render_provenance_table,
        strip_superseded_png_pictures,
        sync_unit_graphics,
    )


PROVENANCE_BEGIN = ".. BEGIN_FOLIO_PROVENANCE"
PROVENANCE_END = ".. END_FOLIO_PROVENANCE"
EDITION_SLUG = "de_noetica_geometriae"


@dataclass(frozen=True)
class ChapterSpec:
    """Mapping between a resource folio directory and a Book Codex unit directory."""

    section_dir: str
    unit_slug: str
    assemble_la: bool = True


CHAPTERS: tuple[ChapterSpec, ...] = (
    ChapterSpec("00_preface", "preface"),
    ChapterSpec("01_caput_1", "caput-1"),
    ChapterSpec("02_caput_2", "caput-2"),
    ChapterSpec("03_caput_3", "caput-3"),
    ChapterSpec("04_caput_4", "caput-4"),
    ChapterSpec("05_caput_5", "caput-5"),
    ChapterSpec("06_caput_6", "caput-6"),
    ChapterSpec("07_caput_7", "caput-7"),
    ChapterSpec("08_appendix", "appendix"),
    ChapterSpec("09_index", "end-index", assemble_la=False),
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


def load_chapter_folios(repo_root: Path, spec: ChapterSpec) -> list[FolioRecord]:
    """Load and parse all ordered ``<NNNN>.rst`` folio records for ``spec``."""
    sec_dir = repo_root / "resources" / EDITION_SLUG / spec.section_dir
    rst_files = sorted(
        p for p in sec_dir.glob("[0-9][0-9][0-9][0-9].rst") if not p.name.endswith(".notes.rst")
    )
    return [parse_folio_rst(p) for p in rst_files]


def build_structure_map(repo_root: Path | None = None, *, write: bool = True) -> dict[str, Any]:
    """Generate ``resources/de_noetica_geometriae/structure_map.json`` covering all 287 scans."""
    root = (repo_root or default_repo_root()).resolve()
    edition_dir = root / "resources" / EDITION_SLUG
    folios_map: dict[str, dict[str, Any]] = {}

    for spec in CHAPTERS:
        unit_id = f"{EDITION_SLUG}/{spec.unit_slug}"
        for rec in load_chapter_folios(root, spec):
            kind = "index" if spec.unit_slug == "end-index" else (
                "frontmatter" if spec.unit_slug == "preface" else "body"
            )
            folios_map[rec.folio_id] = {
                "kind": kind,
                "page": rec.page or str(int(rec.folio_id)),
                "section": spec.section_dir,
                "unit": unit_id,
                "title": rec.title,
            }

    payload: dict[str, Any] = {
        "edition": EDITION_SLUG,
        "title": "De Noetica Geometriae — Origine Theoriae Cognitionis (Rome, 1954)",
        "author": "Petrus Hubertus Jacobus Hoenen, S.J.",
        "year": 1954,
        "source": "Analecta Gregoriana, Vol. LXIII, Pontifical Gregorian University Press",
        "total_scans": len(folios_map),
        "folios": dict(sorted(folios_map.items())),
    }

    if write:
        out_path = edition_dir / "structure_map.json"
        out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    return payload


def extract_chapter_preamble_and_labels(
    chap_txt: str,
) -> tuple[str, list[tuple[str, str, str, str]], list[str]]:
    """Extract ``(preamble, section_labels, normalized_paragraphs)`` from existing chapter ``la.rst``."""
    cleaned = re.sub(
        r"\n*\.\.\s+container::\s+track-nav\n+(?:[ \t]+[^\n]+\n?)+",
        "\n",
        chap_txt,
    )
    cleaned = re.sub(
        r"\n*\.\.\s+contents::[^\n]*\n+(?:[ \t]+:[^\n]+\n?)+",
        "\n",
        cleaned,
    )
    m_head = re.search(
        r"(?m)^([^\n]+\n={3,}(?:\n+\.\.\s+rubric::\s+[^\n]+)*)",
        cleaned,
    )
    if m_head is None:
        raise ValueError("Chapter level-1 heading not found in chapter RST")

    preamble = cleaned[: m_head.end()].strip()
    if "_preface-" not in preamble:
        preamble += (
            "\n\n.. contents:: Conspectus Capitis\n"
            "   :local:\n"
            "   :depth: 3\n"
            "   :backlinks: none"
        )

    rest = cleaned[m_head.end() :]
    labels: list[tuple[str, str, str, str]] = []
    for match in re.finditer(r"(?m)^\.\.\s+_([^:]+):\n\n([^\n]+)\n([=\-~^\"+]+)$", rest):
        lbl = match.group(1).strip()
        title = match.group(2).strip()
        uline_char = match.group(3).strip()[0]
        labels.append((lbl, title, norm_alnum(title), uline_char))

    chap_paras = [norm_alnum(p) for p in rest.split("\n\n") if norm_alnum(p)]
    return preamble, labels, chap_paras


def should_merge_hoenen_boundary(
    prev_block: str,
    next_block: str,
    chap_paras: list[str],
    label_norms: set[str],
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

    n1 = norm_alnum(prev_block)
    n2 = norm_alnum(next_block)
    if len(n1) >= 15 and len(n2) >= 15:
        tail = n1[-25:]
        head = n2[:25]
        for cp in chap_paras:
            pos1 = cp.find(tail)
            if pos1 != -1:
                pos2 = cp.find(head, pos1)
                if pos2 != -1 and (pos2 - (pos1 + len(tail))) <= 5:
                    return True

    return False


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


def inject_provenance_into_notes(
    notes_path: Path,
    folios: list[FolioRecord],
    *,
    repo_root: Path,
    unit_rel_docsrc: str,
    write: bool = True,
) -> str:
    """Insert or refresh the GitHub scholar-audit provenance block in ``notes_path``."""
    table_rst = render_provenance_table(
        folios,
        repo_root=repo_root,
        gh_org="geometor",
        gh_repo="hoenen",
        gh_branch="main",
        unit_rel_docsrc=unit_rel_docsrc,
    ).strip()
    block = f"{PROVENANCE_BEGIN}\n\n{table_rst}\n\n{PROVENANCE_END}\n"

    existing = notes_path.read_text(encoding="utf-8") if notes_path.is_file() else ""
    if PROVENANCE_BEGIN in existing and PROVENANCE_END in existing:
        pattern = re.compile(
            re.escape(PROVENANCE_BEGIN) + r".*?" + re.escape(PROVENANCE_END) + r"\n?",
            re.DOTALL,
        )
        updated = pattern.sub(block, existing, count=1)
    else:
        sep = "\n\n----\n\n" if existing.strip() else ""
        updated = existing.rstrip() + sep + block

    if write:
        notes_path.write_text(updated, encoding="utf-8")
    return updated


def assemble_chapter(
    repo_root: Path,
    spec: ChapterSpec,
    *,
    write_la: bool = True,
    write_notes: bool = True,
) -> dict[str, Any]:
    """Assemble a single chapter from its folios and update its provenance table."""
    unit_dir = repo_root / "docsrc" / EDITION_SLUG / spec.unit_slug
    la_path = unit_dir / "la.rst"
    notes_path = unit_dir / "notes.rst"
    folios = load_chapter_folios(repo_root, spec)

    matched_labels = 0
    total_footnotes = 0

    if spec.assemble_la and la_path.is_file():
        chap_txt = la_path.read_text(encoding="utf-8")
        preamble, labels, chap_paras = extract_chapter_preamble_and_labels(chap_txt)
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

            if accumulated and should_merge_hoenen_boundary(
                accumulated[-1], f_blocks[0], chap_paras, label_norms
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
                f"Chapter {spec.section_dir}: matched {label_idx}/{len(labels)} labels! "
                f"Next unmatched: {labels[label_idx]}"
            )

        matched_labels = len(labels)
        total_footnotes = len(all_footnotes)

        if all_footnotes:
            final_blocks.append("----")
            final_blocks.extend(all_footnotes)

        folio_ids = [r.folio_id for r in folios]
        out_text = strip_superseded_png_pictures("\n\n".join(final_blocks) + "\n", folios)
        out_text = migrate_inline_folios_to_frontmatter(out_text, explicit_folios=folio_ids)
        if write_la:
            la_path.write_text(out_text, encoding="utf-8")
    elif write_la and la_path.is_file():
        folio_ids = [r.folio_id for r in folios]
        la_orig = la_path.read_text(encoding="utf-8")
        la_clean = migrate_inline_folios_to_frontmatter(
            strip_superseded_png_pictures(la_orig, folios),
            explicit_folios=folio_ids,
        )
        if la_clean != la_orig:
            la_path.write_text(la_clean, encoding="utf-8")

    if write_la:
        folio_ids = [r.folio_id for r in folios]
        en_path = unit_dir / "index.rst"
        if en_path.is_file():
            en_orig = en_path.read_text(encoding="utf-8")
            en_clean = migrate_inline_folios_to_frontmatter(
                strip_superseded_png_pictures(en_orig, folios),
                explicit_folios=folio_ids,
            )
            if en_clean != en_orig:
                en_path.write_text(en_clean, encoding="utf-8")

    synced = (
        sync_unit_graphics(folios, unit_dir, invert_art_pngs=True, prune_superseded_pngs=True)
        if write_la
        else {"copied": [], "inverted_png": [], "pruned_png": [], "missing_png": [], "missing_svg": []}
    )

    inject_provenance_into_notes(
        notes_path,
        folios,
        repo_root=repo_root,
        unit_rel_docsrc=f"{EDITION_SLUG}/{spec.unit_slug}",
        write=write_notes,
    )

    return {
        "unit_id": f"{EDITION_SLUG}/{spec.unit_slug}",
        "section_dir": spec.section_dir,
        "folios": [r.folio_id for r in folios],
        "labels": matched_labels,
        "footnotes": total_footnotes,
        "synced_graphics": synced["copied"],
    }


def assemble_edition(
    repo_root: Path | None = None,
    *,
    write: bool = True,
    write_la: bool = True,
    write_notes: bool = True,
    refresh_structure_map: bool = False,
) -> dict[str, Any]:
    """Audit and compile all 10 chapters of *De Noetica Geometriae* (1954)."""
    root = (repo_root or default_repo_root()).resolve()
    edition_dir = root / "resources" / EDITION_SLUG

    if refresh_structure_map:
        build_structure_map(root, write=write)

    audit = audit_edition_structure(edition_dir)
    units = [
        assemble_chapter(root, spec, write_la=(write and write_la), write_notes=(write and write_notes))
        for spec in CHAPTERS
    ]
    return {"edition": EDITION_SLUG, "audit": audit, "units": units}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="GEOMETOR Hoenen auditable folio-to-codex assembler")
    parser.add_argument("--repo", type=Path, default=default_repo_root(), help="Path to hoenen repository root")
    parser.add_argument("--check", action="store_true", help="Dry-run audit and assembly without writing files")
    parser.add_argument("--notes-only", action="store_true", help="Refresh provenance tables only without rewriting la.rst")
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
        f"graphics={audit['total_graphics']}, audit_ok={audit['ok']}"
    )
    for unit in report["units"]:
        print(
            f"  - {unit['unit_id']} ({len(unit['folios'])} folios, "
            f"labels={unit['labels']}, footnotes={unit['footnotes']})"
        )
    return 0 if audit["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
