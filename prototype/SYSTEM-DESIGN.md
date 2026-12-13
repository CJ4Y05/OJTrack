# OJTrack: what the system looks like (front-end prototype)

This document describes the user interface of OJTrack, a web-based internship hours and requirements tracking system with AI-based document verification for BSIT students of the College of Business and Information Technology (CBIT), Saint Joseph Institute of Technology, Butuan City.

The prototype is a clickable mockup made with HTML, CSS and JavaScript. It uses sample data and has no backend yet. The final system will be built with Django and PostgreSQL. All names, companies and numbers below are fictional sample data.

---

## 1. Look and feel

**Colour palette (four colours):**

| Colour | Hex | Used for |
|---|---|---|
| Forest green | #1C352D | Text, sidebar, main buttons, dark bands |
| Sage green | #A6B28B | Progress fills, "Approved" and "Confirmed" states, secondary buttons |
| Peach | #F5C9B0 | AI flags ("Needs review"), highlights, the closing band |
| Paper | #F9F6F3 | Page background |

A muted clay red (#B5543C) is used only for "Unreadable" and "Returned" items, and it always appears with a text label.

**Typography:** Fraunces, a serif, for large headings. Inter, a sans-serif, for all interface text. Numbers use equal-width digits so hours line up in tables.

**Shapes:** soft rounded cards (10 to 24 px corners), pill-shaped buttons and status badges.

**Status badges.** Every status is a small coloured pill with a dot and a label, so colour is never the only signal:

| Badge | Colour |
|---|---|
| Passed checks / Approved / Confirmed | Sage |
| Needs review / With coordinator | Peach |
| Unreadable / Returned | Clay |
| Waiting for supervisor / Not uploaded | Grey-green |
| Other (not a requirement) | Grey |

**Animation and feedback:**
- **Buttons:** rise slightly on hover and press in when clicked, with a ripple.
- **Cards and photos:** linked cards lift 2 px on hover, and photos zoom in slightly inside their frame.
- **Pages:** each page fades and slides up when it opens, and fades out when you leave.
- **Numbers and charts:**
  - Progress rings and bars fill when the page loads.
  - Numbers count up from zero.
  - Bar charts grow from the bottom.
- **Feedback after actions:**
  - Small pop-up messages slide in at the bottom right after an action, for example "Entry sent to Engr. Dalisay for confirmation."
  - Rows slide away when confirmed or removed.
  - Fields with errors shake, and the error message appears under that field.
- **Reduced motion:** all motion stops if the user's computer is set to reduce motion.

**Accessibility:**
- A "Skip to content" link.
- Visible focus rings.
- Labelled form fields.
- Pop-up windows can be closed with Esc and keep keyboard focus inside them.
- Every button and link is at least 44 px tall.

---

## 2. Landing page (before login)

There is no sign-up page. Accounts are created by the Admin.

1. **Top bar.**
   - On the left: the OJTrack logo, a dark green rounded square with a sage progress arc and a white check mark.
   - Links: How it works, Roles, Privacy.
   - On the right: the login itself, with Username and Password fields and a Sign in button.
   - When the username field is focused, a note appears: "No sign-up. Your coordinator or admin creates your account."
   - On phones, the login folds into a "Sign in" button that opens a login panel.
2. **Hero (first screen).**
   - Headline: "OJT hours and requirements, tracked in one place."
   - A short paragraph mentions the 486 required hours, the six requirements, the AI pre-check and the coordinator's final decision.
   - Four "Open a demo account" buttons: Student, Supervisor, Coordinator, Admin.
   - On the right, a live preview of the student dashboard in a browser frame: an hours ring (312 of 486), a weekly bar chart, and a requirement list with status badges.
3. **How it works.** Five steps in a row joined by a line, with a pulse of light travelling along it:
   1. Student logs hours.
   2. Supervisor confirms.
   3. Student uploads.
   4. AI pre-check.
   5. Coordinator decides.

   Below it, a dark green panel titled "Inside the AI pre-check" shows the four AI stages:
   1. Clean the image (OpenCV).
   2. Read the text (Tesseract OCR).
   3. Name the document type (scikit-learn classifier).
   4. Check required items (name, date, signature field).

   The four possible outcomes appear as badges: Passed checks, Needs review, Unreadable, Other. The panel states: "It never approves or rejects. It only flags, and the coordinator sees why."
4. **Roles.** Four cards, each with a photograph, a role tag, a headline and three points:
   - Student: hours, uploads and every status at a glance.
   - Host Supervisor: confirm a week of logs in one pass.
   - OJT Coordinator: a review queue sorted by what needs attention.
   - Admin: accounts, hours and deadlines in one settings page.
5. **Coordinator review demo.**
   - **On the left:** "The coordinator decides, with the AI's notes beside the document."
   - **On the right:** a sample endorsement letter beside an AI result card.
   - **The animation:** when the section scrolls into view, a scan line sweeps down the letter. The student's name and the date are highlighted and ticked one after another. The signature line turns peach and is marked "Signature field not found". Then a "Needs review" badge appears.
   - **The decision:** under "Coordinator's decision" are Approve and Ask for new upload buttons.
6. **Privacy (dark green band).** "Student data stays with the people who need it", following the Data Privacy Act of 2012 (RA 10173). Three cards:
   - Role-based access.
   - Essential data only (no GPS, no biometrics).
   - Every decision has a name.
7. **Closing band (peach).**
   - "Your account is already waiting." with a "Sign in to OJTrack" button that scrolls back up to the login.
   - A large logo mark draws itself on the right.
8. **Footer.** College and school name, the group members' surnames, and a photo credit.

### Loading pop-up after signing in

After a correct login, the page blurs behind a centred card:
1. The logo's arc spins and draws itself.
2. The title reads "Signing you in", with the role and name underneath, for example "OJT Coordinator · Prof. Liza Abellana".
3. Three steps tick off one by one: Checking your account, Loading your role, Preparing your dashboard.
4. A progress bar fills, the check mark draws, and the title changes to "Welcome, Liza!".
5. The page then fades out and that role's dashboard opens.

The whole sequence takes about 2.5 seconds.

A wrong username or password shows a message under the field instead, for example "Wrong password." or "No account with that username. Ask your coordinator."

---

## 3. Dashboard layout (shared by all four roles)

**Left sidebar (dark green):**
- Logo, and a button that collapses the sidebar to icons only.
- A user card: initials avatar, full name and a role badge.
- **Menu:** that role's pages. The current page is a light pill with a peach marker, and waiting counts appear as peach number badges.
- **Useful:** small information cards chosen for that role (see each role below).
- Sign out at the bottom. It shows a short "Signing you out…" pop-up and returns to the landing page.
- On phones the sidebar becomes a drawer that slides in from the left, opened by a menu button.

**Top bar:**
- Role name and page title.
- A search box.
- A notification bell with a red dot. It opens a dropdown of recent notifications for that role.
- The current term (2nd Semester, AY 2026-2027).

**Main area:**
- Most dashboards open with a dark green welcome card: a large progress ring, a greeting, one plain sentence about what needs attention, and one or two action buttons.
- Below it: a row of four number cards, then charts, lists and tables.

---

## 4. Student

**Sidebar "Useful" cards:**
- Hours progress (312 / 486, with a bar).
- Hours waiting for the supervisor (16).
- Next deadlines: Endorsement Letter on Dec 18, Monthly Report on Dec 20.
- A legend of what the AI flags mean.

**Dashboard:**
- **Welcome card:** a ring with 312 of 486 hours. The text reads: "You're 64% of the way there. At 8 hours a day you finish in about 22 working days." Buttons: Log today's hours, Upload a requirement.
- **Number cards:**
  - Confirmed hours.
  - Hours waiting for the supervisor.
  - Requirements approved (3 of 6).
  - Uploads flagged by AI (1, "Coordinator will decide").
- **"This week" bar chart:** hours per day, Monday to Saturday. Hovering a bar shows its value.
- **Recent activity:** flagged upload, hours confirmed, entry returned, requirement approved.
- **Requirement cards** for all six requirements:
  - Memorandum of Agreement
  - Parent Waiver
  - Medical Certificate
  - Endorsement Letter
  - Monthly Accomplishment Report
  - Supervisor Evaluation Form

  Each card shows its status, a note and its AI badge. A flagged card has a peach tint.

**Log hours (photo timestamp):**
- **Today card:** a live clock and the date, then two tiles: Time in and Time out. A student can't type a time.
- **Time in with a photo:** opens the camera window. The student sees the live camera with a face oval and the running clock, takes the photo, then picks Retake or Use this photo. The date, time, name and host office are stamped into the picture. The camera is live only (no file upload), so an old picture can't be used.
- **Time out with a photo:** opens after time in, works the same way.
- **Finishing:** after time out the student writes "What did you work on today?" and clicks Send to supervisor. Hours = time out minus time in, minus a 1-hour lunch on shifts longer than 5 hours. The card then says "Today is logged" until the next day.
- **Privacy line:** "Only your host supervisor sees these photos." The student, coordinator and admin never see the photo list.
- **If the camera fails:** the window says why (blocked, no camera, in use) with a Try the camera again button. There is still no upload option.
- **Side cards:** hours left, three tips before taking the photo, a note on returned entries.
- **Log table:** date, time in, time out, hours, task and status. Filter buttons: All, Waiting, Confirmed, Returned.
- **Django note:** the server clock sets time_in and time_out when each photo arrives, so changing the laptop clock does nothing. Hours_Log gets two photo fields (time_in_photo, time_out_photo).

**Requirements:**
- **Upload card:** choose which requirement the file is, then drop a file or click to choose one.
- **Simulated AI check:** after choosing a file, four steps run with spinners and ticks: Cleaning the image (OpenCV), Reading the text (Tesseract OCR), Identifying the document type (classifier), Checking required items.
- **Result:** "Flagged: signature field not found. Sent to your coordinator. The AI doesn't approve or reject." It shows the detected type with a confidence bar (93%) and a checklist: name found, date found, signature field not found.
- **Tips card:** typed or printed English, flat and bright, name/date/signature visible. Handwritten forms can't be read.
- **Table of all requirements:** due date, AI pre-check badge, coordinator status and note.

---

## 5. Host Supervisor

**Sidebar "Useful" cards:**
- Entries waiting (6), with a Confirm hours button.
- The list of assigned trainees with their hours.

**Dashboard:**
- **Welcome card:** "6 entries waiting". The text says confirming takes about a minute, and there's a Confirm hours button.
- **Number cards:** trainees (4), hours waiting (45.5), confirmed this month, returned entries.
- **"Your trainees":** each trainee with a progress bar toward 486 hours.
- **"Waiting for confirmation":** a list of entries, newest first.

**Confirm hours:**
- **Table:** a checkbox per row and a select-all box. Columns are trainee (with initials avatar), photos (time-in and time-out thumbnails), date and time, hours and task.
- **Check the photos:** clicking a thumbnail opens both photos side by side with the stamped times, and three things to check: same trainee in both photos, face clear, taken inside your office. Confirm hours and Return entry buttons sit in the same window.
- **Row buttons:** Confirm and Return.
- **Confirm selected:** a button at the top that confirms all checked rows at once. Confirmed rows slide away and a pop-up message appears.
- **Return:** opens a pop-up window asking for a note to the student. The note is required.
- **Empty state:** when everything is confirmed, the page shows "All caught up".

---

## 6. OJT Coordinator

**Sidebar "Useful" cards:**
- Queue counts by AI flag: Needs review 2, Unreadable 1, Other 1, Passed checks 2.
- AI compared with the coordinator's decisions: precision 0.86, recall 0.92, F1-score 0.89.
- Upcoming deadlines.

**Dashboard:**
- **Welcome card:** a ring showing 4 uploads that "need a closer look". The text reads: "Six uploads are waiting for your decision. The AI flagged two, couldn't read one, and marked one as 'Other'. The last two passed every check, but they still need your approval."
- **Number cards:**
  - Interns this term (38, in 9 host offices).
  - Waiting for review (6).
  - Approved this term.
  - "AI agreed with you" (89%, across 64 reviews).
- **Review queue preview:** sorted so flagged, unreadable and "Other" uploads come before passed ones.
- **AI accuracy card:** accuracy, precision, recall and F1-score. A note explains that each decision is compared with the AI's flag (TP, FP, TN, FN).
- **Student progress table:** host office, an hours progress bar, and requirements approved (for example 3 / 6).

**Review queue:**
- **Filter buttons with counts:** All, Needs review, Unreadable, Other, Passed checks.
- **Table:** upload ID and time, student, what the student submitted it as, what the AI thinks it is (with confidence), AI flag, the reason ("Signature field not found", "Text too blurry to read", "Looks like a class schedule, not a report") and a Review button.
- **Explanation cards:** "Unreadable" means the scan was too blurry for OCR, so ask for a clearer copy. "Other" means the file doesn't look like any requirement.

**Review detail (one upload):**
- **Left side:** the document preview on a grey desk background. The found name and date are highlighted in sage. The missing signature line is marked with a peach dashed line labelled "Signature field not found".
- **"AI pre-check" card:** labelled "Notes only. You make the decision." It shows the detected type with a confidence bar (91%), the required-items checklist, and OCR details (words read, OCR confidence).
- **"Your decision" card:** labelled "Recorded as Coord_Review with your name". It has three large buttons: Approve (sage), Ask for a new upload (outlined) and Reject (clay). There's also an optional note to the student.
- **Confirming a decision:** each button opens a confirmation window. Approving a flagged document warns that it will count as a disagreement in the AI accuracy numbers.
- **After the decision:** the status badge changes, the student is notified, and the page returns to the queue.

---

## 7. Admin

**Sidebar "Useful" cards:**
- Program settings summary: required hours 486, six requirements, OJT ends Apr 30.
- Accounts by role, with a Create account button.

**Dashboard:**
- **Welcome card:** a ring with "45 of 49 accounts active", a one-line program summary, and buttons for Create account and Program settings.
- **Number cards:** students (38), host supervisors (9), coordinators (2), inactive accounts (4).
- **Recent activity:** accounts created or deactivated, deadlines moved, required hours set.
- **Requirements and deadlines:** a list of the six requirements with their due dates.

**Accounts:**
- **Filter buttons:** All, Students, Host supervisors, Coordinators.
- **Table:** name with avatar, username, role, Active/Inactive badge, last sign-in, and a Reset password button.
- **Create account window:**
  - Fields: full name, role, username (suggested from the name), and program or host office (this field changes with the role).
  - The new account appears highlighted at the top of the table.
- **Privacy note:** only essential data is collected (RA 10173).

**Program settings:**
- **Fields:** required OJT hours, lunch break deducted, OJT start and end dates.
- **"At this setting" card:** updates while you type. It shows the 8-hour days needed (61 for 486 hours) and the weeks at 5 days.
- **Requirements table:** each row has an editable name and deadline, plus what the AI checks for (for example name, date, signature field). There's a remove button per row and an "Add requirement" button. A note says the classifier is trained on these types plus "Other".
- **Save changes** validates the fields and confirms with a pop-up message.

---

## 8. How the screens connect to the study

| Study element | Where it appears in the interface |
|---|---|
| Four roles with role-based access | Separate dashboards and sidebar menus per role. Each user only sees their own data. |
| DFD process: manage users and program | Admin, Accounts and Program settings |
| DFD process: log and confirm hours | Student Log hours page and Supervisor Confirm hours page |
| DFD process: submit requirements | Student Requirements page |
| DFD process: AI document validation | The simulated four-step check after upload, the AI flag badges and the AI pre-check card |
| DFD process: coordinator review | Coordinator Review queue and Review detail |
| DFD process: dashboards and reports | Each role's dashboard, number cards, charts and progress tables |
| ERD tables | Accounts (User), Program settings (Program, Requirement), hour logs (Hours_Log), uploads (Submission), AI result (AI_Validation), coordinator decision (Coord_Review) |
| AI never approves or rejects | The AI only shows badges and notes. Only the coordinator has Approve, Reject and Ask for a new upload buttons. |
| "Unreadable" and "Other" categories | Their own badges, queue filters and explanations |
| AI evaluation (accuracy, precision, recall, F1) | Coordinator dashboard and sidebar |
| Data Privacy Act (RA 10173) | Privacy section on the landing page, note on the Accounts page, essential fields only |
| No sign-up, Admin creates accounts | Login only on the landing page, and the Create account window in Admin |
