/* Photo timestamp: time in and time out with a live camera photo.
   Used by app/student/hours.html (takes the photos) and
   app/supervisor/confirm.html (the only page that shows them).

   Rules this file keeps:
   - The photo comes from the live camera (getUserMedia). There is no file input,
     so a student cannot upload an old picture.
   - The time is the moment the photo is taken. The student never types it.
     In Django the SERVER clock sets time_in / time_out when the photo arrives,
     so changing the laptop clock does nothing.
   - The date, time and name are drawn INTO the picture, so the stamp and the face
     always travel together.

   The prototype has no server, so it keeps today's shift and the sent entries in
   localStorage. That is how the supervisor page can show a photo you just took. */

const PHOTO_W = 640, PHOTO_H = 480;
const SHIFT_KEY = 'ojt-shift';      // today's open shift (time in done, time out not yet)
const SENT_KEY = 'ojt-sent-logs';   // entries sent to the supervisor from this browser

function readStore(key, fallback) {
  try { return JSON.parse(localStorage.getItem(key)) || fallback; } catch (e) { return fallback; }
}
function writeStore(key, value) {
  try { localStorage.setItem(key, JSON.stringify(value)); return true; } catch (e) { return false; }
}

// "8:02 AM" and "Sat, Dec 13, 2026"
function fmtTime(d, seconds) {
  return d.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit', second: seconds ? '2-digit' : undefined });
}
function fmtDay(d) {
  return d.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', year: 'numeric' });
}

// hours = time out - time in, minus a 1-hour lunch when the shift is longer than 5 hours
function workedHours(inAt, outAt) {
  const h = (new Date(outAt) - new Date(inAt)) / 3600000;
  const worked = h > 5 ? h - 1 : h;
  return Math.max(0, Math.round(worked * 10) / 10);
}

// Draw the stamp band over the bottom of the photo.
function drawStamp(ctx, label, when, name, place) {
  const d = new Date(when);
  ctx.fillStyle = 'rgba(28, 53, 45, .82)';
  ctx.fillRect(0, PHOTO_H - 92, PHOTO_W, 92);
  ctx.fillStyle = '#A6B28B';
  ctx.fillRect(0, PHOTO_H - 92, 6, 92);
  ctx.fillStyle = '#F5C9B0';
  ctx.font = '700 15px Inter, system-ui, sans-serif';
  ctx.fillText(label.toUpperCase(), 24, PHOTO_H - 62);
  ctx.fillStyle = '#F9F6F3';
  ctx.font = '700 30px Inter, system-ui, sans-serif';
  ctx.fillText(fmtTime(d, true), 24, PHOTO_H - 28);
  ctx.textAlign = 'right';
  ctx.font = '600 15px Inter, system-ui, sans-serif';
  ctx.fillText(fmtDay(d), PHOTO_W - 22, PHOTO_H - 56);
  ctx.fillStyle = 'rgba(249, 246, 243, .78)';
  ctx.font = '500 14px Inter, system-ui, sans-serif';
  ctx.fillText(name + ' · ' + place, PHOTO_W - 22, PHOTO_H - 30);
  ctx.textAlign = 'left';
}

// Take one frame from the live <video>, stamp it and return a JPEG data URL.
function captureStamped(video, label, when, name, place) {
  const c = document.createElement('canvas');
  c.width = PHOTO_W; c.height = PHOTO_H;
  const ctx = c.getContext('2d');
  // crop the video to 4:3 from the centre
  const vw = video.videoWidth, vh = video.videoHeight;
  const scale = Math.max(PHOTO_W / vw, PHOTO_H / vh);
  const sw = PHOTO_W / scale, sh = PHOTO_H / scale;
  ctx.save();
  ctx.translate(PHOTO_W, 0); ctx.scale(-1, 1); // mirror, same as the preview the student sees
  ctx.drawImage(video, (vw - sw) / 2, (vh - sh) / 2, sw, sh, 0, 0, PHOTO_W, PHOTO_H);
  ctx.restore();
  drawStamp(ctx, label, when, name, place);
  return c.toDataURL('image/jpeg', 0.8);
}

// Sample photos for the made-up entries in data.js (the prototype has no real faces).
// A real entry always carries the camera photo instead.
function samplePhoto(initials, label, when, name, place, tone) {
  const c = document.createElement('canvas');
  c.width = PHOTO_W; c.height = PHOTO_H;
  const ctx = c.getContext('2d');
  const g = ctx.createLinearGradient(0, 0, 0, PHOTO_H);
  g.addColorStop(0, tone || '#d9d4cc'); g.addColorStop(1, '#bfb8ae');
  ctx.fillStyle = g; ctx.fillRect(0, 0, PHOTO_W, PHOTO_H);
  ctx.fillStyle = 'rgba(28, 53, 45, .08)';   // office wall panel lines
  for (let x = 40; x < PHOTO_W; x += 120) ctx.fillRect(x, 0, 2, PHOTO_H);
  ctx.fillStyle = '#8d9a95';                  // head and shoulders
  ctx.beginPath(); ctx.arc(PHOTO_W / 2, 180, 74, 0, Math.PI * 2); ctx.fill();
  ctx.beginPath(); ctx.ellipse(PHOTO_W / 2, 420, 170, 140, 0, Math.PI, 0); ctx.fill();
  ctx.fillStyle = '#F9F6F3';
  ctx.font = '600 44px Fraunces, Georgia, serif';
  ctx.textAlign = 'center'; ctx.fillText(initials, PHOTO_W / 2, 196); ctx.textAlign = 'left';
  drawStamp(ctx, label, when, name, place);
  return c.toDataURL('image/jpeg', 0.8);
}

/* The camera window. Opens the modal, starts the camera, lets the student take,
   retake or use the photo, then calls done({ at, photo }).
   Needs the #cam-modal markup from app/student/hours.html. */
const Camera = (function () {
  let stream = null, onDone = null, label = '', shot = null;
  const $ = function (id) { return document.getElementById(id); };

  function show(state) { // 'live' | 'shot' | 'error' | 'starting'
    $('cam-modal').dataset.state = state;
    $('cam-take').hidden = state !== 'live';
    $('cam-retake').hidden = state !== 'shot';
    $('cam-use').hidden = state !== 'shot';
  }
  function stop() {
    if (stream) stream.getTracks().forEach(function (t) { t.stop(); });
    stream = null;
  }
  function fail(err) {
    stop();
    const msg = !navigator.mediaDevices || !navigator.mediaDevices.getUserMedia
      ? 'This browser can\'t open the camera here. Open OJTrack in Brave or Chrome.'
      : err && err.name === 'NotAllowedError'
        ? 'Camera access is blocked. Click the camera icon in the address bar, allow it, then try again.'
        : err && err.name === 'NotFoundError'
          ? 'No camera found. Plug in or turn on a webcam, then try again.'
          : 'The camera didn\'t start. Close other apps using it, then try again.';
    $('cam-error-text').textContent = msg;
    show('error');
  }
  function start() {
    show('starting');
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) { fail(); return; }
    navigator.mediaDevices.getUserMedia({ video: { facingMode: 'user', width: { ideal: 1280 }, height: { ideal: 960 } }, audio: false })
      .then(function (s) {
        stream = s;
        const v = $('cam-video');
        v.srcObject = s;
        return v.play();
      })
      .then(function () { show('live'); })
      .catch(fail);
  }
  function open(kind, done) {
    label = kind === 'in' ? 'Time in' : 'Time out';
    onDone = done; shot = null;
    $('cam-title').textContent = kind === 'in' ? 'Take your time-in photo' : 'Take your time-out photo';
    openModal('cam-modal');
    start();
  }
  function take() {
    const v = $('cam-video');
    if (!v.videoWidth) return;
    const at = new Date().toISOString(); // Django: replaced by the server time on save
    const acc = OJ.accounts.student;
    shot = { at: at, photo: captureStamped(v, label, at, acc.name, acc.detail.split(' · ')[1]) };
    $('cam-shot').src = shot.photo;
    $('cam-flash').classList.remove('is-on'); void $('cam-flash').offsetWidth; $('cam-flash').classList.add('is-on');
    show('shot');
  }
  function close() { stop(); closeModal($('cam-modal')); }

  function wire() {
    $('cam-take').addEventListener('click', take);
    $('cam-retake').addEventListener('click', function () { shot = null; show('live'); });
    $('cam-retry').addEventListener('click', start);
    $('cam-use').addEventListener('click', function () { const s = shot; close(); if (s && onDone) onDone(s); });
    // closing the modal any other way (X, Esc, backdrop) must also turn the camera off
    new MutationObserver(function () { if ($('cam-modal').hidden) stop(); })
      .observe($('cam-modal'), { attributes: true, attributeFilter: ['hidden'] });
    // live clock on the preview, so the student sees the time that will be stamped
    setInterval(function () { $('cam-clock').textContent = fmtTime(new Date(), true); }, 250);
  }
  return { open: open, wire: wire };
})();
