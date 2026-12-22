# pycmudict
<!-- agent-hint
covers: what pycmudict is, how to install it and one first run
source: pycmudict/harvest/cmu_pronunciations.py, pyproject.toml
generated: no
verify: python ../.github/scripts/check_examples.py
see: docs/index.md
-->

pycmudict gives ARPAbet pronunciations for names that are in your datasets. It reads the names from `*.jsonl` files in one folder, finds them in the [CMU Pronouncing Dictionary](https://github.com/cmusphinx/cmudict), and writes one row for each pronunciation.

It is not a lookup library and not a grapheme-to-phoneme model. It has no call to look up one word, and it gives no pronunciation for a word that the dictionary does not hold.

## Terms of the dictionary

The [licence of the dictionary](https://github.com/cmusphinx/cmudict/blob/master/LICENSE) says "Copyright (C) 1993-2015 Carnegie Mellon University. All rights reserved." and permits "Redistribution and use in source and binary forms, with or without modification", on these conditions:

- "Redistributions of source code must retain the above copyright notice, this list of conditions and the following disclaimer. The contents of this file are deemed to be source code."
- "Redistributions in binary form must reproduce the above copyright notice, this list of conditions and the following disclaimer in the documentation and/or other materials provided with the distribution."

The names come from your datasets, so their terms also apply to the rows.

## Install

You need Python 3.11 or later. pycmudict is not on PyPI. Install from a clone.

```bash
git clone https://github.com/LeMetadatarr/pycmudict
cd pycmudict
uv venv
source .venv/bin/activate
uv pip install --prerelease=allow .
```

## Quickstart

Put your datasets in one folder, then run the harvester on that folder. The first run downloads the dictionary into the folder.

```bash
pycmudict-harvest cmu_pronunciations --output data
```

## Documentation

| Page | What you get there |
| :--- | :--- |
| [Documentation index](docs/index.md) | The reading order |
| [Run a harvest](docs/harvest.md) | A full example, matching rules, options, errors and publication |
| [Dataset fields](docs/dataset.md) | The fields of each row |

## License

Apache-2.0. This licence does not cover the dictionary.
