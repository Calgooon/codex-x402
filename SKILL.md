---
name: x402
description: >
  When to use: the user wants to make BSV-authenticated or paid API requests:
  BRC-31 mutual authentication, BRC-29 micropayments, 402 Payment Required
  flows, or any agent in the x402agency.com directory (image and video
  generation, transcription, X/Twitter research, chat models, web reading, file
  hosting). Also when the user mentions x402, micropayments, a saved payment
  record, retry-payment, or wants to list or discover BSV agents. Requires a
  BRC-100 wallet (MetaNet Client at localhost:3321, or X402_WALLET_URL).
  When NOT to use: building a BSV server or agent, writing Worker code, or any
  HTTP call that is not a client request to a BRC-31/BRC-29 service.
---

## x402: BSV micropayment client for Codex

Version 1.1.7. The commands below run the x402 helper's own code, carried
unchanged from the helper 1.1.7 (commit `7a8805746377`). This release pays once
per request.

### Resolve the helper first

```bash
X402_DIR="$HOME/.agents/skills/x402"
if [ ! -f "$X402_DIR/scripts/brc31_helpers.py" ] && [ -n "${CODEX_HOME:-}" ]; then
  X402_DIR="$CODEX_HOME/skills/x402"
fi
HELPER="$X402_DIR/scripts/brc31_helpers.py"
PY="$X402_DIR/.venv/bin/python"; [ -x "$PY" ] || PY=python3
```

If `HELPER` does not exist, ask the user where the skill is installed. If
`"$PY" -c "import requests"` fails, ask the user to run `"$X402_DIR/setup"`
(it makes a virtual environment inside the skill folder); do not run
`pip install` into the system Python.

### Sandbox

Every command talks to the wallet on localhost and to the agents over HTTPS, and
writes the helper's state under the user's home: payment records in
`~/.x402/pending/` and `~/.x402/closed/`, sessions and the registry cache in
`~/.local/share/brc31-sessions/`. Run them with network access and write access
to those folders (ask the user to approve the command outside the sandbox if
it is refused). If a payment record cannot be written, the helper makes no
payment.

### Wallet

Every wallet call goes to `X402_WALLET_URL` (default `http://localhost:3321`,
MetaNet Client). For a headless wallet, prefix the command:
`X402_WALLET_URL=http://127.0.0.1:<port> "$PY" "$HELPER" pay ...`. Sessions are
cached per (server, wallet identity), so a switch of wallet gets a fresh
handshake. Check MetaNet Client with
`curl -s -H "Origin: http://localhost" http://localhost:3321/isAuthenticated`.

### Long calls: never let `pay` be cut off

Codex stops a command after 10 seconds unless it is given a longer timeout, and a
paid call can take minutes. **Run every `pay`, `retry-payment` and `upload` with
`timeout_ms` of 1000000 (about 16 minutes).**

**After a paid call fails for any reason (cut off, no output, a 401, or any
refusal), never run `pay` again for that request: treat the payment as made,
because the wallet sends it before the door answers and the helper keeps a
record of it, so either present that same payment again with `retry-payment`,
or stop and tell the user what happened and the payment's txid.** The record is
`~/.x402/pending/<txid>.json` (named once the wallet has answered); `pay`
prints its path, and if `pay` printed nothing, `ls -t ~/.x402/pending/` lists
the newest first (a `refund-<txid>.json` is a refund, not a payment). The record
holds no command; run `"$PY" "$HELPER" retry-payment ~/.x402/pending/<txid>.json`.
It presents the same payment, never a new one, while the quote's five-minute
window is open, and refuses after it: then stop and tell the user, with the
txid.

### Commands

All commands print JSON to stdout.

| Command | Purpose |
|:--------|:--------|
| `"$PY" "$HELPER" list` | List the agents in the x402agency.com registry |
| `"$PY" "$HELPER" discover <name_or_url>` | Endpoints, pricing, input schemas of one agent |
| `"$PY" "$HELPER" auth <METHOD> <name_or_url> [body]` | Authenticated request, no payment |
| `"$PY" "$HELPER" pay <METHOD> <name_or_url> [body]` | Authenticated and paid request (handles the 402) |
| `"$PY" "$HELPER" retry-payment <record> [--sign-multipart off\|on\|auto]` | Present a recorded payment again, never a new one |
| `"$PY" "$HELPER" import-refund <record>` | Import a saved refund the wallet did not take |
| `"$PY" "$HELPER" upload <file> [name_or_url] [retention_min] [--public-base URL]` | Pay for and upload a file (UHRP), return its public URL |
| `"$PY" "$HELPER" identity` | The wallet's identity key |
| `"$PY" "$HELPER" execute-action '<action-json>'` | Broadcast a pending action template, after the user confirms |
| `"$PY" "$HELPER" session <base_url>` | Show the current wallet's cached session |

The handshake is automatic: never call it before `auth` or `pay`. Agent names
(`reader`, `bsv-storage`, ...) resolve through the registry, cached for five
minutes; full `https://` URLs work and bypass it.

### Decision tree

1. **List.** Run `list` whenever the request could match a registered agent.
   Match the user's intent against names, taglines and capabilities; do not
   assume which agent.
2. **Discover.** Run `discover <agent>` for its endpoints, pricing and schemas.
3. **Route.**
   - endpoint with `auth: true` and no payment: `auth`
   - endpoint with a satoshi price: `pay` (the user's request is the consent;
     typical costs are a few cents)
   - `auth: false`: plain `curl`, no skill needed
4. **Call.** A JSON body is the fourth argument:
   `"$PY" "$HELPER" pay POST <agent>/<endpoint> '{"key":"value"}'`
5. **Present.** The output is `{status, verdict, headers, body}`; `body` is a
   string that may hold JSON: parse it. Show image or video URLs, format text
   results, and mention any `refund` block.
6. **Action.** If `pay` returns `pending_action` (the 1Sat agent), show its
   costs and ask the user before `execute-action`. Never broadcast on your own.
7. **Async jobs.** Poll `GET <agent>/status/<id>` with `auth` (or `pay`), never
   with plain `curl`: both import a deferred refund a door serves once.

### One payment per request

- Before the wallet's `createAction` is called, the helper writes the request's
  record to `~/.x402/pending/`; the wallet is asked to pay at most once per
  request. When the answer comes back, the transaction joins the record
  (`<txid>.json`). A served payment's record moves to `~/.x402/closed/`.
- If the output names a record and a `retry-payment` command, **never run `pay`
  again for that request.** Run the printed `retry-payment` command (same
  wallet): it presents the SAME payment while the quote's five-minute window is
  open, and refuses after it.
- "Not found YET" means the wallet may still be completing the payment (an
  approval prompt on screen): tell the user to approve or reject it in the
  wallet, then run the printed `retry-payment`. "It made no payment" appears only
  when the wallet answered with a refusal.
- A 409 after a lost answer means the door took the payment: report the record
  to the user. An `ERR_QUOTE_EXPIRED` to a payment presented before means the
  door may already have taken it: never pay again; report the record and any
  status or owed route the helper names.
- 408, 429, `retryable: true` and a retryable 503 (`ERR_PAYMENT_UNAVAILABLE`,
  `ERR_HEADER_SERVICE_UNAVAILABLE`) are handled by the helper: it presents the
  same payment again after `Retry-After`. A 202 is polled while the window is
  open. Any other 4xx (400 `ERR_PAYMENT_INVALID` among them: a refusal that is
  the payer's to correct) or a redirect stops with the record kept and the
  door's code named. The payment may already have left the wallet: never pay
  again; show the user the door's reason and the txid.
- `pay` lists, before it pays, any record `retry-payment` can still act on.
- A refund the wallet did not accept is saved with an `import-refund` command,
  and the command exits non-zero: run that command.
- A refund owed but not paid inline is named with its `/owed/<claim_id>` route:
  fetch it with `auth GET <agent>/owed/<claim_id>`.

### Large payments

Above 8,192 bytes of payment JSON the payment travels in a multipart body
(every x402agency.com agent advertises it). `X402_SIGN_MULTIPART_BOUNDARY`
(`off` default, `on`, `auto`) sets how the request signature covers the
multipart content type. A 401 to a multipart payment names
`retry-payment --sign-multipart off|on|auto <record>`: run that, never `pay`.

### File uploads

`"$PY" "$HELPER" upload ./report.pdf bsv-storage 525600` pays `bsv-storage`
(`https://storage.x402agency.com`), uploads the bytes and returns `publicURL`
on `https://files.x402agency.com`. `retention_min` defaults to one year.
Pricing is $0.05 per GB-month with a 1,000-sat minimum.

### Examples

```bash
"$PY" "$HELPER" list
"$PY" "$HELPER" discover reader
"$PY" "$HELPER" pay POST reader/read '{"url":"https://example.com"}'
"$PY" "$HELPER" auth GET <agent>/status/<id>
```

### Troubleshooting

| Symptom | Fix |
|:--------|:----|
| MetaNet Client not running | Start it, or install it from https://getmetanet.com |
| `No module named 'requests'`, or a Python error at import | The skill's environment is missing or too old: ask the user to run `"$X402_DIR/setup"` (it needs Python 3.9 or later, which a Mac has, and says how to get one) |
| Sandbox refusal writing `~/.x402` or reaching localhost | Ask the user to approve the command outside the sandbox |
| Payment error | Check the wallet for an approval prompt, or insufficient funds; follow the printed `retry-payment`, never `pay` again |
| A 401 that persists | `"$PY" "$X402_DIR/cli.py" session --clear <server_url>`, then rerun the `auth` call (the helper already clears a stale session once); if the output names a record, run its printed `retry-payment`, never `pay` |
| Verbose output | `"$PY" "$X402_DIR/cli.py" -v auth POST "<url>"` |

The helper's own notes on every module are in `lib/CLAUDE.md`; the answer table
it keys on is in `upstream/README.md` ("What the helper does with each answer").

### Protocols

[BRC-31](https://brc.dev/31) mutual authentication, [BRC-29](https://brc.dev/29)
payments, [BRC-105](https://brc.dev/105) multipart transport,
[BRC-100](https://brc.dev/100) wallet interface.
