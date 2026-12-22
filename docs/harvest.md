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

The harvester downloads `cmudict.dict` only when the folder does not hold that file. This example writes two dictionary lines and one dataset, so it needs no network.

```python
import tempfile
from pathlib import Path

from pycmudict.harvest.cmu_pronunciations import CmuPronunciationsSource

folder = Path(tempfile.mkdtemp())
(folder / "cmudict.dict").write_text(
    "aspirin AE1 S P R IH0 N\ncaffeine K AE0 F IY1 N\n"
)
(folder / "drugs.jsonl").write_text('{"generic_name": "Aspirin caffeine"}\n{"drug_name": "Caffeine"}\n')

print(CmuPronunciationsSource().run(folder))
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
| `--delay SECS` | `0` | No effect: the harvester makes one download |
| `--limit N` | `0` | No effect, see [issue 6](https://github.com/LeMetadatarr/pycmudict/issues/6) |
| `-v` | off | Debug messages |

`pycmudict-harvest cmu_pronunciations --help` lists the options.

## Which names it reads

The harvester reads each `*.jsonl` file of the folder, but not its own output. It skips a line that is not JSON, without a message.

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

A completed run saves `cmu_pronunciations_checkpoint.json`, and a later run on the same folder writes no rows, also after you add datasets ([issue 5](https://github.com/LeMetadatarr/pycmudict/issues/5)). To read the datasets again, delete the checkpoint and `cmu_pronunciations.jsonl`, then run again. The downloaded dictionary stays, and the harvester does not update it.

## Download, proxy and errors

The download has a timeout of 60 seconds. It honours the `HTTP_PROXY` and `HTTPS_PROXY` variables. A network error or an HTTP error raises a `requests` exception, and the harvester saves no checkpoint.

The extra `stealth` has no effect on this harvester.

## Publish to Hugging Face

The `hf` extra installs the publisher of harvestkit. `--dry-run` builds the dataset and uploads nothing.

```bash
uv pip install --prerelease=allow ".[hf]"
python -m harvestkit.publish --name cmu_pronunciations --output data --dry-run
```

An upload needs `--license`. Before you upload, make sure that the terms of each input dataset permit it. The dictionary licence is BSD-2-Clause, and its notice goes with the data:

```bash
python -m harvestkit.publish --name cmu_pronunciations --output data --license bsd-2-clause --source-name "CMU Pronouncing Dictionary" --source-url https://github.com/cmusphinx/cmudict --attribution "Copyright (C) 1993-2015 Carnegie Mellon University. BSD-2-Clause."
```

The command uploads a private dataset to `LeData/media-metadata-cmu-pronunciations`. Add the full licence text of the dictionary to that repository.

---
[← Prev](index.md) · [Home](index.md) · [Next →](dataset.md)
