"""Generate one reply per SENSUS Bench v1 evaluation case from an OpenAI-compatible endpoint.

    python3 sample.py --model accounts/<you>/models/<your-model> --out replies.jsonl

Settings match the recorded evaluation: temperature 0, at most 900 output tokens, thinking off.
The endpoint defaults to Fireworks; the key is read from FIREWORKS_API_KEY (or --key-env).
A request is sent again (three tries in all) only when no answer arrived, on HTTP 429 or on a server error.
An answer that cannot be read, another HTTP error, a refused redirect or a request that cannot be addressed (a bad URL,
host, port or proxy setting) is recorded as an error row and not sent again.
Licensed under the MIT License (LICENSE-CODE).
"""
import argparse
import http.client
import json
import os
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


def call(url, key, body):
    return post(url, {"authorization": "Bearer " + key}, body)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--out", default="replies.jsonl")
    ap.add_argument("--eval", default="eval.jsonl")
    ap.add_argument("--url", default="https://api.fireworks.ai/inference/v1/chat/completions")
    ap.add_argument("--key-env", default="FIREWORKS_API_KEY")
    ap.add_argument("--max-tokens", type=int, default=900)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--keep-thinking", action="store_true", help="do not send reasoning_effort=none")
    a = ap.parse_args()
    key = os.environ[a.key_env]
    families = [json.loads(l) for l in open(a.eval, encoding="utf-8") if l.strip()]
    done = set()
    if os.path.exists(a.out):
        done = {json.loads(l)["id"] for l in open(a.out, encoding="utf-8") if l.strip()}

    def one(f):
        body = {"model": a.model, "messages": f["messages"], "temperature": 0, "max_tokens": a.max_tokens}
        if not a.keep_thinking:
            body["reasoning_effort"] = "none"
        last = "no answer"
        for attempt in range(3):
            try:
                d = call(a.url, key, body)
            except NoAnswer as err:
                last = str(err)[:200]
                time.sleep(3 * (attempt + 1))
                continue
            except Exception as err:  # noqa: BLE001
                return {"id": f["id"], "error": str(err)[:200]}
            try:
                return {"id": f["id"], "reply": d["choices"][0]["message"]["content"],
                        "finish_reason": d["choices"][0].get("finish_reason")}
            except (KeyError, IndexError, TypeError) as err:
                return {"id": f["id"], "error": "the endpoint answered without a reply: %r" % err}
        return {"id": f["id"], "error": last}

    todo = [f for f in families if f["id"] not in done]
    with open(a.out, "a", encoding="utf-8") as out, ThreadPoolExecutor(a.workers) as pool:
        for row in pool.map(one, todo):
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(row["id"], "error" if "error" in row else "ok", flush=True)


if __name__ == "__main__":
    main()
