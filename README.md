# Empire MBA University

**A free, private, self-paced MBA program (with an Entrepreneurship concentration) that runs right on your own computer in your web browser—no tuition, no cloud accounts, and no textbooks required.**

Empire MBA University turns a full 36-credit MBA curriculum (12 courses, 72 units) into a clean local web app. Every single unit comes with a complete **written lecture**, inline **"Pause & Think" checks**, step-by-step **worked examples**, a **plain-English glossary**, an **interactive practice Q&A**, optional **embedded YouTube walkthroughs**, and a **graded mastery exam** (with randomized math problems so you genuinely learn the material instead of memorizing answers).

---

## What's Inside

- **12 Full Courses (36 Credits / 72 Units):**
  - **9 Core MBA Courses (27 Credits):**
    1. `MBA-501` — Financial Accounting
    2. `MBA-502` — Managerial Economics
    3. `MBA-503` — Quantitative Methods & Business Statistics
    4. `MBA-504` — Managerial Accounting & Cost Control
    5. `MBA-505` — Corporate Finance
    6. `MBA-506` — Marketing Management
    7. `MBA-507` — Operations & Supply Chain Management
    8. `MBA-508` — Organizational Behavior & Leadership
    9. `MBA-509` — Competitive Strategy
  - **3 Entrepreneurship Concentration Courses (9 Credits):**
    10. `ENT-601` — New Venture Creation & Lean Startup
    11. `ENT-602` — Entrepreneurial Finance & Venture Capital
    12. `ENT-603` — Business Law, IP & Scaling Operations
- **No Textbooks Needed:** All 72 units include self-contained written lectures (~141,000 words total) incorporating the core concepts from OpenStax textbooks, MIT OpenCourseWare, and Saylor Academy—complete with **318 inline Pause & Think Q&As**, **168 worked examples**, **654 glossary terms**, and **432 interactive practice Q&As**.
- **Mastery-Based Exams (80% to Pass):**
  - Every unit has a 15-question randomized exam drawn from **720+ conceptual questions** plus **10 live math generators** (fresh numbers generated every time for NPV/IRR, CAPM/WACC, Break-Even CVP, Confidence Intervals, Little's Law, EOQ, LTV:CAC, Burn/Runway, Cap Table Dilution, and Liquidation Waterfalls).
  - Pass all 6 units in a course to unlock its 30-question **Comprehensive Course Final**.
  - Earn an automatic **4.0-scale GPA**, live credit tracker, and a printable **Digital MBA Diploma** once you complete all 36 credits.
- **100% Local & Private:** Everything runs on your own machine (`http://127.0.0.1:8000`) and saves your progress in a local database file—no sign-ups, no subscriptions, and no tracking.

---

## How to Install and Run

### What You Need First
- **Python 3.10 or newer** installed on your computer.
  - Don't have Python yet? Download it free from [python.org/downloads](https://www.python.org/downloads/).
  - **Windows tip:** During the Python installer, make sure to check the box **"Add python.exe to PATH"** at the bottom before clicking *Install Now*.

---

### Option A: The Easy Way on Windows (Double-Click Launcher)

1. **Download the app:**
   - Go to the [Releases](https://github.com/droman2684/empireuniversity/releases) page and download the latest source ZIP (or click the green **Code → Download ZIP** button at the top of this page).
   - Unzip the folder anywhere you like (for example, `D:\EmpireUniversity` or `C:\EmpireUniversity`).
2. **Double-click `start_mba_university.bat`:**
   - The **first time** you run it, a terminal window will automatically create a private Python environment (`.venv`) and install the 5 small packages the app needs (takes ~15–30 seconds).
   - A couple seconds later, your web browser will automatically open to **`http://127.0.0.1:8000`**.
3. **Start studying!**
   - Keep the black terminal window open while you study (that's the tiny local web server running on your PC). Close it when you're done—your grades and progress are saved automatically.

*(Tip: Right-click `start_mba_university.bat` → **Show more options → Send to → Desktop (create shortcut)** if you want a one-click Desktop icon. You can even set its icon to `local_mba_university/static/img/app.ico`!)*

---

### Option B: Mac, Linux, or Windows Command Line

Open a terminal (Terminal on Mac/Linux, or PowerShell on Windows) and run:

```bash
# 1. Download the repository
git clone https://github.com/droman2684/empireuniversity.git
cd empireuniversity/local_mba_university

# 2. Create an isolated Python environment
python -m venv .venv

# 3. Activate it
# On Mac/Linux:
source .venv/bin/activate
# On Windows PowerShell:
.\.venv\Scripts\Activate.ps1

# 4. Install the lightweight dependencies
pip install -r requirements.txt

# 5. Start the local university server
uvicorn app:app --host 127.0.0.1 --port 8000 --reload
```

Then open your web browser and visit **`http://127.0.0.1:8000`**.

---

### Option C: One-Command Run With Docker (GitHub Package)

If you already have [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed, you don't even need Python—run the pre-built GitHub Package directly in one command:

```bash
docker run -d --name empire-mba -p 8000:8000 -v empire_mba_data:/data ghcr.io/droman2684/empireuniversity:latest
```

Then open **`http://127.0.0.1:8000`** in your browser. The `-v empire_mba_data:/data` volume keeps your exam scores, credits, and GPA safely saved even if you update to a newer version later.

---

### Optional: Adding Full Textbook PDFs
You **do not** need any PDFs—every unit's required reading is already written directly into its lecture and Q&As. However, if you ever want the original free OpenStax textbooks embedded inside the app as optional reference, you can download them from [OpenStax.org](https://openstax.org/subjects/business) and drop the PDFs into `local_mba_university/static/textbooks/`. The app automatically detects any PDF placed there and enables an *"Optional Reference Textbook PDF"* viewer toggle on the course page.

### Optional: Claude-Graded "Pause & Think" Answers
Each lecture section has a **Mark as read** button, and every *Pause & Think* question has a text box where you can type your own answer. Click **Check my answer** and the app runs the [Claude Code](https://claude.com/claude-code) CLI (`claude -p`) on your machine to compare your answer with the model answer and tell you whether it's correct, partially correct, or incorrect. Your answers and Claude's feedback are saved and shown again when you reopen the lesson.

This needs the `claude` command installed and logged in on the computer running the app. It is not installed in the Docker image, so there the check reports that Claude is unavailable. You can tune it with these environment variables: `CLAUDE_REVIEW_MODEL` (default `sonnet`), `CLAUDE_REVIEW_EFFORT` (default `low`), `CLAUDE_REVIEW_TIMEOUT` (seconds, default `120`), and `CLAUDE_CLI_PATH`.

### Optional: Verify Your Setup
From inside `local_mba_university/` (with your virtual environment activated), you can run the built-in checks anytime:

```bash
python check_env.py   # Verifies Python, folders, and installed packages
python test_e2e.py    # Runs the automated test suite (DB, exams, 1,000 math checks, GPA)
```

---

## How the App Was Built (In Plain English)

Empire MBA University was intentionally built to be **simple, transparent, durable, and easy to understand**—no bloated cloud infrastructure, no fragile build pipelines, and no complex enterprise databases. Here is the story of how it came together and what each piece does:

### 1. Start With a Blueprint, Not Code
Before writing any code, the entire program was mapped out in [antigravity_project_blueprint.md](antigravity_project_blueprint.md):
- **Academic structure:** 9 classic MBA core courses (Accounting, Economics, Statistics, Managerial Accounting, Corporate Finance, Marketing, Operations, Organizational Behavior, Strategy) plus 3 Entrepreneurship concentration courses (New Ventures, Venture Capital, Business Law & Scaling).
- **Mastery-only grading:** Instead of essays or busywork, every unit requires scoring **80% or higher** on a randomized exam—and passing all 6 units unlocks the 30-question comprehensive final for that course.
- **Open-source curriculum:** Mapped to real chapters of respected free university textbooks (OpenStax, MIT OpenCourseWare, and Saylor Academy).

### 2. A Tiny Local Web Server (`app.py`)
Even though you use Empire MBA University in Chrome, Edge, or Safari like a normal website, **it never touches the internet** (aside from optional embedded YouTube videos). A lightweight Python framework called **FastAPI** (`local_mba_university/app.py`) runs quietly on your own computer and hands HTML pages directly to your browser whenever you click a course, lecture, or exam.

### 3. A Single-File Registrar's Office (`database.py`)
Instead of requiring you to install a heavy database server, the app uses **SQLite**—Python's built-in, single-file database. The very first time you start the app, `database.py` automatically creates `mba_university.db` and loads all 12 courses, 72 units, and 720+ exam questions from the plain-text JSON files in `local_mba_university/data/`. Every exam you take is saved right in that file so your progress, scores, and GPA persist across sessions.

### 4. Plain-Text Curriculum Files (`data/`)
All course content lives in three readable JSON files—making it dead simple to inspect, improve, or expand:
- `data/catalog_seed.json` — Course descriptions, credit counts, prerequisites, and unit outlines.
- `data/lessons.json` — All 72 complete written lectures, learning objectives, worked examples, glossaries, exam pitfalls, inline *Pause & Think* checks, interactive practice Q&As, and curated video links.
- `data/question_bank.json` — Over 720 scenario-based multiple-choice exam questions with explanations for every single answer.

### 5. Randomized Math Engines (`engines/math_generators.py`)
One big flaw with static online quizzes is that if you fail and retake a finance or stats test, you might just memorize "the answer was `$14,250`." To prevent that, we built **10 Python math generators** that invent fresh, realistic business scenarios and numbers every time an exam starts—calculating the exact correct answer *and* generating 3 plausible "trap" distractors (like forgetting the tax shield in WACC or subtracting salvage value too early in Double-Declining-Balance depreciation).

### 6. Grading & Degree Audit Engine (`engines/grading_engine.py`)
When you start an exam, the grading engine assembles a balanced mix of conceptual questions and freshly generated math problems, stores the answer key in a local session, grades your submission instantly, shows detailed explanations for every question, updates your 4.0-scale GPA, and unlocks your printable diploma when you hit 36 credits.

### 7. Replacing Textbooks With Built-In Written Lectures & Interactive Q&As
Originally, each unit pointed you to chapters in OpenStax textbook PDFs paired with short cheat-sheet summaries. Because nobody wants to wade through ten 800-page PDFs just to learn core MBA concepts, we upgraded the lesson engine (`templates/lesson.html` + `static/css/styles.css`) and authored **complete, professor-style written lectures** for all 72 units—turning every chapter's concepts, formulas, tables, and real-world nuances into engaging 20-minute study modules with built-in interactive Q&As (using pure HTML, CSS, and vanilla JavaScript—zero React/Webpack/Node build tools required).

---

## Project Folder Map

```text
EmpireUniversity/
├── start_mba_university.bat            # One-click Windows setup & launcher
├── README.md                           # This guide
├── antigravity_project_blueprint.md    # Original design blueprint
├── BACKLOG.md                          # Future programs & feature ideas
└── local_mba_university/
    ├── app.py                          # Local FastAPI web server & page routes
    ├── database.py                     # SQLite schema & automatic first-run seeder
    ├── check_env.py                    # Setup & dependency checker
    ├── test_e2e.py                     # Automated end-to-end verification suite
    ├── import_questions.py             # Bulk question-bank importer CLI
    ├── requirements.txt                # 5 Python packages needed to run
    ├── engines/
    │   ├── grading_engine.py           # Exam assembly, scoring, GPA & degree audit
    │   └── math_generators.py          # 10 randomized Finance/Stats/Ops/VC math generators
    ├── data/
    │   ├── catalog_seed.json           # 12 courses & 72 unit outlines
    │   ├── lessons.json                # All 72 self-contained lectures & interactive Q&As
    │   └── question_bank.json          # 720+ conceptual exam questions & explanations
    ├── static/
    │   ├── css/styles.css              # Light/dark theme & lecture/Q&A styling
    │   ├── img/                        # App logo & Windows desktop icon
    │   └── textbooks/                  # Optional folder for local OpenStax PDFs
    └── templates/                      # Clean Jinja2 HTML pages (dashboard, course, lesson, exam, diploma)
```

---

## Future Roadmap

Interested in where this can go next? Check out [BACKLOG.md](BACKLOG.md) for planned expansions—including a Multi-Program Campus switcher, spaced-repetition missed-question drills, P&C Insurance Product Management, Bootstrapped Micro-SaaS, Applied AI Engineering, and full Bachelor's-scale tracks.
