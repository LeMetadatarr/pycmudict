"""CMU Pronouncing Dictionary drug-name extractor.

One-shot download of the CMU Pronouncing Dictionary (125k+ English words with
ARPAbet phonemes), cross-referenced against all drug names collected by the
*other* scrapers' JSONL datasets in the same output directory. This is a
single bulk download + cross-reference pass, not paginated, so it is modelled
as one page: :meth:`fetch` returns ``(all_rows, None)``.

The datasets can change between runs, so :meth:`run` uses no checkpoint: each
run reads them all and replaces the output file. When the new output lacks a row
of the old file, the old file stays beside it.

Schema per row:
  term, arpabet, variant_num, source_file

Run it::

    pycmudict-harvest cmu_pronunciations [--output DIR] [--limit N] [--dict FILE]
"""
from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Dict, List, Optional

from harvestkit.checkpoint import default_output_dir, set_aside
from harvestkit.engine import Source, register, run_cli

CMU_URL = "https://raw.githubusercontent.com/cmusphinx/cmudict/master/cmudict.dict"

LOG = logging.getLogger(__name__)

#: The CMU dictionary has more words than this.
_MIN_WORDS = 100_000

_NAME_FIELDS = [
    "generic_name", "brand_name", "nome_produto", "pref_name",
    "ingredient", "trade_name", "inn", "drug_name", "term",
    "medicine_name", "inn_common_name", "active_substance",
]


def _parse(text: str) -> Dict[str, List[str]]:
    """Return {word_lower: [arpabet_string, ...]} of a dictionary's text."""
    cmu: Dict[str, List[str]] = {}
    for line in text.splitlines():
        if line.startswith(";;;"):
            continue
        # Some entries end in a comment: "aalborg AO1 L B AO0 R G # place, danish"
        parts = line.split(" #")[0].split()
        if len(parts) < 2:
            continue
        # Handle variant entries: ASPIRIN(1), ASPIRIN(2)
        raw_word = parts[0]
        m = re.match(r"^([A-Za-z0-9'-]+?)(?:\((\d+)\))?$", raw_word)
        if not m:
            continue
        word = m.group(1).lower()
        arpabet = " ".join(parts[1:])
        cmu.setdefault(word, []).append(arpabet)
    return cmu


def _load_cmu(output_dir: Path, dict_file: Optional[Path] = None) -> Dict[str, List[str]]:
    """The dictionary of *dict_file*, else the CMU one, cached in *output_dir*.

    A file that the user names may be of any size. The cached and the
    downloaded dictionary must have the size of the CMU one, so that a cut
    file or an error page is never taken for it.
    """
    if dict_file is not None:
        cmu = _parse(Path(dict_file).read_text("utf-8"))
        if not cmu:
            raise ValueError(f"no dictionary entry in {dict_file}")
        return cmu

    cache = output_dir / "cmudict.dict"
    if cache.exists():
        cmu = _parse(cache.read_text("utf-8", errors="replace"))
        if len(cmu) > _MIN_WORDS:
            return cmu

    import requests
    s = requests.Session()
    s.headers["User-Agent"] = "Mozilla/5.0"
    r = s.get(CMU_URL, timeout=60)
    r.raise_for_status()
    cmu = _parse(r.content.decode("utf-8", errors="replace"))
    if len(cmu) <= _MIN_WORDS:
        raise ValueError(f"{CMU_URL} gave {len(cmu)} words, not the CMU dictionary")
    part = cache.with_suffix(".dict.part")
    part.write_bytes(r.content)
    part.replace(cache)
    return cmu


def _collect_drug_names(output_dir: Path, this_name: str) -> set:
    """Collect all known drug names from other scrapers' JSONL output."""
    names: set = set()
    for jsonl_file in output_dir.glob("*.jsonl"):
        if jsonl_file.stem == this_name:
            continue
        number = 0
        try:
            with open(jsonl_file, encoding="utf-8") as f:
                for number, line in enumerate(f, 1):
                    if not line.strip():
                        continue
                    row = json.loads(line)
                    if not isinstance(row, dict):
                        raise ValueError("a row is not a JSON object")
                    for field in _NAME_FIELDS:
                        val = row.get(field)
                        if isinstance(val, str) and val.strip():
                            names.add(val.strip().lower())
                    # Handle synonym lists
                    for syn in row.get("synonyms") or []:
                        if isinstance(syn, dict):
                            v = syn.get("name") or ""
                        else:
                            v = str(syn)
                        if v.strip():
                            names.add(v.strip().lower())
                    for ai in row.get("active_ingredients") or []:
                        if isinstance(ai, dict):
                            v = ai.get("name") or ai.get("ingredient_name") or ""
                            if v.strip():
                                names.add(v.strip().lower())
        except (OSError, ValueError, TypeError, AttributeError) as exc:
            where = f"{jsonl_file}, line {number}" if number else f"{jsonl_file}"
            raise ValueError(f"unreadable dataset {where}: {exc}") from exc
    return names


@register
class CmuPronunciationsSource(Source):
    name = "cmu_pronunciations"
    id_field = ""
    default_delay = 0.0
    #: A dictionary file to use in place of the download.
    dict_file: Optional[Path] = None

    @classmethod
    def add_cli_arguments(cls, parser) -> None:
        parser.add_argument("--dict", type=Path, help="dictionary file in the "
                            "cmudict.dict format (default: download the CMU one)")

    def configure(self, args) -> None:
        self.dict_file = args.dict

    def initial_cursor(self) -> int:
        return 0

    def run(self, output_dir: Optional[Path] = None, *, limit: int = 0,
            refresh: bool = False) -> int:
        """Write the pronunciations of the names that the datasets hold now,
        at most ``limit`` rows. Returns the number of rows.

        A limited run does not replace an output with more rows. A dataset or a
        dictionary that cannot be read raises and leaves the output. An output
        that lacks a row of the old file keeps that file as ``.kept-N``.
        Each run is a refresh, so ``refresh`` changes nothing.
        """
        output_dir = output_dir or default_output_dir()
        output_dir.mkdir(parents=True, exist_ok=True)
        self._output_dir = output_dir
        rows, _ = self.fetch(self.initial_cursor())
        if limit:
            rows = rows[:limit]
        path = output_dir / f"{self.name}.jsonl"
        if limit and path.exists():
            held = sum(1 for line in path.read_bytes().splitlines() if line.strip())
            if held > len(rows):
                raise ValueError(
                    f"{path} holds {held} rows, and a run with --limit {limit} would "
                    f"leave {len(rows)}. Run without --limit, or give another --output.")
        part = path.with_suffix(".jsonl.part")
        part.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                        encoding="utf-8")
        if path.exists():
            old = {line for line in path.read_bytes().splitlines() if line.strip()}
            if old - set(part.read_bytes().splitlines()):
                kept = set_aside(path, "kept")
                LOG.warning("the new output lacks rows of the old file, which is now %s",
                            kept.resolve())
        part.replace(path)
        return len(rows)

    def map_row(self, name: str, arpabet: str, variant_num: int, source_file: str) -> dict:
        return {
            "term": name,
            "arpabet": arpabet,
            "variant_num": variant_num,
            "source_file": source_file,
        }

    def fetch(self, cursor: int):
        if cursor is None:
            return [], None

        output_dir = getattr(self, "_output_dir", None) or default_output_dir()
        output_dir.mkdir(parents=True, exist_ok=True)

        cmu = _load_cmu(output_dir, self.dict_file)
        drug_names = _collect_drug_names(output_dir, self.name)

        rows = []
        for name in sorted(drug_names):
            if name in cmu:
                for i, arpabet in enumerate(cmu[name]):
                    rows.append(self.map_row(name, arpabet, i + 1, "cmudict.dict"))
            else:
                # Try space-separated multi-word (e.g. "amoxicillin and clavulanate")
                parts = name.split()
                if len(parts) > 1:
                    part_arps = [cmu.get(p) for p in parts]
                    if all(part_arps):
                        combined = " ".join(a[0] for a in part_arps)
                        rows.append(self.map_row(name, combined, 1, "cmudict.dict+compound"))

        return rows, None


if __name__ == "__main__":
    raise SystemExit(run_cli(CmuPronunciationsSource))
