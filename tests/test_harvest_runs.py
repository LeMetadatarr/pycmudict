"""Phones only, a fresh output on each run, and ``--limit``.

The offline tests use a synthetic dictionary. The ``live`` test downloads the
real one and checks every entry.
"""
from __future__ import annotations

import json
import re

import pytest
from harvestkit.engine import run_cli

from pycmudict.harvest.cmu_pronunciations import CmuPronunciationsSource, _load_cmu

# The 39 phones of cmudict.phones, with an optional stress digit.
PHONE = re.compile(
    "(AA|AE|AH|AO|AW|AY|B|CH|D|DH|EH|ER|EY|F|G|HH|IH|IY|JH|K|L|M|N|NG|OW|OY|P|R|S|SH"
    "|T|TH|UH|UW|V|W|Y|Z|ZH)[012]?")


def _write(folder, name, *rows):
    (folder / name).write_text("".join(json.dumps(r) + "\n" for r in rows))


@pytest.fixture
def folder(tmp_path):
    (tmp_path / "cmudict.dict").write_text(
        "aalborg AO1 L B AO0 R G # place, danish\n"
        "aspirin AE1 S P ER0 IH0 N\n"
        "aspirin(2) AE1 S P R IH0 N # variant\n"
        "zinc Z IH1 NG K\n", encoding="utf-8")
    return tmp_path


def _rows(folder):
    path = folder / "cmu_pronunciations.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines()]


def test_a_comment_is_not_part_of_the_pronunciation(folder):
    assert _load_cmu(folder) == {
        "aalborg": ["AO1 L B AO0 R G"],
        "aspirin": ["AE1 S P ER0 IH0 N", "AE1 S P R IH0 N"],
        "zinc": ["Z IH1 NG K"],
    }


def test_each_run_reads_the_datasets_again_and_writes_each_row_once(folder):
    run_cli(CmuPronunciationsSource, ["--output", str(folder)])
    assert _rows(folder) == []

    _write(folder, "a.jsonl", {"generic_name": "aspirin"})
    run_cli(CmuPronunciationsSource, ["--output", str(folder)])
    run_cli(CmuPronunciationsSource, ["--output", str(folder)])
    assert [(r["term"], r["variant_num"]) for r in _rows(folder)] == [
        ("aspirin", 1), ("aspirin", 2)]

    _write(folder, "b.jsonl", {"generic_name": "zinc"})
    assert CmuPronunciationsSource().run(folder) == 3


def test_limit(folder):
    _write(folder, "a.jsonl", {"generic_name": "aspirin"}, {"generic_name": "zinc"})

    run_cli(CmuPronunciationsSource, ["--output", str(folder), "--limit", "2"])

    assert len(_rows(folder)) == 2


@pytest.mark.live
def test_every_entry_of_the_dictionary_has_documented_phones_only(tmp_path):
    cmu = _load_cmu(tmp_path)

    assert len(cmu) > 100_000
    assert [(word, arpabet) for word, variants in cmu.items() for arpabet in variants
            if not all(PHONE.fullmatch(p) for p in arpabet.split())] == []
