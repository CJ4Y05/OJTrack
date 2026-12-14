/* Landing page: login form, loading pop-up, and the scan demo.
   The form sends the username and password to Django (/login/, core/views.py
   sign_in). Django checks them against the User table and answers with the
   page to open: the person's dashboard, or the password page on first sign-in. */
(function () {
  const form = document.getElementById('login-form');
  const userInput = document.getElementById('username');
  const passInput = document.getElementById('password');
  const panel = document.getElementById('login-panel');
  const toggle = document.querySelector('.login-toggle');
  const loader = document.getElementById('loader');
  let loaderTimers = [];

  // ---- small helpers ----
  function setError(input, message) {
    const field = input.closest('.field');
    document.getElementById(input.id + '-error').textContent = message;
    field.classList.toggle('is-invalid', !!message);
    input.setAttribute('aria-invalid', message ? 'true' : 'false');
    if (message) input.setAttribute('aria-describedby', input.id + '-error');
    // restart the shake animation
    if (message) { field.classList.remove('is-invalid'); void field.offsetWidth; field.classList.add('is-invalid'); }
    panel.classList.toggle('has-error', !!(userInput.getAttribute('aria-invalid') === 'true' || passInput.getAttribute('aria-invalid') === 'true'));
  }

  function openPanel(open) {
    panel.classList.toggle('is-open', open);
    toggle.setAttribute('aria-expanded', String(open));
    if (open) setTimeout(function () { userInput.focus(); }, 60);
  }

  // ---- mobile: Sign in button opens the login sheet ----
  toggle.addEventListener('click', function () { openPanel(!panel.classList.contains('is-open')); });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && panel.classList.contains('is-open')) { openPanel(false); toggle.focus(); }
  });

  // ---- submit: check each field, then ask Django ----
  const submitBtn = form.querySelector('.login-submit');
  form.addEventListener('submit', function (e) {
    e.preventDefault();
    const user = userInput.value.trim().toLowerCase();
    const pass = passInput.value;
    setError(userInput, user ? '' : 'Enter your username.');
    setError(passInput, pass ? '' : 'Enter your password.');
    if (!user || !pass) { (user ? passInput : userInput).focus(); return; }

    submitBtn.disabled = true;
    fetch(form.action, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-CSRFToken': form.querySelector('[name=csrfmiddlewaretoken]').value },
      body: JSON.stringify({ username: user, password: pass }),
      credentials: 'same-origin'
    }).then(function (res) {
      return res.json().then(function (data) { return { ok: res.ok, data: data }; });
    }).then(function (r) {
      submitBtn.disabled = false;
      if (!r.ok) { setError(passInput, r.data.error || 'Could not sign in.'); passInput.select(); return; }
      signIn(r.data);
    }).catch(function () {
      submitBtn.disabled = false;
      setError(passInput, 'Could not reach the server. Check that it is running.');
    });
  });
  [userInput, passInput].forEach(function (input) {
    input.addEventListener('input', function () { if (input.value) setError(input, ''); });
  });

  // ---- "Sign in" buttons and the role cards: scroll up and put the cursor in the username field ----
  document.querySelectorAll('[data-focus-login]').forEach(function (el) {
    el.addEventListener('click', function (e) {
      e.preventDefault();
      window.scrollTo({ top: 0, behavior: REDUCED ? 'auto' : 'smooth' });
      if (getComputedStyle(toggle).display !== 'none') openPanel(true);
      else setTimeout(function () { userInput.focus(); }, REDUCED ? 0 : 450);
    });
  });

  // ---- the loading pop-up (account = Django's answer: home, name, roleLabel) ----
  function signIn(account) {
    openPanel(false);
    const steps = loader.querySelectorAll('.loader-steps li');
    const fill = document.getElementById('loader-fill');
    document.getElementById('loader-title').textContent = 'Signing you in';
    document.getElementById('loader-sub').textContent = account.roleLabel + ' · ' + account.name;
    steps.forEach(function (li) { li.className = ''; });
    fill.style.width = '0';
    loader.classList.remove('is-done');
    loader.hidden = false;
    document.body.style.overflow = 'hidden';
    loader.querySelector('.loader-card').setAttribute('tabindex', '-1');
    loader.querySelector('.loader-card').focus();

    const stepTime = REDUCED ? 150 : 600;
    steps.forEach(function (li, i) {
      loaderTimers.push(setTimeout(function () {
        if (i > 0) steps[i - 1].className = 'is-done';
        li.className = 'is-active';
        fill.style.width = ((i + 1) / (steps.length + 1) * 100) + '%';
      }, i * stepTime + 200));
    });
    loaderTimers.push(setTimeout(function () {
      steps[steps.length - 1].className = 'is-done';
      fill.style.width = '100%';
      loader.classList.add('is-done');
      document.getElementById('loader-title').textContent = 'Welcome, ' + account.name.split(' ').filter(function (w) { return !/\.$/.test(w); })[0] + '!';
    }, steps.length * stepTime + 200));
    loaderTimers.push(setTimeout(function () {
      leaveTo(account.home);
    }, steps.length * stepTime + (REDUCED ? 300 : 900)));
  }

  // Esc cancels a sign-in that is still loading
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape' || loader.hidden) return;
    loaderTimers.forEach(clearTimeout); loaderTimers = [];
    loader.hidden = true;
    document.body.style.overflow = '';
    userInput.focus();
  });

  // ---- header gets a line once the page scrolls ----
  const header = document.querySelector('.site-header');
  function onScroll() { header.classList.toggle('is-scrolled', window.scrollY > 8); }
  window.addEventListener('scroll', onScroll, { passive: true }); onScroll();

  // ---- the AI scan demo runs once, when its section comes into view ----
  const card = document.getElementById('scan-demo');
  function runScan() {
    const checks = card.querySelectorAll('.rc-checks li');
    if (REDUCED) {
      card.classList.add('show-name', 'show-date', 'show-sign', 'show-flag');
      checks.forEach(function (li) { li.classList.add(li.dataset.ok === '1' ? 'is-ok' : 'is-miss'); });
      return;
    }
    card.classList.add('is-scanning');
    const plan = [
      [500, function () { card.classList.add('show-name'); checks[0].classList.add('is-ok'); }],
      [900, function () { card.classList.add('show-date'); checks[1].classList.add('is-ok'); }],
      [1400, function () { card.classList.add('show-sign'); checks[2].classList.add('is-miss'); }],
      [1800, function () { card.classList.add('show-flag'); }]
    ];
    plan.forEach(function (p) { setTimeout(p[1], p[0]); });
  }
  if ('IntersectionObserver' in window) {
    const io = new IntersectionObserver(function (entries) {
      if (entries[0].isIntersecting) { runScan(); io.disconnect(); }
    }, { threshold: 0.45 });
    io.observe(card);
  } else { runScan(); }

  // the brand mark in the closing section draws itself once
  const close = document.querySelector('.close');
  if ('IntersectionObserver' in window) {
    const io2 = new IntersectionObserver(function (entries) {
      if (entries[0].isIntersecting) { close.classList.add('is-in'); io2.disconnect(); }
    }, { threshold: 0.4 });
    io2.observe(close);
  } else { close.classList.add('is-in'); }
})();
