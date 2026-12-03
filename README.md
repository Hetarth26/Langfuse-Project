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

## Results

All scores are accuracy on the full 19-item dataset unless noted.

| Run | Accuracy | What changed |
|---|---|---|
| prompt-v2 | 73.7% (14/19) | Original short rules |
| prompt-v3 | 78.9% (15/19) | Added business-impact rules ("judge by business impact, not by browser or device", payments, data exposure) above the old ones |
| prompt-v4 | 70.6% (12/17, 2 items rate-limited) | Removed leftover old rules that contradicted the new ones. **Regression** |
| prompt-v5 | **89.5% (17/19)** | Restored usability guidance under Medium, added wrong legal/pricing info under High |

**What each step taught me:**

- **v2 → v3:** v2 rated *"Checkout button hidden behind the cookie banner on mobile Safari"* as **Medium** because it looked like a browser-specific UI bug. The business-impact rules fixed it (now Critical), along with the Android 9 crash and the 8-second search case. But v3 also broke two cases v2 had right: the wrong refund limit in the T&Cs and the off-by-one badge count both dropped to Low. The net gain hid a regression.
- **v3 → v4 (regression):** the v3 prompt still contained the old rules underneath the new ones, and they contradicted each other. Deleting them kept the payment and security cases correct, but also deleted the only guidance on usability problems. Two more Medium bugs (tooltip overlap, unreadable dark-mode text) dropped to **Low**, on top of the badge count and T&Cs cases already broken in v3. The full regression run caught it straight away.
- **v4 → v5:** I added the usability guidance back as explicit rules. All four recovered, and the PDF-invoice case that v2 and v3 over-rated as Critical is now correctly High.

**Remaining failures in v5.** Both are the model over-rating a failure that only affects some users:
- *App crashes on launch on Android 9 only (~2% of users)*: expected High, got Critical (v3 got this right, so v5 regressed on it)
- *Password reset emails not being sent*: expected High, got Critical (failed in every version, so it may be a label question rather than a model error)

**Rate limiting skewed early results.** The Gemini free tier returned `429` errors when all items ran at once, and Langfuse silently left the failed items out of the score. The v4 score and one v3 re-run were based on 17 items, not 19. Adding a retry with back-off and running items one at a time (`max_concurrency=1`) fixed it. **Lesson: always check how many items were scored, not just the score.**

<img width="1200" height="1200" alt="Langfuse_accuracy_by_prompt_version" src="https://github.com/user-attachments/assets/4ab2c882-df8e-4df1-bf5c-42ddc078e839" />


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
- **Labels are a judgement too.** The password-reset case failed in every version, which suggests the label is worth reviewing, not just the prompt.
- **Prompt changes need regression tests.** Removing contradictory rules (v4) fixed one problem and silently created another. Only re-running the full dataset showed it.
- **Don't add a rule for every failure.** Patching the prompt case by case overfits it to the dataset. Fix *patterns* (e.g. "over-rating failures that affect only some users"), and test against new cases the prompt wasn't tuned on.

## Next steps

- Add one pattern-level rule for partial-impact failures (one OS version, some users locked out), then confirm it on a few **new** held-out bug reports, not just the existing 19

- Switch to exact-match scoring (`output.strip().lower() == expected.lower()`) instead of substring matching, so a hedged answer like "High or Critical" can't pass by accident
- Add an LLM-as-a-judge evaluator that scores the reasoning, not just the label
- Compare models (e.g. Gemini vs GPT) on the same dataset
- Run experiments in CI so a prompt change that lowers accuracy blocks the merge
