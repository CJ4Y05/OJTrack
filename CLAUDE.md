# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

# OJTrack

Capstone project (BSIT, College of Business and Information Technology, Saint Joseph Institute of Technology, Butuan City).
Full title: OJTRACK: A Web-Based Internship Hours and Requirements Tracking System with AI-Based Document Verification for College Students.
Group: James Paul Culpa, John Clifford Pamplona, Crisjake Sinajon, Julices Tener. The title was successfully defended.

## What the system does
- Students log OJT hours, submit requirements and track their status.
- Host supervisors confirm the logged hours.
- An AI module pre-checks uploaded documents. It NEVER approves or rejects. It only flags.
- The OJT coordinator reviews flagged documents and makes the final decision.
- Admin manages accounts, program settings, hours, requirements and deadlines.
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

## Current code: front-end prototype (`prototype/`)
The Django backend is not started yet. `prototype/` is a static, clickable mockup (plain HTML/CSS/JS, sample data, no build step, no tests).
- Run: open `prototype/index.html` in Brave. Demo logins: `student`, `supervisor`, `coordinator`, `admin`, all with password `demo123` (or the "Open a demo account" chips).
- `prototype/SYSTEM-DESIGN.md` describes every screen in plain words (for the paper and for the Claude desktop app).

How the pieces fit:
- `js/data.js` holds all sample data in one `OJ` object, shaped after the 7 tables, plus the `FLAG`/`STATUS` badge maps. Every page reads from it, so numbers stay consistent (486 required hours, 312 done, 6 requirements). Change data here, not in the pages.
- Role pages (`app/<role>/*.html`) contain only their `<main>` content. `js/app.js` builds the sidebar, topbar, notifications and sign-out from `<body data-role data-page data-title>`. The menu per role is the `NAV` object; the role-specific sidebar panel is `usefulBlock()`. This is the future Django `base.html`.
- `js/motion.js` runs on every page: swaps `<i data-icon="name">` for SVGs from `js/icons.js`, fills `[data-ring]` / `[data-bar]`, counts up `[data-count]`, adds the button ripple, and fades the page out on internal links (`leaveTo()`; opt out with `data-no-leave`).
- `js/login.js` is landing-only: form validation, demo accounts, the loading pop-up, then redirect to `app/<role>/dashboard.html`.
- Script order matters on role pages: `icons.js`, `data.js`, `motion.js`, `app.js`, then the page's inline script.
- `js/photo.js` (student `hours.html` and supervisor `confirm.html` only, loaded after `app.js`): live-camera time in/out with the time stamped into the photo. No file upload, ever. Photos are shown to the host supervisor only. The prototype passes entries between the two pages through localStorage; `hours.html?reset` clears today for a fresh demo.
- CSS: `css/tokens.css` (palette, buttons, badges, fields, motion; shared), `css/landing.css`, `css/app.css` (dashboard shell and components). Palette is fixed: forest #1C352D, sage #A6B28B, peach #F5C9B0, paper #F9F6F3; clay #B5543C only for "Unreadable"/returned.
- The AI upload result and the coordinator's decision are simulated in each page's inline script. The UI must keep showing the coordinator, not the AI, as the one who decides.
- Photos in `img/` are Unsplash stand-ins, credited in the landing footer.

## Out of scope
No mobile app, GPS, biometrics or integration with other systems. No grading or student placement.

## Rules for working on this project
- The AI must never auto-approve or auto-reject a document.
- Keep the code simple and explain new concepts one small step at a time.
- Protect student data (Data Privacy Act, RA 10173): role-based access, collect only essential data.
