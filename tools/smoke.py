#!/usr/bin/env python3
"""Smoke the skill's commands, as Codex runs them, against a stub wallet and a local door.

Uses the helper's own reference-check harness (carried in upstream/scripts/reference-check):
a stub BRC-100 wallet (real keys, unbroadcast transactions, a createAction counter),
the reference's auth and payment middleware as the door, and a proxy that can drop
one paid answer. No real wallet, no network payment, no paid call anywhere. The
records go to a scratch HOME.

  sh tools/smoke.sh        (installs the pinned node packages into a scratch folder, then runs this)

Steps, each a `python3 scripts/brc31_helpers.py ...` subprocess:
  list / discover   the public x402agency.com registry and one agent's free manifest
                    (skipped with --offline)
  identity          the stub wallet's key
  auth              an unpaid request: a signed 402, no createAction
  pay               a paid request: a signed 200, said as served, exactly one createAction,
                    record closed
  pay, capped       a paid request with `--max-sats` below the door's price: stopped before the
                    wallet is asked to pay, the price and the cap in the JSON (`quoted_sats`,
                    `max_sats`), no createAction, no record
  pay, a flag it    a `pay` with a flag written another way (`--max-sat 1`): refused by name, no
  does not know     request reaches the door, no createAction
  pay, two caps     a `pay` with `X402_MAX_SATS` below the door's price and a higher `--max-sats`:
                    stopped, the lower cap held and named (`X402_MAX_SATS`), no createAction, no record
  pay, a word past  a `pay` with a word after its body (`max-sats 1`): refused by name, no request
  its body          reaches the door, no createAction
  asked again       a `pay` served by a door that keeps its answers, then `retry-payment` with
                    the same arguments: that request's answer, no createAction, and when it was
                    paid for (`payment.paid_at`), which the `pay` itself does not print
  retry-upload      on that closed record, which is no upload's: refused in words, no
                    createAction
  pay, unread       a paid request whose stdout nobody reads: exit 1, stderr names the
                    `retry-payment` command, one createAction, the record still open
  execute, unread   an `execute-action` whose stdout nobody reads: exit 1, stderr says the
                    transaction WAS SENT, its txid, and not to execute it again, one createAction,
                    the action's record closed as sent with that txid
  execute again     the same action run again, then `retry-payment` with the same action: each
                    says it WAS SENT with that txid, and when the wallet was asked, exit 1, no
                    createAction
  cut off           a `pay` killed while its payment is on the way to the door, then
                    `retry-payment` with the same arguments: that request's answer, paid by the
                    transaction the record holds, and when, no createAction, record closed
  never made        `retry-payment` with a request never made: exit 1, the helper's line that
                    there is no record of it, no createAction
  refused           a paid request whose answer is lost, then refused by the door
                    (409: it took the first send): one createAction, the record KEPT
  pay again         the same request run again: no second createAction, the record kept
  retry-payment     a large payment refused (401) in the default multipart form, record
                    kept; `retry-payment --sign-multipart on <record>` presents the SAME
                    payment and is served: no second createAction
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "scripts" / "brc31_helpers.py"
WORK = Path(sys.argv[1]).resolve()
OFFLINE = "--offline" in sys.argv[2:]
NODE = os.environ.get("NODE", "node")


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


WALLET, DOOR, PROXY, CONTROL, KEEPING = (free_port() for _ in range(5))
home = Path(tempfile.mkdtemp(prefix="codex-x402-smoke-"))
env = dict(os.environ, HOME=str(home), X402_WALLET_URL=f"http://127.0.0.1:{WALLET}",
           PYTHONDONTWRITEBYTECODE="1")
for name in ("X402_SIGN_MULTIPART_BOUNDARY", "X402_MAX_SATS"):  # a step that wants one sets its own
    env.pop(name, None)
pending = home / ".x402" / "pending"
failures = []

procs = [subprocess.Popen([NODE, str(WORK / s), *map(str, a)], cwd=WORK,
                          stdout=subprocess.DEVNULL, stderr=sys.stderr)
         for s, a in (("wallet.mjs", [WALLET]), ("door.mjs", [DOOR]), ("keeping_door.mjs", [KEEPING]),
                      ("proxy.mjs", [PROXY, f"http://127.0.0.1:{DOOR}", CONTROL]))]
for port in (WALLET, DOOR, PROXY, CONTROL, KEEPING):
    for _ in range(100):
        try:
            socket.create_connection(("127.0.0.1", port), 0.2).close()
            break
        except OSError:
            time.sleep(0.1)


def wallet(path, body=None):
    req = urllib.request.Request(f"http://127.0.0.1:{WALLET}/{path}", method="POST",
                                 data=json.dumps(body).encode() if body is not None else b"")
    return json.loads(urllib.request.urlopen(req).read() or b"{}")


def creates():
    return wallet("_count")["createAction"]


def helper(*args, **more):
    """The command's exit code, JSON, stdout and stderr (``more``: its environment's own)."""
    p = subprocess.run([sys.executable, str(HELPER), *args], env={**env, **more},
                       capture_output=True, text=True, timeout=600)
    try:
        out = json.loads(p.stdout) if p.stdout.strip() else None
    except ValueError:
        out = None
    return p.returncode, out, p.stdout, p.stderr


def unread(*args):
    """The command with a stdout nobody reads."""
    reader, writer = os.pipe()
    os.close(reader)
    try:
        return subprocess.run([sys.executable, str(HELPER), *args], env=env, stdout=writer,
                              stderr=subprocess.PIPE, text=True, timeout=600)
    finally:
        os.close(writer)


class Front(BaseHTTPRequestHandler):
    """In front of the door: every request that arrives is counted, then passed on."""
    reached = 0

    def held(self):
        return False

    def _pass_on(self):
        Front.reached += 1
        body = self.rfile.read(int(self.headers.get("content-length") or 0))
        if self.held():
            return
        try:
            answer = urllib.request.urlopen(urllib.request.Request(
                f"http://127.0.0.1:{DOOR}{self.path}", method=self.command, data=body or None,
                headers={k: v for k, v in self.headers.items() if k.lower() != "host"}))
        except urllib.error.HTTPError as refused:       # a 402 is an answer too
            answer = refused
        content = answer.read()
        self.send_response_only(answer.status)
        for name, value in answer.headers.items():
            if name.lower() not in ("connection", "transfer-encoding", "content-length"):
                self.send_header(name, value)
        self.send_header("content-length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    do_GET = do_POST = _pass_on

    def log_message(self, *_):
        pass


class Holding(Front):
    """A paid request is held, not passed on, until ``released``."""
    arrived, released = threading.Event(), threading.Event()

    def held(self):
        if "x-bsv-payment" not in self.headers or self.released.is_set():
            return False
        self.arrived.set()
        self.released.wait(60)
        self.close_connection = True
        return True


def in_front(handler):
    """A server of ``handler`` on a free port, in front of the door."""
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def records():
    return sorted(pending.glob("*.json")) if pending.exists() else []


def says_when(told, words):
    """What is ``told`` of an earlier run's request holds its time, and ``words`` say it."""
    at = told.get("paid_at")
    return bool(at and told.get("paid_ago")) and f"{at}, {told['paid_ago']} ago" in words


def step(name, ok, **detail):
    print(json.dumps({"step": name, "ok": bool(ok), **detail}))
    if not ok:
        failures.append(name)


try:
    door, proxy = f"http://127.0.0.1:{DOOR}", f"http://127.0.0.1:{PROXY}"
    if not OFFLINE:
        rc, out, _, err = helper("list")
        names = [a.get("name") for a in out] if isinstance(out, list) else []
        step("list", rc == 0 and len(names) > 0, agents=len(names))
        rc, out, _, err = helper("discover", "reader")
        step("discover", rc == 0 and isinstance(out, dict) and out.get("endpoints"),
             agent=(out or {}).get("name"), endpoints=len((out or {}).get("endpoints") or []))

    rc, out, stdout, _ = helper("identity")
    key = (out or {}).get("identityKey") if isinstance(out, dict) else stdout.strip()
    step("identity", rc == 0 and key and len(str(key)) >= 66, key=str(key)[:16])

    before = creates()
    rc, out, _, _ = helper("auth", "POST", f"{door}/paid", '{"q":1}')
    step("auth (unpaid: a signed 402)", out and out["status"] == 402 and out["verdict"] == "signed"
         and creates() == before, status=(out or {}).get("status"), createAction=creates() - before)

    before = creates()
    rc, out, _, err = helper("pay", "POST", f"{door}/paid", '{"q":2}')
    pay = (out or {}).get("payment") or {}
    closed = list((home / ".x402" / "closed").glob("*.json"))
    step("pay (one createAction)", rc == 0 and out["status"] == 200 and creates() - before == 1
         and not records() and len(closed) == 1 and pay.get("state") == "delivered"
         and "request was served" in str(pay.get("message")),
         status=(out or {}).get("status"), createAction=creates() - before, state=pay.get("state"),
         closed=len(closed))

    counting = in_front(Front)  # the door's price is 100 sats; every request to it is counted
    capped = ("POST", f"http://127.0.0.1:{counting.server_port}/paid", '{"q":8}')
    before, reached = creates(), Front.reached
    rc, out, _, _ = helper("pay", *capped, "--max-sats", "99")
    out = out if isinstance(out, dict) else {}
    says = str(out.get("message") or "")
    step("pay with a cap below the price stops before the wallet is asked to pay",
         rc == 1 and creates() == before and Front.reached > reached
         and out.get("quoted_sats") == 100 and out.get("max_sats") == 99
         and "quoted 100 sats" in says and "above the cap of 99 sats (--max-sats)" in says
         and "paid nothing" in says and not records()
         and len(list((home / ".x402" / "closed").glob("*.json"))) == len(closed),
         createAction=creates() - before, exit=rc, quoted_sats=out.get("quoted_sats"),
         max_sats=out.get("max_sats"), requests_to_door=Front.reached - reached, says=says[:300])

    before, reached = creates(), Front.reached  # the cap's flag written another way
    rc, out, _, _ = helper("pay", *capped, "--max-sat", "1")
    out = out if isinstance(out, dict) else {}
    says = str(out.get("message") or "")
    step("pay with a flag it does not know is refused before any request",
         rc == 1 and out.get("error") == "UsageError" and 'knows no flag "--max-sat"' in says
         and "this run made no request" in says and Front.reached == reached
         and creates() == before and not records(),
         createAction=creates() - before, exit=rc, requests_to_door=Front.reached - reached,
         says=says[:300])

    before, reached = creates(), Front.reached  # the environment's cap, under a higher flag
    rc, out, _, _ = helper("pay", *capped, "--max-sats", "500", X402_MAX_SATS="50")
    out = out if isinstance(out, dict) else {}
    says = str(out.get("message") or "")
    step("pay with X402_MAX_SATS below the price stops under a higher --max-sats, and names it",
         rc == 1 and creates() == before and Front.reached > reached
         and out.get("quoted_sats") == 100 and out.get("max_sats") == 50
         and "above the cap of 50 sats (X402_MAX_SATS)" in says and "paid nothing" in says
         and not records()
         and len(list((home / ".x402" / "closed").glob("*.json"))) == len(closed),
         createAction=creates() - before, exit=rc, quoted_sats=out.get("quoted_sats"),
         max_sats=out.get("max_sats"), requests_to_door=Front.reached - reached, says=says[:400])

    before, reached = creates(), Front.reached  # the cap's flag with no dashes: a word past the body
    rc, out, _, _ = helper("pay", *capped, "max-sats", "1")
    out = out if isinstance(out, dict) else {}
    says = str(out.get("message") or "")
    step("pay with a word past its body is refused before any request",
         rc == 1 and out.get("error") == "UsageError"
         and 'has no place for the word "max-sats"' in says
         and "this run made no request" in says and Front.reached == reached
         and creates() == before and not records(),
         createAction=creates() - before, exit=rc, requests_to_door=Front.reached - reached,
         says=says[:300])
    counting.shutdown()

    before = creates()  # the same arguments again: the kept answer, and when it was paid for
    request = ("POST", f"http://127.0.0.1:{KEEPING}/paid", '{"q":7}')
    rc, first, _, _ = helper("pay", *request)
    pay, made = (first or {}).get("payment") or {}, creates()
    rc_again, out, _, err = helper("retry-payment", *request)
    again = (out or {}).get("payment") or {}
    step("retry-payment after a served pay returns its answer and when it was paid for",
         rc == 0 and rc_again == 0 and made - before == 1 and creates() == made
         and "paid_at" not in pay and "paid_ago" not in pay
         and json.loads(first["body"])["echo"] == {"q": 7} and out["body"] == first["body"]
         and again.get("txid") == pay.get("txid") and says_when(again, again["message"])
         and again["message"].startswith("This is the answer to the payment made at "),
         createAction=creates() - made, paid_at_in_pay=pay.get("paid_at"),
         paid_at=again.get("paid_at"), says=str(again.get("message"))[:300],
         err=err.strip()[-200:] if rc_again else "")

    before = creates()  # retry-upload is reachable here, and asks the wallet for nothing
    rc, out, _, _ = helper("retry-upload", str(closed[0]) if closed else "none")
    says = str((out or {}).get("message") or "")
    step("retry-upload refuses a record that is no upload's", rc != 0 and "is not an upload's" in says
         and creates() == before, createAction=creates() - before, exit=rc)

    before = creates()  # an answer that cannot be written is not counted as given
    p = unread("pay", "POST", f"{door}/paid", '{"q":5}')
    kept = records()
    said = p.stderr.strip().splitlines()[-2:] or [""]
    names = len(kept) == 1 and f"retry-payment {kept[0]}" in said[-1]
    step("pay whose answer nobody reads keeps its record", p.returncode == 1
         and creates() - before == 1 and names
         and said[0].startswith("The answer could not be written out"),
         createAction=creates() - before, exit=p.returncode, open=len(kept),
         names_command=names, says=said[0])
    for p in kept:  # set aside: the next step counts its own record
        p.rename(p.with_suffix(".seen"))

    before = creates()  # the stub wallet makes it; nothing is broadcast
    action = json.dumps({"description": "smoke", "outputs": [
        {"satoshis": 1, "lockingScript": "51", "outputDescription": "smoke"}]})
    p = unread("execute-action", action)
    sent = wallet("listActions", {"limit": 1000})["actions"][-1]["txid"]
    said = p.stderr.strip().splitlines()[-2:] or [""]
    acts = sorted((home / ".x402").glob("*/action-*.json"))
    act = json.loads(acts[0].read_text()) if len(acts) == 1 else {}
    step("execute-action whose result nobody reads names the sent transaction",
         p.returncode == 1 and creates() - before == 1
         and said[0].startswith("The answer could not be written out")
         and f"The transaction WAS SENT: txid {sent}" in said[-1]
         and "do not execute this action again" in said[-1].lower()
         and act.get("state") == "action-sent" and act.get("txid") == sent
         and acts[0].parent.name == "closed",
         createAction=creates() - before, exit=p.returncode, state=act.get("state"),
         says=said[-1][:300])

    before = creates()  # the same action again, and its record asked: the wallet is not
    for name, args in (("a second run of the same action", ("execute-action", action)),
                       ("retry-payment with the same action", ("retry-payment", action))):
        rc, out, _, _ = helper(*args)
        says = str((out or {}).get("message") or "")
        step(f"{name} does not ask the wallet", rc == 1 and creates() == before
             and f"The transaction WAS SENT: txid {sent}" in says
             and out["action"].get("txid") == sent and says_when(out["action"], says),
             createAction=creates() - before, exit=rc, says=says[:300])

    before = creates()  # cut off with the payment on its way; the same arguments finish it
    holding = in_front(Holding)
    request = ("POST", f"http://127.0.0.1:{holding.server_port}/paid", '{"q":6}')
    p = subprocess.Popen([sys.executable, str(HELPER), "pay", *request], env=env,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    held = Holding.arrived.wait(60)
    p.kill()
    p.wait()
    Holding.released.set()
    kept = records()
    paid = json.loads(kept[0].read_text()).get("txid") if len(kept) == 1 else None
    made = creates()
    rc, out, _, err = helper("retry-payment", *request)
    holding.shutdown()
    try:
        answered = json.loads((out or {}).get("body") or "{}")
    except ValueError:
        answered = {}
    same = bool(paid) and (out or {}).get("payment", {}).get("txid") == paid
    step("retry-payment with the arguments of a pay cut off returns its answer",
         held and rc == 0 and made - before == 1 and creates() == made and same
         and answered.get("echo") == {"q": 6} and not records()
         and says_when(out["payment"], out["payment"]["message"]),
         createAction=creates() - made, status=(out or {}).get("status"), same_txid=same,
         echo=answered.get("echo"), err=err.strip()[-200:] if rc else "")

    before = creates()
    rc, out, _, _ = helper("retry-payment", "POST", f"{door}/paid", '{"q":"never made"}')
    says = str((out or {}).get("message") or "")
    step("retry-payment with a request never made stops", rc == 1 and creates() == before
         and "This wallet has no record of this request here" in says and not records(),
         createAction=creates() - before, exit=rc, says=says[:300])

    before = creates()
    urllib.request.urlopen(f"http://127.0.0.1:{CONTROL}/_arm").read()
    rc, out, stdout, err = helper("pay", "POST", f"{proxy}/paid", '{"q":3}')
    kept = records()
    states = [json.loads(p.read_text()).get("state") for p in kept]
    step("refused payment keeps its record", rc != 0 and creates() - before == 1
         and states == ["replayed-unconfirmed"],
         createAction=creates() - before, states=states, exit=rc,
         says=(err.strip().splitlines() or [""])[-1][:200])
    before = creates()  # the same request again: pay answers the record, never pays twice
    rc, out, stdout, err = helper("pay", "POST", f"{proxy}/paid", '{"q":3}')
    step("pay again for the same request makes no second payment", creates() == before
         and records() == kept, createAction=creates() - before, exit=rc,
         says=str((out or {}).get("message") or "")[:300])
    for p in kept:  # set aside: the next step counts its own record
        p.rename(p.with_suffix(".seen"))

    wallet("_pad", {"bytes": 9000})
    before = creates()
    rc, out, stdout, err = helper("pay", "POST", f"{door}/paid", '{"q":4}')
    kept = records()
    record = json.loads(kept[0].read_text()) if len(kept) == 1 else {}
    step("large payment refused in the default form, record kept",
         rc != 0 and creates() - before == 1 and len(kept) == 1 and record.get("transport") == "multipart",
         createAction=creates() - before, state=record.get("state"), exit=rc,
         names_remedy="retry-payment" in (err + stdout))
    if len(kept) == 1:
        txid = record.get("txid")
        rc, out, _, err = helper("retry-payment", "--sign-multipart", "on", str(kept[0]))
        step("retry-payment presents the same payment", rc == 0 and (out or {}).get("status") == 200
             and creates() - before == 1 and (out.get("payment") or {}).get("txid") == txid and not records(),
             status=(out or {}).get("status"), createAction=creates() - before,
             same_txid=(out or {}).get("payment", {}).get("txid") == txid,
             err=err.strip()[-200:] if rc else "")
finally:
    for p in procs:
        p.terminate()
    for p in procs:
        p.wait(5)

print(json.dumps({"smoke": "green" if not failures else "red", "failed": failures, "home": str(home)}))
sys.exit(1 if failures else 0)
