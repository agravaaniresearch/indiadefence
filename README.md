# indiadefence

Collector contract for the Purva Sagar eastern maritime tracker (doctrine L0 v1.0). Grok collects JSON from X posts into this repository. Essays are written in Claude.

> The example data and example run are synthetic and for illustrative purposes only. The code is a pilot tool and has not been run on real collections.

## What is here
| Path | Purpose |
|---|---|
| `brief/grok_brief.md` | Paste this into Grok |
| `schema/run.schema.json` | The record format |
| `tools/check_run.py` | Rejects runs that break the schema or collection rules |
| `examples/synthetic_run.json` | Invented example |
| `tests/` | Checker tests |
| `runs/`, `backfill/`, `rejects/` | Accepted daily runs, accepted back-fill, failed files |
| `pilot/REVIEW.md` | Failure rates and policy review |
| `DEPLOY.md` | Setup and daily routine |

## Example run (synthetic)
```
$ python3 tools/check_run.py examples/synthetic_run.json
OK    examples/synthetic_run.json: 2 items, 1 western control
```
The checker confirms the fields, the post URL, the IST date window, duplicates and the collection rules. The example holds one invented eastern delivery and one invented western delivery, because the east-west ratio needs both.

## Limits
The checker cannot tell whether a post is real, whether its text is complete or whether a tag is right. The manual audit in `pilot/REVIEW.md` covers those.
