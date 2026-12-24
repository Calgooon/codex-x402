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

Version 1.1.9. The commands below run the x402 helper's own code, carried
unchanged from the helper 1.1.9 (commit `e60afb563486`). `pay` is once-only per
unsettled request: run again for the same request, it takes up the earlier record
and never makes a second payment. A request already SERVED (or refunded) is closed:
running `pay` again for it buys it again. To see an answer again, read the saved
result (the output you kept, or the file you wrote it to); never call `pay` for that.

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
paid call can take minutes: the helper waits for the wallet as long as the quote
is open (up to five minutes, while the user approves in the wallet; it says
"Waiting for your wallet (approve the payment if it asks)" once), then the agent
works. If no final answer comes, the helper asks the agent what happened to the
payment, for up to about ten minutes more, and says so on stderr: let it run.
**Run every `pay`, `retry-payment`, `upload` and `retry-upload` with `timeout_ms`
of 1000000 (about 16 minutes).** If Codex cuts one off all the same, the record is
open: run the `retry-payment` command it printed first (for an `upload` whose
payment was answered, that names `retry-upload`; a `retry-upload`: run it again).

**After a paid call fails for any reason (cut off, no output, a 401, or any
refusal), never pay again for that request on your own: treat the payment as
made, because the wallet sends it before the door answers and the helper keeps a
record of it.** `pay` itself now refuses to pay twice for an unsettled request: run
again for the same request it resumes, waits on, or stops at the earlier record, and says what to
do next. Run the command the stop names (`retry-payment`, `retry-upload`,
`import-refund`, or an `auth GET`), or do what its next-step sentence says (not the
closing `--pay-again` offer, which is the user's to choose), and report it and the
record's path to the user. Before the wallet is asked, `pay` prints one line on
stderr, `Paying <amount> to <host>: the record is <path>; if this command is
stopped, finish it with: <command>`: if the call was cut off, run that
`retry-payment` command (if nothing was printed, `ls -t ~/.x402/pending/` lists the
newest record first; a `refund-<txid>.json` is a refund, not a payment).
`retry-payment` presents the same payment, or the one the wallet made after its
answer was lost, never a new one, while the quote's five-minute window is open;
after it, it asks an agent that answers `GET /payments/{txid}` what happened. If it
still stops, tell the user, with the txid and the record, and run it again later
only if the stop names it.
`pay ... --pay-again` buys the same request a second time: use it only when the
user decides to buy again, never as your own cure for a failure.

### Commands

Results are on stdout: the JSON (an error too, as `{"error", "message"}`), and
nothing else. What the helper says while it works (what the wallet and the
service told it, what it did) is on stderr, one message a line; a service's own
words are always in quotes there. When a command stops with an error, its
sentence, what to do next included, is the JSON `message` on stdout, and may not
also be on stderr. Read both.

| Command | Purpose |
|:--------|:--------|
| `"$PY" "$HELPER" list` | List the agents in the x402agency.com registry |
| `"$PY" "$HELPER" discover <name_or_url>` | Endpoints, pricing, input schemas of one agent |
| `"$PY" "$HELPER" auth <METHOD> <name_or_url> [body]` | Authenticated request, no payment |
| `"$PY" "$HELPER" pay <METHOD> <name_or_url> [body] [--pay-again]` | Authenticated and paid request (handles the 402); takes up an open record of the same request instead of paying again; a request already served or refunded is a new purchase (pays again), except one the agent served and keeps no answer for (it stops); `--pay-again` only on the user's decision |
| `"$PY" "$HELPER" retry-payment <record> [--sign-multipart off\|on\|auto]` | Present a recorded payment again, or one the wallet made after its answer was lost, or ask the agent what happened to it; never a new one |
| `"$PY" "$HELPER" import-refund <record>` | Import a saved refund the wallet did not take |
| `"$PY" "$HELPER" upload <file> [name_or_url] [retention_min] [--public-base URL]` | Pay for and upload a file (UHRP), return its public URL |
| `"$PY" "$HELPER" retry-upload <record>` | Send a paid upload's file again to the place its payment bought, or give a stored file's result; never pays |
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
- If the wallet's answer is lost, the helper looks for the payment in the wallet
  every few seconds while the quote is open, and when it appears presents that
  same payment, once. If the quote ends first, it says what the wallet listed and
  when, why it did not present it, and what to do.
- Every sentence about the user's money ends with what to do next, which is
  what `pay` would do with that record now: follow it, and report the sentence
  and the record's path to the user. The helper reports what the wallet and the
  service told it; it does not see the network, so it never says where the
  coins are.
- `pay` run again for the same request (the same agent, method, path, query and
  body; for `upload`, the same file) answers the earlier record in one of four
  ways: it RESUMES one whose quote is open (no new payment); it WAITS when the
  wallet's earlier call got no answer and the quote ended less than 15 minutes
  ago (tell the user to reject any approval for this request in the wallet, and
  wait until the time it names); it STOPS with a sentence when the earlier
  record holds or may hold a payment it can no longer present ("Do not pay
  again": the record goes to the agent's operator; tell the user); otherwise it
  goes on and pays.
- No final answer (none, a 5xx, a 409, or an `ERR_QUOTE_EXPIRED` to a payment
  presented before): at an agent whose manifest names `capabilities.paymentStatus`
  the helper asks what happened to the payment and acts on it: it returns the paid
  answer, imports the refund, returns a job's acceptance with the `auth GET` command
  that reads the job (run it), or stops with the `retry-payment` command that asks
  again later. At any other agent it stops and quotes the door's answer. Never pay
  again; report the record and any status or owed route it names.
- 408, 429, and a 503 that is `retryable: true` or names
  `ERR_PAYMENT_UNAVAILABLE` or `ERR_HEADER_SERVICE_UNAVAILABLE` are handled by
  the helper: it presents the same payment again after `Retry-After`
  (`retryable` on any other status is not read). A 202 is polled while the window
  is open. Any other 4xx (400 `ERR_PAYMENT_INVALID` among them: a refusal that is
  the payer's to correct) or a redirect stops with the record kept and the
  door's code named. The payment may already have left the wallet: never pay
  again; show the user the door's reason and the txid.
- Only one run presents a payment at a time: a second says another run holds it
  and does nothing.
- `pay` lists, before it pays, any other request's record `retry-payment` can
  still act on.
- A refund the wallet did not accept is saved with an `import-refund` command,
  and the command exits non-zero, or 0 when the paid answer came with it: run
  that `import-refund` command either way, never `pay`.
- A refund owed but not paid inline is in `refund_links` on stdout, on an answer
  or an error, with its `/owed/<claim_id>` route: tell the user, and fetch it with
  `auth GET <agent>/owed/<claim_id>`.

### Large payments

Above 8,192 bytes of payment JSON the payment travels in a multipart body
(every x402agency.com agent advertises it). `X402_SIGN_MULTIPART_BOUNDARY`
(`off` default, `on`, `auto`) sets how the request signature covers the
multipart content type. A 401 to a multipart payment names
`retry-payment --sign-multipart off|on|auto <record>`: run that, never `pay`.

### File uploads

`"$PY" "$HELPER" upload ./report.pdf bsv-storage 525600` pays `bsv-storage`
(`https://storage.x402agency.com`), uploads the bytes and returns `publicURL`
on `https://files.x402agency.com`, and `hostedUntil`. `retention_min` defaults to one
year. Pricing is $0.05 per GB-month with a 1,000-sat minimum.

If it stops after the payment, run the `command` under `upload` in the JSON
(`retry-upload <record>`; it never pays). If `command` is null, tell the user what
the message says; buying another place is theirs to decide.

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
| Payment error | Check the wallet for an approval prompt, or insufficient funds; do what the helper's next-step sentence says (the one that begins "Do not pay again", "Until ...", "while the quote is open", or names a `retry-payment` or `retry-upload` command: run it, or wait, or stop and report); the closing `--pay-again` offer is the user's to choose, never your cure for a failure |
| A 401 that persists | `"$PY" "$X402_DIR/cli.py" session --clear <server_url>`, then rerun the `auth` call (the helper already clears a stale session once); if the output names a record, run its printed `retry-payment`, never `pay` |
| Verbose output | `"$PY" "$X402_DIR/cli.py" -v auth POST "<url>"`: the body is on stdout; the status line (`Response: <status> ...`), the headers and the labels are on stderr |

The helper's own notes on every module are in `lib/CLAUDE.md`; the answer table
it keys on is in `upstream/README.md` ("What the helper does with each answer",
"What happened to my payment").

### Protocols

[BRC-31](https://brc.dev/31) mutual authentication, [BRC-29](https://brc.dev/29)
payments, [BRC-105](https://brc.dev/105) multipart transport,
[BRC-100](https://brc.dev/100) wallet interface.
