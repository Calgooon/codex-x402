# x402: Codex skill for BSV micropayments

Pay AI agents with Bitcoin (BSV) from inside [Codex CLI](https://github.com/openai/codex):
generate images and video, transcribe audio, research X/Twitter, read web pages,
host files, from the [x402agency.com](https://x402agency.com) directory.

Who this is for, what it must never fail, and what holds it: [NORTH-STAR.md](NORTH-STAR.md).

Version 1.1.17. This skill runs the [x402 helper](https://github.com/Calgooon/x402)'s
own code, unchanged, so it behaves exactly as the helper 1.1.17 does. `pay` is
once-only per unsettled request: the payment is recorded before the wallet is asked,
a payment whose answer was lost is found in the wallet and presented, and `pay` run
again for the same request takes up that record instead of paying twice. A request
already served or refunded is a new purchase: `pay` run again for it pays again. To see
an answer again, read the saved result, or run `retry-payment` with the same request: it
asks the agent for the copy it kept, says when it was paid for, and pays nothing.

When a paid call ends with no final answer, the helper asks the agent what happened to
the payment (at an agent whose manifest offers it) and brings back the answer, the job
or the refund. A paid upload that did not finish is finished with `retry-upload`, with
no second payment.

If Codex cuts a paid command off before its answer is written, the payment's record is still
there: `retry-payment` with the same request finds it, asks for the answer and pays nothing
more. The answer says when its payment was made, so an earlier purchase of the same request
is told apart from the one that was cut off. An upload's place is in its record as soon as
the paid answer is in hand, and `retry-upload` sends the file there. A call that was served
and gave back the unused part of its payment says so: "The request was served, and 794 of
the 889 sats paid came back as a refund".

A call can be given a cap: `pay ... --max-sats <N>` (satoshis) stops before your wallet is
asked to pay when the price quoted is above N, says the price, and pays nothing. Tell Codex
your budget in satoshis and it passes the cap; when a price is above it, Codex tells you the
price and asks, and after your yes passes that price as the cap. The helper's cap bounds one
call: a budget over several calls is kept by the skill's words, by which Codex makes the calls
one at a time, each begun after the last has ended, passes on each what is left of the budget,
and asks you when nothing is left. A budget in another money is not converted: Codex passes a
cap of 1 satoshi, which stops the call at any higher price and says that price in satoshis,
tells you it beside your budget and asks, or asks you for the cap in satoshis.

## Install

Needs git and Python 3.9 or later: the one your Mac has works. You also need a
BRC-100 wallet (below). Two commands:

```bash
git clone https://github.com/Calgooon/codex-x402.git ~/.agents/skills/x402
~/.agents/skills/x402/setup
```

`setup` puts the helper's one package, `requests`, into a virtual environment inside
the skill folder (`.venv`, ignored by git), so nothing is installed into the system
Python and the "externally managed environment" refusal (PEP 668) does not arise.
It uses your `python3`; on an older machine whose `python3` is below 3.9 it looks for a
newer one, and if there is none it says how to get one. It is safe to run again, works
offline once set up (pip prints a few retry warnings for some seconds, then the
working environment is kept and setup ends ready, exit 0), and says the skill is ready only after the helper has imported in that
environment. The skill runs its commands with that environment's Python.

## Update, or upgrade an older copy

```bash
git -C ~/.agents/skills/x402 pull --ff-only -q && ~/.agents/skills/x402/setup
```

`setup` creates the virtual environment if the copy had none, refreshes `requests`,
and rebuilds the environment if Python itself was upgraded under it.

**If `~/.agents/skills/x402` exists but is not a git clone** (copied by hand), move it
out of the skills folder first, so Codex does not find two skills named x402, then
install:

```bash
mv ~/.agents/skills/x402 ~/codex-x402-old
```

### Coming from 0.2.0

The update step above upgrades a 0.2.0 clone in place. 0.2.0 kept no record of its
payments, so 1.1.17 has nothing to resume from it and `retry-payment` cannot act on
a 0.2.0 payment. If a 0.2.0 request ended without an answer, look at the recent
actions in your wallet before asking for that work again. From 1.1.7 on, every
payment is recorded in `~/.x402/pending/` before the wallet is called; 1.1.17 reads
the records 1.1.7 to 1.1.16 left. Sessions cached by 0.2.0 are not read by
1.1.17 (it keys them per server and wallet); the first call to each agent signs in
afresh.

## Wallet

1. **For a person: MetaNet Client.** Download it from [getmetanet.com](https://getmetanet.com)
   and run it; it listens at `localhost:3321`, the default.
2. **For an agent with no human: bsv-wallet-cli.** The self-hosted headless wallet
   ([README](https://github.com/Calhooon/bsv-wallet-cli#readme)). Point the skill at
   its loopback port: `export X402_WALLET_URL="http://127.0.0.1:<its port>"`.

## Use

Codex finds any folder holding a `SKILL.md` under `~/.agents/skills/`. The skill's commands reach the wallet on localhost and the
agents over HTTPS, and write payment records under `~/.x402/` and sessions under
`~/.local/share/brc31-sessions/`. Codex's sandbox blocks network access and writes
outside the workspace by default, so approve the skill's commands when Codex asks to
run them outside the sandbox. If a payment record cannot be written, no payment is
made.

A paid call can take minutes (the wallet's approval, a video, a long chat answer, a wait the
agent asked for and the helper keeps while the payment can still be presented after it, and up
to about ten minutes of asking the agent what happened when no final answer came). The
skill tells Codex to give `pay` a long timeout, and after a call that was cut off to run
`retry-payment` with the same request, which finds its record, presents the same payment
again or asks the agent about it, and never pays a second time. `pay` itself never pays twice
for an unsettled request (one already served or refunded is a new purchase); it says
what the wallet and the agent told it, what it did, and what to do next. Buying the
same request again is your decision: `pay ... --pay-again`. So is asking the wallet a second
time for the same action: `execute-action ... --again`. So is paying a price above a cap you
gave: Codex tells you the price and asks. `export X402_MAX_SATS=<N>` caps every `pay` and
`upload`: where a call has a cap of its own too, the lower of the two holds. That cap is
yours: the skill tells Codex never to set, change or unset it.

Then ask:

```
> what x402 agents are available?
> generate an image of a mountain sunset, for no more than 2000 sats
> read https://example.com as markdown
> transcribe meeting.wav
```

## Manual check

Results are on stdout (JSON); what the helper says while it works is on stderr, and a
command that stops with an error gives its sentence as the JSON `message` on stdout.

```bash
cd ~/.agents/skills/x402
.venv/bin/python scripts/brc31_helpers.py list
.venv/bin/python scripts/brc31_helpers.py identity       # the wallet must be running
.venv/bin/python scripts/brc31_helpers.py discover reader
cat VERSION
```

## Commands

`list`, `discover`, `auth`, `pay`, `retry-payment`, `import-refund`, `upload`,
`retry-upload`, `identity`, `execute-action`, `session`: see [SKILL.md](SKILL.md). If
`pay` names a saved payment and a `retry-payment` command, or `upload` a `retry-upload`
command, run that command; neither ever makes a new payment.

**From 1.1.8, what the helper says while it works is on stderr**, one message a line,
and a service's own words are always quoted there; stdout holds only the result (the
JSON, or the paid body as it came). When a command stops with an error, its sentence,
what to do next included, is the JSON `message` on stdout and may not also be on
stderr: read both. A script that read `cli.py`'s status line
(`Response: ...`), headers, `Body` label, `handshake` or `session` details, or
`upload`'s "Public URL:" line from stdout must read stderr (the upload's URL stays in
the JSON). `scripts/brc31_helpers.py` prints the same JSON as 1.1.7.

From 1.1.9 the JSON, an error's too, also carries `refund_links` when the agent named a
refund it still owes, and `upload` (the `record` and the `command` to run) when a paid
upload stopped. A paid answer that came back exits 0 even if a refund beside it still
waits to be imported.

From 1.1.10 `payment.state`, printed with a paid call's answer, is `delivered` for a
request that was served, also when part of the payment came back, with one exception:
when the wallet did not take the refund beside the answer, the state is another one
(usually `presenting`), `refund.accepted` is false, the message says the request was
served, and `refund` names the `import-refund` command for the saved refund. `refunded`
is only for a request that was not served.

When stdout does not take a paid answer, stderr says so in two lines, the second with the
command that asks for it, and the exit code is 1.

From 1.1.11, when stdout does not take the result of `execute-action`, stderr says that the
transaction WAS SENT, its txid, and not to execute the action again (under `noSend`: MADE
AND NOT SENT); the exit code is 1. `import-refund` on a record that holds two refunds names
each one the wallet took in (`txid`, `also_taken_in`), and when it took one of them the
message says which.

From 1.1.12 `execute-action` writes the action's record before the wallet is asked, waits up
to five minutes for you to approve, and says whether the transaction WAS SENT, was NOT SENT,
or MAY STILL BE SENT. The same action run again while its record is open or says it was sent
asks the wallet nothing, tells what the record knows, and exits 1; `--again` asks anew.
`retry-payment` on the record of a request already served prints the agent's kept copy of the
answer (x402agency.com agents keep one for 24 hours) with `payment.recovered` as
`door_kept_copy`, or says in one line that there is none. When the wallet's answer names a
transaction and gives none that can be used, `pay` and `upload` look for the payment in the
wallet while the quote is open; if it does not appear they stop, name the txid, and buy anew
only with `--pay-again`.

From 1.1.14 `retry-payment` takes the arguments `pay` was given, or the JSON `execute-action`
was given, in place of a record's path (`retry-payment POST <agent/path> '<body>'`). It finds
the record of that request or action, open or closed, and goes on with it; it never makes a
payment and never asks the wallet for a transaction. With no record it says so in one line and
exits 1. An `upload` is finished by the `retry-payment` command it printed
before the wallet was asked.

An answer to a payment that an earlier run made says when it was made: `payment` holds
`paid_at` (UTC) and `paid_ago` ("7 h 12 min"), its `message` begins with the same in words, and
stderr says it on one line (an upload's result holds the two itself). What is known of an earlier
action is in `action`: `txid`, `paid_at` and `paid_ago`, the time the wallet was asked. A run that
pays prints neither. While another run of the same request is at work, `retry-payment` with that
request says to let that run finish, gives no answer and exits 1.

From 1.1.17 `pay` and `upload` take `--max-sats <N>` (a whole number of satoshis, 1 or more;
`--max-sats=N` too), and `X402_MAX_SATS` is a cap for every `pay` and `upload` of its
environment: both are read, and of the two the lower holds. A price quoted above the cap stops
the call before the wallet is asked to pay: it exits 1, its `message` says the price, the cap
and which of the two held, the JSON holds `quoted_sats` and `max_sats`, and no payment record is
written. A call that goes on from an earlier record makes no new payment and says the cap does
not apply. A word that begins with a dash and is no flag of the command is refused by name
before any request (`error` is `UsageError`, and the message says "this run made no request"),
as are a word past the last place the command has (`pay`: a method, an address and one body;
`upload`: a file, a server and its minutes; `execute-action`: its action) and a cap that is no
such number, in the flag or in the environment; the name of an `upload`'s file may begin with a
dash. A body of `pay` that begins with one is the one word after `--` (`pay POST <url> -- '-5'`),
with every flag before it. `execute-action` takes no cap: what an action costs is for your wallet
to show. A wallet that answers HTTP 413 for the size of a request is said as that: a request it
could not sign is not sent, and an answer it could not check has the verdict `NOT VERIFIED`.

## How this skill stays in step with the helper

One implementation of paying: the helper's. This repository carries, byte for byte,
the helper's `skills/x402/lib/`, `scripts/brc31_helpers.py`, `cli.py` and
`requirements.txt` (at `lib/`, `scripts/`, `cli.py`, `requirements.txt` here), and
under `upstream/` the helper's tests, the documents they read, its reference-check
harness and its license. `HELPER_SOURCE.json` names the helper commit and the SHA-256
of every carried file. What is Codex's own: `SKILL.md`, this README, `CHANGELOG.md`,
`agents/openai.yaml`, `setup` and `tools/`. A carried file edited here, added to a
carried folder, or missing fails `tests/test_drift.py`; a fix to paying belongs in the
helper, then `refresh`.

## For maintainers

No CI runs on this repository. Before a release, run one command; it runs the drift
check, this skill's tests, the helper's own suite against the carried files and an
offline smoke of the skill's commands, and exits non-zero on any failure (needs
`requests`, `pytest` and node 22):

```bash
python3 tools/release_check.py
```

To take a new helper release: `python3 tools/sync_helper.py refresh <commit>`, bring
`SKILL.md`, this README and `CHANGELOG.md` into step, then run the command above.
`python3 tools/sync_helper.py check` confirms online that the carried bytes are the
recorded commit's.

## License

Apache 2.0 for this repository's own files. The carried helper code is MIT
(`upstream/LICENSE`).
