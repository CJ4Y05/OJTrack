/* The page's data, from the database.
   The Django view builds it for the person who is signed in (core/pagedata.py) and
   app_base.html puts it in the page as <script id="oj-data" type="application/json">.
   Every page reads it through OJ. Lists for parts that are not built yet
   (the AI check, evaluation forms) are empty, so those pages show
   their "nothing yet" state. The landing page has no data: OJ stays empty there. */
const OJ = (function () {
  const el = document.getElementById('oj-data');
  const data = el ? JSON.parse(el.textContent) : {};
  // safe defaults, so a page never breaks on a missing list
  return Object.assign({
    me: { name: '', initials: '', role: '', roleLabel: '', detail: '' },
    today: new Date().toISOString().slice(0, 10),
    term: '',
    program: null,
    requirements: [],
    student: { hoursDone: 0, hoursPending: 0, weekly: [] },
    hoursLog: [], trainees: [], pendingLogs: [], evaluations: [],
    queue: [], students: [], uploads: [], weeks: [],
    aiStats: { accuracy: 0, precision: 0, recall: 0, f1: 0, reviewed: 0 },
    accountList: [], programs: []
  }, data);
})();

// label + badge class for each AI flag and status
const FLAG = {
  passed:     { label: 'Passed checks', cls: 'ok' },
  flagged:    { label: 'Needs review',  cls: 'flag' },
  unreadable: { label: 'Unreadable',    cls: 'bad' },
  other:      { label: 'Other',         cls: 'other' },
  // the AI pre-check arrives with iteration 4; until then uploads show this
  pending:    { label: 'Not checked yet', cls: 'wait' }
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

// save and read small things in this browser. Still used by the parts that have no
// tables behind them yet: today's time-in photos and the evaluation forms.
function readStore(key, fallback) {
  try { return JSON.parse(localStorage.getItem(key)) || fallback; } catch (e) { return fallback; }
}
function writeStore(key, value) {
  try { localStorage.setItem(key, JSON.stringify(value)); return true; } catch (e) { return false; }
}

// send JSON to a Django view and get JSON back. The CSRF token proves the request
// comes from our own page (Django refuses a POST without it).
function api(url, body) {
  const token = document.querySelector('meta[name="csrf-token"]');
  return fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': token ? token.content : '' },
    body: JSON.stringify(body || {}),
    credentials: 'same-origin'
  }).then(function (res) {
    return res.json().catch(function () { return {}; }).then(function (data) {
      if (!res.ok) { data.failed = true; data.status = res.status; }
      return data;
    });
  }).catch(function () { return { failed: true, error: 'Could not reach the server. Check that it is running.' }; });
}

// send a form with a file (FormData) to a Django view and get JSON back
function apiForm(url, formData) {
  const token = document.querySelector('meta[name="csrf-token"]');
  return fetch(url, {
    method: 'POST',
    headers: { 'X-CSRFToken': token ? token.content : '' },
    body: formData,
    credentials: 'same-origin'
  }).then(function (res) {
    return res.json().catch(function () { return {}; }).then(function (data) {
      if (!res.ok) { data.failed = true; data.status = res.status; }
      return data;
    });
  }).catch(function () { return { failed: true, error: 'Could not reach the server. Check that it is running.' }; });
}

function findAccount(user) { return OJ.accountList.find(function (a) { return a.user === user; }); }
function findProgram(code) { return OJ.programs.find(function (p) { return p.code === code; }); }

// text from the database or typed by someone, made safe to put inside HTML
function esc(text) {
  return String(text == null ? '' : text).replace(/[&<>"']/g, function (c) {
    return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
  });
}
// "Engr. Marco Dalisay" -> "MD"
function initials(name) {
  return String(name || '').split(/\s+/).filter(function (w) { return w && !/\.$/.test(w); })
    .map(function (w) { return w[0]; }).join('').slice(0, 2).toUpperCase();
}
// "2027-04-30" -> "Apr 30, 2027"
function niceDate(iso) {
  return iso ? new Date(iso + 'T00:00:00').toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }) : '';
}

// each role's home page (its dashboard). Must match the URLs in core/urls.py.
const ROLE_HOME = { student: '/student/', supervisor: '/supervisor/', coordinator: '/coordinator/', admin: '/admin-panel/' };
