# AI Writing Assistant

Week 1 mini project for the Skill Nexis Generative AI & LLMs internship.

This is a Python app that uses the Gemini API to write four kinds of text: blog posts, emails, explanations of code and social media posts. Each one has its own prompt template. The temperature can be changed and the output can be markdown, plain text or JSON.

## Files

- `writing_assistant.py` is the app.
- `sample_outputs.md` has the results from running the demo.
- `requirements.txt` lists the library I used (`google-genai`).

## Running it

1. Install the library with `pip install -r requirements.txt` (on my Windows machine I used `py -m pip install -r requirements.txt`).
2. Get an API key from Google AI Studio and set it as an environment variable called `GEMINI_API_KEY`, so the key is never written in the code. In PowerShell this is `$env:GEMINI_API_KEY="your-key"`.
3. Run a command:

```
python writing_assistant.py blog --topic "Why sleep matters" --tone friendly --temperature creative
python writing_assistant.py email --purpose "ask for a deadline extension" --recipient "my professor"
python writing_assistant.py code --file my_script.py --level beginner
python writing_assistant.py social --topic "my first Python project" --platform linkedin --format json
python writing_assistant.py demo
python writing_assistant.py
```

Running it with nothing after the file name opens a simple menu. The `demo` command runs every template once and saves the results in `sample_outputs.md`.

## Prompt templates

Each task has a system instruction, which tells the model what role to play, and a prompt template with fields that get filled in. Fields with a default can be left out.

- **Blog:** topic (required), tone, audience, number of words
- **Email:** purpose (required), recipient, tone, key points
- **Code explanation:** the code or a file (required), language, level
- **Social post:** topic (required), platform, tone, number of hashtags

## Temperature

Temperature controls how random the answer is. Low values give safer and more predictable text, and high values give more varied text. The app takes a number from 0 to 2, or one of three names: `precise` (0.2), `balanced` (0.7) and `creative` (1.2). A value outside 0 to 2 is rejected before anything is sent to the API.

## Output formats

- `markdown` gives headings and bullet lists.
- `plain` gives plain text with the Markdown symbols removed.
- `json` gives structured output with fixed keys for each task. The app checks that the answer is valid JSON and prints it neatly. If it is not valid, the raw text is shown with a warning.

Social posts are also checked against the length limit of the platform (280 characters for Twitter, 3,000 for LinkedIn and 2,200 for Instagram).

## Error handling

- A missing API key, a missing required input, a temperature outside 0 to 2 and an unknown platform each give a clear message.
- If the model is busy (error 503), the app waits and retries, then tries the next model in its list. If a model name is not found, it also moves to the next one. The model can be set with the `GEMINI_MODEL` environment variable.
- Other errors, such as a bad key or a rate limit, are shown as they are.

## AI Writing Assistant
- `ai-writing-assistant/` has a Python app that uses the Gemini API to write blog posts, emails, code explanations and social media posts, with temperature control and output formatting.
- `ai-writing-assistant/README.md` explains how to run it and `ai-writing-assistant/sample_outputs.md` has the results.


## What I noticed in the sample outputs

The assistant followed all four templates and all three formats, and the JSON output was valid. Temperature had only a small effect on the short social post: the precise (0.2) and creative (1.2) versions had the same length and hashtags, and differed mainly in a couple of sentences. The model also added details I never gave it, such as "Day 50" in the Python post and "messy datasets" in the AI project post, so generated text needs to be read and checked before it is used. The results also change from run to run, so the sample outputs are one example and not a fixed result.
