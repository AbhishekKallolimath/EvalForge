"""EvalForge v0.1: block a prompt or model change that makes answers worse.

  python evalforge.py baseline --prompt prompt.txt
  python evalforge.py check    --prompt bad_prompt.txt
Exit codes: 0 = PASS or WARN, 1 = BLOCK, 2 = could not run.
"""
import argparse, hashlib, json, random, re, sys, urllib.request
from pathlib import Path


def ask(url, model, system, prompt):
    body = {"model": model, "stream": False,
            "options": {"temperature": 0, "seed": 42},
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": prompt}]}
    req = urllib.request.Request(url + "/api/chat", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.load(r)["message"]["content"]


def contains(answer, term):
    # Whole-word match, so "7" does not match "17"
    return re.search(rf"(?<!\w){re.escape(term)}(?!\w)", answer, re.I) is not None


def passed(case, answer):
    return (all(contains(answer, t) for t in case.get("must_include", [])) and
            not any(contains(answer, t) for t in case.get("must_not_include", [])))


def run_suite(args):
    cases = [json.loads(line) for line in
             Path(args.cases).read_text(encoding="utf-8").splitlines() if line.strip()]
    if not cases:
        raise ValueError("no test cases found")
    system = Path(args.prompt).read_text(encoding="utf-8")
    results = {}
    for c in cases:
        answer = ask(args.url, args.model, system, c["prompt"])
        results[c["id"]] = {"score": int(passed(c, answer)), "answer": answer}
        print(("ok   " if results[c["id"]]["score"] else "FAIL ") + c["id"])
    digest = hashlib.sha256(json.dumps(cases, sort_keys=True).encode()).hexdigest()
    return {"cases_hash": digest, "model": args.model, "results": results}


def upper_bound(deltas, rounds=5000):
    """One-sided 95% upper bound of the mean change (bootstrap)."""
    rng = random.Random(0)
    n = len(deltas)
    means = sorted(sum(rng.choices(deltas, k=n)) / n for _ in range(rounds))
    return means[int(0.95 * rounds)]


def gate(base, new, max_drop):
    if base["cases_hash"] != new["cases_hash"]:
        raise ValueError("test cases changed; record a new baseline")
    ids = list(base["results"])
    deltas = [new["results"][i]["score"] - base["results"][i]["score"] for i in ids]
    delta = sum(deltas) / len(deltas)
    high = upper_bound(deltas)
    if delta >= -max_drop:
        decision = "PASS"
    else:  # block only when we are fairly sure the drop is real
        decision = "BLOCK" if high < 0 else "WARN"
    broke = [i for i, d in zip(ids, deltas) if d < 0]
    return decision, delta, high, broke


def main():
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["baseline", "check"])
    p.add_argument("--prompt", default="prompt.txt")
    p.add_argument("--cases", default="cases.jsonl")
    p.add_argument("--baseline", default="baseline.json")
    p.add_argument("--model", default="qwen2.5:3b")
    p.add_argument("--url", default="http://localhost:11434")
    p.add_argument("--max-drop", type=float, default=0.05)
    args = p.parse_args()
    try:
        run = run_suite(args)
        score = sum(r["score"] for r in run["results"].values()) / len(run["results"])
        if args.command == "baseline":
            Path(args.baseline).write_text(json.dumps(run, indent=2), encoding="utf-8")
            print(f"\nBaseline saved. Score {score:.0%}")
            return 0
        base = json.loads(Path(args.baseline).read_text(encoding="utf-8"))
        decision, delta, high, broke = gate(base, run, args.max_drop)
        Path("last_run.json").write_text(json.dumps(run, indent=2), encoding="utf-8")
    except (OSError, ValueError, KeyError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2
    print(f"\nScore {score:.0%}, change {delta:+.0%}, 95% upper bound {high:+.0%}")
    if broke:
        print("Newly failing:", ", ".join(broke))
    print("Decision:", decision)
    return 1 if decision == "BLOCK" else 0


if __name__ == "__main__":
    sys.exit(main())
