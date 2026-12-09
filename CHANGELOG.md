# Changelog

## 1.1.7

The Codex skill now runs the x402 helper's own code, unchanged, at the helper's 1.1.7
(commit `7a8805746377`). Its version follows the helper's. (The previous release here
was 0.2.0; everything since is in this entry.)

- **Python 3.9 or later: the one your Mac has works.** The helper 1.1.7 runs on the
  `python3` macOS ships (3.9), prints one plain sentence instead of a traceback for a
  Python that is too old or lacks `requests`, and shows no library warning on the Mac's
  own Python.
- **This release pays once per request.** Before the wallet's `createAction` is called,
  the request's record is written to `~/.x402/pending/`; the wallet is asked to pay at
  most once per request. A lost or slow answer is looked up in the wallet and presented
  again with the same payment while the quote window is open.
- **`retry-payment <record>`** presents a recorded payment again; **`import-refund
  <record>`** imports a saved refund. `pay` lists the records `retry-payment` can still
  act on before it pays.
- **The doors' answers** are handled as the helper's table says: 408, 429, retryable
  503s (`ERR_PAYMENT_UNAVAILABLE`, `ERR_HEADER_SERVICE_UNAVAILABLE`) and
  `retryable: true` present the same payment after `Retry-After`; a 202 is polled while
  the window is open; other refusals stop with the record kept and the code named.
- **Refunds** are imported from any signed body, by `auth` as by `pay`, so a `/status`
  poll takes a deferred refund; an owed refund names its `/owed/<claim_id>` route.
- **Large payments** travel in a BRC-105 multipart body above 8,192 bytes, with the
  helper's signing switch (`X402_SIGN_MULTIPART_BOUNDARY`: `off`, `on`, `auto`).
- **`upload`** pays for and uploads a file to `bsv-storage` and returns its public URL.
- **Install and update:** two commands install (`git clone`, then `setup`, which makes a
  virtual environment inside the skill folder with `requests`, so no package goes into
  the system Python: PEP 668); one command updates any earlier clone:
  `git -C ~/.agents/skills/x402 pull --ff-only -q && ~/.agents/skills/x402/setup`.
- **`setup`** (POSIX sh) needs Python 3.9 or later. It uses `python3`; on an older
  machine whose `python3` is below 3.9 it tries `python3.14` down to `python3.9`, then the
  usual Homebrew folders, and names what it found when none is new enough, with how to
  get one. It creates or refreshes the environment, rebuilds one whose Python no longer runs,
  is too old or has lost pip, works through a symlink, keeps a working environment when it
  cannot reach the package index (pip prints retry warnings, then exit 0 and ready), is safe to run
  again, and says ready only after the helper imports with the environment's Python.
- **Long calls:** SKILL.md tells Codex to run `pay`, `retry-payment` and `upload` with a
  long timeout, and what to do after one was cut off: `retry-payment`, never `pay`.
- **Coming from 0.2.0:** 0.2.0 kept no record of its payments; there is nothing for
  `retry-payment` to resume from it.
- **In step with the helper:** `HELPER_SOURCE.json` names the helper commit and the
  SHA-256 of every carried file; `tools/sync_helper.py` verifies, checks and refreshes
  them; `tools/run_tests.py` runs the helper's own suite (405 tests) against the carried
  files; `tests/test_drift.py` fails when a carried byte changes. `tools/smoke.sh` runs
  the skill's commands against a stub wallet and the reference door.
- **No CI:** `python3 tools/release_check.py` is the one check a maintainer runs before
  a release (drift, the skill's tests, the helper's suite, the offline smoke).
- `references/protocol.md` is removed; the helper's notes are in `lib/CLAUDE.md`.
- `--version` is gone (the helper has none): the version is in `VERSION`.

## 0.2.0

Multipart transport gated on the server's advertised support.
