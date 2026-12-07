\# DataPilot AI



\### Local-first, agentic AI-powered data analytics platform



!\[Status](https://img.shields.io/badge/Status-Active%20Development-orange)

!\[Python](https://img.shields.io/badge/Python-3776AB?logo=python\&logoColor=white)

!\[React](https://img.shields.io/badge/React-20232A?logo=react\&logoColor=61DAFB)

!\[FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi\&logoColor=white)

!\[Tests](https://img.shields.io/badge/Python%20Tests-1509%20Passed-brightgreen)

!\[Build](https://img.shields.io/badge/Production%20Build-Passing-brightgreen)



\## Overview



\*\*DataPilot AI\*\* is a local-first, AI-powered data analytics application designed to make data exploration, statistical analysis, visualization, data quality assessment, and reporting accessible through a unified interface.



The platform enables users to upload structured datasets, explore their contents, ask analytical questions in natural language, identify meaningful patterns, and generate evidence-backed reports without manually writing analytical code or SQL queries.



Unlike conventional AI chatbots that rely primarily on language models to generate answers, DataPilot AI combines deterministic analytical tools with a structured AI planning and execution pipeline.



The objective is to ensure that analytical findings are derived from actual dataset computations rather than fabricated by a language model.



DataPilot AI is currently under active development, with its core analytical infrastructure implemented and the final application refinement phase underway.



\---



\## Project Objectives



\- Simplify data analysis through natural-language interaction.

\- Provide accurate, reproducible, and evidence-backed analytical results.

\- Automatically discover meaningful patterns and data quality issues.

\- Reduce dependence on manual SQL queries and Python scripts.

\- Support multiple dataset structures without domain-specific hardcoding.

\- Enable local AI inference without requiring paid cloud-based LLM APIs.

\- Provide transparent analytical execution and supporting evidence.

\- Integrate data exploration, analysis, visualization, cleaning, and reporting into a single application.



\---



\## Key Features



\### 1. Dataset Management



\- CSV and Excel (.xlsx) file uploads.

\- Backend-powered dataset parsing.

\- Automatic dataset profiling.

\- Persistent local dataset storage.

\- Dataset retrieval and deletion.

\- Dataset-specific analytical sessions.

\- File validation and upload size restrictions.

\- Automatic column type identification.

\- Detection of identifier, numerical, categorical, and date columns.



\### 2. Automated Data Profiling



DataPilot AI automatically generates a comprehensive overview of uploaded datasets.



Supported profiling capabilities include:



\- Total rows and columns.

\- Missing-value detection.

\- Duplicate record detection.

\- Unique-value counts.

\- Numerical summaries.

\- Column type identification.

\- Interquartile range-based outlier detection.

\- Inconsistent categorical value detection.

\- Leading and trailing whitespace detection.



These findings provide an initial understanding of dataset structure and quality before further analysis.



\### 3. AI-Powered Analytical Assistant



Users can interact with their datasets using natural-language questions.



The analytical assistant translates supported requests into structured analytical operations, validates the requested operations, executes them against the dataset, and produces evidence-backed responses.



Example questions:



\- What is the average revenue?

\- Show the five highest salaries.

\- How many missing values are present?

\- Identify outliers in delivery duration.

\- Is there a correlation between temperature and humidity?

\- Calculate the average score by classroom.

\- Show records where quantity is greater than five.

\- Calculate average revenue after excluding outliers.

\- Compare average revenue before and after removing outliers.

\- Show records where units are greater than five and revenue exceeds 1,000.



These examples illustrate supported analytical patterns. The system is designed to work with different datasets and column names rather than relying on predefined business domains.



Broader natural-language interpretation and conversational follow-up support are currently being developed.



\### 4. Hybrid Analytical Planning



DataPilot AI uses a hybrid approach to analytical request processing.



The system incorporates:



\- Deterministic intent parsing.

\- Schema-aware column resolution.

\- Structured intent representation.

\- LLM-assisted intent extraction.

\- Analytical plan compilation.

\- Semantic validation.

\- Tool argument validation.

\- Controlled analytical execution.

\- Deterministic response rendering.

\- Evidence-grounded insight generation.



Supported requests can be processed through deterministic pathways, reducing unnecessary language model calls.



Language model assistance is available for selected interpretation and insight-selection tasks.



This architecture prioritizes analytical reliability over unrestricted text generation.



\### 5. Statistical Analysis Engine



The analytical engine is powered by Pandas, NumPy, and DuckDB.



| Operation | Support |

|---|---|

| Dataset summary | Implemented |

| Missing-value analysis | Implemented |

| Mean and median | Implemented |

| Minimum and maximum | Implemented |

| Standard deviation | Implemented |

| Sum and count | Implemented |

| Quartile analysis | Implemented |

| IQR outlier detection | Implemented |

| Pearson correlation | Implemented |

| Category frequency analysis | Implemented |

| Distinct-value extraction | Implemented |

| Grouped aggregation | Implemented |

| Top and bottom record retrieval | Implemented |

| Conditional filtering | Implemented |

| Compound conditions | Implemented |

| Filtered statistical analysis | Implemented |

| Before-and-after comparisons | Implemented |



The analytical engine performs calculations independently of the language model.



\### 6. Advanced Filtering and Transformations



DataPilot AI supports structured analytical conditions and temporary dataset transformations.



Supported capabilities include:



\- Numerical comparisons.

\- Equality and inequality conditions.

\- Compound AND/OR conditions.

\- Range-based filtering.

\- Missing-value conditions.

\- Filtered analytical operations.

\- Temporary duplicate removal.

\- Temporary missing-value exclusion.

\- Temporary outlier exclusion.

\- Before-and-after statistical comparisons.



Analytical transformations operate on working data rather than automatically modifying the original stored dataset.



A dedicated persistent data-cleaning workflow is planned for the final development phase.



\### 7. Automated Exploratory Data Analysis



The application includes an automated exploration engine capable of executing multiple analytical operations within a controlled operation budget.



It can identify:



\- Missing values.

\- Duplicate records.

\- Unusual numerical distributions.

\- Potential outliers.

\- Correlations between numerical variables.

\- Differences between categorical groups.

\- Category frequency patterns.

\- Data consistency problems.



The exploration engine produces structured analytical results that can be used by the insight-generation, visualization, and reporting systems.



\### 8. Evidence-Grounded Insight Generation



DataPilot AI generates insights from verified analytical results.



Its insight-generation pipeline supports:



\- Individual result interpretation.

\- Cross-result analytical insights.

\- Insight prioritization.

\- Duplicate insight suppression.

\- Correlation-strength-based prioritization.

\- Grouped analytical comparisons.

\- Analytical scope preservation.

\- Supporting evidence references.



Rather than presenting unsupported findings, the system associates insights with their underlying analytical operations and result values.



Optional LLM-assisted insight selection has also been introduced, allowing the local model to select relevant findings from existing verified evidence.



\### 9. Interactive Data Visualization



The application includes interactive visualizations powered by Recharts.



Supported visualization capabilities include:



\- Numerical distribution analysis.

\- Histograms.

\- Scatter plots.

\- Bar charts.

\- Categorical frequency charts.

\- Missing-value visualizations.

\- Grouped analytical comparisons.

\- Before-and-after comparisons.



Visualizations can be generated from dataset exploration and analytical results.



The application also provides structured result tables for supported analytical operations.



\### 10. Data Quality Assessment



The Data Quality interface provides visibility into common dataset problems, including:



\- Missing values.

\- Duplicate records.

\- Numerical outliers.

\- Inconsistent categorical values.

\- Unnecessary whitespace.

\- Column-level quality issues.



Data quality detection is implemented.



The upcoming cleaning workflow will extend this functionality with controlled transformations, previews, undo support, and the ability to save cleaned datasets separately.



\### 11. Reporting and Export



DataPilot AI supports exporting analytical findings and their associated evidence.



Currently supported formats:



\- PDF

\- CSV

\- JSON



Reports can include dataset information, analytical findings, supporting results, and data quality observations.



The reporting system is intended to preserve analytical transparency rather than presenting conclusions without supporting evidence.



Further improvements to report formatting, chart integration, and executive summaries are planned.



\### 12. Local AI Inference



DataPilot AI integrates with Ollama for local language model inference.



The current default model is:



`qwen3:1.7b`



The smaller model was selected to balance inference performance, hardware requirements, and analytical assistance.



The application does not require a paid cloud-based LLM API for its current core functionality.



Deterministic analytical operations remain independent of the language model, and supported response-synthesis operations include fallback behavior when model assistance is unavailable.



\---



\## System Architecture



```mermaid

flowchart TD

&#x20;   U\[User] --> F\[React Frontend]

&#x20;   F --> A\[FastAPI Backend]



&#x20;   A --> D\[Dataset Management]

&#x20;   D --> S\[Local Dataset Storage]

&#x20;   D --> P\[Data Profiling]



&#x20;   A --> H\[Hybrid Analytical Planner]

&#x20;   H --> I\[Deterministic Intent Parser]

&#x20;   H --> L\[Ollama - Qwen3]



&#x20;   I --> V\[Structured Plan Validation]

&#x20;   L --> V



&#x20;   V --> E\[Analytical Execution Engine]

&#x20;   S --> E



&#x20;   E --> PD\[Pandas and NumPy]

&#x20;   E --> DB\[DuckDB]



&#x20;   PD --> R\[Verified Analytical Results]

&#x20;   DB --> R



&#x20;   R --> G\[Grounded Insight Engine]

&#x20;   R --> T\[Response Renderer]

&#x20;   G --> T



&#x20;   T --> F

&#x20;   R --> C\[Visualization and Reporting]

&#x20;   C --> F

```



\### Analytical Execution Workflow



1\. The user uploads or selects a dataset.

2\. The backend parses and profiles the dataset.

3\. The user submits an analytical question.

4\. The hybrid planner interprets the request.

5\. Column references and analytical arguments are resolved against the dataset schema.

6\. The proposed analytical operations are validated.

7\. Pandas or DuckDB executes the approved operations.

8\. Structured analytical results are returned.

9\. Relevant insights are generated and prioritized.

10\. The response renderer produces an evidence-backed answer.

11\. Results are displayed through the frontend and made available for reporting.



\### Design Principles



\*\*Deterministic calculations\*\*



Numerical results are calculated using analytical libraries rather than generated by the language model.



\*\*Schema grounding\*\*



Analytical requests are validated against the available dataset columns and supported operations.



\*\*Controlled tool execution\*\*



The agent operates through registered analytical tools with structured argument validation.



\*\*Evidence preservation\*\*



Analytical results remain available as supporting evidence for generated findings.



\*\*Local-first operation\*\*



Datasets and language model inference are designed to operate within the local application environment.



\*\*Modular architecture\*\*



Planning, execution, validation, insight generation, response rendering, and presentation are separated into dedicated components.



\---



\## Technology Stack



| Layer | Technology |

|---|---|

| Frontend | React |

| Build tooling | Vite |

| Styling | Tailwind CSS |

| Visualization | Recharts |

| Backend | FastAPI |

| Backend server | Uvicorn |

| Programming language | Python |

| Data processing | Pandas, NumPy |

| Analytical query engine | DuckDB |

| Agent orchestration | LangGraph |

| LLM integration | LangChain, Ollama |

| Local language model | Qwen3:1.7b |

| Schema validation | Pydantic |

| Excel processing | openpyxl |

| PDF generation | ReportLab |

| Python testing | pytest |

| Property-based testing | Hypothesis |

| Frontend testing | Node.js test runner |

| Version control | Git and GitHub |



\---



\## Application Modules



| Module | Purpose |

|---|---|

| Dashboard | Dataset overview and analytical entry point |

| Upload | CSV and Excel dataset ingestion |

| Data Explorer | Dataset inspection and column exploration |

| AI Analyst | Natural-language analytical interaction |

| Charts | Interactive data visualization |

| Data Quality | Detection of dataset quality problems |

| Reports | Analytical findings and evidence export |

| Settings | Backend and local AI configuration status |



\---



\## Project Structure



```text

Data-Pilot-AI/

│

├── analysis/

│   ├── profiler.py

│   ├── pandas\_tools.py

│   ├── sql\_tools.py

│   ├── condition\_engine.py

│   └── transformation\_engine.py

│

├── backend/

│   ├── main.py

│   ├── report\_export.py

│   │

│   ├── agent/

│   │   ├── planned\_graph.py

│   │   ├── hybrid\_planner.py

│   │   ├── advanced\_planner.py

│   │   ├── intent\_parser.py

│   │   ├── intent\_extractor.py

│   │   ├── intent\_schema.py

│   │   ├── compiler.py

│   │   ├── schemas.py

│   │   ├── validators.py

│   │   ├── semantic\_validator.py

│   │   ├── exploration.py

│   │   ├── insight\_engine.py

│   │   ├── cross\_insights.py

│   │   ├── insight\_priority.py

│   │   ├── insight\_integration.py

│   │   ├── result\_renderer.py

│   │   └── response\_synthesis.py

│   │

│   └── services/

│       ├── dataset\_service.py

│       ├── storage\_service.py

│       └── analysis\_service.py

│

├── frontend/

│   ├── src/

│   │   ├── pages/

│   │   ├── services/

│   │   ├── App.jsx

│   │   ├── context.jsx

│   │   └── main.jsx

│   ├── tests/

│   ├── package.json

│   └── vite.config.js

│

├── tests/

├── benchmark\_agent\_e2e.py

├── benchmark\_parser.py

├── benchmark\_planner.py

├── benchmark\_verified.py

├── .gitignore

└── README.md

```



The structure above highlights the primary application components and is not an exhaustive listing of every source file.



\---



\## Getting Started



\### Prerequisites



\- Python 3.11 or a compatible newer version.

\- Node.js and npm.

\- Git.

\- Ollama.

\- Sufficient system memory for local language model inference.



A dedicated GPU is beneficial for local inference but is not required for deterministic data analysis.



\### 1. Clone the Repository



```bash

git clone https://github.com/Ayman047/Data-Pilot-AI.git

cd Data-Pilot-AI

```



\### 2. Create a Python Virtual Environment



```bash

python -m venv .venv

```



Windows PowerShell:



```powershell

.\\.venv\\Scripts\\Activate.ps1

```



Linux or macOS:



```bash

source .venv/bin/activate

```



\### 3. Install Backend Dependencies



A version-pinned dependency manifest is planned for the final release.



For the current development version, the primary dependencies can be installed using:



```bash

python -m pip install fastapi uvicorn python-multipart pandas numpy duckdb openpyxl pydantic langgraph langchain langchain-ollama ollama reportlab pytest hypothesis httpx

```



Exact dependency compatibility may vary until the final requirements file is published.



\### 4. Install and Configure Ollama



Download Ollama from:



https://ollama.com/



Download the default language model:



```bash

ollama pull qwen3:1.7b

```



Start Ollama if it is not already running:



```bash

ollama serve

```



Verify the model:



```bash

ollama run qwen3:1.7b

```



\### 5. Start the Backend



From the project root:



```bash

python -m uvicorn backend.main:app --reload

```



Backend:



http://localhost:8000



Interactive API documentation:



http://localhost:8000/docs



\### 6. Install Frontend Dependencies



Open a separate terminal:



```bash

cd frontend

npm ci

```



\### 7. Start the Frontend



```bash

npm run dev

```



Open:



http://localhost:5173



The Vite development server proxies API requests to the FastAPI backend.



\---



\## API Overview



| Method | Endpoint | Description |

|---|---|---|

| GET | `/api/health` | Backend and local AI health |

| POST | `/api/datasets` | Upload a dataset |

| GET | `/api/datasets` | List stored datasets |

| GET | `/api/datasets/{dataset\_id}` | Retrieve a dataset |

| DELETE | `/api/datasets/{dataset\_id}` | Delete a dataset |

| GET | `/api/analysis/tools` | List supported analytical tools |

| POST | `/api/datasets/{dataset\_id}/analysis` | Execute an analytical operation |

| POST | `/api/datasets/{dataset\_id}/agent` | Submit a natural-language question |

| POST | `/api/datasets/{dataset\_id}/explore` | Execute automated exploration |



The application also includes report-export functionality.



Refer to the interactive FastAPI documentation for current request schemas, response schemas, and available endpoints.



\---



\## Example Analytical Interaction



\*\*User\*\*



What is the average revenue?



\*\*DataPilot AI\*\*



Average of revenue: 1,151.23, based on 1,002 finite values.



\*\*User\*\*



Calculate average revenue after excluding revenue outliers.



\*\*DataPilot AI\*\*



The average revenue after excluding outliers is approximately 1,005.37.



These example values are based on a development test dataset.



The system performs the requested calculations using the analytical engine rather than relying on the language model to estimate numerical results.



Short conversational follow-ups that depend on previous questions are part of the upcoming conversational intelligence upgrade.



\---



\## Testing and Quality Assurance



DataPilot AI has undergone extensive automated testing throughout development.



\### Latest Verified Development Results



| Verification | Result |

|---|---|

| Python regression suite | 1,509 tests passed |

| Frontend automated tests | 7 passed in the last recorded run |

| Frontend production build | Passed |

| Earlier end-to-end agent benchmark | 72/72 passed |

| Application smoke testing | 8/8 completed |

| PDF export | Verified |

| CSV export | Verified |

| JSON export | Verified |



\### Test Coverage Areas



\- Statistical calculation correctness.

\- Data profiling.

\- SQL-backed analytical operations.

\- Tool argument validation.

\- Intent parsing.

\- Structured intent compilation.

\- Semantic validation.

\- Hybrid planning.

\- Compound filtering.

\- Filtered analytical operations.

\- Dataset transformations.

\- Before-and-after comparisons.

\- Automated exploration.

\- Individual and cross-result insights.

\- Insight prioritization.

\- Evidence validation.

\- Response rendering.

\- LLM-assisted evidence selection.

\- Model failure fallback.

\- API integration.

\- Report generation.

\- Frontend presentation utilities.



Property-based testing is also used to evaluate analytical behavior across generated datasets and input combinations.



\### Running Python Tests



From the project root:



```bash

python -m pytest tests/ -q

```



\### Running Frontend Tests



```bash

cd frontend

node --test tests/\*.test.mjs

```



\### Creating a Production Build



```bash

cd frontend

npm run build

```



The latest verified production build completed successfully in 6.42 seconds.



Passing automated tests establish correctness for tested behavior, but do not guarantee unrestricted natural-language understanding or correctness for every possible dataset and question.



\---



\## Development Progress



\*\*Current stage:\*\* Final application refinement.



\*\*Major development milestones:\*\* 13 of 14 completed.



The core analytical infrastructure is implemented. Remaining work primarily focuses on conversational intelligence, data-cleaning workflows, application usability, security, performance, and release preparation.



| Development Area | Status |

|---|---|

| Project initialization | Complete |

| Local LLM integration | Complete |

| Dataset ingestion and storage | Complete |

| Automated profiling | Complete |

| Statistical analysis engine | Complete |

| Structured analytical tools | Complete |

| Agent orchestration | Complete |

| Schema and semantic validation | Complete |

| Hybrid analytical planning | Complete |

| Advanced filtering and transformations | Complete |

| Automated exploratory analysis | Complete |

| Grounded insight generation | Complete |

| Frontend integration and reporting | Complete |

| Final intelligence and application refinement | In progress |



Milestone completion represents implementation progress rather than a guarantee of production readiness.



\---



\## Development Roadmap



\### Phase 14.1 — Intelligent Response Engine



\*\*Status: In progress\*\*



The objective is to transform DataPilot AI from a reliable analytical tool into a more natural and context-aware AI data analyst.



Implemented:



\- \[x] Question-specific response rendering.

\- \[x] Improved numerical formatting.

\- \[x] Insight prioritization.

\- \[x] Duplicate insight suppression.

\- \[x] Improved grouped analytical context.

\- \[x] Backend Ollama connectivity checks.

\- \[x] Optional LLM-assisted evidence selection.

\- \[x] Validation of selected evidence.

\- \[x] Model failure fallback.

\- \[x] Structured result tables.

\- \[x] Updated application settings.



Remaining:



\- \[ ] Dataset-scoped conversational memory.

\- \[ ] Context-aware follow-up questions.

\- \[ ] Broader natural-language interpretation.

\- \[ ] Evidence-grounded natural explanations.

\- \[ ] Improved ambiguity detection and clarification.

\- \[ ] Better multi-step analytical conversations.

\- \[ ] Prevention of incorrect context inheritance.

\- \[ ] Improved insight relevance and analytical recommendations.

\- \[ ] Live local-model quality evaluation.

\- \[ ] Comprehensive conversational regression testing.



The language model will continue to assist with interpretation and communication, while deterministic tools remain responsible for numerical calculations.



\### Phase 14.2 — Complete Data Cleaning Workflow



\*\*Status: Planned\*\*



Extend existing data quality detection and temporary analytical transformations into a dedicated cleaning workspace.



Planned functionality:



\- \[ ] Missing-value treatment.

\- \[ ] Duplicate record removal.

\- \[ ] Categorical value normalization.

\- \[ ] Whitespace removal.

\- \[ ] Column type conversion.

\- \[ ] Controlled outlier treatment.

\- \[ ] Cleaning previews.

\- \[ ] Before-and-after data quality comparisons.

\- \[ ] Transformation history.

\- \[ ] Undo support.

\- \[ ] Save cleaned datasets as separate versions.

\- \[ ] Preserve original dataset integrity.

\- \[ ] Automated cleaning workflow tests.



\### Phase 14.3 — Application and Reporting Refinement



\*\*Status: Planned\*\*



Improve the overall user experience and consistency of application modules.



Planned functionality:



\- \[ ] Improved dashboard presentation.

\- \[ ] More informative analytical summaries.

\- \[ ] Enhanced chart recommendations.

\- \[ ] Improved chart customization.

\- \[ ] Better dataset navigation.

\- \[ ] Improved data exploration experience.

\- \[ ] More readable analytical result tables.

\- \[ ] Improved report formatting.

\- \[ ] Executive summary generation.

\- \[ ] Chart integration into exported reports.

\- \[ ] Consistent loading and error states.

\- \[ ] Responsive interface improvements.

\- \[ ] Accessibility improvements.

\- \[ ] Improved settings and model configuration.



\### Phase 14.4 — Performance and Security



\*\*Status: Planned\*\*



Improve application reliability and resource efficiency before public release.



Planned improvements:



\- \[ ] Frontend code splitting.

\- \[ ] JavaScript bundle optimization.

\- \[ ] Improved large-dataset handling.

\- \[ ] Analytical execution resource limits.

\- \[ ] Request timeout management.

\- \[ ] Improved local inference performance.

\- \[ ] Dataset storage management.

\- \[ ] Additional malformed-file handling.

\- \[ ] Prompt injection resistance evaluation.

\- \[ ] API security review.

\- \[ ] Authentication and access-control assessment.

\- \[ ] Dependency security review.

\- \[ ] Improved application logging.

\- \[ ] Expanded performance benchmarks.



\### Phase 14.5 — Release Preparation



\*\*Status: Planned\*\*



Prepare DataPilot AI for reproducible installation and wider use.



Planned deliverables:



\- \[ ] Version-pinned Python dependency manifest.

\- \[ ] Complete installation documentation.

\- \[ ] Architecture documentation.

\- \[ ] Application screenshots.

\- \[ ] Demonstration video.

\- \[ ] Public synthetic example datasets.

\- \[ ] Usage examples.

\- \[ ] Final regression testing.

\- \[ ] Cross-platform compatibility verification.

\- \[ ] License selection.

\- \[ ] Release packaging.

\- \[ ] Stable version 1.0 release.



\---



\## Current Limitations



DataPilot AI is currently a development-stage application.



Known limitations include:



\- Natural-language understanding is limited to supported analytical intents and planning pathways.

\- Full conversational memory is not yet implemented.

\- LLM-assisted synthesis currently focuses on selecting verified findings rather than unrestricted analytical explanations.

\- Local model quality and inference performance depend on available hardware.

\- Persistent dataset cleaning and transformation history are still under development.

\- Large-dataset performance requires further evaluation.

\- The frontend production build currently reports a non-blocking JavaScript chunk-size warning.

\- Production-grade authentication and multi-user deployment have not been completed.

\- Dependency versions have not yet been finalized in a reproducible installation manifest.



The application is intended primarily for local development and evaluation at this stage.



\---



\## Data Privacy and Analytical Safety



DataPilot AI is designed around local dataset processing and local language model inference.



The current architecture incorporates:



\- Dataset schema validation.

\- Structured analytical requests.

\- Controlled tool execution.

\- Analytical argument validation.

\- Restricted SQL execution pathways.

\- Evidence-backed findings.

\- Temporary analytical transformations.

\- Preservation of original datasets during analytical operations.



Uploaded datasets, local environments, generated build files, and sensitive configuration files are excluded from version control.



These measures provide a foundation for safer analytical execution but should not be interpreted as a completed production security audit.



\---



\## Future Vision



The long-term vision for DataPilot AI is to provide an intelligent, autonomous analytical workspace capable of helping users understand unfamiliar datasets with minimal manual intervention.



Future development may include:



\- Multi-dataset analytical workflows.

\- Advanced time-series analysis.

\- Forecasting and predictive analytics.

\- Machine learning-assisted pattern discovery.

\- Automated analytical recommendations.

\- Database connectivity.

\- Additional file format support.

\- Configurable local language models.

\- Custom analytical workflows.

\- Expanded autonomous reporting capabilities.



These capabilities represent longer-term directions beyond the currently implemented analytical engine.



\---



\## Author



\*\*Ayman Mohammed Shabbir\*\*



Computer Science and Engineering — Data Science



Interests: Data Science, Artificial Intelligence, Agentic AI, Data Analytics, and Full-Stack Development.



GitHub: \[Ayman047](https://github.com/Ayman047)



Project repository: \[DataPilot AI](https://github.com/Ayman047/Data-Pilot-AI)



\---



\## License



A project license will be selected before the stable public release.



\---



\*\*DataPilot AI — Making data analysis more accessible, intelligent, transparent, and evidence-driven.\*\*



\*Currently under active development.\*



