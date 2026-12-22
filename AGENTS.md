# AGENTS.md

pycmudict is a harvestkit source that gives CMUdict pronunciations for the names in sibling datasets.

| Path | Content |
| :--- | :--- |
| `pycmudict/harvest/cmu_pronunciations.py` | download, name collection and matching |
| `pycmudict/harvest/__init__.py` | the `pycmudict-harvest` command |
| `docs/` | user documentation |

## Commands

```bash
uv venv
source .venv/bin/activate
uv pip install --prerelease=allow -e ".[test]"
pytest tests/ -q
git clone https://github.com/LeMetadatarr/.github ../.github  # once
python ../.github/scripts/check_examples.py
```

The checker runs the Python examples of the README and the docs without network.

## Rules

- Do not edit `version.py`.
- Tests and examples write their own `cmudict.dict` file and make no download.
- When you change the name fields or the matching, change `docs/harvest.md`. When you change `map_row`, change `docs/dataset.md`.
