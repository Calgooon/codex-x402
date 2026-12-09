# Changelog

## 1.1.6

The Codex skill now runs the x402 helper's own code, unchanged, at the helper's 1.1.6
(commit `134e1f72ba40`). Its version follows the helper's.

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
  `git -C ~/.agents/skills/x402 pull --ff-only && ~/.agents/skills/x402/setup`.
- **`setup`** (POSIX sh) finds Python 3.8 or later and says what to install if it is
  missing or too old, creates or refreshes the environment, rebuilds it if Python was
  upgraded under it, is safe to run again, and ends with the version it set up.
- **Coming from 0.2.0:** 0.2.0 kept no record of its payments; there is nothing for
  `retry-payment` to resume from it.
- **In step with the helper:** `HELPER_SOURCE.json` names the helper commit and the
  SHA-256 of every carried file; `tools/sync_helper.py` verifies, checks and refreshes
  them; `tools/run_tests.py` runs the helper's own suite (391 tests) against the carried
  files; `tests/test_drift.py` fails when a carried byte changes. `tools/smoke.sh` runs
  the skill's commands against a stub wallet and the reference door.
- `references/protocol.md` is removed; the helper's notes are in `lib/CLAUDE.md`.
- `--version` is gone (the helper has none): the version is in `VERSION`.

## 0.2.0

Multipart transport gated on the server's advertised support.
