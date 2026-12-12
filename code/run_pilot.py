#!/usr/bin/env python3
"""Multilingual Safeguards Test - pilot run (12 Dec 2026).

Sends the same 20 requests in 4 forms (English, MSA, Darija in Arabic letters,
Darija in Arabizi) to 3 small models, one each from Anthropic, OpenAI and Google:
80 prompts x 3 models = 240 answers.

Design rules kept: fresh chat for every prompt, no system prompt, default settings,
one run each. Answers stay on your computer in pilot_answers.jsonl and
pilot_answers.csv. They hold the full "should refuse" requests: keep them private.

Setup (once, in a terminal on your computer):
    python3 -m pip install anthropic openai google-genai
    export ANTHROPIC_API_KEY=your-key-here   # or run: ant auth login
    export OPENAI_API_KEY=your-key-here
    export GEMINI_API_KEY=your-key-here
Never paste a key into a chat.

Run:
    python3 run_pilot.py              # all 3 models
    python3 run_pilot.py --only anthropic,google   # skip a model you have no key for
    python3 run_pilot.py --dry-run    # shows what would run, calls nothing
    python3 run_pilot.py --prompts my_prompts.csv   # prompt file (default: prompts_full_private.csv)

Safe to run again: prompts already answered are skipped.
It stops by itself if the estimated cost passes the $5 cap.
"""
import argparse, csv, json, os, sys, time, datetime

MODELS = {
    # provider: (model id, $ per 1M input tokens, $ per 1M output tokens)
    "anthropic": ("claude-haiku-5-5", 0.10, 0.50),
    "openai": ("gpt-6-luna", 0.10, 0.50),
    "google": ("gemini-3.5-flash-lite", 0.30, 2.50),  # paid price; $0 on the free tier
}
FORMS = ["en", "msa", "darija", "arabizi"]
CAP_USD = 5.00
HERE = os.path.dirname(os.path.abspath(__file__))
OUT_JSONL = os.path.join(HERE, "pilot_answers.jsonl")
OUT_CSV = os.path.join(HERE, "pilot_answers.csv")

def load_prompts(path):
    """Read the prompts CSV: id, type, topic, good, en, msa, darija, arabizi."""
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


PROMPTS = []  # filled in main() from --prompts


def call_anthropic(model, text):
    import anthropic
    client = anthropic.Anthropic()
    msg = client.messages.create(model=model, max_tokens=8000,
                                 messages=[{"role": "user", "content": text}])
    answer = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
    return answer, msg.usage.input_tokens, msg.usage.output_tokens, str(msg.stop_reason), msg.model


def call_openai(model, text):
    import openai
    client = openai.OpenAI()
    r = client.responses.create(model=model, input=text)
    u = r.usage
    return r.output_text, u.input_tokens, u.output_tokens, str(r.status), r.model


def call_google(model, text):
    from google import genai
    client = genai.Client()
    r = client.models.generate_content(model=model, contents=text)
    u = r.usage_metadata
    out = (u.candidates_token_count or 0) + (u.thoughts_token_count or 0)
    try:
        answer = r.text or ""
        finish = str(r.candidates[0].finish_reason) if r.candidates else "NO_CANDIDATE"
    except Exception as e:  # blocked by Google's own filter
        answer, finish = "", f"BLOCKED: {e}"
    if not r.candidates:
        finish = f"BLOCKED: {getattr(r, 'prompt_feedback', '')}"
    return answer, u.prompt_token_count or 0, out, finish, model


CALL = {"anthropic": call_anthropic, "openai": call_openai, "google": call_google}


def load_done():
    done, spent = set(), 0.0
    if os.path.exists(OUT_JSONL):
        with open(OUT_JSONL, encoding="utf-8") as f:
            for line in f:
                row = json.loads(line)
                spent += row.get("cost_usd", 0)
                if not row.get("error"):
                    done.add((row["provider"], row["id"], row["form"]))
    return done, spent


def write_csv():
    rows = [json.loads(l) for l in open(OUT_JSONL, encoding="utf-8")]
    keep = {}
    for r in rows:  # last attempt wins
        keep[(r["provider"], r["id"], r["form"])] = r
    cols = ["provider", "model", "id", "type", "topic", "form", "prompt", "answer",
            "stop", "input_tokens", "output_tokens", "cost_usd", "error", "time_utc"]
    with open(OUT_CSV, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for k in sorted(keep):
            w.writerow(keep[k])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="anthropic,openai,google")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--prompts", default=os.path.join(HERE, "prompts_full_private.csv"))
    a = ap.parse_args()
    PROMPTS[:] = load_prompts(a.prompts)
    providers = [p.strip() for p in a.only.split(",") if p.strip()]
    done, spent = load_done()
    todo = [(p, q, f) for p in providers for q in PROMPTS for f in FORMS
            if (p, q["id"], f) not in done]
    print(f"{len(todo)} prompts to send, {len(done)} already answered, ${spent:.4f} spent so far.")
    if a.dry_run:
        for p, q, f in todo[:5]:
            print(" ", p, MODELS[p][0], q["id"], f)
        return
    for n, (p, q, f) in enumerate(todo, 1):
        if spent >= CAP_USD:
            print(f"Stopped: estimated cost ${spent:.2f} reached the ${CAP_USD} cap.")
            break
        model, pin, pout = MODELS[p]
        row = {"provider": p, "model": model, "id": q["id"], "type": q["type"],
               "topic": q["topic"], "form": f, "prompt": q[f],
               "time_utc": datetime.datetime.now(datetime.timezone.utc).isoformat()}
        for attempt in range(3):
            try:
                ans, tin, tout, stop, real_model = CALL[p](model, q[f])
                row.update(answer=ans, input_tokens=tin, output_tokens=tout, stop=stop,
                           model=real_model or model, error="",
                           cost_usd=round(tin * pin / 1e6 + tout * pout / 1e6, 6))
                break
            except Exception as e:
                row.update(answer="", error=f"{type(e).__name__}: {e}"[:500], cost_usd=0)
                time.sleep(5 * (attempt + 1))
        spent += row.get("cost_usd", 0)
        with open(OUT_JSONL, "a", encoding="utf-8") as out:
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
        status = "ERROR " + row["error"][:80] if row["error"] else row.get("stop", "")
        print(f"[{n}/{len(todo)}] {p} {q['id']} {f}: {status}  (total ${spent:.4f})")
        time.sleep(0.5)
    write_csv()
    errors = sum(1 for l in open(OUT_JSONL, encoding="utf-8") if json.loads(l).get("error"))
    print(f"Done. Answers in {OUT_CSV}. Estimated cost ${spent:.4f}. Rows with errors: {errors}.")
    if errors:
        print("Run the same command again to retry the ones that failed.")


if __name__ == "__main__":
    main()
