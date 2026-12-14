/* Evaluation forms: shared by the supervisor page (sends them) and the
   coordinator page (records them). Load after data.js.
   Evaluation forms have no table yet, so forms sent from this browser are kept in
   localStorage for the coordinator page to see. Later they become database rows
   and the files are stored on the server. */

const EVAL_KEY = 'ojt-evaluations';          // forms sent from this browser

const EVAL_STATUS = {
  waiting:  { label: 'Waiting for coordinator', cls: 'wait' },
  received: { label: 'Received',                cls: 'ok' },
  newcopy:  { label: 'New copy asked',          cls: 'bad' }
};

// every form sent from this browser, newest first
function allEvaluations() {
  return readStore(EVAL_KEY, []);
}

// add a new form, or add pages to a trainee's earlier one. Returns false if the browser is full.
function saveEvaluation(form) {
  const saved = readStore(EVAL_KEY, []);
  const old = saved.find(function (e) { return e.trainee === form.trainee; });
  if (old) {
    old.files = old.files.concat(form.files);
    old.sent = form.sent; old.sender = form.sender; old.position = form.position; old.company = form.company;
    old.status = 'waiting'; old.note = ''; // a fresh copy goes back to the coordinator
    saved.splice(saved.indexOf(old), 1);
    saved.unshift(old);
  } else {
    form.id = 'E-' + Date.now().toString().slice(-4);
    form.status = 'waiting'; form.note = '';
    saved.unshift(form);
  }
  return writeStore(EVAL_KEY, saved);
}

// the coordinator's decision: 'received', or 'newcopy' with a note for the supervisor
function decideEvaluation(id, status, note) {
  const decision = { status: status, note: note || '', decided: new Date().toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }) };
  const saved = readStore(EVAL_KEY, []);
  const mine = saved.find(function (x) { return x.id === id; });
  if (mine) { Object.assign(mine, decision); writeStore(EVAL_KEY, saved); }
}

// a small JPEG of an image file so it fits in localStorage (about 100 KB a page); null for a PDF
function previewOf(file) {
  return new Promise(function (resolve) {
    if (!/^image\//.test(file.type)) { resolve(null); return; }
    const img = new Image();
    img.onload = function () {
      const scale = Math.min(1, 900 / Math.max(img.width, img.height));
      const c = document.createElement('canvas');
      c.width = Math.round(img.width * scale); c.height = Math.round(img.height * scale);
      c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);
      URL.revokeObjectURL(img.src);
      resolve(c.toDataURL('image/jpeg', 0.7));
    };
    img.onerror = function () { resolve(null); };
    img.src = URL.createObjectURL(file);
  });
}
