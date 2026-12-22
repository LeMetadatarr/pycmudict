# Dataset fields
<!-- agent-hint
covers: the fields of one cmu_pronunciations row
source: pycmudict/harvest/cmu_pronunciations.py (map_row, _load_cmu)
generated: no
verify: python ../.github/scripts/check_examples.py
see: harvest.md
-->

The harvester writes one JSON object for each pronunciation of a name to `cmu_pronunciations.jsonl`. The rows are in the order of `term`.

| Field | Type | Meaning |
| :--- | :--- | :--- |
| `term` | string | The name, in lower case |
| `arpabet` | string | ARPAbet phonemes with stress digits, separated by spaces. A few entries also hold a comment, see [issue 4](https://github.com/LeMetadatarr/pycmudict/issues/4). |
| `variant_num` | integer | Number of the pronunciation, from 1 |
| `source_file` | string | `cmudict.dict`, or `cmudict.dict+compound` for a joined name of more than one word |

---
[← Prev](harvest.md) · [Home](index.md)
