"""Phones only, a fresh output on each run, and ``--limit``.

The offline tests use a synthetic dictionary. The ``live`` test downloads the
real one and checks every entry.
"""
from __future__ import annotations

import json
import re

import pytest
import requests
from harvestkit.engine import run_cli

from pycmudict.harvest import cmu_pronunciations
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


def _run(folder, *args):
    run_cli(CmuPronunciationsSource,
            ["--output", str(folder), "--dict", str(folder / "cmudict.dict"), *args])


def _rows(folder):
    path = folder / "cmu_pronunciations.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines()]


def test_a_comment_is_not_part_of_the_pronunciation(folder):
    assert _load_cmu(folder, folder / "cmudict.dict") == {
        "aalborg": ["AO1 L B AO0 R G"],
        "aspirin": ["AE1 S P ER0 IH0 N", "AE1 S P R IH0 N"],
        "zinc": ["Z IH1 NG K"],
    }


def test_each_run_reads_the_datasets_again_and_writes_each_row_once(folder):
    _run(folder)
    assert _rows(folder) == []

    _write(folder, "a.jsonl", {"generic_name": "aspirin"})
    _run(folder)
    _run(folder)
    assert [(r["term"], r["variant_num"]) for r in _rows(folder)] == [
        ("aspirin", 1), ("aspirin", 2)]

    _write(folder, "b.jsonl", {"generic_name": "zinc"})
    source = CmuPronunciationsSource()
    source.dict_file = folder / "cmudict.dict"
    assert source.run(folder) == 3


def test_limit(folder):
    _write(folder, "a.jsonl", {"generic_name": "aspirin"}, {"generic_name": "zinc"})

    _run(folder, "--limit", "2")

    assert len(_rows(folder)) == 2


def _download(monkeypatch, body):
    """Serve *body* for the dictionary download; a low size bar stands for 100,000."""
    def get(self, url, **kwargs):
        response = requests.Response()
        response.status_code, response._content = 200, body
        return response

    monkeypatch.setattr(requests.Session, "get", get)
    monkeypatch.setattr(cmu_pronunciations, "_MIN_WORDS", 2, raising=False)


FULL = b"aspirin AE1 S\nzinc Z IH1 NG K\nwater W AO1 T ER0\n"


@pytest.mark.parametrize("body", [b"", b"<html>blocked</html>", b"aspirin AE1 S\n"],
                         ids=["empty", "page", "cut"])
def test_a_download_that_is_not_the_dictionary_raises_and_keeps_all(tmp_path, monkeypatch, body):
    _write(tmp_path, "a.jsonl", {"generic_name": "zinc"})
    (tmp_path / "cmu_pronunciations.jsonl").write_text("old\n")
    _download(monkeypatch, body)

    with pytest.raises(ValueError, match="not the CMU dictionary"):
        CmuPronunciationsSource().run(tmp_path)

    assert (tmp_path / "cmu_pronunciations.jsonl").read_text() == "old\n"
    assert not (tmp_path / "cmudict.dict").exists()


def test_a_cut_cache_is_downloaded_again(tmp_path, monkeypatch):
    (tmp_path / "cmudict.dict").write_bytes(FULL[:20])
    _write(tmp_path, "a.jsonl", {"generic_name": "zinc"})
    _download(monkeypatch, FULL)

    assert CmuPronunciationsSource().run(tmp_path) == 1
    assert (tmp_path / "cmudict.dict").read_bytes() == FULL


@pytest.mark.parametrize("content", [b"\xff\xfe\n", b'{"generic_name": "asp', b"[1]\n"],
                         ids=["not-utf-8", "cut-line", "not-an-object"])
def test_an_unreadable_dataset_raises_and_keeps_the_output(folder, content):
    _write(folder, "a.jsonl", {"generic_name": "aspirin"})
    _run(folder)
    before = (folder / "cmu_pronunciations.jsonl").read_bytes()
    (folder / "b.jsonl").write_bytes(content)

    with pytest.raises(ValueError, match="b.jsonl"):
        _run(folder)

    assert (folder / "cmu_pronunciations.jsonl").read_bytes() == before


def test_a_limited_run_does_not_replace_a_larger_output(folder):
    _write(folder, "a.jsonl", {"generic_name": "aspirin"}, {"generic_name": "zinc"})
    _run(folder)

    with pytest.raises(ValueError, match="--limit"):
        _run(folder, "--limit", "2")

    assert len(_rows(folder)) == 3


@pytest.mark.live
def test_every_entry_of_the_dictionary_has_documented_phones_only(tmp_path):
    cmu = _load_cmu(tmp_path)

    assert len(cmu) > 100_000
    assert [(word, arpabet) for word, variants in cmu.items() for arpabet in variants
            if not all(PHONE.fullmatch(p) for p in arpabet.split())] == []


def _kept(folder, number):
    path = folder / f"cmu_pronunciations.jsonl.kept-{number}"
    return [json.loads(line)["term"] for line in path.read_text().splitlines()]


def test_a_run_that_lacks_old_rows_keeps_the_old_file(folder, caplog):
    _write(folder, "a.jsonl", {"generic_name": "aspirin"}, {"generic_name": "zinc"})
    _run(folder)
    (folder / "cmudict.dict").write_text("zinc Z IH1 NG K\n", encoding="utf-8")

    _run(folder)

    assert [r["term"] for r in _rows(folder)] == ["zinc"]
    assert _kept(folder, 1) == ["aspirin", "aspirin", "zinc"]
    assert "cmu_pronunciations.jsonl.kept-1" in caplog.text

    (folder / "cmudict.dict").write_text("zinc Z IH1 NG\n", encoding="utf-8")
    _run(folder)

    assert _kept(folder, 1) == ["aspirin", "aspirin", "zinc"]
    assert _kept(folder, 2) == ["zinc"]


def test_a_run_with_every_old_row_keeps_no_file(folder):
    _write(folder, "a.jsonl", {"generic_name": "aspirin"})
    _run(folder)
    _write(folder, "b.jsonl", {"generic_name": "zinc"})

    _run(folder)

    assert len(_rows(folder)) == 3
    assert not list(folder.glob("*.kept-*"))


def test_refresh(folder):
    _write(folder, "a.jsonl", {"generic_name": "aspirin"}, {"generic_name": "zinc"})
    _run(folder)
    (folder / "a.jsonl").write_text('{"generic_name": "zinc"}\n')

    _run(folder, "--refresh")

    assert [r["term"] for r in _rows(folder)] == ["zinc"]
    assert _kept(folder, 1) == ["aspirin", "aspirin", "zinc"]
