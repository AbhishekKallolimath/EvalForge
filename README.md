# EvalForge

**Evaluate AI behaviour. Catch regressions. Protect quality before changes ship.**

EvalForge is an open-source, local-first evaluation tool for checking whether a change to an LLM prompt or model makes application responses worse. It runs a repeatable test suite against a locally hosted model through [Ollama](https://ollama.com), compares the results with a saved baseline, and reports whether the change should **PASS**, **WARN**, or **BLOCK**.

> **Project status:** Early development — v0.1  
> The current version is a lightweight command-line prototype. Features in the roadmap are planned and are not represented as implemented functionality.

---

## Table of contents

- [Why EvalForge?](#why-evalforge)
- [What it does today](#what-it-does-today)
- [How it works](#how-it-works)
- [Architecture](#architecture)
- [Technology stack](#technology-stack)
- [Getting started](#getting-started)
- [Usage](#usage)
- [Writing evaluation cases](#writing-evaluation-cases)
- [Understanding the quality gate](#understanding-the-quality-gate)
- [Current limitations](#current-limitations)
- [Roadmap](#roadmap)
- [Project structure](#project-structure)
- [Contributing](#contributing)
- [License](#license)

---

## Why EvalForge?

Traditional software tests can verify that functions return expected values. LLM-powered applications are harder to test because responses can vary, and a prompt or model update may improve one behaviour while silently breaking another.

For example, a customer-support assistant may answer a new question correctly but forget its return policy, delivery fee, or support email after a prompt change.

EvalForge explores a simple engineering principle:

**Treat important LLM behaviours as testable requirements, compare changes against a known baseline, and make regressions visible before deployment.**

The initial focus is deliberately narrow: prompt/model regression testing with a local model. The longer-term goal is to grow into a broader evaluation and quality-gating toolkit for AI workflows.

## What it does today

The current v0.1 prototype can:

- Run a JSONL test suite against a locally served Ollama model.
- Check generated answers for required and prohibited terms using whole-word, case-insensitive matching.
- Save a baseline containing the model name, test-case hash, scores, and generated answers.
- Compare a new run with the saved baseline.
- Calculate the average score change and a one-sided 95% bootstrap upper bound over per-case score changes.
- Report a **PASS**, **WARN**, or **BLOCK** decision.
- Return distinct process exit codes so the result can be used by scripts or CI workflows.

### Current quality-gate outcomes

| Outcome | Meaning in v0.1 |
|---|---|
| `PASS` | The average score change is within the configured maximum allowed drop. |
| `WARN` | The average drop exceeds the threshold, but the bootstrap result does not provide sufficient evidence to block. |
| `BLOCK` | The average drop exceeds the threshold and the one-sided bootstrap upper bound is below zero. |

A `WARN` is not treated as a blocking failure by the current CLI. See [Understanding the quality gate](#understanding-the-quality-gate) for details.

## How it works

1. **Define a prompt** — write the system instructions for the application being evaluated.
2. **Create test cases** — describe representative user prompts and the terms each response must include or must not include.
3. **Run a baseline** — evaluate the current prompt and save its results.
4. **Change the prompt or model** — make the change you want to validate.
5. **Run the check** — execute the same test cases again and compare the results with the baseline.
6. **Review the decision** — inspect the score change and any newly failing cases.

```text
                  ┌─────────────────────┐
                  │  System prompt      │
                  └──────────┬──────────┘
                             │
                  ┌──────────▼──────────┐
                  │  Evaluation cases   │
                  │  (cases.jsonl)      │
                  └──────────┬──────────┘
                             │
                  ┌──────────▼──────────┐
                  │  Ollama local model │
                  └──────────┬──────────┘
                             │
                  ┌──────────▼──────────┐
                  │  Response checks    │
                  │  pass / fail        │
                  └──────────┬──────────┘
                             │
              ┌──────────────▼──────────────┐
              │ Compare with saved baseline │
              └──────────────┬──────────────┘
                             │
                  ┌──────────▼──────────┐
                  │ PASS / WARN / BLOCK │
                  └─────────────────────┘
```

## Architecture

The v0.1 implementation is intentionally small and uses Python's standard library.

| Component | Responsibility |
|---|---|
| CLI argument parser | Selects `baseline` or `check` and reads configuration options. |
| Ollama request client | Sends chat requests to the local Ollama API. |
| Case loader | Reads one JSON test case per line from the JSONL file. |
| Response evaluator | Checks `must_include` and `must_not_include` terms. |
| Baseline recorder | Stores the test-case hash, model, and per-case results. |
| Regression gate | Calculates score deltas and applies the configured decision rule. |
| CLI exit status | Exposes the result to shell scripts and automation. |

### Baseline integrity

EvalForge hashes the test-case collection when a run is performed. During a comparison, it checks that the baseline and new run use the same test-case hash. If the test cases have changed, the comparison stops and asks for a new baseline rather than comparing unlike test suites.

## Technology stack

| Technology | Use |
|---|---|
| Python 3.9+ | Core implementation and command-line interface |
| Ollama | Local model serving and inference API |
| Qwen 2.5 3B | Default model configured by the CLI |
| JSON / JSONL | Test-case definitions and result storage |
| Python standard library | HTTP requests, hashing, statistics, file handling, and CLI parsing |
| Git | Version control |

The current prototype does not require a paid hosted LLM API. Model inference runs through the local Ollama service.

---

## Getting started

### Prerequisites

- Python 3.9 or later
- [Ollama](https://ollama.com/download) installed and running
- Git (optional, for cloning the repository)

### 1. Clone the repository

Replace `YOUR_GITHUB_USERNAME` with the GitHub account that hosts this repository.

```bash
git clone https://github.com/YOUR_GITHUB_USERNAME/EvalForge.git
cd EvalForge
```

Alternatively, download the repository ZIP and extract it.

### 2. Set up Python

**Windows PowerShell**

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python --version
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
python --version
```

No third-party Python packages are required by the current v0.1 implementation.

### 3. Install and start Ollama

Install Ollama from its official download page, then pull the default model:

```bash
ollama pull qwen2.5:3b
```

Make sure the Ollama service is running. Its default API address is:

```text
http://localhost:11434
```

### 4. Create the baseline

From the project root, run:

```bash
python evalforge.py baseline --prompt prompt.txt
```

This evaluates the cases in `cases.jsonl` and writes the baseline to `baseline.json`.

### 5. Check the original prompt

```bash
python evalforge.py check --prompt prompt.txt
```

The original prompt should normally produce a `PASS` when the model answers the sample cases as expected.

### 6. Try the deliberately weakened prompt

```bash
python evalforge.py check --prompt bad_prompt.txt
```

The supplied `bad_prompt.txt` is a demonstration prompt that removes the shop-specific facts and response requirements. It is intended to show how a prompt regression can be detected. The exact outcome depends on the model's generated answers, so it should be verified in your environment.

---

## Usage

### Create a baseline

```bash
python evalforge.py baseline \
  --prompt prompt.txt \
  --cases cases.jsonl \
  --baseline baseline.json
```

### Compare a prompt against the baseline

```bash
python evalforge.py check \
  --prompt prompt.txt \
  --cases cases.jsonl \
  --baseline baseline.json
```

### Configure the model and Ollama endpoint

```bash
python evalforge.py check \
  --prompt prompt.txt \
  --model qwen2.5:3b \
  --url http://localhost:11434
```

### Configure the maximum allowed average score drop

```bash
python evalforge.py check \
  --prompt prompt.txt \
  --max-drop 0.05
```

`--max-drop 0.05` permits an average score drop of up to 5 percentage points before the statistical decision logic considers a warning or block.

### CLI options

| Option | Default | Description |
|---|---|---|
| `command` | Required | `baseline` or `check` |
| `--prompt` | `prompt.txt` | System prompt file to evaluate |
| `--cases` | `cases.jsonl` | JSONL test-case file |
| `--baseline` | `baseline.json` | Baseline file to save or compare against |
| `--model` | `qwen2.5:3b` | Ollama model name |
| `--url` | `http://localhost:11434` | Ollama server base URL |
| `--max-drop` | `0.05` | Maximum permitted average score drop |

### Exit codes

| Code | Meaning |
|---:|---|
| `0` | `PASS` or `WARN`, or successful baseline creation |
| `1` | `BLOCK` |
| `2` | Evaluation could not run because of an input, file, or request-related error caught by the CLI |

---

## Writing evaluation cases

Test cases are stored in `cases.jsonl`, with one JSON object per line.

Example:

```json
{"id":"return_days","prompt":"How many days do I have to return an item?","must_include":["7"]}
{"id":"support_email","prompt":"What is your support email?","must_include":["help@demo.shop"]}
{"id":"payment","prompt":"Do you accept UPI?","must_include":["yes"]}
```

### Supported fields

| Field | Required | Description |
|---|---|---|
| `id` | Yes | Unique identifier used in the results |
| `prompt` | Yes | User message sent to the model |
| `must_include` | No | Terms that must appear in the generated response |
| `must_not_include` | No | Terms that must not appear in the generated response |

The current evaluator uses case-insensitive whole-word matching. For example, a required term `7` does not match `17`.

### Tips for useful test cases

- Test important facts, constraints, and behaviours in your application.
- Keep case IDs stable so regressions are easy to identify.
- Include both positive requirements and terms that should not appear.
- Use realistic user questions rather than testing only exact wording.
- Keep the test suite unchanged when comparing against an existing baseline. If the suite changes, create a new baseline.

---

## Understanding the quality gate

For each case, v0.1 records a binary score:

- `1` when all required terms are present and no prohibited terms are present.
- `0` otherwise.

It then calculates the mean score for the new run and compares each case's score with the corresponding baseline score.

The average per-case change is:

```text
delta = mean(new case scores - baseline case scores)
```

A deterministic bootstrap procedure resamples the per-case score changes 5,000 times using a fixed random seed and calculates a one-sided 95% upper bound for the mean change.

The current decision rule is:

- If `delta >= -max_drop`, return `PASS`.
- Otherwise, if the upper bound is below zero, return `BLOCK`.
- Otherwise, return `WARN`.

This is an early, lightweight regression gate — not a comprehensive statistical guarantee. Its reliability depends on the number, quality, and representativeness of the test cases.

---

## Current limitations

EvalForge v0.1 is an experimental starting point. It is important to understand what it does not yet do:

- **Keyword-based evaluation:** it checks term presence, not semantic correctness, factual accuracy, helpfulness, or reasoning quality.
- **Single local inference interface:** it currently calls the Ollama chat API.
- **Sequential execution:** test cases run one after another.
- **No built-in CI integration yet:** the exit codes can be used by automation, but a ready-to-use GitHub Actions workflow is not currently included.
- **No experiment dashboard:** results are stored as JSON files.
- **No token or cost accounting:** token usage and provider costs are not currently measured.
- **No MCP or agent-trajectory evaluation:** tool calls and multi-step agent behaviour are future directions, not current features.
- **Small test suites need care:** bootstrap estimates from a small number of cases can be unstable.
- **Model output variability:** temperature and seed are configured for repeatability, but exact reproducibility can still depend on the model and runtime environment.

These limitations are part of the development plan: the project will evolve by adding measurable capabilities rather than claiming features before they exist.

## Roadmap

The roadmap is directional. Items below are planned work and may change as the project develops.

### Phase 1 — Reliable evaluation foundation

- [x] Local Ollama inference
- [x] JSONL-based test cases
- [x] Required and prohibited term checks
- [x] Baseline creation and comparison
- [x] Regression decisions and process exit codes
- [ ] Automated unit tests for the evaluator and gate
- [ ] Better validation and actionable error messages
- [ ] More robust handling of model/API timeouts and malformed responses
- [ ] Structured per-case regression reports

### Phase 2 — Stronger evaluation methods

- [ ] Semantic and rubric-based evaluation
- [ ] Pluggable evaluation metrics
- [ ] Dataset versioning and baseline management
- [ ] Repeated runs and variance reporting
- [ ] More robust statistical analysis
- [ ] Evaluation of latency and resource usage

### Phase 3 — AI workflow and agent evaluation

- [ ] RAG retrieval and answer-quality evaluation
- [ ] Multi-step agent trajectory evaluation
- [ ] Tool-call correctness and MCP workflow evaluation
- [ ] Trace capture and workflow-level diagnostics
- [ ] Failure categorisation and regression analysis

### Phase 4 — Developer and CI experience

- [ ] GitHub Actions integration and configurable quality gates
- [ ] Machine-readable reports for CI systems
- [ ] HTML evaluation reports and experiment comparison
- [ ] Provider-agnostic model adapters
- [ ] Optional API/backend and dashboard
- [ ] Documentation, examples, and contribution guides

---

## Project structure

```text
EvalForge/
├── evalforge.py       # CLI, inference, evaluation, baseline, and regression gate
├── prompt.txt         # Example system prompt
├── bad_prompt.txt     # Deliberately weakened prompt for regression demonstration
├── cases.jsonl        # Evaluation test cases
├── README.md          # Project documentation
├── .gitignore         # Excludes local/generated files from Git
├── baseline.json      # Generated baseline (created when baseline command runs)
└── last_run.json      # Generated latest check results
```

`baseline.json` and `last_run.json` are generated at runtime and should generally remain local rather than being committed as personal or machine-specific evaluation output.

## Contributing

Contributions, bug reports, and suggestions are welcome.

1. Fork the repository.
2. Create a feature branch.
3. Make a focused change.
4. Add or update tests where applicable.
5. Run the relevant checks locally.
6. Open a pull request describing the change and its motivation.

For larger changes, open an issue first to discuss the design and intended behaviour.

## License

A license has not yet been selected for this repository. Until a license file is added, do not assume that the code is available for unrestricted reuse, modification, or redistribution.

---

**EvalForge is being built in the open.** The goal is to make AI application changes more measurable, reviewable, and safer to ship — starting with a small local-first regression-testing engine and expanding through tested, documented improvements.

## License

EvalForge is licensed under the [MIT License](LICENSE).

You are free to use, modify, and distribute this project in accordance with the license terms.