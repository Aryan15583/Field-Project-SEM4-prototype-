/* Codeingo offline practice. Runs on the offline page (offline.html), with no connection and no framework.
 * Questions come from the pack the app saved while online (lib/offline.js): only questions from lessons the
 * learner has finished, so the answers it carries are ones they have already seen. Answers are checked here, on
 * the device: no XP, hearts or progress change, and nothing is sent anywhere. */
(function () {
  "use strict";
  var ROUND = 10;
  var root = document.getElementById("practice");
  var intro = document.getElementById("offline-intro");
  if (!root || !intro) return;

  var pack = null;
  try {
    pack = JSON.parse(localStorage.getItem("cg_offline_pack") || "null");
  } catch (e) {
    pack = null;
  }
  var all = (pack && pack.questions) || [];
  if (!all.length) return;

  function el(tag, attrs, children) {
    var node = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) {
      if (k === "text") node.textContent = attrs[k];
      else if (k === "onclick") node.addEventListener("click", attrs[k]);
      else node.setAttribute(k, attrs[k]);
    });
    (children || []).forEach(function (c) {
      if (c) node.appendChild(c);
    });
    return node;
  }
  function shuffle(list) {
    var a = list.slice();
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1));
      var t = a[i];
      a[i] = a[j];
      a[j] = t;
    }
    return a;
  }
  var norm = function (s) {
    return String(s).trim().split(/\s+/).join(" ");
  };
  function sameList(a, b) {
    return a.length === b.length && a.every(function (v, i) {
      return v === b[i];
    });
  }
  function isRight(q, value) {
    if (q.kind === "mcq") return value === q.check.token;
    if (q.kind === "fill") return q.check.accepted.some(function (a) {
      return norm(a) === norm(value);
    });
    return q.check.alternatives.some(function (alt) {
      return sameList(alt, value);
    });
  }
  function answered(q, value) {
    if (q.kind === "mcq") return value != null;
    if (q.kind === "fill") return norm(value || "") !== "";
    return value.length === (q.data.lines || []).length;
  }

  // a round: mistakes you made first (the pack is ordered that way), mixed with others
  var queue, index, score, value, checked;
  function newRound() {
    var missed = all.filter(function (q) { return q.missed; });
    var rest = shuffle(all.filter(function (q) { return !q.missed; }));
    queue = shuffle(shuffle(missed).slice(0, Math.ceil(ROUND / 2)).concat(rest)).slice(0, ROUND);
    if (queue.length < ROUND) queue = shuffle(all).slice(0, ROUND);
    index = 0;
    score = 0;
    start();
  }
  function start() {
    var q = queue[index];
    value = q.kind === "order" ? [] : q.kind === "fill" ? "" : null;
    checked = null;
    render();
  }

  function check() {
    var q = queue[index];
    if (checked || !answered(q, value)) return;
    checked = isRight(q, value) ? "right" : "wrong";
    if (checked === "right") score++;
    if (navigator.vibrate && localStorage.getItem("cg_sound") !== "off") navigator.vibrate(checked === "right" ? 15 : [30, 40, 30]);
    render();
  }
  function next() {
    index++;
    if (index >= queue.length) return renderDone();
    start();
  }

  function renderQuestion(q) {
    var parts = [];
    if (q.kind === "mcq") {
      if (q.code) parts.push(el("pre", { class: "code", text: q.code }));
      var opts = el("div", { class: "options", role: "radiogroup", "aria-label": "Answers" });
      (q.data.options || []).forEach(function (opt, i) {
        var token = q.data.option_tokens[i];
        var picked = value === token;
        var cls = "tile" + (picked ? " picked" : "") + (checked && picked ? " " + checked : "") + (checked && !picked && token === q.check.token ? " right-soft" : "");
        opts.appendChild(
          el("button", { type: "button", class: cls, role: "radio", "aria-checked": String(picked), onclick: function () {
            if (checked) return;
            value = token;
            render();
          } }, [el("span", { class: "num", text: String(i + 1) }), el("span", { class: "mono", text: opt })]),
        );
      });
      parts.push(opts);
    } else if (q.kind === "fill") {
      var pieces = (q.code || "___").split("___");
      var input = el("input", { type: "text", maxlength: "60", autocomplete: "off", autocapitalize: "off", spellcheck: "false", "aria-label": "Your answer for the blank", class: "blank" + (checked ? " " + checked : "") });
      input.value = value;
      if (checked) input.disabled = true;
      input.addEventListener("input", function () {
        value = input.value;
        document.getElementById("check").disabled = !answered(q, value);
      });
      parts.push(el("div", { class: "code fill" }, [el("span", { class: "pre", text: pieces[0] }), input, el("span", { class: "pre", text: pieces.slice(1).join("___") })]));
      setTimeout(function () { if (!checked) input.focus(); }, 0);
    } else {
      if (q.code) parts.push(el("pre", { class: "code", text: q.code }));
      var lines = q.data.lines || [];
      var byId = {};
      lines.forEach(function (l) { byId[l.id] = l.text; });
      var chosen = el("div", { class: "built", "aria-label": "Your answer" });
      value.forEach(function (id) {
        chosen.appendChild(el("button", { type: "button", class: "tile mono" + (checked ? " " + checked : ""), onclick: function () {
          if (checked) return;
          value = value.filter(function (v) { return v !== id; });
          render();
        }, text: byId[id] }));
      });
      var bank = el("div", { class: "bank" });
      lines.forEach(function (l) {
        var used = value.indexOf(l.id) !== -1;
        bank.appendChild(el("button", { type: "button", class: "tile mono" + (used ? " used" : ""), onclick: function () {
          if (checked || used) return;
          value = value.concat([l.id]);
          render();
        }, text: l.text }));
      });
      parts.push(chosen, bank);
    }
    return parts;
  }

  function render() {
    var q = queue[index];
    root.textContent = "";
    var bar = el("div", { class: "bar", role: "progressbar", "aria-valuemin": "0", "aria-valuemax": String(queue.length), "aria-valuenow": String(index) }, [
      el("span", { style: "width:" + Math.round((100 * index) / queue.length) + "%" }),
    ]);
    var head = el("div", { class: "head" }, [
      el("button", { type: "button", class: "ghost small", onclick: showIntro, "aria-label": "Stop practising", text: "✕" }),
      bar,
    ]);
    var meta = el("p", { class: "meta", text: (q.course.icon || "") + " " + q.course.title + (q.missed ? " · you missed this before" : "") });
    var prompt = el("h2", { class: "prompt", text: q.prompt });
    var body = el("div", { class: "qbody" }, renderQuestion(q));
    var foot;
    if (!checked) {
      var btn = el("button", { type: "button", id: "check", class: "primary", onclick: check, text: "Check" });
      btn.disabled = !answered(q, value);
      foot = el("div", { class: "foot" }, [btn]);
    } else {
      foot = el("div", { class: "foot verdict " + checked, "aria-live": "polite" }, [
        el("p", { class: "verdict-title", text: checked === "right" ? "Correct!" : "Not quite" }),
        checked === "wrong" ? el("p", { class: "answer", text: "Answer: " + q.answer }) : null,
        q.explanation ? el("p", { class: "expl", text: q.explanation }) : null,
        el("button", { type: "button", class: "primary", onclick: next, text: index + 1 >= queue.length ? "See results" : "Continue" }),
      ]);
    }
    root.appendChild(el("div", { class: "quiz" }, [head, meta, prompt, body, foot]));
  }

  function renderDone() {
    root.textContent = "";
    root.appendChild(el("div", { class: "quiz done" }, [
      el("h2", { class: "prompt", text: score === queue.length ? "Perfect round!" : "Round done" }),
      el("p", { class: "big", text: score + " / " + queue.length }),
      el("p", { class: "muted", text: "Offline practice earns no XP and isn't saved. Back online, Practice picks up your mistakes again." }),
      el("button", { type: "button", class: "primary", onclick: newRound, text: "Practise again" }),
      el("a", { href: "/practice", class: "ghost", text: "Try going online" }),
    ]));
  }

  function showIntro() {
    root.hidden = true;
    intro.hidden = false;
  }

  document.addEventListener("keydown", function (e) {
    if (root.hidden || e.ctrlKey || e.metaKey || e.altKey) return;
    var q = queue && queue[index];
    if (!q) return;
    var typing = e.target instanceof HTMLInputElement;
    if (e.key === "Enter" && !(e.target instanceof HTMLButtonElement)) {
      e.preventDefault();
      if (checked) next();
      else check();
    } else if (!typing && !checked && q.kind === "mcq") {
      var n = Number(e.key);
      if (n >= 1 && n <= (q.data.options || []).length) {
        value = q.data.option_tokens[n - 1];
        render();
      }
    }
  });

  var made = pack.made_at ? new Date(pack.made_at) : null;
  var startBtn = document.getElementById("practise-offline");
  var note = document.getElementById("pack-note");
  note.textContent = all.length + " questions from lessons you've finished" + (made ? ", saved " + made.toLocaleDateString(undefined, { day: "numeric", month: "short" }) : "") + ". No XP offline.";
  startBtn.hidden = false;
  note.hidden = false;
  startBtn.addEventListener("click", function () {
    intro.hidden = true;
    root.hidden = false;
    newRound();
  });
})();
