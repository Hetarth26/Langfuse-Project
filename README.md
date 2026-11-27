LLM Evaluation: Bug Severity Classifier

An evaluation of an LLM that classifies bug reports as Critical, High, Medium or Low, built with Langfuse experiments and the Gemini API.

The goal wasn't a perfect score. It was to apply QA discipline (test data, baselines, regression runs, questioning the test oracle) to an AI feature, and see what a small test set hides.

Key findings
A perfect score on a small dataset proved nothing. Prompt v2 scored 100% on 4 items but dropped to 74% on 19.
Overfitting is real. A rule added to fix one failing case (a Safari tooltip) caused a new failure: a mobile checkout bug was rated Medium instead of Critical.
Fixes cause regressions. v3 fixed 3 cases but broke 2 that v2 had passed. Only running the full suite caught this.
Some "failures" are label problems, not model problems. Whether a password-reset bug is High or Critical is a judgement call that human testers would also disagree on.
The evaluation pipeline had a flaw. In one run, 2 items errored (API 503 / rate limits) and were silently excluded from the average, inflating the score from 0.79 to 0.82. In production, a broken API could make quality metrics look better.
Results
Run	Items	Passed	Score	What it showed
v1	4	3	0.75	Vague severity criteria; the model had to guess the team's rules
v2	4	4	1.00	Looked perfect...
v2	19	14	0.74	...but was overfit
v3	19	15	0.79	Impact-based rules: 3 fixes, 2 regressions
v3 rerun	17*	14	0.82	*2 errored items dropped silently; pipeline flaw found

On the same 17 items, both v3 runs gave identical answers, so the remaining failures are consistent behaviour, not randomness.

Full item-by-item results: [`results/langfuse_eval_results.csv`](Langfuse-Project/langfuse_eval_results.csv)



How it works
Dataset (seed_dataset.py): 19 bug reports with expected severity, stored in Langfuse. Each item is tagged clear or borderline, and borderline items note why they're hard (e.g. security, performance, legal impact the prompt doesn't cover).
Task (run_eval.py): sends each report to the model with a severity prompt.
Evaluator: severity_match checks whether the expected label appears in the model's answer. A "contains" check is used rather than exact match, because LLMs often add punctuation or extra words.
Tracing: every call is traced in Langfuse, so each failure can be opened to see the exact prompt and response, and runs can be compared side by side.
Prompt versions
v1: "Classify the bug severity. Reply with exactly one word."
v2: Added definitions for each level, including a rule for browser-specific UI issues → Medium.
v3: Judge by business impact, not by browser or device. Checked in order: Critical (payments, data exposure, financial loss, no one can log in) → High → Medium → Low.
Run it yourself
bash
pip install -r requirements.txt

Create a .env file (not committed):

LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_BASE_URL=https://cloud.langfuse.com
GEMINI_API_KEY=...

Then:

bash
python seed_dataset.py   # creates/updates the dataset in Langfuse
python run_eval.py       # runs the experiment and prints scores

Change PROMPT and run_name in run_eval.py to test a new version, then compare runs under Datasets → bug-severity in Langfuse.

The model used was gemini-flash-lite-latest on the free tier. The newest models returned frequent 503 (overloaded) errors.

What I'd do next
Count errored items as failures, or fail the run if any item errors, so scores can't be inflated by outages.
Measure human agreement: have another tester label the 19 bugs blind. If two humans only agree on ~80%, that's the realistic ceiling for the model.
Add retries with backoff for transient API errors.
Grow the dataset with more borderline cases, and run each prompt several times to measure variance.
Add an LLM-as-a-judge evaluator that scores the model's reasoning for a severity, not just the label.
Tools

Python · Langfuse (datasets, experiments, tracing) · Gemini API via its OpenAI-compatible endpoint
