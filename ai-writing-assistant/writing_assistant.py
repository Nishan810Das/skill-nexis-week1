#!/usr/bin/env python3
"""AI Writing Assistant (Skill Nexis, Generative AI & LLMs, Week 1 mini project).

Uses the Gemini API with a different prompt template for each task:
blog writing, email drafting, code explanation and social media posts.
You can control the temperature and choose the output format
(markdown, plain text or JSON).

Setup:
    pip install google-genai
    export GEMINI_API_KEY="your-key"        (Windows: set GEMINI_API_KEY=your-key)

Examples:
    python writing_assistant.py blog --topic "Why sleep matters" --tone friendly --temperature creative
    python writing_assistant.py email --purpose "ask for a deadline extension" --recipient "my professor"
    python writing_assistant.py code --file my_script.py --level beginner
    python writing_assistant.py social --topic "launching my first Python project" --platform linkedin
    python writing_assistant.py demo        # runs every template and saves sample_outputs.md
    python writing_assistant.py             # interactive menu
"""
import argparse
import json
import os
import re
import sys
import time

# Errors that mean "try again" or "try another model"
NOT_FOUND_HINTS = ("404", "not found", "not_found")
BUSY_HINTS = ("503", "unavailable", "overloaded", "high demand")
RETRIES = 3          # tries per model when it is busy
RETRY_DELAY = 3      # seconds, multiplied by the attempt number

# The free-tier model names change often, so several are tried in order.
# Set GEMINI_MODEL to use a specific one.
DEFAULT_MODELS = ["gemini-3.5-flash-lite", "gemini-3.6-flash", "gemini-2.5-flash-lite"]

PRESETS = {"precise": 0.2, "balanced": 0.7, "creative": 1.2}
MIN_TEMP, MAX_TEMP = 0.0, 2.0
FORMATS = ["markdown", "plain", "json"]
SOCIAL_LIMITS = {"twitter": 280, "linkedin": 3000, "instagram": 2200}

# ----------------------------------------------------------------------------
# Prompt templates. A field whose default is None is required.
# ----------------------------------------------------------------------------
TEMPLATES = {
    "blog": {
        "system": (
            "You are an experienced blog writer. You write clear, engaging posts with a "
            "strong hook, well organised sections and a useful ending. You never invent "
            "statistics or quotes."
        ),
        "fields": {"topic": None, "tone": "friendly", "audience": "general readers", "words": "500"},
        "prompt": (
            "Write a blog post about: {topic}\n"
            "Tone: {tone}\n"
            "Audience: {audience}\n"
            "Target length: about {words} words.\n"
            "Include a catchy title, a short introduction, 3 to 4 sections with subheadings "
            "and a brief conclusion."
        ),
        "json_keys": "title, introduction, sections (a list of objects with heading and body), conclusion",
    },
    "email": {
        "system": (
            "You are a professional communication assistant. You write emails that are "
            "clear, polite and to the point, with an appropriate subject line."
        ),
        "fields": {"purpose": None, "recipient": "the recipient", "tone": "professional", "points": ""},
        "prompt": (
            "Draft an email.\n"
            "Purpose: {purpose}\n"
            "Recipient: {recipient}\n"
            "Tone: {tone}\n"
            "Key points to include: {points}\n"
            "Include a subject line, a greeting, a short body and a polite closing. "
            "Use [Your Name] as the sender placeholder."
        ),
        "json_keys": "subject, greeting, body, closing",
    },
    "code": {
        "system": (
            "You are a patient programming teacher. You explain code accurately and in "
            "simple language, and you only describe what the code actually does."
        ),
        "fields": {"code": None, "language": "the language of the code", "level": "beginner"},
        "prompt": (
            "Explain the following {language} code for a {level}.\n"
            "Start with a one-sentence summary, then explain it step by step, list the key "
            "concepts used, and finish with one or two possible improvements.\n\n"
            "CODE:\n{code}"
        ),
        "json_keys": "summary, step_by_step (a list of strings), concepts (a list of strings), possible_improvements (a list of strings)",
    },
    "social": {
        "system": (
            "You are a social media copywriter. You write short, engaging posts that fit "
            "the platform and match the requested tone."
        ),
        "fields": {"topic": None, "platform": "linkedin", "tone": "enthusiastic", "hashtags": "3"},
        "prompt": (
            "Write one {platform} post about: {topic}\n"
            "Tone: {tone}\n"
            "Add {hashtags} relevant hashtags at the end.\n"
            "Follow the usual style and length of {platform}."
        ),
        "json_keys": "post, hashtags (a list of strings)",
    },
}

FORMAT_RULES = {
    "markdown": "Format the answer in Markdown: use # for the title, ## for section headings and bullet lists where useful.",
    "plain": ("Use plain text only. Do not use Markdown formatting: no # headings, no *, _ or backticks. "
              "Hashtags that start with # are allowed when hashtags are requested."),
    "json": "Return ONLY valid JSON, with no code fences and no extra text, using exactly these keys: {keys}.",
}


# ----------------------------------------------------------------------------
# Core logic (no network calls here, so it is easy to test)
# ----------------------------------------------------------------------------
def parse_temperature(value):
    """Accept a preset name (precise, balanced, creative) or a number from 0 to 2."""
    if isinstance(value, str) and value.lower() in PRESETS:
        return PRESETS[value.lower()]
    try:
        t = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"Temperature must be a number from {MIN_TEMP} to {MAX_TEMP} "
                         f"or one of {list(PRESETS)}.")
    if not MIN_TEMP <= t <= MAX_TEMP:
        raise ValueError(f"Temperature must be between {MIN_TEMP} and {MAX_TEMP}, got {t}.")
    return t


def build_prompt(task, values, fmt):
    """Fill the template for a task and add the output-format rule. Returns (system, prompt)."""
    if task not in TEMPLATES:
        raise ValueError(f"Unknown task '{task}'. Choose from {list(TEMPLATES)}.")
    if fmt not in FORMATS:
        raise ValueError(f"Unknown format '{fmt}'. Choose from {FORMATS}.")
    tpl = TEMPLATES[task]
    merged = {k: v for k, v in tpl["fields"].items() if v is not None}
    merged.update({k: str(v).strip() for k, v in values.items() if v is not None and str(v).strip()})
    missing = [k for k, v in tpl["fields"].items() if v is None and not merged.get(k)]
    if missing:
        raise ValueError(f"Missing required input: {', '.join(missing)}.")
    if task == "social" and merged["platform"].lower() not in SOCIAL_LIMITS:
        raise ValueError(f"Platform must be one of {list(SOCIAL_LIMITS)}.")
    prompt = tpl["prompt"].format(**merged)
    rule = FORMAT_RULES[fmt].format(keys=tpl["json_keys"]) if fmt == "json" else FORMAT_RULES[fmt]
    return tpl["system"], prompt + "\n\n" + rule


def to_plain_text(text):
    """Remove common Markdown symbols so the result reads as plain text."""
    text = re.sub(r"```[a-zA-Z]*\n?", "", text)
    text = re.sub(r"^\s{0,3}#{1,6}\s+", "", text, flags=re.MULTILINE)  # headings only; keeps #hashtags
    text = re.sub(r"(\*\*|__)(.*?)\1", r"\2", text)
    text = re.sub(r"(?<!\w)[*_](\S.*?)[*_](?!\w)", r"\1", text)
    text = re.sub(r"^\s*[*\-]\s+", "- ", text, flags=re.MULTILINE)
    return text.replace("`", "").strip()


def format_output(text, fmt):
    """Tidy the model output for the chosen format. Returns (text, warning_or_None)."""
    text = (text or "").strip()
    if not text:
        return "", "The model returned an empty answer. Try again or raise the temperature a little."
    if fmt == "plain":
        return to_plain_text(text), None
    if fmt == "json":
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text).strip()
        try:
            return json.dumps(json.loads(cleaned), indent=2, ensure_ascii=False), None
        except json.JSONDecodeError:
            return text, "The model did not return valid JSON, so the raw text is shown."
    return text, None


def social_length_warning(platform, text):
    limit = SOCIAL_LIMITS.get(platform.lower())
    if limit and len(text) > limit:
        return f"The post is {len(text)} characters, over the {limit}-character limit for {platform}."
    return None


def word_count(text):
    return len(text.split())


# ----------------------------------------------------------------------------
# Gemini API
# ----------------------------------------------------------------------------
def get_api_key():
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not key:
        try:  # inside Google Colab, keys can be stored under the key icon (Secrets)
            from google.colab import userdata
            key = userdata.get("GEMINI_API_KEY")
        except Exception:
            key = None
    return key


def make_client():
    key = get_api_key()
    if not key:
        raise RuntimeError("No API key found. Set the GEMINI_API_KEY environment variable "
                           "(get a key from Google AI Studio).")
    from google import genai
    return genai.Client(api_key=key)


def generate(client, system, prompt, temperature, fmt, models=None):
    """Call the model. Tries each model name in turn if one is not found."""
    from google.genai import types
    models = models or ([os.environ["GEMINI_MODEL"]] if os.environ.get("GEMINI_MODEL") else DEFAULT_MODELS)
    cfg = {"system_instruction": system, "temperature": temperature}
    if fmt == "json":
        cfg["response_mime_type"] = "application/json"
    config = types.GenerateContentConfig(**cfg)
    last_error = None
    busy = False
    for model in models:
        for attempt in range(RETRIES):
            try:
                response = client.models.generate_content(model=model, contents=prompt, config=config)
                return response.text, model
            except Exception as e:
                message = str(e).lower()
                if any(w in message for w in NOT_FOUND_HINTS):
                    last_error = e          # this model does not exist: try the next one
                    break
                if any(w in message for w in BUSY_HINTS):
                    last_error = e          # model is overloaded: wait, retry, then try the next one
                    busy = True
                    if attempt < RETRIES - 1:
                        print(f"The model is busy, retrying in {RETRY_DELAY * (attempt + 1)}s...", file=sys.stderr)
                        time.sleep(RETRY_DELAY * (attempt + 1))
                    continue
                raise                       # anything else (bad key, rate limit, ...) is shown as it is
    if busy:
        raise RuntimeError("The Gemini models are busy right now. Please wait a minute and try again. "
                           f"Last error: {last_error}")
    raise RuntimeError(f"None of the models were found ({', '.join(models)}). "
                       f"Set GEMINI_MODEL to a current model name. Last error: {last_error}")


def run_task(client, task, values, temperature, fmt, models=None):
    """Build the prompt, call the model, format the result. Returns a dict."""
    temperature = parse_temperature(temperature)
    system, prompt = build_prompt(task, values, fmt)
    raw, model = generate(client, system, prompt, temperature, fmt, models)
    text, warning = format_output(raw, fmt)
    warnings = [w for w in [warning] if w]
    if task == "social":
        platform = values.get("platform") or TEMPLATES["social"]["fields"]["platform"]
        w = social_length_warning(platform, text)
        if w:
            warnings.append(w)
    return {"task": task, "text": text, "model": model, "temperature": temperature,
            "format": fmt, "words": word_count(text), "warnings": warnings}


def show(result):
    print("\n" + "=" * 70)
    print(result["text"])
    print("=" * 70)
    print(f"[{result['task']} | model: {result['model']} | temperature: {result['temperature']} "
          f"| format: {result['format']} | {result['words']} words]")
    for w in result["warnings"]:
        print("Warning:", w)


# ----------------------------------------------------------------------------
# Command line and interactive mode
# ----------------------------------------------------------------------------
def read_code(args):
    if args.file:
        with open(args.file, encoding="utf-8") as f:
            return f.read()
    return args.code


def values_from_args(args):
    t = args.task
    if t == "blog":
        return {"topic": args.topic, "tone": args.tone, "audience": args.audience, "words": args.words}
    if t == "email":
        return {"purpose": args.purpose, "recipient": args.recipient, "tone": args.tone, "points": args.points}
    if t == "code":
        return {"code": read_code(args), "language": args.language, "level": args.level}
    return {"topic": args.topic, "platform": args.platform, "tone": args.tone, "hashtags": args.hashtags}


def build_parser():
    p = argparse.ArgumentParser(description="AI writing assistant using the Gemini API.")
    sub = p.add_subparsers(dest="task")

    def common(sp):
        sp.add_argument("--temperature", default="balanced",
                        help="precise (0.2), balanced (0.7), creative (1.2) or a number from 0 to 2")
        sp.add_argument("--format", choices=FORMATS, default="markdown")
        sp.add_argument("--save", help="save the result to this file")

    b = sub.add_parser("blog", help="write a blog post")
    b.add_argument("--topic", required=True)
    b.add_argument("--tone")
    b.add_argument("--audience")
    b.add_argument("--words")
    common(b)

    e = sub.add_parser("email", help="draft an email")
    e.add_argument("--purpose", required=True)
    e.add_argument("--recipient")
    e.add_argument("--tone")
    e.add_argument("--points")
    common(e)

    c = sub.add_parser("code", help="explain code")
    c.add_argument("--file", help="path to a code file")
    c.add_argument("--code", help="code as text")
    c.add_argument("--language")
    c.add_argument("--level")
    common(c)

    s = sub.add_parser("social", help="write a social media post")
    s.add_argument("--topic", required=True)
    s.add_argument("--platform", choices=list(SOCIAL_LIMITS))
    s.add_argument("--tone")
    s.add_argument("--hashtags")
    common(s)

    sub.add_parser("demo", help="run every template and save sample_outputs.md")
    return p


def ask(label, default=None):
    suffix = f" [{default}]" if default else ""
    value = input(f"{label}{suffix}: ").strip()
    return value or default


def interactive(client):
    names = list(TEMPLATES)
    print("AI Writing Assistant. Press Ctrl+C to quit.")
    while True:
        print("\n1) Blog post  2) Email  3) Explain code  4) Social media post  5) Quit")
        choice = input("Choose: ").strip()
        if choice == "5":
            return
        if choice not in {"1", "2", "3", "4"}:
            print("Please enter 1 to 5.")
            continue
        task = names[int(choice) - 1]
        values = {}
        for field, default in TEMPLATES[task]["fields"].items():
            if field == "code":
                print("Paste your code, then enter a line with only END:")
                lines = []
                while (line := input()) != "END":
                    lines.append(line)
                values[field] = "\n".join(lines)
            else:
                values[field] = ask(field, default)
        temp = ask("Temperature (precise / balanced / creative / 0-2)", "balanced")
        fmt = ask(f"Format ({'/'.join(FORMATS)})", "markdown")
        try:
            show(run_task(client, task, values, temp, fmt))
        except Exception as e:
            print("Error:", e)


def demo(client):
    """Run each template once, plus a low vs high temperature comparison."""
    jobs = [
        ("Blog post (markdown, balanced)", "blog",
         {"topic": "Why students should learn to use AI tools responsibly", "words": "300"}, "balanced", "markdown"),
        ("Email (plain text, precise)", "email",
         {"purpose": "ask my professor for a two-day extension on the Week 1 assignment",
          "recipient": "Professor Rao", "points": "I was unwell for two days; I have finished half of the work"},
         "precise", "plain"),
        ("Code explanation (markdown, precise)", "code",
         {"code": "def is_even(n):\n    return n % 2 == 0\n\nprint([x for x in range(10) if is_even(x)])",
          "language": "Python", "level": "beginner"}, "precise", "markdown"),
        ("Social media post (JSON, balanced)", "social",
         {"topic": "finishing my first AI project during my internship", "platform": "linkedin"}, "balanced", "json"),
    ]
    for temp in ("precise", "creative"):
        jobs.append((f"Temperature comparison: social post at '{temp}'", "social",
                     {"topic": "learning Python every day", "platform": "twitter"}, temp, "plain"))
    out = ["# Sample outputs\n"]
    for title, task, values, temp, fmt in jobs:
        print("Running:", title)
        try:
            r = run_task(client, task, values, temp, fmt)
            out.append(f"## {title}\n\nModel: {r['model']} | temperature: {r['temperature']} | "
                       f"format: {r['format']} | {r['words']} words\n\n```\n{r['text']}\n```\n")
            for w in r["warnings"]:
                out.append(f"Warning: {w}\n")
        except Exception as e:
            out.append(f"## {title}\n\nFailed: {e}\n")
    with open("sample_outputs.md", "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    print("Saved sample_outputs.md")


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        client = make_client()
        if args.task is None:
            interactive(client)
        elif args.task == "demo":
            demo(client)
        else:
            values = values_from_args(args)
            result = run_task(client, args.task, values, args.temperature, args.format)
            show(result)
            if args.save:
                with open(args.save, "w", encoding="utf-8") as f:
                    f.write(result["text"])
                print("Saved to", args.save)
    except KeyboardInterrupt:
        print("\nBye.")
    except Exception as e:
        print("Error:", e, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
