# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

# OJTrack

Capstone project (BSIT, College of Business and Information Technology, Saint Joseph Institute of Technology, Butuan City).
Full title: OJTRACK: A Web-Based Internship Hours and Requirements Tracking System with AI-Based Document Verification for College Students.
Group: James Paul Culpa, John Clifford Pamplona, Crisjake Sinajon, Julices Tener. The title was successfully defended.

## What the system does
- Students log OJT hours, submit requirements and track their status.
- Host supervisors confirm the logged hours.
- At the end of a trainee's OJT, the host supervisor sends the evaluation form (`/supervisor/evaluation/`): sender name, role and company come prefilled from their account; the trainee is picked from their own assigned trainees only; the form is uploaded as one or more images/PDFs and goes to the OJT coordinator. The coordinator opens it at `/coordinator/evaluations/` and records it as received or asks for a new copy (a note is required); the supervisor sees that answer. No AI check on evaluation forms. In the prototype, `js/evaluations.js` passes forms between the two pages through localStorage (`readStore`/`writeStore` now live in `data.js`).
- An AI module pre-checks uploaded documents. It NEVER approves or rejects. It only flags.
- The OJT coordinator reviews flagged documents and makes the final decision.
- Admin manages accounts, program settings, hours and requirements.
- Student requirements: CV, Weekly Report with DTR, Final Report, Certificate of Completion. They have NO deadlines: finishing the required hours is what counts.
- Weekly Report with DTR is two uploads every week: the Weekly Report and the DTR. Each file is its own Submission with its own AI_Validation and Coord_Review. So the classifier's types are CV, Weekly Report, DTR, Final Report, Certificate of Completion, plus Other.
- Programs and coordinators: CBIT has several OJT coordinators, one per group of programs (IT/CS, business, tourism, hospitality). Each Program has one coordinator (`Program.coordinator_id`); one coordinator can handle several programs (BSIT and BSCS). Each program sets its own required hours and OJT dates; the 4 requirements are shared. A student account carries its program and its host supervisor, so a coordinator's students are the students in their programs, and a supervisor's trainees are the students assigned to them. The admin adds programs at `/admin-panel/program/` (list, then `#CODE` for one program's settings). Accounts and programs are saved in PostgreSQL through the admin's JSON endpoints in `core/views.py`.
- Four roles: Student, Host Supervisor, OJT Coordinator, Admin. Each role has its own dashboard (role-based access).

## Stack
- Backend: Python, Django. Database: PostgreSQL.
- Front end: HTML, CSS, JavaScript.
- Code in Visual Studio Code, version control with Git and GitHub, tested in the Brave browser.
- Runs on a laptop (Windows 11). No GPU needed. Users only need a web browser.

## Database (Crow's Foot ERD, 7 tables)
User, Program, Requirement, Hours_Log, Submission, AI_Validation, Coord_Review.
Each table has a primary key (PK); foreign keys (FK) link tables.
One user can log many hours and upload many documents. Each uploaded document gets one AI_Validation, then one Coord_Review.

## AI pipeline (in this order)
1. OpenCV cleans the scanned image.
2. Tesseract OCR (pytesseract) reads the text.
3. scikit-learn classifier identifies the document type (the exact classifier is NOT chosen yet; compare options on the sample documents and keep the best F1-score).
4. Rule checks look for required items (for example name, date, signature field).
5. Result goes to the coordinator for the final decision.
- Reads typed or printed English documents only. No handwriting, signature verification or forgery detection.
- Unclear documents are flagged "Unreadable".
- Train with an "Other" category so unrelated uploads are not forced into a requirement type.

## Data flow (DFD Level 1)
Six processes: manage users and program; log and confirm hours; submit requirements; AI document validation; coordinator review; dashboards and reports.
Three data stores: D1 Users and Program, D2 Hours and Submissions, D3 Validation Results.

## Method: Extreme Programming (5 iterations)
1. User management and program settings
2. Hours logging and confirmation
3. Requirements submission and tracking
4. AI verification and coordinator review
5. Dashboards and reports
Coordinator gives feedback each iteration. Test every release (unit, integration, acceptance).

## Evaluation (planned, after the defense)
- ISO/IEC 25010:2023 for software quality, Technology Acceptance Model (PU and PEOU) for acceptance.
- Survey on paper: 5 students who had gone OJT and 1 CBIT OJT coordinator. Weighted mean scale: 4.21-5.00 Strongly Agree down to 1.00-1.80 Strongly Disagree.
- AI accuracy, precision, recall and F1-score against the coordinator's decisions (TP, FP, TN, FN).

## Current code: Django project (`ojtrack/`)
Django 5.2 serves the front end, connected to PostgreSQL 18 on the laptop (database and user `ojtrack`; settings read `ojtrack/.env`, see `.env.example`). There is no sample data: everything comes from the database. Done: the 7 models (`core/models.py`, migration `0002` adds the 4 requirements), real sign-in with role checks, first-sign-in password change, and the admin's Accounts and Programs pages. Not built yet (these pages show "nothing yet" states): Hours_Log saving (iteration 2), requirement uploads (iteration 3), the AI pre-check and coordinator review (iteration 4). Until then, time-in photos and evaluation forms still pass between pages through localStorage.
- Setup (once): `python -m venv venv`, then `venv\Scripts\python -m pip install -r requirements.txt`.
- First run: copy `ojtrack/.env.example` to `ojtrack/.env` and fill in `DB_PASSWORD` and `SECRET_KEY`, then in `ojtrack/` run `..\venv\Scripts\python manage.py migrate` and `..\venv\Scripts\python manage.py createsuperuser` (that account is the admin; the admin creates everyone else).
- Run: `cd ojtrack`, then `..\venv\Scripts\python manage.py runserver`, then open http://127.0.0.1:8000/ in Brave.
- Test: in `ojtrack/`, run `..\venv\Scripts\python manage.py test`. `core/tests.py` checks sign-in, that each role opens only its own pages, which students each coordinator and supervisor sees, and the admin endpoints. Django builds a separate `test_ojtrack` database for them (the `ojtrack` user needs CREATEDB).
- `prototype/` is the frozen static mockup, kept for the paper. Don't edit it. Make changes in `ojtrack/templates` and `ojtrack/static`. `prototype/SYSTEM-DESIGN.md` describes every screen in plain words.

Layout:
- `ojtrack/ojtrack/`: project settings and root `urls.py`. The settings set `TEMPLATES DIRS = templates/`, `STATICFILES_DIRS = static/` and `TIME_ZONE = Asia/Manila`.
- `ojtrack/core/`: the app. `urls.py` has one named route per screen: `/`, `/student/...`, `/supervisor/...`, `/coordinator/...`, `/admin-panel/...`. Django's own admin stays at `/admin/`. `views.py` has sign-in/out, `role_page(template, role)` (login + role check, then renders with `oj`) and the admin JSON endpoints under `/admin-panel/api/`.
- `ojtrack/templates/`: `base.html` (shared head), `landing.html`, `app_base.html` (dashboard shell + shared scripts), and role pages in `student/`, `supervisor/`, `coordinator/` and `panel/`. The admin role uses `panel/` because a `templates/admin/` folder would override Django's admin templates.
- Role pages `{% extends 'app_base.html' %}` and fill the blocks `role`, `page`, `page_title`, `content`, `modals` and `page_scripts`. Links in templates use `{% url 'name' %}`.

How the front-end pieces fit (all in `ojtrack/static/`):
- `core/pagedata.py` `build_oj(user)` builds the signed-in person's data; `role_page()` in `core/views.py` passes it to the template as `oj`, and `app_base.html` writes it into the page as JSON (`#oj-data`). `js/data.js` reads that into the `OJ` object (with empty defaults), and holds the `FLAG`/`STATUS` badge maps, `ROLE_HOME`, `esc()` (escape text before putting it in HTML), `initials()` and `api(url, body)` (JSON POST with the CSRF token). To show new data on a page, add it in `build_oj`, not in the JS.
- `js/app.js` fills the empty sidebar and topbar of `app_base.html` from `<body data-role data-page data-title>`. The menu per role is the `NAV` object (absolute URLs). The role-specific sidebar panel is `usefulBlock()`. If a URL changes in `core/urls.py`, also update `NAV` and `ROLE_HOME`.
- `js/motion.js` runs on every page: swaps `<i data-icon="name">` for SVGs from `js/icons.js`, fills `[data-ring]` / `[data-bar]`, counts up `[data-count]`, adds the button ripple, and fades the page out on internal links (`leaveTo()`; opt out with `data-no-leave`).
- `js/login.js` is landing-only: form validation, POST to `/login/`, the loading pop-up, then the page Django names (the dashboard, or `/password/` when `must_change_password` is set).
- Script order matters on role pages: `icons.js`, `data.js`, `motion.js`, `app.js`, then the page's scripts. `app_base.html` already loads the first four.
- `js/photo.js` (student hours and supervisor confirm pages only, loaded in `page_scripts`): live-camera time in/out with the time stamped into the photo. No file upload, ever. Photos are shown to the host supervisor only. For now, entries pass between the two pages through localStorage (the supervisor sees only their own trainees' entries); `/student/hours/?reset` clears today.
- CSS: `css/tokens.css` (palette, buttons, badges, fields, motion; shared), `css/landing.css`, `css/app.css` (dashboard shell and components). Palette is fixed: forest #1C352D, sage #A6B28B, peach #F5C9B0, paper #F9F6F3; clay #B5543C only for "Unreadable"/returned.
- Coordinator **Students** page (`/coordinator/students/`, replaced the flat review queue): a file explorer with one folder per student. Inside: CV, Weekly Reports (one folder per week holding that week's Report and DTR), Final Report, Certificate of Completion, Evaluation form. The level lives in the URL hash (`#andrea-villanueva/weekly/6?f=flagged`) so Back works. Filters (All, Needs review, Unreadable, Other, Passed checks) look only at uploads waiting for the coordinator. Folders fade in (`tileIn`) and open on hover/focus; both are off under reduced motion.
- Inactivity: a folder shows a peach mark after 3 working days without a time-in and a red one after 5 (weekends don't count), plus "Not timed in today". It reads `lastTimeIn` on each `OJ.students` entry against `OJ.today` (the server date). A student with no time-in yet shows "No time-in yet".
- `OJ.uploads` and `OJ.queue` are empty until uploads are built (iteration 3-4).
- The AI upload result and the coordinator's review are not built yet (the student upload card and the review page show empty states). The UI must keep showing the coordinator, not the AI, as the one who decides.
- Photos in `img/` are Unsplash stand-ins, credited in the landing footer.

## Out of scope
No mobile app, GPS, biometrics or integration with other systems. No grading or student placement.

## Rules for working on this project
- The AI must never auto-approve or auto-reject a document.
- Keep the code simple and explain new concepts one small step at a time.
- Protect student data (Data Privacy Act, RA 10173): role-based access, collect only essential data.
