// Scripted phone demo: journal → ask → answer with its source entry.
// Plays once when scrolled into view; the step buttons jump straight to each state.
(function () {
  var root = document.querySelector('.demo');
  if (!root) return;
  root.classList.add('armed');

  var QUESTION = 'Who is Dave?';
  var ANSWER = "Dave is more than a son; he's your bridge to the past and your guide in the present. He encourages you to remember things that once brought joy, like making burritos, and he patiently helps you through moments of confusion.";

  var screen = root.querySelector('.screen');
  var views = {
    home: root.querySelector('.view-home'),
    chat: root.querySelector('.view-chat'),
    entry: root.querySelector('.view-entry')
  };
  var thread = root.querySelector('.thread');
  var typed = root.querySelector('.typed');
  var tap = root.querySelector('.tap');
  var steps = root.querySelectorAll('.demo-steps li');
  var replay = root.querySelector('.replay');
  var reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var run = 0;

  function sleep(ms, token) {
    return new Promise(function (resolve, reject) {
      setTimeout(function () { token === run ? resolve() : reject('cancelled'); }, ms);
    });
  }

  function view(name) {
    Object.keys(views).forEach(function (k) { views[k].classList.toggle('is-active', k === name); });
    root.querySelectorAll('.tabbar span').forEach(function (t) {
      t.classList.toggle('is-on', t.dataset.tab === (name === 'entry' ? 'chat' : name));
    });
  }

  function step(i) {
    steps.forEach(function (li, j) { li.classList.toggle('is-current', j === i); });
  }

  function bubble(cls, html) {
    var b = document.createElement('div');
    b.className = 'bubble ' + cls;
    b.innerHTML = html;
    thread.appendChild(b);
    return b;
  }

  function answerHTML() {
    return '<span class="who">Memento</span>' + ANSWER +
      '<span class="source">From your entry · Oct 5, 2021 ›</span>';
  }

  function tapAt(el) {
    var s = screen.getBoundingClientRect(), r = el.getBoundingClientRect();
    tap.style.left = (r.left - s.left + r.width / 2) + 'px';
    tap.style.top = (r.top - s.top + r.height / 2) + 'px';
    tap.classList.remove('go');
    void tap.offsetWidth; // restart the animation
    tap.classList.add('go');
  }

  function reset() {
    thread.innerHTML = '';
    typed.textContent = '';
    root.classList.remove('typing');
    views.home.querySelectorAll('.entry').forEach(function (e) { e.classList.remove('in'); });
  }

  // Jump straight to the end state of a step (no animation).
  function show(i) {
    run++;
    reset();
    step(i);
    views.home.querySelectorAll('.entry').forEach(function (e) { e.classList.add('in'); });
    if (i === 0) { view('home'); return; }
    bubble('me', QUESTION);
    bubble('bot', answerHTML());
    view(i === 1 ? 'chat' : 'entry');
    replay.textContent = '▶ Play the demo';
  }

  async function play() {
    var token = ++run;
    replay.textContent = '↺ Replay';
    try {
      reset();
      view('home');
      step(0);
      var entries = views.home.querySelectorAll('.entry');
      for (var i = 0; i < entries.length; i++) {
        await sleep(260, token);
        entries[i].classList.add('in');
      }
      await sleep(1800, token);

      tapAt(root.querySelector('.tabbar [data-tab="chat"]'));
      await sleep(450, token);
      view('chat');
      step(1);
      await sleep(600, token);

      root.classList.add('typing');
      for (var c = 1; c <= QUESTION.length; c++) {
        typed.textContent = QUESTION.slice(0, c);
        await sleep(85, token);
      }
      await sleep(350, token);
      tapAt(root.querySelector('.send'));
      await sleep(250, token);
      root.classList.remove('typing');
      typed.textContent = '';
      bubble('me', QUESTION);

      await sleep(400, token);
      var dots = bubble('bot dots', '<i></i><i></i><i></i><span class="hint">Searching your journal…</span>');
      await sleep(1900, token);
      dots.remove();
      bubble('bot', answerHTML());
      step(2);
      await sleep(2600, token);

      tapAt(thread.querySelector('.source'));
      await sleep(450, token);
      view('entry');
    } catch (e) { /* a newer run took over */ }
  }

  replay.addEventListener('click', play);
  steps.forEach(function (li, i) {
    li.querySelector('button').addEventListener('click', function () { show(i); });
  });

  show(0);
  if (!reduced && 'IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (es) {
      if (es[0].isIntersecting) { io.disconnect(); play(); }
    }, { threshold: 0.6 });
    io.observe(root.querySelector('.phone'));
  }
})();
