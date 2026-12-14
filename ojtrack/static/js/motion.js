/* Shared motion for every page:
   1. icons   2. button press ripple   3. page leave fade
   4. count-up numbers   5. progress rings and bars fill
   Everything rests when the user prefers reduced motion. */
const REDUCED = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

function runMotion(root) {
  root = root || document;
  paintIcons(root);

  // count up: <span data-count="312">0</span>
  root.querySelectorAll('[data-count]').forEach(function (el) {
    const end = parseFloat(el.dataset.count);
    const decimals = (el.dataset.count.split('.')[1] || '').length;
    if (REDUCED) { el.textContent = end.toFixed(decimals); return; }
    const start = performance.now(), dur = 1100;
    (function tick(now) {
      const p = Math.min((now - start) / dur, 1);
      const eased = 1 - Math.pow(1 - p, 3);
      el.textContent = (end * eased).toFixed(decimals);
      if (p < 1) requestAnimationFrame(tick);
    })(start);
  });

  // ring: <svg class="ring" data-ring="64"> with a .ring-fill circle (r=52)
  root.querySelectorAll('[data-ring]').forEach(function (svg) {
    const fill = svg.querySelector('.ring-fill');
    const r = parseFloat(fill.getAttribute('r'));
    const c = 2 * Math.PI * r;
    fill.style.strokeDasharray = c;
    fill.style.strokeDashoffset = c;
    requestAnimationFrame(function () {
      requestAnimationFrame(function () {
        fill.style.strokeDashoffset = c * (1 - parseFloat(svg.dataset.ring) / 100);
      });
    });
  });

  // bar: <div class="bar"><span data-bar="72"></span></div>
  root.querySelectorAll('[data-bar]').forEach(function (el) {
    requestAnimationFrame(function () {
      requestAnimationFrame(function () { el.style.width = el.dataset.bar + '%'; });
    });
  });
}

// press ripple on every button
document.addEventListener('pointerdown', function (e) {
  const btn = e.target.closest('.btn');
  if (!btn || REDUCED) return;
  const rect = btn.getBoundingClientRect();
  const size = Math.max(rect.width, rect.height);
  const dot = document.createElement('span');
  dot.className = 'ripple';
  dot.style.width = dot.style.height = size + 'px';
  dot.style.left = (e.clientX - rect.left - size / 2) + 'px';
  dot.style.top = (e.clientY - rect.top - size / 2) + 'px';
  btn.appendChild(dot);
  setTimeout(function () { dot.remove(); }, 650);
});

// fade the page out before following a link to another page of the prototype
function leaveTo(href) {
  if (REDUCED) { window.location.href = href; return; }
  document.body.classList.add('is-leaving');
  setTimeout(function () { window.location.href = href; }, 200);
}
document.addEventListener('click', function (e) {
  const a = e.target.closest('a[href]');
  if (!a || a.target === '_blank' || e.metaKey || e.ctrlKey || e.shiftKey) return;
  const href = a.getAttribute('href');
  if (!href || href.startsWith('#') || href.startsWith('mailto:') || /^https?:/.test(href)) return;
  if (a.hasAttribute('data-no-leave')) return;
  e.preventDefault();
  leaveTo(href);
});

// coming back with the browser's back button: show the page again
window.addEventListener('pageshow', function () { document.body.classList.remove('is-leaving'); });

document.addEventListener('DOMContentLoaded', function () { runMotion(); });
