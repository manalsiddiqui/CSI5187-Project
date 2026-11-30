# RQ2: Impact of Prompt Ordering on LLM Code Generation

## Research Objective

Investigate whether changing the order of prompt
components affects the functional correctness of
LLM-generated Python code.

## Dataset

- Benchmark: CodePromptEval
- Original benchmark functions: 221
- Prepared prompt variations: 1,105
- Self-contained functions examined: 33
- Selected pilot functions: 10

## Experimental Design

Five prompt ordering configurations:

| ID | Configuration |
|---|---|
| O1 | Original ordering |
| O2 | Signature first |
| O3 | Few-shot first |
| O4 | Packages first |
| O5 | Chain-of-thought first |

Prompt component content remains constant across
configurations, with normalized boundary whitespace.
Several component positions change simultaneously.

Each function is evaluated under five configurations,
with three repetitions per configuration.

Total: 10 x 5 x 3 = 150 generations.

## Model Configuration

- Model: openai/gpt-oss-120b
- Provider: Groq
- Temperature: 0.2
- Top-p: 1.0
- Maximum completion tokens: 2048
- Reasoning effort: low
- Repetitions: 3
- Request ordering seed: 42

## Evaluation Environment

- Python 3.11 inside Docker
- Pytest 8.3.5
- Execution timeout: 60 seconds
- Memory limit: 512 MB
- CPU limit: 1
- Network access disabled
- Non-root container execution
- Original benchmark tests retained

## Reproduce Existing Results

Run the following commands from the repository root.

Install dependencies:

    python -m pip install -r rq2/requirements.txt

Build the evaluation environment:

    docker build -t rq2-evaluator:1.0 rq2/

Evaluate saved model responses:

    python rq2/evaluate_generated.py

Run statistical analysis:

    python rq2/statistical_analysis.py

Generate figures:

    python rq2/generate_figures.py

These steps use existing model responses and do not
require new API requests.

## Repeat Model Generation

A Groq API key is required for new model generations.
Store the key in the GROQ_API_KEY environment variable.

    python rq2/generate_llm.py

The generation script resumes incomplete experiments.
Archive existing results separately before starting
a fresh experimental run.

New generations may produce different outputs.

## Results

| Configuration | Passed | Total | Pass@1 |
|---|---:|---:|---:|
| O1 | 22 | 30 | 73.33% |
| O2 | 24 | 30 | 80.00% |
| O3 | 22 | 30 | 73.33% |
| O4 | 20 | 30 | 66.67% |
| O5 | 22 | 30 | 73.33% |
| Overall | 110 | 150 | 73.33% |

## Statistical Analysis

An exact blocked permutation test accounts for
repeated measurements on the same benchmark functions.

- Functions: 10
- Exact permutations: 400
- Extreme permutations: 180
- Observed statistic: 200
- Significance threshold: 0.05
- Exact p-value: 0.45

Decision: Fail to reject the null hypothesis.

The observed differences do not establish a
statistically significant prompt ordering effect.

## Limitations

- Limited pilot sample of 10 functions.
- Only self-contained benchmark functions.
- One language model evaluated.
- Correctness depends on benchmark test coverage.
- Multiple prompt component positions change together.
- Original prompt boundary whitespace was normalized.
- Statistical conclusions have limited generalizability.

## Output Files

- results/pilot_generations.jsonl
- results/pilot_evaluation.csv
- results/statistical_results.txt
- figures/rq2_prompt_order.pdf
- figures/rq2_correctness_heatmap.pdf
- figures/rq2_function_correctness.pdf

## Reference

CodePromptEval, Khojah et al. (2025).

DOI: 10.1109/TSE.2025.3587794
