# Changelog

## 1.1.17

The Codex skill takes the x402 helper 1.1.17 (commit `f085e728e086`), unchanged: the
paying code is the helper's at that commit, byte for byte. This entry is what the helper's
1.1.15, 1.1.16 and 1.1.17 bring together.

- **A cap on what one call may cost.** `pay` and `upload` take `--max-sats <N>`, a whole number
  of satoshis, and `X402_MAX_SATS` is a cap for every `pay` and `upload` of its environment:
  both are read, and of the two the lower holds. A price quoted above the cap stops the call
  before your wallet is asked to pay: one line says the price, the cap and which of the two
  held, the JSON holds the price and the cap as numbers (`quoted_sats`, `max_sats`), nothing is
  paid and no payment record is left. When a price is above a cap, Codex tells you the price
  and asks, and after your yes passes that price as the cap.
- **How Codex keeps a budget.** Tell Codex your budget in satoshis and it passes the cap. The
  helper's cap bounds one call: a budget over several calls is kept by the skill's words, by
  which Codex makes the calls one at a time, each begun after the last has ended, and passes on
  each what is left of the budget, counting what each paying run says it pays
  (`Paying <N> sats to <host>`); with nothing left it asks you. A budget in another money is not
  converted, from a rate Codex remembers or from the seller's listing: Codex passes a cap of 1
  satoshi, which stops the call at any higher price and says that price in satoshis, tells you
  it beside your budget and asks, or asks you for the cap in satoshis. `X402_MAX_SATS` is yours:
  Codex never sets, changes or unsets it.
- **A call that goes on from an earlier record makes no new payment**, so the cap does not apply
  to it, and it says so.
- **A flag is its whole name, and every word has a place.** `pay` and `upload` refuse, by name
  and before any request, a word that begins with a dash and is no flag of theirs, and say which
  they take. `pay`, `upload` and `execute-action` refuse the same way a word past their last
  place (`pay` takes a method, an address and one body), so a cap written with no dashes, or a
  body in several words, stops the run. Codex corrects the command and keeps the cap.
- **A body that begins with a dash** is the one word after `--` (`pay POST <url> -- '-5'`). The
  cap stands before `--`; the word after it is sent as it stands.
- **A wallet that cannot take a request for its size is said as that.** When your wallet answers
  HTTP 413 to a request to sign, the helper says so with the size and does not send it; when it
  answers so to an answer to check, the verdict is `NOT VERIFIED`. Neither is called a bad
  signature.
- **An action's earlier requests are said as earlier.** A report that names the txid of an
  earlier request of the same action says it is that request's, in the run that asked and in
  every run after it.
- **The offline smoke** also runs a `pay` with a cap below the stub door's price, and one with
  `X402_MAX_SATS` below it and a higher `--max-sats` (each stops, the stub wallet is asked for
  no transaction, and the second names `X402_MAX_SATS`); and a `pay` with a flag written another
  way, and one with a word past its body (each is refused, and no request reaches the door). It
  runs with no cap from the maintainer's own environment.

Records left by 1.1.7 to 1.1.16 in `~/.x402/` are read by 1.1.17. Update with
`git -C ~/.agents/skills/x402 pull --ff-only -q && ~/.agents/skills/x402/setup`.

## 1.1.14

The Codex skill takes the x402 helper 1.1.14 (commit `48dea3cf5fdd`), unchanged: the
paying code is the helper's at that commit, byte for byte.

- **After a cut-off, one command finds the record.** `retry-payment` takes the very arguments
  `pay` took, or the very JSON `execute-action` took. The helper finds that request's or that
  action's own record, open or closed, brings back the answer or says what is known, and never
  makes a payment or asks your wallet for a transaction. With no record it says so in one line,
  and Codex asks you before it pays.
- **An answer given again says when it was paid for.** The JSON holds `paid_at` and `paid_ago`,
  and the message begins with them. When that is before the call that was cut off, Codex tells you
  it is an earlier purchase's answer, and asks before it pays again. What is known of an action
  says when your wallet was asked, and names a txid as its own only when it is that request's.
- **A run still going is seen.** While another run of the same request is at work,
  `retry-payment` says to let that run finish, and Codex waits and asks again.
- **A paid answer's text is the agent's.** An answer given again is the text the agent's signed
  answer holds: a string keeps its quotes, a number its digits.
- **A closed record keeps two digests** that let the same request from the same wallet find it,
  for the 30 days it is kept, and never the request's body.
- **The offline smoke** also finishes a `pay` stopped with its payment on the way, asks again for
  an answer already given and checks that it says when it was paid for, and runs `retry-payment`
  with a request never made and with an action's JSON: the stub wallet is asked for no
  transaction.

Records left by 1.1.7 to 1.1.13 in `~/.x402/` are read by 1.1.14. Update with
`git -C ~/.agents/skills/x402 pull --ff-only -q && ~/.agents/skills/x402/setup`.

## 1.1.12

The Codex skill takes the x402 helper 1.1.12 (commit `4b38ae82268c`), unchanged: the
paying code is the helper's at that commit, byte for byte.

- **An action is asked of your wallet once.** `execute-action` writes the action's record
  before the wallet is asked, waits up to five minutes for you to approve, and says whether
  the transaction was sent, was not sent, or may still be sent. Run again while its record is
  open or says it was sent, it tells what the record knows and asks the wallet nothing. Only
  `--again`, your word, asks anew.
- **A paid answer Codex lost can be had again.** `retry-payment` on the record of a request
  already served asks the agent for the copy it kept and pays nothing. When there is no copy,
  it says so in one line.
- **`pay` stops for your word when the wallet's answer leaves doubt.** The helper goes on to a
  new payment after a wallet's refusal only when the wallet's own list, read deep, shows none
  for the request. When the wallet named a transaction and gave none that can be used, the
  record keeps the txid, the stop says what to look for, and only `--pay-again` buys anew.
- **SKILL.md is simpler.** One rule for however `execute-action` ends, one command
  (`retry-payment`) for a cut-off call and for a lost answer, and `--again` and `--pay-again`
  are never passed by Codex on its own.
- **The offline smoke** also runs the same action a second time, and `retry-payment` on its
  record, and checks that each names the sent transaction and asks the stub wallet nothing.

Records left by 1.1.7 to 1.1.11 in `~/.x402/` are read by 1.1.12. Update with
`git -C ~/.agents/skills/x402 pull --ff-only -q && ~/.agents/skills/x402/setup`.

## 1.1.11

The Codex skill takes the x402 helper 1.1.11 (commit `3b088d391af3`), unchanged: the
paying code is the helper's at that commit, byte for byte.

- **A wait the agent asks for is kept.** When a signed answer to a payment asks for a
  wait, the helper waits that long before it presents the same payment again, while the
  payment can still be presented at the end of it; otherwise it goes on as if no wait had
  been asked.
- **An upload Codex cuts off goes on from its payment.** The place the payment bought is
  in the payment's record as soon as the paid answer is in hand. `retry-upload` on that
  record sends the file there, or gives the result of a file already stored, and never pays.
- **Two refunds with one answer are each offered to the wallet.** One the wallet does not
  take is saved with its own `import-refund` command. `import-refund` names each refund it
  took (`txid`, `also_taken_in`).
- **A transaction that was sent is named.** When the result of `execute-action` cannot be
  written out, stderr says that the transaction WAS SENT, its txid, and not to execute the
  action again; under `noSend`, that it was MADE AND NOT SENT. The exit code is 1.
- **Plainer words.** `retry-payment` on a saved refund's file names the command that takes
  it, and a refund link in a stop's message is said whole.
- **SKILL.md** tells Codex to let a quiet command run to its own end, to finish a cut-off
  upload with `retry-upload` on `<txid>.json`, and to run each `import-refund` command once.
- **A paid command has the time it needs.** Where Codex sets a time limit, it is 50 minutes,
  enough for the helper's long waits; where Codex hands the command back still
  running, it polls that session to the end and never starts the command again.
- **An `execute-action` is repeated only by your decision.** One that ended with no txid
  is treated as possibly sent, and you are asked to check the wallet first.
- **A cut-off upload's record is found** when nothing was printed: under
  `~/.x402/pending/`, then `~/.x402/closed/`.
- **The offline smoke** also runs an `execute-action` whose result nobody reads, against
  the stub wallet, and checks the exit code, both lines, the txid and the single action.

Records left by 1.1.7 to 1.1.10 in `~/.x402/` are read by 1.1.11. Update with
`git -C ~/.agents/skills/x402 pull --ff-only -q && ~/.agents/skills/x402/setup`.

## 1.1.10

The Codex skill takes the x402 helper 1.1.10 (commit `023d10e32477`), unchanged: the
paying code is the helper's at that commit, byte for byte.

- **A command Codex cuts off keeps its answer within reach.** `pay` and `retry-payment`
  close a payment's record only after the answer has been written. Cut off before that,
  the record stays open. Once the payment has been made, the `retry-payment` command `pay`
  printed (or the same `pay` again) goes on from that same payment and makes no new one.
  At an agent that answers what happened to a payment, you get the copy of the answer it
  kept.
- **A served call says it was served.** When the unused part of a payment comes back, as
  from a call priced on usage, `payment.state` is `delivered` and the message says how
  much: "The request was served, and 794 of the 889 sats paid came back as a refund".
  `refunded` is kept for a request that was not served.
- **An answer that cannot be written out is said plainly**, in two lines on stderr: that
  it could not be written, and the one command that asks for it and pays nothing more.
  The exit code is 1.
- **A paid answer whose refund the wallet did not take in is saved with that refund**
  until it has been written, and is given from the record. The refund stays saved, with
  its `import-refund` command, until the wallet takes it in.
- **SKILL.md is shorter.** It tells Codex how to read the outcome, what to run after a
  cut-off (for an upload, `retry-upload` on the record under `~/.x402/closed/`), and to
  run a command that asks again later, later. The rule never to pay again and the time
  limit are each said once.
- **The offline smoke** also runs a `pay` whose answer nobody reads, and checks the exit
  code, the command named, the open record and the single payment.

Records left by 1.1.7, 1.1.8 and 1.1.9 in `~/.x402/` are read by 1.1.10. Update with
`git -C ~/.agents/skills/x402 pull --ff-only -q && ~/.agents/skills/x402/setup`.

## 1.1.9

The Codex skill takes the x402 helper 1.1.9 (commit `e60afb563486`), unchanged: the
paying code is the helper's at that commit, byte for byte.

- **A paid call with no final answer now finds out what happened.** When the answer is
  lost, or the agent answers with a server error or a 409, the helper asks the agent
  what happened to that payment (`GET /payments/{txid}`, at an agent whose manifest names
  `capabilities.paymentStatus`). You get the paid answer, the job, or the refund,
  with no second payment. It asks for up to about ten minutes; then the record stays open
  and the stop names the `retry-payment` command that asks again later.
- **If the agent does not know the payment**, the helper presents the same payment
  again first, while the quote is open, then goes on asking. It never makes a new one.
- **A paid upload that does not finish is finished without paying again.** The stop names
  one command, `retry-upload <record>`: it sends the same file to the place already paid
  for, or gives the result of a file already stored. The same `upload` run again does so
  too. Results say when the hosting ends (`hostedUntil`).
- **A refund is taken in once.** A receipt an agent sends again is not offered again to a
  wallet that already took it in, and one whose first answer was lost is still imported.
- **Refunds still owed are on stdout** as `refund_links`, on an answer and on an error.
- **A paid answer that came back exits 0**, also when a refund beside it still waits for
  its `import-refund` command, which is named.
- **SKILL.md** tells Codex to let the helper finish asking, to run `retry-payment` if a
  call is cut off, to run the command a stop names (`retry-upload` among them), and to
  report `refund_links`.
- **The offline smoke** also runs `retry-upload` through the skill's command and checks
  that the wallet is not asked to pay.

Records left by 1.1.7 and 1.1.8 in `~/.x402/` are read by 1.1.9. Update with
`git -C ~/.agents/skills/x402 pull --ff-only -q && ~/.agents/skills/x402/setup`.

## 1.1.8

The Codex skill takes the x402 helper 1.1.8 (commit `8ba4419cf40e`), unchanged.

- **`pay` is once-only per unsettled request.** Run again for the same request (the same agent,
  method, path, query and body; for `upload`, the same file), `pay` takes up the earlier
  record: it presents the same payment while the quote is open, waits when the wallet may
  still be showing an approval, or stops with what to do. It never makes a second payment;
  `pay ... --pay-again` buys again, only when you decide to. A request already served
  or refunded is a new purchase: `pay` run again for it pays again.
- **A payment whose answer was lost is found and presented.** If the wallet pays but its
  answer never reaches the helper, the helper finds the payment in the wallet while the
  quote is open and presents that same payment, once. `retry-payment` does the same.
- **The wallet is waited on while the quote lives**, about five minutes instead of two,
  so an owner who approves late still gets the work; the helper says once that it is
  waiting for the wallet. Before it asks, `pay` prints the record's path and the exact
  `retry-payment` command that finishes it if the call is cut off.
- **The helper says what the wallet and the agent told it, what it did, and what to do
  next.** Every sentence about your money ends with the next step, which is what `pay`
  would do with that record now. An agent's own words are always quoted.
- **Results on stdout, the helper's voice on stderr.** stdout holds only the JSON (or
  the paid body as it came); what the helper says while it works is on stderr, one
  message a line. When a command stops with an error, its sentence is the JSON
  `message` on stdout, and may not also be on stderr. `cli.py`'s status line, headers and labels moved from stdout to stderr.
  `scripts/brc31_helpers.py` prints the same JSON as 1.1.7.
- **`retryable: true` is read on a 503 only.** On any other status the answer is read
  as its status says.
- **SKILL.md** tells Codex to read both stdout and stderr, to follow the helper's
  next-step sentence after a failed paid call, never to pay again on its own, and never
  to take the closing `--pay-again` offer, which is the user's to choose, as a cure for
  a failure.
- **The offline smoke** runs `pay` again for a request whose payment is held and checks
  that the wallet is not asked a second time.

Python 3.9 or later, as before; the wallet is `X402_WALLET_URL`, by default MetaNet
Client at `localhost:3321`. Records left by 1.1.7 in `~/.x402/` are read by 1.1.8.
Update with `git -C ~/.agents/skills/x402 pull --ff-only -q && ~/.agents/skills/x402/setup`.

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
