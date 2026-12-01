# Deployment

Needs Python 3.9 or later and git. There are no packages, keys or servers.

1. `git clone https://github.com/agravaaniresearch/indiadefence && cd indiadefence`
2. `python3 -m unittest discover -s tests`
3. Paste `brief/grok_brief.md`, `schema/run.schema.json` and `examples/synthetic_run.json` into Grok, and name the window.
4. Save the JSON as `runs/YYYY-MM-DD.json` or `backfill/START_END.json`.
5. `python3 tools/check_run.py <file>`
6. Commit the file if it prints `OK`. Otherwise move it to `rejects/` and send Grok the `FAIL` lines.

To batch several days, save all the files first and pass them to the checker in one command.

Rollback: `git revert <commit>`.

Public repository: collected post text will be publicly visible here. Make the repository private if that is not intended.
