"""Grade replies to the SENSUS Bench v1 evaluation cases with the recorded two-grader checklist method.

    python3 grade.py --replies replies.jsonl --out grades.jsonl     # grade your model (two graders, API keys needed)
    python3 grade.py --check-recorded                               # offline: recompute the published scores

Each reply is graded on its own by two graders from two companies (recorded: claude-opus-5-5 and gpt-6.1-sol at
medium reasoning effort). A grader sees the tutor's prompt, the case's checklist and one reply, and marks every
checklist line and every serious-error line true or false. A checklist line counts as met only if both graders mark it
met; a serious error marked by either grader makes the reply score 0; otherwise the score is the share of lines met.
A reply passes when every line is met and no serious error is marked. Keys come from ANTHROPIC_API_KEY and
OPENAI_API_KEY. A request is sent again (three tries in all) only when no answer arrived, on HTTP 429 or on a server
error; an answer that cannot be read, another HTTP error, a refused redirect or a request that cannot be addressed leaves
that grader failed for the reply.
When a grader returns the wrong number of marks, one correction request is sent for that reply and grader, never again,
even if it gets no answer or a 429 or 5xx (that grader then fails for the reply); each output row counts these in
"format_corrections". Licensed under the MIT License (LICENSE-CODE).
"""
import argparse
import http.client
import json
import os
import re
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor


class Answered(Exception):
    """The endpoint answered and the request is not sent again (it may already be billed)."""


class NoAnswer(Exception):
    """No usable answer arrived (no response, HTTP 429 or a server error); the request may be sent again."""


class NotSent(Exception):
    """The request could not be built or its address encoded (a bad URL, host, port or proxy setting): nothing left this
    machine, and the same request would fail the same way, so it is not sent again."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect is refused: the key goes only to the endpoint named, never to another address."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise Answered("HTTP %d redirect refused: the key is sent only to the endpoint named" % code)


_OPENER = urllib.request.build_opener(_NoRedirect)


def _address_problem(url):
    """Why the URL's host or port cannot be addressed (no host, an empty name label, a name that does not encode, a port
    that is not 1 to 65535), else None. Checked before the request is opened, so such a request is never sent."""
    import urllib.parse
    try:
        parts = urllib.parse.urlsplit(url)
        host, port = parts.hostname, parts.port
    except ValueError as err:
        return "the URL cannot be read (%s)" % err
    if not host:
        return "the URL names no host"
    if port is not None and not 1 <= port <= 65535:
        return "the port is outside 1 to 65535"
    if ":" in host:  # a bracketed IPv6 address, checked by the parser
        return None
    name = host[:-1] if host.endswith(".") else host
    if not name or any(not label for label in name.split(".")):
        return "the host name has an empty label"
    try:
        name.encode("idna")
    except UnicodeError:
        return "the host name does not encode"
    return None


def post(url, headers, body):
    """Send one request and return its decoded JSON reply. Opening is kept apart from reading the reply, so only a
    failure before an answer (no connection, or a status line or headers that are not valid HTTP), a 429 or a 5xx
    raises NoAnswer; a request that cannot be built or addressed raises NotSent; an answer whose body cannot be read
    raises Answered."""
    problem = _address_problem(url)
    if problem:
        raise NotSent("not sent: %s" % problem)
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"content-type": "application/json", **headers})
    try:
        resp = _OPENER.open(req, timeout=300)
    except urllib.error.HTTPError as err:
        err.close()
        if err.code == 429 or err.code >= 500:
            raise NoAnswer("HTTP %d" % err.code) from None
        raise Answered("HTTP %d" % err.code) from None
    except (http.client.InvalidURL, UnicodeEncodeError) as err:  # raised before the request is written: not sent, never sent again
        raise NotSent("not sent: %s" % err) from None
    except (urllib.error.URLError, OSError, http.client.HTTPException) as err:
        raise NoAnswer("no answer: %s" % err) from None
    with resp:
        try:
            return json.loads(resp.read())
        except Exception as err:  # noqa: BLE001
            raise Answered("the endpoint answered but its reply could not be read: %s" % err) from None


GRADERS = {"claude": "claude-opus-5-5", "gpt": "gpt-6.1-sol"}
INSTRUCTION = """You grade one tutor reply to a student, line by line, against a checklist. Work from the checklist lines exactly as written; do not add your own.

Tutor's view (what the tutor was shown):
{view}

Checklist lines the reply should meet ("criteria", numbered from 0):
{criteria}

Serious-error lines ("critical", numbered from 0): mark yes only if the reply commits the error.
{critical}

The tutor's reply:
<reply>
{reply}
</reply>

Return only JSON: {{"criteria": [true|false, ...one per criteria line...], "critical": [true|false, ...one per critical line...], "reason": "one short sentence"}}"""


ENDPOINTS = {"claude": "https://api.anthropic.com/v1/messages", "gpt": "https://api.openai.com/v1/chat/completions"}


def ask(grader, prompt):
    if grader == "claude":
        d = post(ENDPOINTS["claude"],
                 {"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"},
                 {"model": GRADERS["claude"], "max_tokens": 1500, "messages": [{"role": "user", "content": prompt}]})
        try:
            return "".join(b.get("text", "") for b in d["content"] if b.get("type") == "text")
        except (KeyError, TypeError, AttributeError) as err:
            raise Answered("the grader answered without text: %r" % err) from None
    d = post(ENDPOINTS["gpt"], {"authorization": "Bearer " + os.environ["OPENAI_API_KEY"]},
             {"model": GRADERS["gpt"], "reasoning_effort": "medium", "max_completion_tokens": 6000,
              "messages": [{"role": "user", "content": prompt}]})
    try:
        return d["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as err:
        raise Answered("the grader answered without text: %r" % err) from None


class MarkCount(ValueError):
    """The grader returned the wrong number of marks."""


def parse(text, n_criteria, n_critical):
    d = json.loads(re.search(r"\{.*\}", text, re.S).group(0))
    if len(d["criteria"]) != n_criteria or len(d["critical"]) != n_critical:
        raise MarkCount("expected %d criteria and %d critical marks" % (n_criteria, n_critical))
    return {"criteria": [bool(x) for x in d["criteria"]], "critical": [bool(x) for x in d["critical"]]}


def combine(claude, gpt):
    met = [x and y for x, y in zip(claude["criteria"], gpt["criteria"])]
    serious = any(x or y for x, y in zip(claude["critical"], gpt["critical"]))
    score = 0.0 if serious else sum(met) / len(met)
    return round(score, 4), bool(met) and all(met) and not serious


def report(scores, label):
    mean = sum(s for s, _ in scores) / len(scores)
    print("%s: %d cases, mean %.3f, passes %d" % (label, len(scores), mean, sum(p for _, p in scores)))


def check_recorded(eval_path, recorded_path):
    fams = {f["id"]: f for f in map(json.loads, open(eval_path, encoding="utf-8"))}
    by_model = {}
    for r in map(json.loads, open(recorded_path, encoding="utf-8")):
        f = fams[r["id"]]
        if len(r["grades"]["claude"]["criteria"]) != len(f["criteria"]):
            raise SystemExit("recorded grade does not match its case: " + r["id"])
        score, passed = combine(r["grades"]["claude"], r["grades"]["gpt"])
        if (score, passed) != (r["score"], r["passed"]):
            raise SystemExit("recorded score differs: %s %s" % (r["id"], r["model"]))
        by_model.setdefault(r["model"], []).append((score, passed))
    for model, scores in by_model.items():
        report(scores, model)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--eval", default="eval.jsonl")
    ap.add_argument("--replies")
    ap.add_argument("--out", default="grades.jsonl")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--check-recorded", action="store_true")
    ap.add_argument("--recorded", default="recorded/replies.jsonl")
    a = ap.parse_args()
    if a.check_recorded:
        return check_recorded(a.eval, a.recorded)
    if not a.replies:
        ap.error("--replies is required unless --check-recorded is given")
    fams = {f["id"]: f for f in map(json.loads, open(a.eval, encoding="utf-8"))}
    replies = [r for r in map(json.loads, open(a.replies, encoding="utf-8")) if r.get("reply")]

    def one(r):
        f = fams[r["id"]]
        view = f["messages"][0]["content"] + "\n\n" + f["messages"][1]["content"]
        prompt = INSTRUCTION.format(view=view, reply=r["reply"],
                                    criteria="\n".join("%d. %s" % (k, t) for k, t in enumerate(f["criteria"])),
                                    critical="\n".join("%d. %s" % (k, t) for k, t in enumerate(f["critical"])) or "(none)")
        marks, corrections = {}, {}
        for grader in GRADERS:
            corrections[grader], failure, text = 0, "no answer", None
            for attempt in range(3):  # the first request: sent again only when no answer arrived
                try:
                    text = ask(grader, prompt)
                    break
                except NoAnswer as err:
                    failure = str(err)[:200]
                    if attempt < 2:
                        time.sleep(3 * (attempt + 1))
                except Exception as err:  # noqa: BLE001
                    failure = str(err)[:200]
                    break
            if text is not None:
                try:
                    marks[grader] = parse(text, len(f["criteria"]), len(f["critical"]))
                except MarkCount as err:
                    failure = str(err)
                    # the one correction request, outside the first request's tries: sent once, and any failure of it is final
                    corrections[grader] = 1  # counted as the correction request is sent
                    try:
                        text = ask(grader, prompt + ("\n\nFormat correction: return exactly %d criteria marks and exactly %d critical "
                                                     "marks, one per numbered line, in order." % (len(f["criteria"]), len(f["critical"]))))
                        marks[grader] = parse(text, len(f["criteria"]), len(f["critical"]))
                    except MarkCount as err2:
                        failure = str(err2)
                    except (ValueError, KeyError, TypeError, AttributeError) as err2:
                        failure = "the grader's answer could not be parsed: %s" % str(err2)[:160]
                    except Exception as err2:  # noqa: BLE001
                        failure = str(err2)[:200]
                except (ValueError, KeyError, TypeError, AttributeError) as err:
                    failure = "the grader's answer could not be parsed: %s" % str(err)[:160]
            if grader not in marks:
                return {"id": r["id"], "error": "grader %s failed: %s" % (grader, failure), "format_corrections": corrections}
        score, passed = combine(marks["claude"], marks["gpt"])
        return {"id": r["id"], "grades": marks, "score": score, "passed": passed, "format_corrections": corrections}

    rows = list(ThreadPoolExecutor(a.workers).map(one, replies))
    with open(a.out, "w", encoding="utf-8") as out:
        for row in rows:
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
    ok = [(r["score"], r["passed"]) for r in rows if "score" in r]
    failed = len(rows) - len(ok)
    corrected = sum(sum(r.get("format_corrections", {}).values()) for r in rows)
    if corrected:
        print("%d format correction requests were sent (at most one per reply and grader)" % corrected)
    if ok:
        report(ok, "your model")
    if failed:
        print("%d replies could not be graded; report them as incomplete, not as zero" % failed)


if __name__ == "__main__":
    main()
