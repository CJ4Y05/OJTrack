/* Sample data for the prototype. Every name and company here is made up.
   In the Django version this comes from the 7 tables:
   User, Program, Requirement, Hours_Log, Submission, AI_Validation, Coord_Review. */
const OJ = {
  program: {
    name: 'BS Information Technology',
    college: 'College of Business and Information Technology',
    term: '2nd Semester, AY 2026-2027',
    requiredHours: 486,
    endDate: 'Apr 30, 2027'
  },

  // demo accounts (Admin creates real accounts; there is no sign-up)
  accounts: {
    student:     { password: 'demo123', name: 'Andrea Villanueva', role: 'student',     roleLabel: 'Student',         initials: 'AV', detail: 'BSIT 4-A · Riverbend Digital Office' },
    supervisor:  { password: 'demo123', name: 'Engr. Marco Dalisay', role: 'supervisor', roleLabel: 'Host Supervisor', initials: 'MD', detail: 'IT Section Head · Riverbend Digital Office' },
    coordinator: { password: 'demo123', name: 'Prof. Liza Abellana', role: 'coordinator', roleLabel: 'OJT Coordinator', initials: 'LA', detail: 'CBIT OJT Coordinator' },
    admin:       { password: 'demo123', name: 'Ramon Taguines', role: 'admin',       roleLabel: 'Admin',           initials: 'RT', detail: 'System administrator' }
  },

  student: {
    hoursDone: 312,
    hoursPending: 16,
    weekly: [ // hours per day this week
      { d: 'Mon', h: 8 }, { d: 'Tue', h: 8 }, { d: 'Wed', h: 7.5 },
      { d: 'Thu', h: 8 }, { d: 'Fri', h: 6 }, { d: 'Sat', h: 0 }
    ]
  },

  // Hours_Log: time in and time out come from the live photo, never typed.
  // The photos themselves are only shown to the host supervisor.
  hoursLog: [
    { date: 'Dec 11, 2026', in: '7:56 AM', out: '4:58 PM', hrs: 8, task: 'Encoded inventory records into the new asset tracker', status: 'pending' },
    { date: 'Dec 10, 2026', in: '8:02 AM', out: '5:01 PM', hrs: 8, task: 'Helped set up 12 workstations for the records unit', status: 'pending' },
    { date: 'Dec 9, 2026',  in: '8:04 AM', out: '4:36 PM', hrs: 7.5, task: 'Network cable testing, 2nd floor', status: 'confirmed' },
    { date: 'Dec 8, 2026',  in: '7:58 AM', out: '5:00 PM', hrs: 8, task: 'Updated the office website announcements page', status: 'confirmed' },
    { date: 'Dec 5, 2026',  in: '8:57 AM', out: '3:59 PM', hrs: 6, task: 'Backed up shared drive and wrote a restore guide', status: 'confirmed' },
    { date: 'Dec 4, 2026',  in: '8:01 AM', out: '5:00 PM', hrs: 8, task: 'Printer driver installs and troubleshooting', status: 'returned' }
  ],

  // the 4 student requirements: the types the classifier is trained on (plus "Other").
  // No deadlines: finishing the required hours is what counts.
  // The weekly report repeats every week; its row shows the newest week.
  // checks = what the AI rule checks look for in that document.
  // files = the documents uploaded for it. The weekly requirement is two files a week
  // (the report and the DTR); each file gets its own AI check and coordinator review.
  requirements: [
    { id: 'cv',     name: 'CV',                        checks: 'Name, contact details, education',               status: 'approved', ai: 'passed',  note: 'Approved by coordinator on Nov 5' },
    { id: 'weekly', name: 'Weekly Report with DTR',    checks: 'Two files. Weekly Report: name, week covered, tasks. DTR: name, dates and times, supervisor signature field',
      files: [
        { id: 'report', name: 'Weekly Report', checks: 'Name, week covered, tasks' },
        { id: 'dtr',    name: 'DTR',           checks: 'Name, dates and times, supervisor signature field' }
      ],
      status: 'review', ai: 'flagged', note: 'Weeks 1-5 approved. Week 6: report passed the AI check; DTR flagged, supervisor signature field not found' },
    { id: 'final',  name: 'Final Report',              checks: 'Name, title page, date',                         status: 'missing',  ai: null,      note: 'Not uploaded yet' },
    { id: 'coc',    name: 'Certificate of Completion', checks: 'Name, hours rendered, signature field',          status: 'missing',  ai: null,      note: 'Your host office issues this when you finish your hours' }
  ],

  trainees: [
    { name: 'Andrea Villanueva', initials: 'AV', hrs: 312, pending: 2 },
    { name: 'Joshua Ompad',      initials: 'JO', hrs: 288, pending: 3 },
    { name: 'Kimberly Sanchez',  initials: 'KS', hrs: 340, pending: 0 },
    { name: 'Rhea Montero',      initials: 'RM', hrs: 264, pending: 1 }
  ],

  // what the supervisor confirms: each entry has a time-in and a time-out photo
  pendingLogs: [
    { id: 1, student: 'Andrea Villanueva', date: 'Dec 11', inAt: '2026-12-11T07:56:12', outAt: '2026-12-11T16:58:40', hrs: 8, task: 'Encoded inventory records into the new asset tracker' },
    { id: 2, student: 'Andrea Villanueva', date: 'Dec 10', inAt: '2026-12-10T08:02:31', outAt: '2026-12-10T17:01:05', hrs: 8,   task: 'Helped set up 12 workstations for the records unit' },
    { id: 3, student: 'Joshua Ompad',      date: 'Dec 11', inAt: '2026-12-11T08:00:47', outAt: '2026-12-11T17:02:19', hrs: 8,   task: 'Helpdesk tickets and password resets' },
    { id: 4, student: 'Joshua Ompad',      date: 'Dec 10', inAt: '2026-12-10T08:31:08', outAt: '2026-12-10T16:33:52', hrs: 7,   task: 'Wrote SQL report for monthly attendance' },
    { id: 5, student: 'Joshua Ompad',      date: 'Dec 9', inAt: '2026-12-09T07:59:20', outAt: '2026-12-09T17:00:14', hrs: 8,   task: 'Cleaned up duplicate customer records' },
    { id: 6, student: 'Rhea Montero',      date: 'Dec 11', inAt: '2026-12-11T09:28:44', outAt: '2026-12-11T16:57:03', hrs: 6.5, task: 'Scanned and labelled archive folders' }
  ],

  // what the coordinator sees: every upload has one AI_Validation and waits for one Coord_Review
  queue: [
    // the weekly requirement arrives as two uploads (report + DTR), each reviewed on its own
    { id: 'S-1042', student: 'Andrea Villanueva', doc: 'DTR · Week 6',           detected: 'DTR',           conf: 0.91, flag: 'flagged',    reason: 'Supervisor signature field not found', uploaded: 'Dec 11, 2:14 PM' },
    { id: 'S-1043', student: 'Andrea Villanueva', doc: 'Weekly Report · Week 6', detected: 'Weekly Report', conf: 0.94, flag: 'passed',     reason: 'All required items found',  uploaded: 'Dec 11, 2:14 PM' },
    { id: 'S-1041', student: 'Joshua Ompad',      doc: 'Weekly Report · Week 6', detected: 'Weekly Report', conf: 0.96, flag: 'passed',     reason: 'All required items found',  uploaded: 'Dec 11, 10:02 AM' },
    { id: 'S-1039', student: 'Rhea Montero',      doc: 'CV',                     detected: '—',             conf: 0.00, flag: 'unreadable', reason: 'Text too blurry to read (OCR confidence 31%)', uploaded: 'Dec 10, 4:47 PM' },
    { id: 'S-1038', student: 'Kimberly Sanchez',  doc: 'DTR · Week 6',           detected: 'Other',         conf: 0.78, flag: 'other',      reason: 'Looks like a class schedule, not a DTR', uploaded: 'Dec 10, 1:30 PM' },
    { id: 'S-1036', student: 'Carlo Bautista',    doc: 'Weekly Report · Week 6', detected: 'Weekly Report', conf: 0.88, flag: 'flagged',    reason: 'Week covered not found', uploaded: 'Dec 9, 9:15 AM' },
    { id: 'S-1035', student: 'Mae Lagura',        doc: 'CV',                     detected: 'CV',                     conf: 0.94, flag: 'passed',     reason: 'All required items found',  uploaded: 'Dec 9, 8:40 AM' }
  ],

  // reqs = requirements approved out of 4 (CV, Weekly Report with DTR, Final Report, Certificate of Completion)
  students: [
    { name: 'Andrea Villanueva', host: 'Riverbend Digital Office', hrs: 312, reqs: '1 / 4' },
    { name: 'Joshua Ompad',      host: 'Riverbend Digital Office', hrs: 288, reqs: '1 / 4' },
    { name: 'Kimberly Sanchez',  host: 'Riverbend Digital Office', hrs: 340, reqs: '1 / 4' },
    { name: 'Rhea Montero',      host: 'Riverbend Digital Office', hrs: 264, reqs: '0 / 4' },
    { name: 'Carlo Bautista',    host: 'Hillside Cooperative Bank', hrs: 402, reqs: '1 / 4' },
    { name: 'Mae Lagura',        host: 'Hillside Cooperative Bank', hrs: 455, reqs: '1 / 4' }
  ],

  aiStats: { accuracy: 0.89, precision: 0.86, recall: 0.92, f1: 0.89, reviewed: 64 },

  accountList: [
    { name: 'Andrea Villanueva',   user: 'avillanueva', role: 'Student',         status: 'Active',   last: 'Today' },
    { name: 'Joshua Ompad',        user: 'jompad',      role: 'Student',         status: 'Active',   last: 'Today' },
    { name: 'Engr. Marco Dalisay', user: 'mdalisay',    role: 'Host Supervisor', status: 'Active',   last: 'Yesterday' },
    { name: 'Prof. Liza Abellana', user: 'labellana',   role: 'OJT Coordinator', status: 'Active',   last: 'Today' },
    { name: 'Carlo Bautista',      user: 'cbautista',   role: 'Student',         status: 'Active',   last: 'Dec 9' },
    { name: 'Ana Cuarteros',       user: 'acuarteros',  role: 'Host Supervisor', status: 'Inactive', last: 'Nov 28' },
    { name: 'Rhea Montero',        user: 'rmontero',    role: 'Student',         status: 'Active',   last: 'Dec 10' }
  ]
};

// label + badge class for each AI flag and status
const FLAG = {
  passed:     { label: 'Passed checks', cls: 'ok' },
  flagged:    { label: 'Needs review',  cls: 'flag' },
  unreadable: { label: 'Unreadable',    cls: 'bad' },
  other:      { label: 'Other',         cls: 'other' }
};
const STATUS = {
  approved:  { label: 'Approved',          cls: 'ok' },
  review:    { label: 'With coordinator',  cls: 'flag' },
  missing:   { label: 'Not uploaded',      cls: 'wait' },
  pending:   { label: 'Waiting for supervisor', cls: 'wait' },
  confirmed: { label: 'Confirmed',         cls: 'ok' },
  returned:  { label: 'Returned',          cls: 'bad' }
};
function badge(map, key) {
  const b = map[key];
  return '<span class="badge badge--' + b.cls + '">' + b.label + '</span>';
}

// each role's home page (its dashboard). Used by login.js after sign-in and by
// app.js for the sidebar logo. Must match the URLs in core/urls.py.
const ROLE_HOME = { student: '/student/', supervisor: '/supervisor/', coordinator: '/coordinator/', admin: '/admin-panel/' };
