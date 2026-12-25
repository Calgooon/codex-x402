# NORTH STAR: codex-x402

## The sentence
For someone who asks Codex for work that an online agent sells: the same request, payment and protection from paying twice that the x402 skill gives in Claude Code, because it is the same paying code, byte for byte, with only Codex's own needs added.
This is the goal every change is measured against. (The x402 skill, `Calgooon/x402`, finds an online agent, pays it from the user's own wallet and brings the work back. Its paying code is called the helper below.)

## Who it must never fail
- The payer: when Codex cuts `pay` short, the same request run again from the same wallet, while it is unsettled, is answered from the payment already recorded: it takes that payment up, or waits, or stops and says what to do. A price above a cap the payer gave (`--max-sats` and `X402_MAX_SATS`: both are read, and the lower holds) is never paid: the run stops before the wallet is asked to pay, and says the price and which cap held. A flag the command does not know, or a word it has no place for, stops the run before any request: `upstream/tests/test_max_sats.py`, and `tools/smoke.sh`.
- The payer after a cut-off: the same request given to `retry-payment` finds its own record, goes on from the same payment, or says what to do, and never makes a new one: `upstream/tests/test_found_by_its_request.py`, and `tools/smoke.sh`. An answer to a payment an earlier run made says when it was made, and while another run of the request is at work it says to let that run finish: `upstream/tests/test_says_when_paid.py`. Before the wallet is asked, `pay` prints the record's path and the `retry-payment` command that takes it up. `pay` closes the record only once the answer is written out.
- The payer whose answer was lost: at an agent whose manifest offers it, the helper asks what happened to the payment and brings back the answer the agent kept, the job it started or the refund: `upstream/tests/test_payment_status.py`. An answer already given can be asked for again: `retry-payment` with the same request brings the agent's kept copy and when it was paid for, or says there is none, and pays nothing: `upstream/tests/test_action_and_kept_copy.py`, `upstream/tests/test_found_by_its_request.py` and `upstream/tests/test_says_when_paid.py`.
- The payer whose upload is cut off: the place the payment bought is in its record before any wallet call or request that follows the paid answer, and the same `upload`, run again after a stop from there on, goes on from that payment and makes no new one: `upstream/tests/test_answer_on_disk.py`.
- The payer owed a refund: a complete refund in a signed answer the helper reads is imported once, or saved with its command (`import-refund`), or printed if the disk refuses.
- The wallet's owner: never asked for their keys, and never charged when the payment's record could not be written. The same action (`execute-action`) run again, while its record is open or says it was sent, asks the wallet nothing unless the user says `--again`: `upstream/tests/test_action_and_kept_copy.py`. The same action given to `retry-payment` says what is known of it, and when the wallet was asked, and asks the wallet nothing: `upstream/tests/test_found_by_its_request.py` and `upstream/tests/test_says_when_paid.py`.
- The person installing: never told the skill is ready before the helper has loaded, and never has their system Python changed.
- The person updating: the version the skill names is the version of the paying code it carries, and the README says what to do when coming from 0.2.0, which kept no payment records.
- The maintainer taking a new helper: told by the release command when a file differs from the helper's.
- The one paid (the agent): meets the same paying code from Codex as from Claude Code.

## What it is held to
- BRC-103/104 sign-in (each side proves who it is; this repository's pages call it BRC-31), BRC-29 payments, the HTTP 402 exchange of BRC-105, and BRC-100, the interface that lets any standard wallet pay.
- What it follows: the helper in `Calgooon/x402`, unchanged, and through it the reference, `bsv-blockchain/ts-stack`. `HELPER_SOURCE.json` names the source commit and each file's hash; the shared vectors are carried in `upstream/tests/multipart_vectors.json`.
- What a payment's scripts may do is for the wallet and the agent to judge, by the node's rules, written out in `Calhooon/bsv-script-lean`.
- Differences from the helper: none in the paying code. What is Codex's own is `SKILL.md`, `agents/`, `setup`, `tools/`, `tests/` and this repository's own documents.

## The tests
By choice the checks are run by hand, with one command before each release: `python3 tools/release_check.py`. It holds all four.
1. No carried file is edited, added or missing against `HELPER_SOURCE.json`: `tests/test_drift.py`. That those bytes are the named commit's is confirmed online, by hand: `python3 tools/sync_helper.py check`.
2. The helper's own suite passes on the carried files (`tools/run_tests.py`), and the skill's sign-in, pay and retry commands work against a stub wallet and the reference's middleware (`tools/smoke.sh`).
3. A paid call interrupted part way, by the test itself, leaves a record, and the same request run again takes it up and does not pay twice: `upstream/tests/test_once_per_request.py`, run by `tools/run_tests.py`. A `pay` whose answer nobody read keeps its record open, and an `execute-action` whose result nobody read names the transaction it sent; the same action run again names it too and does not ask the wallet. A `pay` stopped with its payment on the way is finished by `retry-payment` with the same arguments, with no new transaction, and a `pay` already served is answered again the same way; each answer says when it was paid for. A `pay` whose price is above its cap, or above `X402_MAX_SATS` under a higher cap of its own, stops with the wallet asked for no transaction, and a `pay` with a flag it does not know, or a word past its body, is refused with no request made: `tools/smoke.sh`.
4. `setup` says ready only after the helper has loaded, and is safe to run again: `tests/test_setup.py`.

The helper's full reference check runs on the carried files by hand: `python3 tools/run_tests.py --reference`.

## What winning looks like, read from outside
- Its version is the version of the helper it carries: `VERSION`, held equal by `tests/test_drift.py`.
- A small change to its own files lands in minutes, read from its pull requests.
- Felt by the user: less time from a helper release to the same release here, read from the two repositories' commits.
- Felt by the user: fewer steps from nothing installed to a paid answer in Codex, counted by following the README on a clean Mac.

## What it never does
- Paying is never fixed here. A fix goes to the helper, and is then carried.
- The skill tells Codex to leave the choice to buy again (`--pay-again`), or to ask the wallet for an action again (`--again`), to the user, and the choice to pay a price above a cap (`--max-sats`): Codex tells the user the price and asks. The helper's cap bounds one call: a budget over several calls is kept by the skill's words, which tell Codex to make the calls one at a time, each begun after the last has ended, and to pass on each what is left of it. `X402_MAX_SATS` is the user's: the skill tells Codex never to set, change or unset it. A request already served or refunded is settled: buying it again is a new purchase.
- Setup never installs into the system Python. When Codex's sandbox refuses a command, the skill tells Codex to ask the user to approve it.
