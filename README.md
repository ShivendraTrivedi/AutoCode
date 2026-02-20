# AutoCode: LLMs as Problem Setters for Competitive Programming

Implementation of the AutoCode framework from the LiveCodeBench Pro research paper (2025).
Closed-loop Validator-Generator-Checker framework for robust test case generation and novel
competitive programming problem generation with dual-verification.

## Components

- **Validator**: Ensures inputs satisfy problem constraints (reduces FNR).
- **Generator**: Creates diverse test cases (exhaustive small, random/extreme, TLE-inducing).
- **Checker**: Compares contestant output to reference solution.
- **Interactor**: For interactive problems; discriminates correct vs mutant solutions.
- **Problem Generation**: Topic + difficulty → new problem + reference + brute-force → dual-verification → translation (C#, Java, PHP, Python3, Swift).

## Installation

```bash
pip install -r requirements.txt
```

Set your API key and choose a provider in `config.yaml`:
- **OpenAI**: `provider: openai`, set `OPENAI_API_KEY`
- **Anthropic**: `provider: anthropic`, set `ANTHROPIC_API_KEY`
- **Mock** (no API): `provider: mock` for testing

## Web frontend

1. Start the server **from the project root** (the directory that contains the `autocode` package folder and `config.yaml`). If you are inside `autocode/autocode/`, run `cd ..` first.
   ```bash
   cd /path/to/autocode
   uvicorn autocode.app:app --host 0.0.0.0 --port 8000
   ```
   Your shell prompt should show the project root (e.g. `~/autocode$`), not the package (e.g. not `~/autocode/autocode$`). **Important:** Do **not** use `--reload` when generating problems; job state is in memory and a restart shows "Job no longer available".
2. Open http://localhost:8000 in a browser.
3. Choose **Topic** (dropdown: Data Structures, Algorithms, Mathematical, Other), **Difficulty** (Easy / Medium / Hard, Codeforces-style), and **Quantity** (1–10).
4. Click **Generate** and watch the log and completeness percentage. Results appear when the job finishes.

## CLI usage

### Generate problems from topic + difficulty (UI-style)

```bash
python3 -m autocode generate --topic "Dynamic Programming" --difficulty medium --quantity 2 --output-dir ./generated
```

### Test case generation for an existing problem

```bash
python3 -m autocode testcases --spec examples/sample_problem.md --reference reference.cpp --output-dir ./tests
```

### Build validator only

```bash
python3 -m autocode validator --spec examples/sample_problem.md --output validator.cpp
```

For testing without an API key, set `llm.provider: mock` in `config.yaml`.

## One-call generation

**One problem is generated in a single API call.** The model outputs problem statement (with optional short storyline), reference solution, brute solution, validator, test case inputs (exactly 10), checker, and translations in one response. Dual-verification runs locally. Temperature (default 0.85 in `config.yaml`) is used to encourage unique problems.

### Why does generation take time?

1. **Single LLM call** – The model generates a large response (problem + reference + brute + validator + 10 tests + checker + 5 translations). API latency and token generation time (often 1–3+ minutes) dominate.
2. **Dual-verification** – The reference and brute C++ solutions are compiled once each and run on all test inputs. Compilation is done once per solution (not per test) to keep this step fast. If the brute hits the time limit on hard tests, that adds time.

If translations are missing from the one-call response, a fallback runs 5 extra API calls, which adds more time.

## Dual-verification

After the model generates a problem, the system **dual-verifies** it locally:

1. **Reference solution** – the intended efficient C++ solution.
2. **Brute-force solution** – a simpler, slower C++ solution that is meant to be correct.

On each test input (in00, in01, …), both programs are run. Their outputs must **match**. If they differ on any test, or if the reference times out or crashes, **dual-verification fails** and the problem is rejected (no files written for that problem).

This check ensures the problem and solutions are consistent. If you see "Dual-verification failed", the log will indicate why (e.g. reference timed out, reference crashed, or reference and brute outputs differ on a test). You can retry with a new topic/difficulty or adjust `problem_gen.dual_verify_timeout_brute_sec` in `config.yaml` if the brute often times out.

Problems that **fail** dual-verification are still stored in a separate folder **`ai_resilient_problems`** (at the same level as `generated/`), with the same layout per problem (statement.md, tests.zip, reference.cpp, etc.). They are **not** added to the master Excel sheet; only passed problems go there.

## Output layout (per problem)

Each generated problem is written to a **folder named by the question title** (e.g. `generated/sum_of_two_numbers/`). There is no intermediate `problem_00` or job-id folder.

- **statement.md** – Problem with headings (optional short storyline; rules in bullet points if any).
- **tests.zip** – All input and output test files only (in00.txt, out00.txt, …). No separate in/out files on disk.
- **reference.cpp**, **brute.cpp**, **validator.cpp**, **checker.cpp** – Solutions and validator/checker.
- **reference.cs, reference.java, reference.php, reference.py, reference.swift** – Translations.
- **sample_explanation.md** – Bullet-point explanation for first test case (in00 → out00).

## Master Excel Sheet

Only problems that **pass** dual-verification are tracked in **`problems_master.xlsx`** at the project root. This Excel file contains two columns:
- **Problem Name** – The title of the problem
- **Problem Statement** – The full problem statement text

The file is created on the first successful problem and appended to each time a new problem passes dual-verification. Problems that fail dual-verification are stored in `ai_resilient_problems/` but are not added to this sheet. If `openpyxl` is not installed, Excel tracking is silently skipped.

## Project structure

```
autocode/
├── autocode/
│   ├── app.py         # FastAPI backend (topic/difficulty/quantity, jobs, progress)
│   ├── validator.py   # Algorithm 1: Build Validator
│   ├── generator.py   # Algorithm 2: Build Generator Suite
│   ├── checker.py     # Algorithm 3: Build Checker
│   ├── interactor.py  # Algorithm 4: Build Interactor
│   ├── problem_gen.py # Problem generation (topic + difficulty, one-call), dual-verification, write_generated_problem
│   ├── translate.py   # C++ → C#, Java, PHP, Python3, Swift
│   ├── topics.py      # Topic/difficulty options for UI
│   ├── executor.py    # Sandbox for running solutions
│   ├── llm.py         # LLM client abstraction
│   └── prompts/       # Prompt templates
├── frontend/
│   └── index.html     # Topic/difficulty/quantity UI, log, completeness %
├── config.yaml
├── requirements.txt
└── README.md
```
