# DataPilot AI

**A local-first, agentic AI workspace for data analysis, visualization and reporting.**

![Status](https://img.shields.io/badge/status-active_development-orange)
![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![React](https://img.shields.io/badge/React-20232A?logo=react&logoColor=61DAFB)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Tests](https://img.shields.io/badge/tests-1509_passed-brightgreen)
![Build](https://img.shields.io/badge/build-passing-brightgreen)

## Overview

DataPilot AI turns CSV and Excel datasets into an interactive analytical workspace. Users can explore data, ask natural-language questions, discover patterns, assess data quality and export evidence-backed reports without manually writing Python or SQL.

The project combines local language model inference with deterministic analytical tools. The model assists with interpretation and finding selection; Pandas and DuckDB perform the actual calculations. Structured validation and supporting evidence make analytical results inspectable and reproducible.

> **Development status:** 13 of 14 major implementation milestones completed. Final conversational intelligence and application refinement are underway. This is a development-stage application, not a production-ready service.

## Features

| Capability | Current implementation |
| --- | --- |
| Dataset management | CSV/XLSX ingestion, profiling, local storage and retrieval |
| AI Analyst | Schema-aware natural-language planning and validated tool execution |
| Statistical analysis | Descriptive statistics, quartiles, Pearson correlation and IQR outliers |
| Query engine | Grouped aggregation, ranking, distinct values and compound filtering |
| Transformations | Temporary duplicate, missing-value and outlier exclusion; before/after comparisons |
| Automated exploration | Budgeted analytical operations and evidence-grounded insights |
| Visualization | Interactive charts, structured result tables and analytical comparisons |
| Data quality | Missing values, duplicates, inconsistent categories and whitespace detection |
| Reporting | PDF, CSV and JSON exports with supporting evidence |
| Local AI | Ollama with Qwen3:1.7b, optional evidence selection and deterministic fallback |

## Architecture

```mermaid
flowchart TD
    U[User] --> F[React and Recharts]
    F --> A[FastAPI]
    A --> D[Dataset ingestion and profiling]
    D --> S[Local storage]
    A --> P[Hybrid analytical planner]
    P --> I[Deterministic intent parser]
    P --> L[Ollama / Qwen3]
    I --> V[Schema and semantic validation]
    L --> V
    V --> E[Controlled tool execution]
    S --> E
    E --> B[Pandas and DuckDB]
    B --> R[Verified analytical results]
    R --> G[Grounded insight generation]
    G --> T[Response rendering]
    R --> T
    T --> F
    R --> X[Charts and report exports]
    X --> F
```

### Analytical workflow

1. Upload a dataset and generate its profile.
2. Interpret a question against the available dataset schema.
3. Compile and validate a structured analytical plan.
4. Execute approved operations using deterministic tools.
5. Generate, rank and deduplicate evidence-backed insights.
6. Render the answer, supporting results and relevant visualizations.

Optional LLM-assisted finding selection is constrained to existing evidence. Unrestricted natural-language synthesis and conversational follow-ups are still being developed.

## Technology stack

| Layer | Technologies |
| --- | --- |
| Frontend | React, Vite, Tailwind CSS, Recharts |
| Backend | Python, FastAPI, Uvicorn |
| Analytics | Pandas, NumPy, DuckDB, openpyxl |
| Agent orchestration | LangGraph, LangChain, Pydantic |
| Local inference | Ollama, Qwen3:1.7b |
| Reporting | ReportLab, CSV, JSON |
| Testing | pytest, Hypothesis, Node.js test runner |

## Example questions

- What is the average revenue?
- Show the five highest salaries.
- Identify outliers in delivery duration.
- Is there a correlation between temperature and humidity?
- Calculate average score by classroom.
- Show records where units exceed five and revenue exceeds 1,000.
- Compare average revenue before and after excluding revenue outliers.

These illustrate supported analytical patterns, not hardcoded dataset domains. Column names must correspond to the selected dataset.

## Application modules

| Module | Purpose |
| --- | --- |
| Dashboard | Dataset overview and analytical entry point |
| Upload | Dataset ingestion |
| Explorer | Inspect records and column profiles |
| Analyst | Natural-language analysis and supporting evidence |
| Charts | Interactive visual exploration |
| Quality | Identify data quality problems |
| Reports | Export analytical findings |
| Settings | Backend and local model status |

## Repository structure

```text
Data-Pilot-AI/
├── analysis/                 # Profiling, statistics, SQL and transformations
├── backend/
│   ├── main.py               # FastAPI application
│   ├── report_export.py      # Report generation
│   ├── agent/                # Planning, validation, insights and responses
│   └── services/             # Dataset storage and analytical execution
├── frontend/
│   ├── src/
│   │   ├── pages/            # Application modules
│   │   └── services/         # API and presentation utilities
│   ├── tests/
│   └── package.json
├── tests/                    # Python regression and integration tests
├── benchmark_agent_e2e.py
├── benchmark_parser.py
├── benchmark_planner.py
├── benchmark_verified.py
└── README.md
```

## Getting started

### Prerequisites

Install Python, Node.js/npm, Git and [Ollama](https://ollama.com/). A GPU is helpful for local inference but is not required for deterministic calculations.

### 1. Clone and configure the backend

```bash
git clone https://github.com/Ayman047/Data-Pilot-AI.git
cd Data-Pilot-AI
python -m venv .venv
```

Activate the environment on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

On Linux/macOS:

```bash
source .venv/bin/activate
```

Install the primary development dependencies:

```bash
python -m pip install fastapi uvicorn python-multipart pandas numpy duckdb openpyxl pydantic langgraph langchain langchain-ollama ollama reportlab pytest hypothesis httpx
```

A pinned dependency manifest and clean-install verification are pending; these installation instructions are provisional.

### 2. Configure local AI

```bash
ollama pull qwen3:1.7b
```

Start Ollama if it is not already running (`ollama serve`).

### 3. Run the backend

From the repository root:

```bash
python -m uvicorn backend.main:app --reload
```

API documentation: <http://localhost:8000/docs>

### 4. Run the frontend

In a separate terminal, from the repository root:

```bash
cd frontend
npm ci
npm run dev
```

Open <http://localhost:5173>.

## Testing and engineering quality

Latest recorded development verification:

| Verification | Result |
| --- | ---: |
| Python regression tests | 1,509 passed |
| Frontend tests (previous run) | 7 passed |
| Earlier end-to-end agent benchmark | 72/72 passed |
| Application smoke checks | 8/8 completed |
| Production build | Passed (6.42 s) |
| PDF, CSV and JSON exports | Verified |

Tests cover statistical correctness, property-based generated inputs, schema validation, intent parsing, hybrid planning, compound conditions, transformations, insight generation, response rendering, model failure fallback, API integration and reporting.

```bash
# From the repository root
python -m pytest tests/ -q
npm --prefix frontend run build
```

```bash
cd frontend
node --test tests/*.test.mjs
```

These are recorded development results, not a live CI badge or a guarantee of universal analytical accuracy.

## Development roadmap

### Phase 14.1 — Conversational intelligence (in progress)

- [x] Question-specific response rendering and numerical formatting
- [x] Insight ranking and duplicate suppression
- [x] Optional LLM-assisted evidence selection and validation
- [x] Model failure fallback and structured result tables
- [x] Backend Ollama connectivity checks and settings updates
- [ ] Dataset-scoped conversational memory and follow-up questions
- [ ] Broader natural-language interpretation and ambiguity handling
- [ ] Evidence-grounded natural explanations
- [ ] Context isolation and prevention of incorrect filter inheritance
- [ ] Live model evaluation across unfamiliar datasets and conversational regression tests

### Phase 14.2 — Data cleaning workspace

- [ ] Missing-value treatment, duplicate removal and category normalization
- [ ] Whitespace cleanup, type conversion and controlled outlier treatment
- [ ] Preview changes and compare quality metrics before and after cleaning
- [ ] Transformation history and undo support
- [ ] Save cleaned datasets separately while preserving originals
- [ ] Automated cleaning workflow verification

### Phase 14.3 — Application and reporting refinement

- [ ] Improve dashboard, navigation, exploration and responsive layouts
- [ ] Refine chart recommendations, customization and result tables
- [ ] Improve report layouts, executive summaries and chart exports
- [ ] Consistent loading states, error handling and accessibility
- [ ] Improve settings and model configuration

### Phase 14.4 — Performance and security

- [ ] Frontend code splitting and bundle optimization
- [ ] Large-dataset performance and local inference benchmarks
- [ ] Resource limits, request timeouts and storage management
- [ ] Malformed-file handling and prompt injection resistance evaluation
- [ ] API security, access-control and dependency review
- [ ] Improved logging and error diagnostics

### Phase 14.5 — Release preparation

- [ ] Pinned Python dependencies and reproducible installation
- [ ] Cross-platform compatibility checks
- [ ] Application screenshots, demonstration video and synthetic example datasets
- [ ] Final documentation and regression testing
- [ ] License selection, release packaging and stable release

## Known limitations

- Natural-language understanding is limited to supported analytical pathways.
- Full conversational memory and free-form grounded explanations are not yet implemented.
- Persistent cleaning workflows are still planned; current analytical transformations are temporary.
- Large-dataset performance and live model quality require further evaluation.
- The production build reports a non-blocking JavaScript chunk-size warning.
- Production-grade authentication, multi-user isolation and a complete security audit are pending.

DataPilot AI is intended for local development and evaluation. Do not expose the development API publicly without appropriate security controls.

## Author

**Ayman Mohammed Shabbir** — Computer Science and Engineering (Data Science)

[GitHub profile](https://github.com/Ayman047) · [Project repository](https://github.com/Ayman047/Data-Pilot-AI)

## License

A project license has not yet been selected.
