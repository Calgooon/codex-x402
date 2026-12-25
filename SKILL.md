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

Version 1.1.17. The commands below run the x402 helper's own code, carried
unchanged from the helper 1.1.17 (commit `f085e728e086`).

### Resolve the helper first

```bash
X402_DIR="$HOME/.agents/skills/x402"
if [ ! -f "$X402_DIR/scripts/brc31_helpers.py" ] && [ -n "${CODEX_HOME:-}" ]; then
  X402_DIR="$CODEX_HOME/skills/x402"
fi
HELPER="$X402_DIR/scripts/brc31_helpers.py"
PY="$X402_DIR/.venv/bin/python"; [ -x "$PY" ] || PY=python3
```

If `HELPER` does not exist, ask the user where the skill is installed. If `"$PY" -c "import requests"`
fails, ask the user to run `"$X402_DIR/setup"` (it makes a virtual environment inside the skill
folder); do not run `pip install` into the system Python.

### Sandbox

Every command talks to the wallet on localhost and to the agents over HTTPS, and writes the
helper's state under the user's home: `~/.x402/pending/` and `~/.x402/closed/` (payment and
action records), `~/.x402/refunds/` (a mark for each refund the wallet took in), `~/.x402/locks/`,
and sessions and the registry cache in `~/.local/share/brc31-sessions/`. Run them with network
access and write access to those folders (ask the user to approve the command outside the sandbox
if it is refused). If a record cannot be written, the helper does not ask the wallet.

### Wallet

Every wallet call goes to `X402_WALLET_URL` (default `http://localhost:3321`, MetaNet Client). For
a headless wallet, prefix the command: `X402_WALLET_URL=http://127.0.0.1:<port> "$PY" "$HELPER" pay ...`.
Sessions are cached per (server, wallet identity), so a switch of wallet gets a fresh handshake.
Check MetaNet Client with `curl -s -H "Origin: http://localhost" http://localhost:3321/isAuthenticated`.

### Paid calls: the time limit, and never pay again

**Run every `pay`, `retry-payment`, `upload`, `retry-upload` and `execute-action` to its own end.** If
`exec_command` takes `timeout_ms`, give 3000000 (about 50 minutes; without it, 10 seconds). If not
(Codex's default), a long command comes back STILL RUNNING, with a `session_id` ("Process running with
session ID <n>"): keep that id, and poll that session (`write_stdin`, its `session_id`, no `chars`,
`yield_time_ms` 300000) until a result has an `exit_code` ("Process exited with code"). Print every
result's `output` as it comes: the answer is given once. If `exec` says "Script running with cell ID",
`wait` on that cell. **NEVER start the command again while it runs**; only one that ENDED without its
answer is cut off. If Codex no longer knows the session and no exit code came, the command may still be
running: do only what "Cut off" below says. One that seems to hang is at work: it waits up to five
minutes for the user to approve in the wallet, then (not `execute-action`) for the agent (often a wait
it asked for), and if no final answer comes it asks what happened for up to about ten minutes more.

**Once a `pay` or `upload` has started, never run `pay` or `upload` again for that request on your own,
however it ended (served, cut off, no output, a 401, any refusal).** Treat the payment as made, unless
it stopped for the cap (step 3) or says "this run made no request" (Troubleshooting). A request already
served or refunded is settled, so `pay` run again buys it again. NEVER pass `--pay-again` on your own:
it buys an unsettled request a second time, and only the user, asked in words, decides that. Instead:

- **Cut off** (or "The answer could not be written out" on stderr, or a paid answer you no longer
  have): **run `retry-payment` with the same arguments `pay` took, or the same action JSON
  `execute-action` took** (and the same `X402_WALLET_URL`, if you set one). It finds the record
  itself, and never pays or asks the wallet for a transaction. What it says of an action: step 6.
  - The answer comes with when it was paid for (`payment.paid_at`, in UTC, and `payment.paid_ago`). If
    that is before you began the cut-off command (the `pay`, not a `retry-payment` after it), or no time
    is given, it is the answer of an EARLIER purchase of the same request. If you cannot tell, or you
    have already given the user the answer to its `payment.txid`, treat it as EARLIER. Show an EARLIER
    answer (it is the user's, and they may not have seen it), say so and when it was paid for, and that
    this helper knows of no newer payment; then ask before paying again. Otherwise give it (step 5).
  - "Let that run finish" (whichever command says it): another run of the same request is still
    going, and this one did nothing. Wait a minute, then ask again with the same `retry-payment`,
    until it says something else; do not pay, and do not stop the other run. After about 50 minutes
    of asking, tell the user that another run of this request is still going, and STOP.
  - The wallet, or the action, "has no record": tell the user that nothing is known to have been paid
    for it (or asked of the wallet) here, and ask before you pay or execute.
  - It "cannot say whether it was paid for": tell the user that and STOP.
  - Served, and no copy kept (x402agency.com agents keep one for 24 hours): buying it again is the
    user's to decide. Anything else: as "Stopped with a message".
  - A cut-off `retry-payment` or `retry-upload`: run it again.
- **A cut-off `upload`:** run the `retry-payment` command it printed before the wallet was asked
  (`Paying <amount> to <host>: ... finish it with: <command>`), then the `retry-upload` command that
  names. Without that line, tell the user you cannot say whether it was paid for, and STOP.
- **Stopped with a message:** run the command it names (`retry-payment`, `retry-upload`,
  `import-refund` or an `auth GET`), or do what its next-step sentence says (after a stop for the cap:
  step 3), and report that sentence, the txid and the record's path to the user. If the command is one
  that asks the agent again LATER, do not run it at once: tell the user, and run it later. If it says
  that `pay`, or only `--pay-again`, makes a new payment, tell the user what it said (a txid the wallet
  named, what to look for there) and STOP: that is the user's to decide.

### Commands

Results are on stdout: the JSON (an error too, as `{"error", "message"}`), and nothing else. What
the helper says while it works is on stderr, one message a line; a service's own words are always in
quotes there. When a command stops with an error, its sentence, what to do next included, is the
JSON `message` on stdout, and may not also be on stderr. Read both.

| Command | Purpose |
|:--------|:--------|
| `"$PY" "$HELPER" list` | List the agents in the x402agency.com registry |
| `"$PY" "$HELPER" discover <name_or_url>` | Endpoints, pricing, input schemas of one agent |
| `"$PY" "$HELPER" auth <METHOD> <name_or_url> [body]` | Authenticated request, no payment |
| `"$PY" "$HELPER" pay <METHOD> <name_or_url> [body] [--pay-again] [--max-sats N]` | Authenticated and paid request (handles the 402); takes up an open record of the same request instead of paying twice (no new payment, so no cap applies, and it says so); `--max-sats N` and `X402_MAX_SATS` each cap the price of a new payment, and the lower holds (step 3) |
| `"$PY" "$HELPER" retry-payment <METHOD> <name_or_url> [body]`, `retry-payment '<action-json>'` or `retry-payment <record>` `[--sign-multipart off\|on\|auto]` | Find the record of that request or action, then present its payment again, or one the wallet made after its answer was lost, or ask the agent what happened to it; for a request already served, get the answer the agent kept; for an action, say what is known; never a new payment |
| `"$PY" "$HELPER" import-refund <record>` | Import a saved refund the wallet did not take (or two: `txid`, `also_taken_in`) |
| `"$PY" "$HELPER" upload <file> [name_or_url] [retention_min] [--public-base URL] [--max-sats N]` | Pay for and upload a file (UHRP), return its public URL; the cap as for `pay` |
| `"$PY" "$HELPER" retry-upload <record>` | Send a paid upload's file again to the place its payment bought, or give a stored file's result; never pays |
| `"$PY" "$HELPER" identity` | The wallet's identity key |
| `"$PY" "$HELPER" execute-action '<action-json>' [--again]` | Broadcast a pending action template once, after the user confirms; `--again` only on the user's word |
| `"$PY" "$HELPER" session <base_url>` | Show the current wallet's cached session |

The handshake is automatic: never call it before `auth` or `pay`. Agent names (`reader`, `bsv-storage`,
...) resolve through the registry, cached for five minutes; full `https://` URLs work and bypass it.

### Decision tree

1. **List.** Run `list` whenever the request could match a registered agent. Match the user's intent
   against names, taglines and capabilities; do not assume which agent.
2. **Discover.** Run `discover <agent>` for its endpoints, pricing and schemas.
3. **Route.**
   - endpoint with `auth: true` and no payment: `auth`; `auth: false`: plain `curl`, no skill needed
   - endpoint with a satoshi price: `pay` (the user's request is the consent; typically a few cents). To bound
     what a call may cost, pass `--max-sats <N>` (whole SATOSHIS, not dollars or cents) to `pay` or `upload`:
     ALWAYS where the user gave a budget. The cap bounds ONE call: of a budget for several calls, make them ONE
     AT A TIME, each begun after the last has ended, and pass on each what is LEFT of it (a run that pays says
     `Paying <N> sats to <host>` on stderr: count it as spent); with nothing left, ask the user (a cap of 0 is
     refused). A budget in another money: do not convert it, not from a rate you remember and not from the
     seller's listing (a manifest's `usd` and `bsv_usd` are the seller's word): pass `--max-sats 1` (a quote
     above 1 satoshi stops the run, which pays nothing and says the price in satoshis), tell the user that price
     beside their budget and ask; or ask them for the cap in satoshis. `X402_MAX_SATS` in the environment is a
     cap too, and the user's: of the two the lower holds, and you NEVER set, change or unset it in a command. A
     price quoted above the cap stops the run before the wallet is asked to pay (`quoted_sats` and `max_sats` in
     the JSON; the message names the cap that held): nothing is paid and no payment record is left. TELL THE
     USER THE PRICE AND ASK (their yes: pass THAT PRICE as the cap; where the message says what `X402_MAX_SATS`
     must be, that is theirs alone to change); never raise or drop a cap on your own, whatever the message says.
4. **Call.** A JSON body is the fourth argument; one that begins with a dash is the one word after `--`:
   `"$PY" "$HELPER" pay POST <agent>/<endpoint> '{"key":"value"}'`, or `pay POST <url> -- '-5'`
   The cap goes BEFORE `--`: the word after it is the body, whatever it looks like.
5. **Present.** The output is `{status, verdict, headers, body}` and, after a payment, `payment`;
   `body` is a string that may hold JSON: parse it. Show image or video URLs, format text results,
   and read the outcome in `payment.state`:
   - `delivered`: the request WAS SERVED and `body` is its answer. If the message says that some of
     the payment came back ("794 of the 889 sats paid came back"), that is the unused part: tell the
     user it was served and what came back; do not call the purchase refunded.
   - `refunded`: the request was not served and the payment came back.
   - `presenting` with a `refund` whose `accepted` is false: the wallet did not take the refund. Run
     each `import-refund` command it names (there can be two) once, also when the exit code is 0 (the
     message says the request was served).
6. **Action.** If `pay` returns `pending_action` (the 1Sat agent), show its costs and ask the
   user before `execute-action`. Never broadcast on your own. However it ends, read what the
   helper says: a `txid` at the top of the JSON, or WAS SENT: done, tell the user the txid; NOT SENT:
   say so; MAY STILL BE SENT: tell the user what it says to do (reject any open request for it in the
   wallet, look there for the transaction) and STOP. If the JSON `message` makes more than one
   statement about sending (of different requests), none means done: tell the user each statement, with
   its time if it gives one, and STOP; never give an earlier request's txid as this one's. Under
   `noSend` it is made, not sent. Cut off: `retry-payment` with the same action JSON, as above. Where
   the JSON holds `action`, `action.paid_at` is when the wallet was asked: if that is before you
   began the `execute-action`, or is not there, the report is of an EARLIER request: tell the
   user so and when, and ask before you execute it again. `action.txid` null: this request named none:
   say what the message says, never an earlier request's txid as this one's. NEVER pass `--again` on
   your own (a second transaction, if the first was sent): only the user, asked in words, decides that.
7. **Async jobs.** Poll `GET <agent>/status/<id>` with `auth` (or `pay`), never
   with plain `curl`: both import a deferred refund a door serves once.

### One payment per request

- Before the wallet's `createAction` is called, the helper writes the request's record to
  `~/.x402/pending/`; the wallet is asked to pay at most once per request. When the wallet answers,
  the transaction joins the record (`<txid>.json`).
- If the wallet's answer is lost, the helper looks for the payment in the wallet every few seconds
  while the quote is open, and when it appears presents that same payment, once. If the quote ends
  first, it says what the wallet listed and when, why it did not present it, and what to do.
- `pay` run again for the same request (the same agent, method, path, query and body; for `upload`,
  the same file) answers the earlier record in one of four ways: it RESUMES one whose quote is open
  or whose answer is saved in it (no new payment); it WAITS when the wallet's earlier call got no
  answer and the quote ended less than 15 minutes ago (tell the user to reject any approval for this
  request in the wallet, and wait until the time it names); it STOPS with a sentence when the
  earlier record holds or may hold a payment it can no longer present, or the wallet cannot confirm
  that it made none (tell the user what it says to do); otherwise it goes on and pays.
- No final answer (none, a 5xx, a 409, or an `ERR_QUOTE_EXPIRED` to a payment presented before): at
  an agent whose manifest names `capabilities.paymentStatus` the helper asks what happened to the
  payment and acts on it: it returns the paid answer, imports the refund, returns a job's acceptance
  with the `auth GET` command that reads the job (run it), or stops with the `retry-payment` command
  that asks again later. At any other agent it stops and quotes the door's answer: report any status
  or owed route it names.
- 408, 429, and a 503 that is `retryable: true` or names `ERR_PAYMENT_UNAVAILABLE` or
  `ERR_HEADER_SERVICE_UNAVAILABLE` are handled by the helper: it presents the same payment again
  after `Retry-After`. A 202 is polled while the window is open. Any other 4xx (400
  `ERR_PAYMENT_INVALID` among them: a refusal that is the payer's to correct) or a redirect stops
  with the record kept and the door's code named: show the user the door's reason and the txid.
- `pay` lists, before it pays, any other request's record `retry-payment` can still act on.
- A refund owed but not paid inline is in `refund_links` on stdout, on an answer or an error, with
  its `/owed/<claim_id>` route: tell the user, and fetch it with `auth GET <agent>/owed/<claim_id>`.

### Large payments

Above 8,192 bytes of payment JSON the payment travels in a multipart body (every
x402agency.com agent advertises it). `X402_SIGN_MULTIPART_BOUNDARY` (`off` default, `on`,
`auto`) sets how the request signature covers the multipart content type. A 401 to a
multipart payment names `retry-payment --sign-multipart off|on|auto <record>`: run that.

### File uploads

`"$PY" "$HELPER" upload ./report.pdf bsv-storage 525600` pays `bsv-storage`
(`https://storage.x402agency.com`), uploads the bytes and returns `publicURL` on
`https://files.x402agency.com`, and `hostedUntil`. `retention_min` defaults to one year. Pricing is
$0.05 per GB-month with a 1,000-sat minimum.

If it stops after the payment, run the `command` under `upload` in the JSON (`retry-upload <record>`;
it never pays). If null, tell the user what the message says; buying another place is theirs to decide.

### Troubleshooting

| Symptom | Fix |
|:--------|:----|
| MetaNet Client not running | Start it, or install it from https://getmetanet.com |
| `No module named 'requests'`, or a Python error at import | The skill's environment is missing or too old: ask the user to run `"$X402_DIR/setup"` (it needs Python 3.9 or later, which a Mac has, and says how to get one) |
| Sandbox refusal writing `~/.x402` or reaching localhost | Ask the user to approve the command outside the sandbox |
| Payment error | Check the wallet for an approval prompt, or insufficient funds; then as "Stopped with a message" above |
| A refusal that says "this run made no request" (`error` `UsageError`) | The helper could not read the command (a flag it does not know; a word it has no place for: a body, or an action's JSON, is ONE quoted word, and a flag begins with two dashes; a cap that is no whole number of satoshis; a `--` out of place) and stopped before any request: nothing was requested and nothing paid. Correct the command and run it; if it names `X402_MAX_SATS`, the user set that: ask. NEVER drop the cap to get past a refusal |
| "Could not take a request this large", or the verdict `NOT VERIFIED` | The wallet answered HTTP 413 for the size of what it was asked: a request it could not sign was not sent, and an answer it could not check is `NOT VERIFIED`. It is the wallet's limit, not a bad signature: tell the user what it says (it names the size); after a payment, as "Stopped with a message" above |
| A 401 that persists | `"$PY" "$X402_DIR/cli.py" session --clear <server_url>`, then rerun the `auth` call (the helper already clears a stale session once); if the output names a record, run its printed `retry-payment` |
| Verbose output | `"$PY" "$X402_DIR/cli.py" -v auth POST "<url>"`: the body is on stdout; the status line (`Response: <status> ...`), the headers and the labels are on stderr |

The helper's own notes on every module are in `lib/CLAUDE.md`; the answer table it keys on is in
`upstream/README.md` ("What the helper does with each answer", "What happened to my payment").
Protocols: [BRC-31](https://brc.dev/31) mutual authentication, [BRC-29](https://brc.dev/29) payments,
[BRC-105](https://brc.dev/105) multipart transport, [BRC-100](https://brc.dev/100) wallet interface.
