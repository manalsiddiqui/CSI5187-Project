# RQ1: Impact of Function Complexity on LLM Code Generation

## Research Objective

Investigate whether different cyclomatic complexities affect the functional correctness of LLM-generated Python code

## Analysis of Existing GPT-4 Results

The main part of the work can be found in the data_analysis_GPT4 folder.

## Small GPT-OSS-120B Experiment

What follows relates to a small experiment with GPT-OSS-120B that was unfortunately limited due to technical and time constraints.

## Dataset

- Benchmark: CodePromptEval
- Original benchmark functions: 221
- Self-contained functions examined: 33

## Model Configuration

- Model: openai/gpt-oss-120b
- Provider: Groq
- Temperature: 0.2
- Top-p: 1.0
- Maximum completion tokens: 2048
- Reasoning effort: low
- Repetitions: 1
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

    python -m pip install -r rq1/requirements.txt

Build the evaluation environment:

    docker build -t rq1-evaluator:1.0 rq1/

Evaluate saved model responses:

    python rq1/evaluate_generated.py

Run statistical analysis:

    python rq1/statistical_analysis.py

Generate figures:

    python rq1/generate_figures.py

These steps use existing model responses and do not
require new API requests.

## Repeat Model Generation

A Groq API key is required for new model generations.
Store the key in the GROQ_API_KEY environment variable.

    python rq1/generate_llm.py

The generation script resumes incomplete experiments.
Archive existing results separately before starting
a fresh experimental run.

New generations may produce different outputs.

## Reference

CodePromptEval, Khojah et al. (2025).

DOI: 10.1109/TSE.2025.3587794
