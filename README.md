# Innodata AI Hackathon

A collaborative hackathon project focused on building reproducible AI
task-generation pipelines or visual problem/model-evaluation workflows,
following the official participant guide.

> **Hackathon tracks:** Track 1 --- Coding Task Factory · Track 2 ---
> Visual Problem & Model Evaluation\
> **Finalist presentation:** December 20\
> **Team size:** 1--4 participants

------------------------------------------------------------------------

## Project Overview

This repository contains our team's implementation, experiments,
validation evidence, documentation, and demo materials for the Innodata
AI Hackathon.

We will select and implement **one** of the two tracks:

-   **Track 1 --- Coding Task Factory:** Build an automated pipeline
    that inspects an approved starter repository and generates five
    meaningfully different feature-development task packages.
-   **Track 2 --- Visual Problem & Model Evaluation:** Define a
    practical visual problem, build an evaluation pipeline, and document
    model strengths, weaknesses, and findings.

Update this README as the project develops. Replace the placeholders
below with the team's actual decisions and links.

## Track Selection

**Selected track:** `TODO: Track 1 or Track 2`

**Problem statement:**\
`TODO: Briefly describe the problem our team is solving and why it matters.`

**Team members:**

  Name     Role / responsibility
  -------- -----------------------
  `TODO`   `TODO`
  `TODO`   `TODO`
  `TODO`   `TODO`
  `TODO`   `TODO`

------------------------------------------------------------------------

## Track 1 --- Coding Task Factory

Complete this section if the team selects Track 1.

### Objective

Create an automated task factory---not a collection of manually written
tasks. Given a local clone of one approved repository at a recorded
commit, the pipeline should generate **five distinct feature-development
tasks**.

Tasks must introduce new features or change existing behaviour. Bug-fix
tasks are out of scope. Each task must start from an unmodified
repository at a real commit where the original test suite passes.

### Approved starter repositories

Choose exactly one:

  ---------------------------------------------------------------------------------------------------------------------------------
  Repository                                                                        Language                Test runner /
                                                                                                            validation
  --------------------------------------------------------------------------------- ----------------------- -----------------------
  [`pallets/click`](https://github.com/pallets/click)                               Python                  `pytest`

  [`colinhacks/zod`](https://github.com/colinhacks/zod)                             JavaScript / TypeScript `vitest`

  [`open-source-parsers/jsoncpp`](https://github.com/open-source-parsers/jsoncpp)   C++                     CMake and `ctest`
  ---------------------------------------------------------------------------------------------------------------------------------

**Chosen repository:** `TODO`\
**Base commit (full 40-character SHA):** `TODO`\
**Release tag, if applicable:** `TODO`

The selected commit must be stable, build successfully, and pass the
repository's existing tests. Generated features must not already exist
upstream.

### Task package structure

Each generated task must follow the Harbor task-package interface:

``` text
task-name/
├── instruction.md
├── solution/
│   └── ... reference implementation / patch
├── tests/
│   ├── ... feature tests and test runners
│   ├── fail_to_pass.json
│   └── pass_to_pass.json
├── environment/
│   └── Dockerfile
└── task.toml
```

-   `instruction.md` contains the complete task requirements and is the
    only file visible to the evaluated coding agent.
-   `solution/` contains the reference implementation.
-   `tests/` contains feature tests, regression-test information, and
    test runners.
-   `environment/` defines the Docker environment.
-   `task.toml` records repository metadata, licensing, and the full
    `base_commit` SHA.

### Task variation requirements

The factory must produce five substantively different tasks from the
same repository. Variation must change behaviour, rules, or
interactions---not merely wording, names, or superficial details.

### Track 1 environment

Requirements:

-   Docker running locally
-   Git
-   Harbor `0.25.x`
-   Python environment for installing/running Harbor
-   Model API access, with keys stored in environment variables

Install Harbor:

``` bash
pip install "harbor==0.25.*"
```

Use the selected repository's own language, dependencies, build process,
and test runner for generated tasks.

### Harbor validation

Run these checks for every task package:

**1. Baseline / no-op check**

``` bash
harbor run -p <task_dir> -a nop -k 1 -o <out_dir> --no-delete -y
```

Expected result:

-   Reward: `0.0`
-   New feature tests fail because the feature has not been implemented.
-   Existing regression tests pass.

**2. Oracle / reference-solution check**

``` bash
harbor run -p <task_dir> -a oracle -k 1 -o <out_dir> --no-delete -y
```

Expected result:

-   Reward: `1.0`
-   All feature tests and regression tests pass.

A regression-test failure results in a reward of `0.0`. If all feature
tests pass and no regression tests fail, the reward is `1.0`; otherwise,
it reflects the proportion of passing feature tests. A null reward
indicates an environment/runtime failure.

Record command output, logs, failures, and any manual fixes. Mutation
testing is strongly recommended to show that feature tests catch
deliberately incorrect implementations.

------------------------------------------------------------------------

## Track 2 --- Visual Problem & Model Evaluation

Complete this section if the team selects Track 2.

### Objective

Choose an image family and define a visual problem with practical
impact. Build a repeatable pipeline to evaluate models on that problem.

### Planned work

1.  Define the image family and the real-world problem.
2.  Explain why the problem matters and what a successful model should
    do.
3.  Prepare the evaluation data and document its source and any relevant
    usage restrictions.
4.  Implement the evaluation pipeline.
5.  Run the selected model(s) and record results.
6.  Analyse model strengths, weaknesses, common failure cases, and
    limitations.
7.  Submit the pipeline, task outputs, and findings.

**Image family:** `TODO`\
**Visual problem:** `TODO`\
**Model(s) to evaluate:** `TODO`\
**Evaluation metrics:** `TODO`

------------------------------------------------------------------------

## Repository Structure

The structure below is a suggested starting point. Adapt it to the
selected track.

``` text
.
├── README.md
├── src/                    # Pipeline implementation
├── configs/                # Configuration files
├── data/                   # Data instructions / small permitted samples
├── outputs/                # Generated tasks or evaluation outputs
├── tests/                  # Project-level tests
├── docs/                   # Technical explanation and design notes
├── evidence/               # Validation logs, metrics, failure cases
└── demo/                   # Walkthrough/demo assets
```

Do not commit API keys, passwords, private credentials, or
large/unlicensed datasets. Keep secrets in environment variables and
provide a `.env.example` containing placeholder variable names only.

## Setup & Usage

Add the actual commands for this project once implementation begins.

``` bash
# Clone the repository
git clone <repository-url>
cd <repository-folder>

# Create and activate a virtual environment if the project uses Python
python -m venv .venv

# Windows PowerShell
.\.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate

# Install project dependencies (replace with the project's actual command)
pip install -r requirements.txt
```

**Run the pipeline:** `TODO: Add the exact command`\
**Run project tests:** `TODO: Add the exact command`

------------------------------------------------------------------------

## Deliverables Checklist

-   [ ] Runnable source code with setup and execution instructions
-   [ ] Sample outputs (five task packages for Track 1, or evaluation
    outputs/findings for Track 2)
-   [ ] Validation evidence: logs, metrics, failure cases, and
    documented manual fixes
-   [ ] Technical explanation: architecture, assumptions, reused
    components, model/tool choices, and methodology
-   [ ] Walkthrough video demonstrating the pipeline end-to-end
-   [ ] All models, coding agents, and tools declared in the technical
    documentation

### Track 1 additional checks

-   [ ] Exactly one approved starter repository selected
-   [ ] Full 40-character base commit SHA recorded in each `task.toml`
-   [ ] Original tests pass at the selected base commit
-   [ ] Five substantively different feature-development tasks generated
-   [ ] No bug-fix tasks and no tasks starting from a modified
    repository
-   [ ] Every task has the required Harbor package structure
-   [ ] Baseline (`nop`) and oracle checks run successfully

### Track 2 additional checks

-   [ ] Image family and practical visual problem clearly defined
-   [ ] Pipeline and task outputs included
-   [ ] Model strengths, weaknesses, and failure cases documented

------------------------------------------------------------------------

## Collaboration Workflow

We use a branch-and-pull-request workflow so that changes can be
reviewed before entering the shared `main` branch.

1.  Pull the latest `main` branch before starting work.
2.  Create a separate branch for each feature, fix, or documentation
    change.
3.  Make changes and run relevant checks.
4.  Commit changes with a clear message.
5.  Push the branch to GitHub.
6.  Open a Pull Request (PR) targeting `main`.
7.  Ask a teammate to review and approve the PR.
8.  Merge only after approval and after resolving requested changes.

Suggested branch names:

``` text
docs/add-project-readme
feat/task-generation-pipeline
feat/visual-evaluation-pipeline
test/add-harbor-validation
```

Suggested commit messages:

``` text
docs: add project README
feat: implement task generation pipeline
test: add task validation checks
docs: document model evaluation findings
```

See the contribution steps below for the exact Git commands.

------------------------------------------------------------------------

## Evaluation Priorities

The submission should prioritise:

-   **Implementation and repeatability:** Judges must be able to run the
    project in a standardised Docker environment.
-   **Validity and validation evidence:** Follow the required validation
    process and demonstrate test-suite integrity.
-   **Task quality and novelty:** Tasks should be realistic, clearly
    specified, and meaningfully different.

## Security & Responsible Use

-   Do not create or exploit vulnerabilities or include malicious code.
-   Do not require external network access or real credentials in task
    tests.
-   Keep API keys and credentials out of source control.
-   Declare models, coding agents, and tools used.
-   Respect the selected repository's licence and the usage terms of all
    datasets and assets.

------------------------------------------------------------------------

## Important Dates

-   **Finalist presentation:** December 20
-   **Other deadlines:**
    `TODO: Add any team/event deadlines confirmed by the organisers`

## References

-   [Harbor documentation /
    repository](https://github.com/laude-institute/harbor)
-   [Click repository](https://github.com/pallets/click)
-   [Zod repository](https://github.com/colinhacks/zod)
-   [JsonCpp repository](https://github.com/open-source-parsers/jsoncpp)

------------------------------------------------------------------------

## Maintainers

For questions about this project, contact the team through the
hackathon's agreed communication channel.

**Status:** `In progress`
