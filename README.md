# x402: Codex skill for BSV micropayments

Pay AI agents with Bitcoin (BSV) from inside [Codex CLI](https://github.com/openai/codex):
generate images and video, transcribe audio, research X/Twitter, read web pages,
host files, from the [x402agency.com](https://x402agency.com) directory.

Version 1.1.6. This skill runs the [x402 helper](https://github.com/Calgooon/x402)'s
own code, unchanged, so it behaves exactly as the helper 1.1.6 does. This release
pays once per request: the payment is recorded before the wallet is asked, and a
lost answer is presented again with the same payment.

## Install

Needs git, Python 3.10 or later (`setup` finds one; if none is installed it says how to get one),
and a BRC-100 wallet (below). Two commands:

```bash
git clone https://github.com/Calgooon/codex-x402.git ~/.agents/skills/x402
~/.agents/skills/x402/setup
```

`setup` puts the helper's one package, `requests`, into a virtual environment inside
the skill folder (`.venv`, ignored by git), so nothing is installed into the system
Python and the "externally managed environment" refusal (PEP 668) does not arise.
It uses the newest Python 3.10 or later it can find (`python3`, then `python3.14` down to
`python3.10`, then the usual Homebrew folders); macOS's own `python3` is 3.9, too old for
the helper. It is safe to run again, works offline once set up (it says it could not check
for updates), and says the skill is ready only after the helper has imported in that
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
payments, so 1.1.6 has nothing to resume from it and `retry-payment` cannot act on
a 0.2.0 payment. If a 0.2.0 request ended without an answer, look at the recent
actions in your wallet before asking for that work again. From 1.1.6 on, every
payment is recorded in `~/.x402/pending/` before the wallet is called. Sessions
cached by 0.2.0 are not read by 1.1.6 (it keys them per server and wallet); the
first call to each agent signs in afresh.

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

A paid call can take minutes (a video, a long chat answer). The skill tells Codex to give
`pay` a long timeout, and after a call that was cut off to run `retry-payment`, which
presents the same payment again and never pays a second time.

Then ask:

```
> what x402 agents are available?
> generate an image of a mountain sunset
> read https://example.com as markdown
> transcribe meeting.wav
```

## Manual check

```bash
cd ~/.agents/skills/x402
.venv/bin/python scripts/brc31_helpers.py list
.venv/bin/python scripts/brc31_helpers.py identity       # the wallet must be running
.venv/bin/python scripts/brc31_helpers.py discover reader
cat VERSION
```

## Commands

`list`, `discover`, `auth`, `pay`, `retry-payment`, `import-refund`, `upload`,
`identity`, `execute-action`, `session`: see [SKILL.md](SKILL.md). If `pay` names a
saved payment and a `retry-payment` command, run that command; it presents the same
payment again and never makes a new one.

## How this skill stays in step with the helper

One implementation of paying: the helper's. This repository carries, byte for byte,
the helper's `skills/x402/lib/`, `scripts/brc31_helpers.py`, `cli.py` and
`requirements.txt` (at `lib/`, `scripts/`, `cli.py`, `requirements.txt` here), and
under `upstream/` the helper's tests, the documents they read, its reference-check
harness and its license. `HELPER_SOURCE.json` names the helper commit and the SHA-256
of every carried file. What is Codex's own: `SKILL.md`, this README, `CHANGELOG.md`,
`agents/openai.yaml` and `tools/`.

```bash
python3 tools/sync_helper.py verify      # offline: no carried byte has changed
python3 tools/sync_helper.py check       # online: the carried bytes are the recorded commit's
python3 tools/sync_helper.py refresh <commit>   # take a new helper release (commit, tag or branch)
python3 tools/run_tests.py               # drift check, this skill's tests, the helper's own suite
python3 tools/run_tests.py --reference   # plus the helper's reference check (node 22)
sh tools/smoke.sh                        # the skill's commands against a stub wallet and a local door
```

The tests need `requests` and `pytest` (`.venv/bin/pip install pytest`).
A carried file edited here, added to a carried folder, or missing fails
`tests/test_drift.py`; a fix to paying belongs in the helper, then `refresh`.

## License

Apache 2.0 for this repository's own files. The carried helper code is MIT
(`upstream/LICENSE`).
