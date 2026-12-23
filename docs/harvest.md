# Run a harvest
<!-- agent-hint
covers: the cmu_pronunciations harvester, matching rules, options, reruns, errors, publication
source: pycmudict/harvest/__init__.py:main, pycmudict/harvest/cmu_pronunciations.py
generated: no
verify: python ../.github/scripts/check_examples.py
see: dataset.md
-->

`cmu_pronunciations` runs on [harvestkit](https://github.com/LeMetadatarr/harvestkit).

## Example

This example gives its own dictionary of two lines, so it needs no network. Without a dictionary file, the harvester downloads the CMU one.

```python
import tempfile
from pathlib import Path

from pycmudict.harvest.cmu_pronunciations import CmuPronunciationsSource

folder = Path(tempfile.mkdtemp())
(folder / "words.dict").write_text(
    "aspirin AE1 S P R IH0 N\ncaffeine K AE0 F IY1 N\n"
)
(folder / "drugs.jsonl").write_text('{"generic_name": "Aspirin caffeine"}\n{"drug_name": "Caffeine"}\n')

source = CmuPronunciationsSource()
source.dict_file = folder / "words.dict"
print(source.run(folder))
print((folder / "cmu_pronunciations.jsonl").read_text(), end="")
```

```text
2
{"term": "aspirin caffeine", "arpabet": "AE1 S P R IH0 N K AE0 F IY1 N", "variant_num": 1, "source_file": "cmudict.dict+compound"}
{"term": "caffeine", "arpabet": "K AE0 F IY1 N", "variant_num": 1, "source_file": "cmudict.dict"}
```

## Command

```bash
pycmudict-harvest --list
```

```bash
pycmudict-harvest cmu_pronunciations --output data
```

| Option | Default | Effect |
| :--- | :--- | :--- |
| `--output DIR` | `~/.cache/metadatarr/scrapers` | Folder of the datasets, the dictionary and the rows |
| `--dict FILE` | the CMU dictionary | Dictionary file in the `cmudict.dict` format |
| `--delay SECS` | `0` | No effect: the harvester makes one download at most |
| `--refresh` | off | No effect, see [Run again](#run-again) |
| `--limit N` | `0` (no limit) | Write at most `N` rows, see [Run again](#run-again) |
| `-v` | off | Debug messages |

`pycmudict-harvest cmu_pronunciations --help` lists the options.

## Which names it reads

The harvester reads each `*.jsonl` file of the folder, but not its own output. It skips empty lines. A line that is not a JSON object stops the run with a `ValueError` that names the file and the line.

- These fields, when the value is a string: `generic_name`, `brand_name`, `nome_produto`, `pref_name`, `ingredient`, `trade_name`, `inn`, `drug_name`, `term`, `medicine_name`, `inn_common_name`, `active_substance`.
- `synonyms`: a list of strings, or of objects with `name`.
- `active_ingredients`: a list of objects with `name` or `ingredient_name`.

It changes each name to lower case. A folder with no names gives no rows and no error.

## How it matches

1. A name that the dictionary holds gives one row for each pronunciation.
2. A name of more than one word gives one row when the dictionary holds each word. The row joins the first pronunciation of each word.
3. Other names give no row.

The harvester skips dictionary words that contain a full stop, such as `a.m.`.

## Run again

Each run reads the datasets again and replaces `cmu_pronunciations.jsonl` as a whole. There is no checkpoint. A run that fails or stops keeps the old file. `--refresh` does the same as a run without it.

When the new output does not hold each row of the old file, the old file stays as `cmu_pronunciations.jsonl.kept-1`, or the next free number, with a warning. This occurs when a dataset loses names, or when the dictionary changes.

A run with `--limit` does not replace a file that holds more rows than the run gives. It stops with a `ValueError`. Run without `--limit`, or give another `--output`.

## Dictionary, proxy and errors

The harvester keeps the download in the folder as `cmudict.dict`, and uses it again. It downloads again when that file holds 100,000 words or fewer. It does not look for a newer dictionary: delete the file to get one.

The download has a timeout of 60 seconds. It honours the `HTTP_PROXY` and `HTTPS_PROXY` variables. A network error or an HTTP error raises a `requests` exception. A download with 100,000 words or fewer raises a `ValueError`. A file that you name with `--dict` can have any size, but it must hold an entry.

The extra `stealth` has no effect on this harvester.

## Publish to Hugging Face

The `hf` extra installs the publisher of harvestkit. `--dry-run` builds the dataset and uploads nothing.

```bash
uv pip install --prerelease=allow ".[hf]"
python -m harvestkit.publish --name cmu_pronunciations --output data --dry-run
```

An upload needs `--license`. The dictionary licence is BSD-2-Clause:

```bash
python -m harvestkit.publish --name cmu_pronunciations --output data --license bsd-2-clause --source-name "CMU Pronouncing Dictionary" --source-url https://github.com/cmusphinx/cmudict --attribution "Copyright (C) 1993-2015 Carnegie Mellon University. BSD-2-Clause."
```

The command uploads a private dataset to `LeData/media-metadata-cmu-pronunciations`.

---
[← Prev](index.md) · [Home](index.md) · [Next →](dataset.md)
