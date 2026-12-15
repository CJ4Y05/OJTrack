/* App shell for every role page.
   Each page sets <body data-role="student" data-page="dashboard" data-title="...">.
   This file builds the sidebar and topbar from that, so the menu lives in one place.
   Django serves the page from templates/app_base.html; this file still fills the
   empty sidebar and topbar. Links are absolute Django URLs (see core/urls.py). */

const NAV = {
  student: [
    { page: 'dashboard', label: 'Dashboard', icon: 'home', href: '/student/' },
    { page: 'hours', label: 'Log hours', icon: 'clock', href: '/student/hours/' },
    { page: 'requirements', label: 'Requirements', icon: 'file', href: '/student/requirements/', count: function () { return OJ.requirements.filter(function (r) { return r.status === 'missing'; }).length; } },
    { page: 'search', label: 'Search', icon: 'search', href: '/search/' }
  ],
  supervisor: [
    { page: 'dashboard', label: 'Dashboard', icon: 'home', href: '/supervisor/' },
    { page: 'confirm', label: 'Confirm hours', icon: 'checkCircle', href: '/supervisor/confirm/', count: function () { return OJ.pendingLogs.length; } },
    { page: 'evaluation', label: 'Evaluation forms', icon: 'file', href: '/supervisor/evaluation/' },
    { page: 'search', label: 'Search', icon: 'search', href: '/search/' }
  ],
  coordinator: [
    { page: 'dashboard', label: 'Dashboard', icon: 'home', href: '/coordinator/' },
    { page: 'students', label: 'Students', icon: 'users', href: '/coordinator/students/', count: function () { return OJ.queue.length; } },
    { page: 'evaluations', label: 'Evaluation forms', icon: 'file', href: '/coordinator/evaluations/' },
    { page: 'search', label: 'Search', icon: 'search', href: '/search/' }
  ],
  admin: [
    { page: 'dashboard', label: 'Dashboard', icon: 'home', href: '/admin-panel/' },
    { page: 'accounts', label: 'Accounts', icon: 'users', href: '/admin-panel/accounts/' },
    { page: 'program', label: 'Programs', icon: 'settings', href: '/admin-panel/program/' },
    { page: 'search', label: 'Search', icon: 'search', href: '/search/' }
  ]
};

// the "Useful" block in each role's sidebar, picked from what the study says each role needs.
// Everything comes from the database (OJ); an empty list shows a short "nothing yet" line.
function sbEmpty(text) { return '<p class="sb-empty">' + text + '</p>'; }
function usefulBlock(role) {
  const p = OJ.program;
  if (role === 'student') {
    const s = OJ.student, need = p ? p.requiredHours : 0;
    const pct = need ? Math.min(100, Math.round(s.hoursDone / need * 100)) : 0;
    return '' +
      '<div class="sb-card"><h4>' + icon('clock') + 'Hours progress</h4>' +
        '<div class="sb-big num">' + s.hoursDone + '<small>/ ' + need + ' hrs</small></div>' +
        '<div class="sb-bar"><span data-bar="' + pct + '"></span></div>' +
        '<div class="sb-row"><span>Waiting for supervisor</span><b>' + s.hoursPending + ' hrs</b></div></div>' +
      '<div class="sb-card"><h4>' + icon('file') + 'Requirements</h4><div class="sb-rows">' +
        OJ.requirements.map(function (r) {
          return '<div class="sb-row"><span>' + esc(r.name) + '</span><b>' + (r.status === 'approved' ? 'Done' : r.status === 'review' ? 'In review' : 'To do') + '</b></div>';
        }).join('') + '</div></div>' +
      '<div class="sb-card"><h4>' + icon('sparkle') + 'What the AI flags mean</h4><div class="sb-rows">' +
        '<div class="sb-row"><span><i class="sb-dot" style="background:var(--sage)"></i>Passed checks</span></div>' +
        '<div class="sb-row"><span><i class="sb-dot" style="background:var(--peach)"></i>Needs review</span></div>' +
        '<div class="sb-row"><span><i class="sb-dot" style="background:var(--clay)"></i>Unreadable</span></div>' +
        '<div class="sb-row"><span><i class="sb-dot" style="background:#cfc8c0"></i>Other (not a requirement)</span></div>' +
      '</div></div>';
  }
  if (role === 'supervisor') {
    return '' +
      '<div class="sb-card"><h4>' + icon('checkCircle') + 'Waiting for you</h4>' +
        '<div class="sb-big num">' + OJ.pendingLogs.length + '<small>entries</small></div>' +
        '<a class="btn btn--sage btn--sm sb-cta" href="/supervisor/confirm/">Confirm hours</a></div>' +
      '<div class="sb-card"><h4>' + icon('users') + 'Your trainees</h4>' +
        (OJ.trainees.length ? '<div class="sb-rows">' + OJ.trainees.map(function (t) {
          return '<div class="sb-row"><span>' + esc(t.name) + '</span><b>' + t.hrs + ' h</b></div>';
        }).join('') + '</div>' : sbEmpty('No trainees assigned yet.')) + '</div>';
  }
  if (role === 'coordinator') {
    const q = OJ.queue, a = OJ.aiStats;
    const count = function (f) { return q.filter(function (x) { return x.flag === f; }).length; };
    const top = OJ.students.slice().sort(function (x, y) { return y.hrs - x.hrs; }).slice(0, 2);
    return '' +
      '<div class="sb-card"><h4>' + icon('flag') + 'Queue by AI flag</h4><div class="sb-rows">' +
        '<div class="sb-row"><span><i class="sb-dot" style="background:var(--peach)"></i>Needs review</span><b>' + count('flagged') + '</b></div>' +
        '<div class="sb-row"><span><i class="sb-dot" style="background:var(--clay)"></i>Unreadable</span><b>' + count('unreadable') + '</b></div>' +
        '<div class="sb-row"><span><i class="sb-dot" style="background:#cfc8c0"></i>Other</span><b>' + count('other') + '</b></div>' +
        '<div class="sb-row"><span><i class="sb-dot" style="background:var(--sage)"></i>Passed checks</span><b>' + count('passed') + '</b></div>' +
      '</div></div>' +
      '<div class="sb-card"><h4>' + icon('chart') + 'AI vs your decisions</h4>' +
        (a.reviewed ? '<div class="sb-rows">' +
          '<div class="sb-row"><span>Precision</span><b>' + a.precision.toFixed(2) + '</b></div>' +
          '<div class="sb-row"><span>Recall</span><b>' + a.recall.toFixed(2) + '</b></div>' +
          '<div class="sb-row"><span>F1-score</span><b>' + a.f1.toFixed(2) + '</b></div></div>'
          : sbEmpty('Shows up after your first reviews.')) + '</div>' +
      '<div class="sb-card"><h4>' + icon('clock') + 'Most hours so far</h4>' +
        (top.length ? '<div class="sb-rows">' + top.map(function (s) {
          return '<div class="sb-row"><span>' + esc(s.name) + '</span><b>' + s.hrs + ' h</b></div>';
        }).join('') + '</div>' : sbEmpty('No students in your programs yet.')) + '</div>';
  }
  // admin
  const roles = { Student: 0, 'Host Supervisor': 0, 'OJT Coordinator': 0 };
  OJ.accountList.forEach(function (a) { if (roles[a.role] !== undefined) roles[a.role]++; });
  return '' +
    '<div class="sb-card"><h4>' + icon('settings') + 'Programs</h4><div class="sb-rows">' +
      '<div class="sb-row"><span>Programs</span><b>' + OJ.programs.length + '</b></div>' +
      '<div class="sb-row"><span>Requirements</span><b>' + OJ.requirements.length + '</b></div>' +
    '</div></div>' +
    '<div class="sb-card"><h4>' + icon('users') + 'Accounts by role</h4><div class="sb-rows">' +
      Object.keys(roles).map(function (r) { return '<div class="sb-row"><span>' + r + '</span><b>' + roles[r] + '</b></div>'; }).join('') +
    '</div><a class="btn btn--sage btn--sm sb-cta" href="/admin-panel/accounts/?new=1">Create account</a></div>';
}

// what the top-bar search box says it can find (each role searches only what it may see)
const SEARCH_HINT = {
  student: 'Search your documents, hours…',
  supervisor: 'Search trainees, hours…',
  coordinator: 'Search students, documents…',
  admin: 'Search accounts, programs…'
};

// notifications come with the features that make them (hours, uploads, reviews)
const NOTIFS = { student: [], supervisor: [], coordinator: [], admin: [] };

function buildShell() {
  const body = document.body;
  const role = body.dataset.role;
  const page = body.dataset.page;
  const me = OJ.me;
  if (localStorage.getItem('ojtrack-sb') === '1') body.classList.add('sb-collapsed');

  // sidebar
  const nav = NAV[role].map(function (n) {
    const active = n.page === page || (page === 'review-detail' && n.page === 'students');
    return '<a class="sb-link' + (active ? ' is-active' : '') + '" href="' + n.href + '"' + (active ? ' aria-current="page"' : '') + ' title="' + n.label + '">' +
      icon(n.icon) + '<span>' + n.label + '</span>' + (n.count && n.count() ? '<span class="sb-count">' + n.count() + '</span>' : '') + '</a>';
  }).join('');

  document.getElementById('sidebar').innerHTML = '' +
    '<div class="sb-top">' +
      '<a class="sb-logo" href="' + ROLE_HOME[role] + '" aria-label="OJTrack dashboard">' +
        '<svg viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="8" fill="#F9F6F3" fill-opacity=".1"/><path d="M16 6a10 10 0 1 1-10 10" fill="none" stroke="#A6B28B" stroke-width="3" stroke-linecap="round"/><path d="M11 16.5l3.5 3.5 6.5-7" fill="none" stroke="#F9F6F3" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>' +
        '<span>OJTrack</span></a>' +
      '<button class="sb-collapse" type="button" aria-label="Collapse sidebar" aria-pressed="' + body.classList.contains('sb-collapsed') + '">' + icon('chevronLeft') + '</button>' +
    '</div>' +
    '<div class="sb-user"><span class="avatar">' + esc(me.initials) + '</span><div class="sb-user-text"><b>' + esc(me.name) + '</b><span class="sb-role">' + esc(me.roleLabel) + '</span></div></div>' +
    '<p class="sb-label">Menu</p>' +
    '<nav class="sb-nav" aria-label="Main">' + nav + '</nav>' +
    '<p class="sb-label sb-useful-label">Useful</p>' +
    '<div class="sb-useful">' + usefulBlock(role) + '</div>' +
    '<div class="sb-bottom">' +
      '<button class="sb-link js-signout" type="button" title="Sign out">' + icon('logout') + '<span>Sign out</span></button>' +
    '</div>';

  // topbar
  const notifs = NOTIFS[role].map(function (n) {
    return '<div class="notif-item"><span class="ni-icon" style="background:' + n[1] + '">' + icon(n[0]) + '</span><div><b>' + n[2] + '</b><small>' + n[3] + '</small></div></div>';
  }).join('') || '<p class="notif-empty">No notifications yet.</p>';
  document.getElementById('topbar').innerHTML = '' +
    '<button class="icon-btn tb-menu" type="button" aria-label="Open menu" aria-expanded="false" aria-controls="sidebar">' + icon('menu') + '</button>' +
    '<div class="tb-title"><small>' + esc(me.roleLabel) + '</small><h1>' + body.dataset.title + '</h1></div>' +
    // the search box opens the search page (templates/search.html); that page has its own big box
    (page === 'search' ? '<div class="tb-gap"></div>' :
      '<form class="tb-search" role="search" action="/search/" method="get">' + icon('search') + '<label class="sr-only" for="tb-q">Search</label><input class="input" id="tb-q" name="q" type="search" placeholder="' + SEARCH_HINT[role] + '" autocomplete="off"></form>') +
    '<div class="notif"><button class="icon-btn" type="button" aria-label="Notifications" aria-expanded="false" aria-controls="notif-panel">' + icon('bell') + (NOTIFS[role].length ? '<span class="dot"></span>' : '') + '</button>' +
      '<div class="notif-panel" id="notif-panel"><h2>Notifications</h2>' + notifs + '</div></div>' +
    '<div class="tb-term"><b>School year</b>' + esc(OJ.term.replace('AY ', '')) + '</div>';

  // scrim for the mobile drawer
  const scrim = document.createElement('div');
  scrim.className = 'scrim';
  document.body.appendChild(scrim);

  wireShell(scrim);
}

function wireShell(scrim) {
  const body = document.body;
  const collapse = document.querySelector('.sb-collapse');
  collapse.addEventListener('click', function () {
    body.classList.toggle('sb-collapsed');
    const on = body.classList.contains('sb-collapsed');
    collapse.setAttribute('aria-pressed', String(on));
    localStorage.setItem('ojtrack-sb', on ? '1' : '0');
  });

  // mobile drawer
  const menuBtn = document.querySelector('.tb-menu');
  function drawer(open) {
    body.classList.toggle('sb-open', open);
    menuBtn.setAttribute('aria-expanded', String(open));
    menuBtn.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
    if (open) document.querySelector('.sb-link').focus();
  }
  menuBtn.addEventListener('click', function () { drawer(!body.classList.contains('sb-open')); });
  scrim.addEventListener('click', function () { drawer(false); });

  // notifications
  const bell = document.querySelector('.notif .icon-btn');
  const panel = document.getElementById('notif-panel');
  bell.addEventListener('click', function (e) {
    e.stopPropagation();
    const open = !panel.classList.contains('is-open');
    panel.classList.toggle('is-open', open);
    bell.setAttribute('aria-expanded', String(open));
    if (open) bell.querySelector('.dot') && bell.querySelector('.dot').remove();
  });
  document.addEventListener('click', function (e) {
    if (!e.target.closest('.notif')) { panel.classList.remove('is-open'); bell.setAttribute('aria-expanded', 'false'); }
  });

  // press "/" anywhere (outside a text box) to jump to the search box
  document.addEventListener('keydown', function (e) {
    if (e.key !== '/' || e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.target.closest('input, textarea, select, [contenteditable]')) return;
    const box = document.getElementById('sq') || document.getElementById('tb-q');
    e.preventDefault();
    if (box && box.offsetParent !== null) { box.focus(); box.select(); }
    else leaveTo('/search/');             // on a phone the top-bar box is hidden: open the page
  });

  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape') return;
    if (panel.classList.contains('is-open')) { panel.classList.remove('is-open'); bell.setAttribute('aria-expanded', 'false'); bell.focus(); }
    if (body.classList.contains('sb-open')) { drawer(false); menuBtn.focus(); }
  });

  // sign out: short pop-up, then back to the landing page
  document.querySelector('.js-signout').addEventListener('click', function () {
    const o = document.createElement('div');
    o.className = 'signout';
    o.setAttribute('role', 'status');
    o.innerHTML = '<div class="signout-card"><span class="spinner"></span><b>Signing you out…</b></div>';
    document.body.appendChild(o);
    // Django ends the session; then back to the landing page
    const wait = new Promise(function (ok) { setTimeout(ok, REDUCED ? 100 : 700); });
    Promise.all([api('/logout/'), wait]).then(function () { leaveTo('/'); });
  });
}

// ---------- helpers the pages use ----------
function toast(message, iconName) {
  let box = document.getElementById('toasts');
  if (!box) {
    box = document.createElement('div');
    box.id = 'toasts'; box.className = 'toasts';
    box.setAttribute('aria-live', 'polite');
    document.body.appendChild(box);
  }
  const t = document.createElement('div');
  t.className = 'toast';
  t.innerHTML = icon(iconName || 'checkCircle') + '<span>' + message + '</span>';
  box.appendChild(t);
  setTimeout(function () { t.classList.add('is-out'); setTimeout(function () { t.remove(); }, 320); }, 3200);
}

let lastFocus = null;
function openModal(id) {
  const m = document.getElementById(id);
  lastFocus = document.activeElement;
  m.hidden = false;
  document.body.style.overflow = 'hidden';
  const first = m.querySelector('input, select, textarea, button');
  if (first) setTimeout(function () { first.focus(); }, 50);
}
function closeModal(m) {
  m.hidden = true;
  document.body.style.overflow = '';
  if (lastFocus) lastFocus.focus();
}
document.addEventListener('click', function (e) {
  const opener = e.target.closest('[data-open]');
  if (opener) { openModal(opener.dataset.open); return; }
  const closer = e.target.closest('[data-close]');
  if (closer) { closeModal(closer.closest('.modal')); return; }
  if (e.target.classList && e.target.classList.contains('modal')) closeModal(e.target);
});
document.addEventListener('keydown', function (e) {
  const m = document.querySelector('.modal:not([hidden])');
  if (!m) return;
  if (e.key === 'Escape') { closeModal(m); return; }
  if (e.key === 'Tab') { // keep focus inside the modal
    const items = Array.from(m.querySelectorAll('a[href], button, input, select, textarea')).filter(function (el) { return el.offsetParent !== null; });
    const first = items[0], last = items[items.length - 1];
    if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  }
});

// build the shell before motion.js paints icons and fills rings
buildShell();
