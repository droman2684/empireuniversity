# Project Blueprint: Self-Paced Local MBA University (Entrepreneurship Concentration)

**Target Agent:** Google Antigravity  
**Architecture:** Local Python (FastAPI or Flask) + SQLite + Vanilla HTML/CSS/JS (HTMX)  
**Academic Structure:** 36 Credits (9 Core MBA Courses + 3 Entrepreneurship Concentration Courses), 100% Exam-Based Mastery (80% Passing Threshold, No Essays/Capstones).

---

## 🤖 MANDATORY AGENT EXECUTION & REPORTING PROTOCOL

**CRITICAL INSTRUCTIONS FOR ANTIGRAVITY:**
You must execute this project sequentially by **Phase** and **Task ID**. Do **NOT** skip ahead or silently complete multiple tasks without reporting.

### 1. Real-Time Progress Reporting Format
Immediately upon completing **every single Task ID** (e.g., `T1.1`, `T1.2`), you must pause and output a structured status report in the chat using this exact format before proceeding to the next task:

```text
=================================================================
✅ COMPLETED: [Task ID] - [Task Name]
📊 PROJECT COMPLETION: [X]% ([Completed Tasks] / 18 Total Tasks)
-----------------------------------------------------------------
🛠️ Summary of Work Done:
- [Bullet point of files created/modified]
- [Bullet point of key logic or schema implemented]

🧪 Verification Check:
- [How you verified the code runs/passes tests]

⏭️ Next Up: [Next Task ID] - [Next Task Name]
=================================================================
```

### 2. Progress Calculation Table
Use this exact denominator (**18 Total Tasks**) to calculate `[X]%` completion after every step:
* **Phase 1 (Foundation & Database):** Tasks `T1.1` – `T1.4` (0% $\rightarrow$ 22.2%)
* **Phase 2 (Backend & Exam Engine):** Tasks `T2.1` – `T2.4` (22.2% $\rightarrow$ 44.4%)
* **Phase 3 (Parameterized Math Generators):** Tasks `T3.1` – `T3.4` (44.4% $\rightarrow$ 66.7%)
* **Phase 4 (Frontend UI & Transcript Dashboard):** Tasks `T4.1` – `T4.4` (66.7% $\rightarrow$ 88.9%)
* **Phase 5 (Content Seeding & E2E Verification):** Tasks `T5.1` – `T5.2` (88.9% $\rightarrow$ 100%)

---

## 🏗️ SYSTEM ARCHITECTURE & DIRECTORY STRUCTURE

Build the application cleanly inside a root folder named `local_mba_university/`:

```text
local_mba_university/
├── app.py                      # Main FastAPI/Flask web server & routes
├── database.py                 # SQLite connection, schema init, and seed loader
├── mba_university.db           # Auto-generated SQLite database
├── requirements.txt            # Python dependencies
├── engines/
│   ├── __init__.py
│   ├── grading_engine.py       # Exam scoring, GPA calc, prerequisite unlocker
│   └── math_generators.py      # Parameterized Finance, Stats & Cap-Table generators
├── data/
│   ├── catalog_seed.json       # 12 Courses (27 Core + 9 Entrepreneurship) & 72 Units
│   └── question_bank.json      # Static conceptual MCQs mapped by unit_id
├── static/
│   ├── css/styles.css          # Clean academic dashboard styling
│   └── textbooks/              # Local folder for user-dropped OpenStax PDFs
└── templates/
    ├── base.html               # Navigation & overall progress header
    ├── dashboard.html          # GPA, Credit tracker, Prerequisite Skill Tree
    ├── course_detail.html      # Unit list, PDF viewer links, Unit exam triggers
    ├── exam_runner.html        # Timed/untimed unit exam interface
    └── diploma.html            # Unlocked upon 36 credits >= 80% mastery
```

---

## 📋 PHASE-BY-PHASE EXECUTION PLAN

### PHASE 1: Environment, Schema & Catalog Seeding (4 Tasks)

* **`T1.1` — Project Scaffolding & Dependencies**
  * Create the directory structure above and `requirements.txt` (`fastapi`, `uvicorn`, `jinja2`, `python-multipart`, `pydantic` — or `flask` if preferred).
  * Initialize a clean virtual environment check script.
* **`T1.2` — SQLite Database Schema (`database.py`)**
  * Create tables:
    * `courses`: `id`, `code` (e.g., `MBA-501`), `title`, `track` (`CORE` or `ENTREPRENEURSHIP`), `credits` (`3`), `description`, `oer_source_title`, `oer_url`
    * `course_prerequisites`: `course_id`, `required_course_id`
    * `units`: `id`, `course_id`, `unit_number`, `title`, `reading_assignment`, `pdf_filename`, `key_concepts`
    * `questions`: `id`, `unit_id`, `question_type` (`STATIC_MCQ` or `DYNAMIC_MATH`), `generator_key` (nullable), `question_text`, `options_json`, `correct_answer`, `explanation`
    * `exam_attempts`: `id`, `unit_id`, `is_final_exam` (boolean), `timestamp`, `score_percent`, `passed` (boolean), `answers_snapshot_json`
* **`T1.3` — 12-Course Catalog & 72-Unit Seed File (`data/catalog_seed.json`)**
  * Populate all **9 Core Courses (27 Credits)**:
    1. `MBA-501`: Financial Accounting (*OpenStax Principles of Accounting Vol. 1*) — Prereq: None
    2. `MBA-502`: Managerial Economics (*OpenStax Microeconomics & Macroeconomics*) — Prereq: None
    3. `MBA-503`: Quantitative Methods & Business Stats (*OpenStax Introductory Business Statistics*) — Prereq: None
    4. `MBA-504`: Managerial Accounting & Cost Control (*OpenStax Principles of Accounting Vol. 2*) — Prereq: `MBA-501`
    5. `MBA-505`: Corporate Finance (*OpenStax Principles of Finance* + *MIT OCW 15.401*) — Prereq: `MBA-501`, `MBA-503`
    6. `MBA-506`: Marketing Management (*OpenStax Principles of Marketing*) — Prereq: `MBA-502`
    7. `MBA-507`: Operations & Supply Chain Management (*MIT OCW 15.761*) — Prereq: `MBA-503`
    8. `MBA-508`: Organizational Behavior & Leadership (*OpenStax Organizational Behavior*) — Prereq: None
    9. `MBA-509`: Competitive Strategy (*OpenStax Principles of Management* + *Saylor Strategic Management*) — Prereq: `MBA-504`, `MBA-505`, `MBA-506`
  * Populate all **3 Entrepreneurship Concentration Courses (9 Credits)**:
    10. `ENT-601`: New Venture Creation & Lean Startup (*OpenStax Entrepreneurship* + *MIT OCW 15.390*) — Prereq: `MBA-506`
    11. `ENT-602`: Entrepreneurial Finance & Venture Capital (*MIT OCW 15.431*) — Prereq: `MBA-505`
    12. `ENT-603`: Business Law, IP & Scaling Operations (*OpenStax Business Law I Essentials*) — Prereq: `ENT-601`
  * Break each of the 12 courses into **6 structured units** (72 units total) mapped to real chapters of those open textbooks.
* **`T1.4` — Database Seeder Script**
  * Write `init_db()` in `database.py` to idempotently create tables and load `catalog_seed.json` on first run.

---

### PHASE 2: Core Backend, Prerequisite Gating & Grading Engine (4 Tasks)

* **`T2.1` — Prerequisite & Course Unlocking Logic (`engines/grading_engine.py`)**
  * Implement `get_course_status(course_id)`:
    * `LOCKED` if any prerequisite course has not achieved `PASSED` status.
    * `AVAILABLE` if prerequisites are met and `< 6` units passed.
    * `PASSED` when all 6 unit exams AND the comprehensive course final exam score $\ge 80\%$.
* **`T2.2` — GPA & Degree Audit Calculator (`engines/grading_engine.py`)**
  * Convert highest passing course percentages to a 4.0 GPA scale ($93\text{–}100\% = 4.0$, $90\text{–}92\% = 3.7$, $87\text{–}89\% = 3.3$, $83\text{–}86\% = 3.0$, $80\text{–}82\% = 2.7$).
  * Compute separate credit tallies for `CORE` (target: 27) and `ENTREPRENEURSHIP` (target: 9), plus overall degree completion percentage.
* **`T2.3` — Exam Assembly Engine (`engines/grading_engine.py`)**
  * Implement `generate_exam(unit_id, is_final=False)`:
    * For a **Unit Exam**: Draw 15 questions (mix of randomized static MCQs from `questions` + freshly generated parameterized math questions).
    * For a **Course Final Exam**: Draw 30 questions evenly across all 6 units of that course.
* **`T2.4` — Exam Submission & Grading Endpoint (`app.py`)**
  * Create `POST /exam/submit` to evaluate user answers against stored session answer keys, record the attempt in `exam_attempts`, unlock the next unit/course if $\ge 80\%$, and return detailed per-question explanations.

---

### PHASE 3: Parameterized Quantitative & Entrepreneurship Math Generators (4 Tasks)

*Because this MBA has no written papers, quantitative rigor is enforced via randomized Python problem generators that prevent answer memorization.*

* **`T3.1` — Core Finance & Accounting Generators (`engines/math_generators.py`)**
  * `gen_npv_irr()`: Randomizes initial outlay, 4–5 years of cash flows, and WACC; computes exact Net Present Value and generates 3 realistic distractor options (e.g., forgetting Year 0 outflow or failing to discount Year 1).
  * `gen_wacc_capm()`: Randomizes risk-free rate, beta, market return, debt/equity weights, cost of debt, and tax rate.
  * `gen_breakeven_cvp()`: Randomizes fixed costs, unit price, and variable cost per unit; solves for break-even units and target profit volume.
* **`T3.2` — Business Statistics & Operations Generators (`engines/math_generators.py`)**
  * `gen_littles_law()`: Randomizes throughput rate and flow time/inventory in an operations bottleneck scenario.
  * `gen_eoq()`: Economic Order Quantity generator using randomized annual demand, setup cost, and holding cost.
  * `gen_confidence_interval()`: Sample mean, standard deviation, and $n$ randomized to test $z$-score / $t$-statistic intervals.
* **`T3.3` — Entrepreneurship Unit Economics Generators (`engines/math_generators.py` — for `ENT-601`)**
  * `gen_ltv_cac()`: Randomizes monthly ARPU, gross margin %, monthly churn rate %, and paid marketing spend/new customers; asks for LTV, LTV:CAC ratio, or CAC payback months.
  * `gen_burn_runway()`: Randomizes cash on hand, monthly gross burn, and monthly recurring revenue growth rate.
* **`T3.4` — Cap Table, Dilution & Waterfall Generators (`engines/math_generators.py` — for `ENT-602`)**
  * `gen_cap_table_dilution()`: Randomizes founder shares, pre-money valuation, Series A investment amount, and post-money option pool expansion; solves for exact post-round founder ownership percentage.
  * `gen_liquidation_waterfall()`: Randomizes exit acquisition price, Series A investment amount, and liquidation preference ($1\times$ non-participating vs. $1\times$ participating preferred); solves for common founder payout.

---

### PHASE 4: Web UI, Study Reader & Transcript Dashboard (4 Tasks)

* **`T4.1` — Base Layout & Live Progress Header (`templates/base.html`, `static/css/styles.css`)**
  * Build a clean, distraction-free academic UI (dark/light mode toggle, sticky top bar showing `Credits Earned: X/36`, `Core: X/27`, `Entrepreneurship: X/9`, and `Cumulative GPA`).
* **`T4.2` — Academic Dashboard & Prerequisite Skill Tree (`templates/dashboard.html`)**
  * Display all 12 courses grouped by **Core MBA** and **Entrepreneurship Concentration**, visually indicating `LOCKED` (with missing prerequisite badges), `IN PROGRESS` (e.g., `3/6 Units Passed`), and `COMPLETED` (with final course grade).
* **`T4.3` — Course Syllabus & Local Textbook Study View (`templates/course_detail.html`)**
  * List all 6 units for a selected course, showing reading assignments, key formulas/concepts, an embedded local PDF viewer/link (pointing to `static/textbooks/`), past exam attempt history, and a **"Take Unit Exam"** button (plus **"Take Comprehensive Final"** once all 6 units are passed).
* **`T4.4` — Interactive Exam Runner & Digital Diploma (`templates/exam_runner.html`, `templates/diploma.html`)**
  * Clean single-page exam form with progress indicator, instant post-submission grading breakdown showing explanations for missed questions, and an automated **"MBA — Concentration in Entrepreneurship"** printable certificate view once all 36 credits are earned.

---

### PHASE 5: Initial Question Bank Seeding & End-to-End Verification (2 Tasks)

* **`T5.1` — Seed Initial Conceptual Question Bank (`data/question_bank.json`)**
  * Populate at least **10 high-quality scenario-based MCQs per unit across all 12 courses (720 starter conceptual questions)** mapped to the OpenStax/MIT OCW syllabus topics, paired with the dynamic math generators from Phase 3.
  * Also include a CLI utility script (`import_questions.py`) so the user can easily bulk-import additional JSON question banks later.
* **`T5.2` — Automated End-to-End Test Suite & Launch Instructions**
  * Run an automated verification script testing:
    1. Database initialization & 12-course seeding.
    2. Prerequisite enforcement (verifying `ENT-602` rejects exam attempts before `MBA-505` is passed).
    3. Dynamic math generator accuracy (verifying zero runtime errors across 100 iterations of every generator).
    4. Full simulated student progression through a course to verify GPA and credit updates.
  * Provide exact terminal commands to launch the local university (`uvicorn app:app --reload` or `python app.py`) and instructions on where to drop downloaded OpenStax PDFs.