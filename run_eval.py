import os
from dotenv import load_dotenv
load_dotenv()

from langfuse import Evaluation, get_client
from langfuse.openai import OpenAI  # drop-in wrapper, traces every call automatically

langfuse = get_client()

# Gemini (free tier) via its OpenAI-compatible endpoint
client = OpenAI(
    api_key=os.environ["GEMINI_API_KEY"],
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
)
MODEL = MODEL = "gemini-flash-lite-latest" # if you get "model not found", swap for a Flash model listed in Google AI Studio

PROMPT = PROMPT = PROMPT = """Classify the bug severity. Reply with exactly one word: Critical, High, Medium or Low.
Judge by business impact, not by which browser or device is affected. Check in this order:

Critical: blocks payments or checkout, exposes other users' data, causes financial loss, or stops all users logging in.
High: a major feature is broken with no workaround, even if only some users are affected.
Medium: a feature is impaired but still usable, has a workaround, or is slow but works.
Low: cosmetic only, with no effect on what users can do.

Critical: core functionality or payments broken for many users.
High: major feature broken, no workaround.
Medium: UI or functional issue that affects usability, including browser-specific issues where an element is obscured or hard to use.
Low: purely cosmetic with no impact on use, e.g. typos, minor alignment."""


def classify(report: str) -> str:
    r = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": PROMPT},
            {"role": "user", "content": report},
        ],
    )
    return r.choices[0].message.content.strip()


# The "system under test"
def task(*, item, **kwargs):
    return classify(item.input["report"])


# The "assertion"
def severity_match(*, output, expected_output, **kwargs):
    passed = expected_output.lower() in output.lower()
    return Evaluation(name="severity_match", value=1.0 if passed else 0.0)


try:
    dataset = langfuse.get_dataset("bug-severity")
    result = dataset.run_experiment(
        name="Bug severity classifier",
        run_name="prompt-v3",
        task=task,
        evaluators=[severity_match],
    )
    print(result.format(include_item_results=True))
finally:
    langfuse.flush()  # make sure traces are sent before the script exits