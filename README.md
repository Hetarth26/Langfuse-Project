# Langfuse-Project: Evaluating an LLM Bug-Severity Classifier

An LLM classifies bug reports as **Critical, High, Medium or Low**. A labelled dataset in [Langfuse](https://langfuse.com) checks every prompt change against the same test cases, so improvements and regressions are measured instead of guessed.

Severity triage is a judgement call that QA teams make every day, which makes it a good test of whether an LLM's judgement can be trusted, and of how to test that judgement properly.

## How it works

```
seed_dataset.py  →  Langfuse dataset "bug-severity" (19 labelled bug reports)
                              │
run_eval.py      →  runs the classifier on every item
                 →  scores each output against the expected severity
                 →  logs the run (e.g. "prompt-v3") as an experiment in Langfuse
```

Each prompt version runs as a separate named experiment, so you can compare runs side by side in the Langfuse UI and see exactly which bug reports a change fixed or broke. Every model call is traced automatically through Langfuse's OpenAI wrapper.

## The dataset

`seed_dataset.py` creates 19 bug reports, each with an expected severity and a difficulty tag:

**Clear cases (11).** Obvious answers that any reasonable classifier should get right, e.g.:
- *"Payment page crashes for all users on checkout"* → Critical
- *"Company logo is 2px off-centre on the homepage"* → Low

**Borderline cases (8).** Deliberate judgement calls, each tagged with *why* it's hard. These are the cases that expose gaps in the prompt:

| Report | Expected | Why it's tricky |
|---|---|---|
| Users can see other customers' orders by changing the ID in the URL | Critical | Security, not a "broken feature" |
| Customer is charged twice on double-click | Critical | Payments, but doesn't affect "many users" |
| Checkout button hidden behind cookie banner on mobile Safari | Critical | Browser-specific UI issue that blocks payment |
| App crashes on launch on Android 9 only (~2% of users) | High | Total failure, but a small group |
| T&Cs show the refund limit as £500 instead of £50 | High | Looks like a typo, but has legal and financial impact |
| Search takes 8 seconds but returns correct results | Medium | Performance, not functionality |

Items have fixed IDs, so re-running the seed script updates the dataset instead of creating duplicates.

## The evaluator

`severity_match` scores each output 1 if it contains the expected severity, and 0 if not. Langfuse aggregates the scores per run, so each prompt version gets an overall accuracy, plus a per-item breakdown showing exactly which reports failed.

## The iteration loop

This is the core of the project, and it mirrors how regression testing works in traditional QA:

1. Run the experiment and review the failures in Langfuse.
2. For each failure, decide whether the **prompt** is wrong or the **expected label** is wrong.
3. Turn new failure patterns into new dataset items, so they become permanent regression tests.
4. Update the prompt (e.g. add an explicit rule that security and data exposure are Critical).
5. Re-run as a new named version and compare it with the previous run.

The prompt rules came out of this loop. "Judge by business impact, not by which browser or device is affected" exists because browser-specific bugs were being under-rated even when they blocked payment.

## Stack

- **Langfuse.** Datasets, experiments, scoring and tracing
- **Gemini Flash Lite** (free tier) through Google's OpenAI-compatible endpoint
- **Python** with the Langfuse SDK and `python-dotenv`

## Running it

```bash
pip install langfuse openai python-dotenv
```

Create a `.env` file. Never commit it.

```
GEMINI_API_KEY=...
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_HOST=https://cloud.langfuse.com
```

Then run:

```bash
python seed_dataset.py   # create or update the dataset
python run_eval.py       # run an experiment and print per-item results
```

Open the **bug-severity** dataset in Langfuse to compare runs.

## What I learned

- **Clear cases prove nothing on their own.** A classifier can score well on obvious bugs and still fail on the cases that matter. The borderline set is where the real testing happens.
- **Tag *why* a case is hard.** Recording the reason with each borderline item turns a failure from "the model got it wrong" into a specific gap in the prompt to fix.
- **Labels are a judgement too.** Some failures turned out to be debatable expected values, not model errors. Reviewing both sides is part of evaluating an LLM.
- **Prompt changes need regression tests.** A rule that fixes one borderline case can break a clear one. Re-running the full dataset on every version is the only way to know.

## Next steps

- Switch to exact-match scoring (`output.strip().lower() == expected.lower()`) instead of substring matching, so a hedged answer like "High or Critical" can't pass by accident
- Add an LLM-as-a-judge evaluator that scores the reasoning, not just the label
- Compare models (e.g. Gemini vs GPT) on the same dataset
- Run experiments in CI so a prompt change that lowers accuracy blocks the merge
