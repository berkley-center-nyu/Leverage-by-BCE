/* Build's first look (contract 0.5.0, C2.5). One drawing script for first-look.html and the page (build.html): the
   page script puts this file into both, with the model it works out from build.json. It draws the name as a wordmark
   in the chosen look and the kind's visual: a landing page mock, a home-screen mock, one sample exchange, or a 3D
   mockup the student can turn. Text goes in with textContent only. Nothing loads from the internet. */
var BuildFirstLook = (function () {
  "use strict";
  var CSS = [
    ".fl { color: #1c1b1f; font: 15px/1.5 -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; }",
    ".fl * { box-sizing: border-box; }",
    ".fl-note { font-size: 14px; color: #4a4854; margin: 0 0 12px; }",
    ".fl-chip { display: inline-block; font-size: 12px; font-weight: 700; letter-spacing: .04em; text-transform: uppercase; padding: 3px 9px; border-radius: 999px; background: #fbf0d9; color: #5c3d00; margin: 0 6px 6px 0; }",
    ".fl-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 16px; }",
    ".fl-card { border: 1px solid #e4e1ea; border-radius: 14px; padding: 16px; background: #fff; min-width: 0; }",
    ".fl-card h4 { margin: 0 0 10px; font-size: 14px; }",
    ".fl-word { border-radius: 12px; padding: 26px 18px; text-align: center; overflow-wrap: anywhere; }",
    ".fl-word b { display: block; font-size: 34px; line-height: 1.1; font-weight: 700; }",
    ".fl-word span { display: block; height: 5px; width: 56px; margin: 12px auto 0; border-radius: 3px; }",
    ".fl-swatches { display: flex; gap: 8px; margin-top: 10px; flex-wrap: wrap; }",
    ".fl-swatch { display: flex; align-items: center; gap: 6px; font-size: 12px; color: #4a4854; }",
    ".fl-swatch i { width: 18px; height: 18px; border-radius: 4px; border: 1px solid rgba(0,0,0,.15); display: inline-block; }",
    ".fl-browser { border: 1px solid #d8d5de; border-radius: 12px; overflow: hidden; }",
    ".fl-bar { display: flex; gap: 6px; align-items: center; padding: 8px 10px; background: #eceaf0; }",
    ".fl-bar i { width: 10px; height: 10px; border-radius: 50%; background: #c9c5d1; display: inline-block; }",
    ".fl-hero { padding: 22px 20px 26px; }",
    ".fl-hero .fl-top { font-weight: 700; font-size: 18px; margin-bottom: 18px; }",
    ".fl-hero h3 { font-size: 24px; line-height: 1.2; margin: 0 0 10px; }",
    ".fl-hero p { margin: 0 0 8px; }",
    ".fl-button { display: inline-block; margin-top: 12px; padding: 10px 18px; border-radius: 10px; font-weight: 700; border: 0; font: inherit; }",
    ".fl-phone { width: 250px; max-width: 100%; margin: 0 auto; border: 10px solid #1f1d24; border-radius: 34px; overflow: hidden; min-height: 440px; display: flex; flex-direction: column; }",
    ".fl-phone .fl-status { height: 22px; font-size: 11px; padding: 3px 14px; opacity: .7; }",
    ".fl-phone .fl-top { font-weight: 700; font-size: 20px; padding: 6px 14px 4px; }",
    ".fl-phone h3 { font-size: 16px; margin: 4px 14px 10px; line-height: 1.3; }",
    ".fl-item { margin: 0 12px 10px; padding: 12px; border-radius: 12px; font-size: 14px; }",
    ".fl-tabs { margin-top: auto; display: flex; justify-content: space-around; padding: 10px 0 12px; }",
    ".fl-tabs i { width: 22px; height: 22px; border-radius: 7px; display: inline-block; opacity: .85; }",
    ".fl-chat { border-radius: 14px; padding: 14px; display: flex; flex-direction: column; gap: 10px; }",
    ".fl-chat .fl-top { font-weight: 700; font-size: 18px; display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }",
    ".fl-msg { max-width: 85%; padding: 10px 12px; border-radius: 14px; overflow-wrap: anywhere; }",
    ".fl-msg small { display: block; font-size: 11px; font-weight: 700; opacity: .75; margin-bottom: 2px; }",
    ".fl-msg.fl-person { align-self: flex-end; background: #ffffff; color: #1c1b1f; border: 1px solid rgba(0,0,0,.12); }",
    ".fl-msg.fl-agent { align-self: flex-start; }",
    ".fl-stage { height: 320px; perspective: 900px; display: flex; align-items: center; justify-content: center; border-radius: 14px; cursor: grab; touch-action: none; user-select: none; overflow: hidden; }",
    ".fl-stage:active { cursor: grabbing; }",
    ".fl-model { position: relative; transform-style: preserve-3d; }",
    ".fl-face { position: absolute; left: 0; top: 0; display: flex; align-items: center; justify-content: center; text-align: center; overflow: hidden; backface-visibility: visible; }",
    ".fl-face b { font-size: 22px; line-height: 1.1; padding: 6px; overflow-wrap: anywhere; }",
    ".fl-turn { display: flex; gap: 8px; justify-content: center; margin-top: 10px; flex-wrap: wrap; }",
    ".fl-turn button { font: inherit; font-size: 14px; padding: 6px 12px; border-radius: 8px; border: 1px solid #cfcbd6; background: #fff; color: #1c1b1f; cursor: pointer; }",
    ".fl-caption { font-size: 13px; color: #4a4854; margin: 10px 0 0; }"
  ].join("\n");

  function node(tag, attrs, kids) {
    var e = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) {
      if (k === "text") e.textContent = attrs[k];
      else if (k === "class") e.className = attrs[k];
      else if (k === "style") Object.keys(attrs[k]).forEach(function (s) { e.style[s] = attrs[k][s]; });
      else e.setAttribute(k, attrs[k]);
    });
    (kids || []).forEach(function (kid) {
      if (kid === null || kid === undefined) return;
      e.appendChild(typeof kid === "string" ? document.createTextNode(kid) : kid);
    });
    return e;
  }

  function ensureStyle(doc) {
    if (doc.getElementById("fl-style")) return;
    var s = doc.createElement("style");
    s.id = "fl-style";
    s.textContent = CSS;
    (doc.head || doc.documentElement).appendChild(s);
  }

  function channel(v) { v = v / 255; return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }
  function lum(hex) {
    var n = parseInt(String(hex).slice(1), 16);
    if (isNaN(n)) return 1;
    return 0.2126 * channel((n >> 16) & 255) + 0.7152 * channel((n >> 8) & 255) + 0.0722 * channel(n & 255);
  }
  function ratio(a, b) { var x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }
  function readableOn(bg, a, b) { return ratio(a, bg) >= ratio(b, bg) ? a : b; }
  function shade(hex, amount) {
    var n = parseInt(String(hex).slice(1), 16);
    if (isNaN(n)) return hex;
    var parts = [(n >> 16) & 255, (n >> 8) & 255, n & 255].map(function (c) {
      var v = amount < 0 ? c * (1 + amount) : c + (255 - c) * amount;
      return Math.max(0, Math.min(255, Math.round(v)));
    });
    return "#" + parts.map(function (c) { return (c < 16 ? "0" : "") + c.toString(16); }).join("");
  }

  function wordmark(name, look) {
    return node("div", { class: "fl-word", style: { background: look.background, color: look.text, fontFamily: look.font } }, [
      node("b", { text: name }), node("span", { style: { background: look.accent } })
    ]);
  }

  function swatches(look) {
    return node("div", { class: "fl-swatches" }, [["background", look.background], ["text", look.text], ["accent", look.accent]].map(function (c) {
      return node("span", { class: "fl-swatch" }, [node("i", { style: { background: c[1] } }), c[0] + " " + c[1]]);
    }).concat([node("span", { class: "fl-swatch", text: "type: " + (look.font_name || "") })]));
  }

  function website(m, look, sk) {
    var on = readableOn(look.accent, "#ffffff", "#111111");
    return node("div", { class: "fl-browser" }, [
      node("div", { class: "fl-bar" }, [node("i"), node("i"), node("i")]),
      node("div", { class: "fl-hero", style: { background: look.background, color: look.text, fontFamily: look.font } }, [
        node("div", { class: "fl-top", text: m.name }),
        node("h3", { text: sk.headline }),
        node("div", {}, (sk.lines || []).map(function (l) { return node("p", { text: l }); })),
        node("span", { class: "fl-button", style: { background: look.accent, color: on }, text: sk.button })
      ])
    ]);
  }

  function app(m, look, sk) {
    var tint = shade(look.accent, 0.82);
    return node("div", { class: "fl-phone", style: { background: look.background, color: look.text, fontFamily: look.font } }, [
      node("div", { class: "fl-status", text: "9:41" }),
      node("div", { class: "fl-top", text: m.name }),
      node("h3", { text: sk.headline }),
      node("div", {}, (sk.lines || []).map(function (l) {
        return node("div", { class: "fl-item", style: { background: tint, color: readableOn(tint, look.text, "#111111") }, text: l });
      })),
      node("div", { class: "fl-tabs", style: { borderTop: "1px solid " + shade(look.background, -0.12) } },
        [0, 1, 2].map(function (i) { return node("i", { style: { background: i === 0 ? look.accent : shade(look.background, -0.18) } }); }))
    ]);
  }

  function agent(m, look, sk) {
    var tint = shade(look.accent, 0.85);
    var who = { person: "A person (sample)", agent: m.name + " (sample)" };
    return node("div", { class: "fl-chat", style: { background: look.background, color: look.text, fontFamily: look.font } }, [
      node("div", { class: "fl-top" }, [m.name, node("span", { class: "fl-chip", text: "Sample" })]),
      sk.headline ? node("div", { text: sk.headline }) : null
    ].concat((sk.exchange || []).map(function (x) {
      var mine = x.who === "agent";
      return node("div", { class: "fl-msg " + (mine ? "fl-agent" : "fl-person"),
        style: mine ? { background: tint, color: readableOn(tint, look.text, "#111111") } : {} }, [
        node("small", { text: who[x.who] || x.who }), x.says
      ]);
    })).concat([node("div", { class: "fl-caption", style: { color: look.text }, text: "Sample: one example exchange, made up to show the idea. Not a real conversation." })]));
  }

  var SIZES = { box: [170, 200, 120], slab: [230, 150, 26], cylinder: [150, 210, 150] };

  function face(w, h, transform, colour, kids) {
    return node("div", { class: "fl-face", style: { width: w + "px", height: h + "px", marginLeft: (-w / 2) + "px",
      marginTop: (-h / 2) + "px", transform: transform, background: colour } }, kids || []);
  }

  function model3d(m, look, sk) {
    var shape = SIZES[sk.shape] ? sk.shape : "box";
    var size = SIZES[shape], w = size[0], h = size[1], d = size[2];
    var body = look.accent, label = { color: look.text, fontFamily: look.font };
    var faces = [];
    var name = function () { return [node("b", { style: label, text: m.name })]; };
    if (shape === "cylinder") {
      var n = 20, r = w / 2, facet = 2 * r * Math.tan(Math.PI / n) + 1;
      for (var i = 0; i < n; i++) {
        var light = Math.cos((i * 360 / n) * Math.PI / 180);
        faces.push(face(facet, h, "rotateY(" + (i * 360 / n) + "deg) translateZ(" + r + "px)", shade(body, light > 0 ? light * 0.18 : light * 0.35)));
      }
      faces.push(face(w, w, "rotateX(90deg) translateZ(" + (h / 2) + "px)", shade(body, 0.25), []));
      faces.push(face(w, w, "rotateX(-90deg) translateZ(" + (h / 2) + "px)", shade(body, -0.35), []));
      faces[faces.length - 1].style.borderRadius = "50%";
      faces[faces.length - 2].style.borderRadius = "50%";
      faces.push(face(w * 0.78, h * 0.42, "translateZ(" + (r + 2) + "px)", look.background, name()));
    } else {
      faces.push(face(w, h, "translateZ(" + (d / 2) + "px)", look.background, name()));
      faces.push(face(w, h, "rotateY(180deg) translateZ(" + (d / 2) + "px)", shade(body, -0.25)));
      faces.push(face(d, h, "rotateY(90deg) translateZ(" + (w / 2) + "px)", shade(body, -0.1)));
      faces.push(face(d, h, "rotateY(-90deg) translateZ(" + (w / 2) + "px)", shade(body, -0.1)));
      faces.push(face(w, d, "rotateX(90deg) translateZ(" + (h / 2) + "px)", shade(body, 0.2)));
      faces.push(face(w, d, "rotateX(-90deg) translateZ(" + (h / 2) + "px)", shade(body, -0.4)));
      faces[0].style.border = "6px solid " + body;
    }
    var turn = { x: -12, y: -28 };
    var solid = node("div", { class: "fl-model", "data-turn-x": String(turn.x), "data-turn-y": String(turn.y) }, faces);
    function apply() {
      solid.style.transform = "rotateX(" + turn.x + "deg) rotateY(" + turn.y + "deg)";
      solid.setAttribute("data-turn-x", String(Math.round(turn.x)));
      solid.setAttribute("data-turn-y", String(Math.round(turn.y)));
    }
    var stage = node("div", { class: "fl-stage", tabindex: "0", role: "img",
      "aria-label": "A 3D mockup of " + m.name + ": drag it, or use the arrow keys, to turn it.",
      style: { background: shade(look.background, -0.05) } }, [solid]);
    var drag = null;
    stage.addEventListener("pointerdown", function (e) {
      drag = { x: e.clientX, y: e.clientY };
      if (stage.setPointerCapture) { try { stage.setPointerCapture(e.pointerId); } catch (err) { /* fine */ } }
    });
    stage.addEventListener("pointermove", function (e) {
      if (!drag) return;
      turn.y += (e.clientX - drag.x) * 0.6;
      turn.x = Math.max(-70, Math.min(70, turn.x - (e.clientY - drag.y) * 0.4));
      drag = { x: e.clientX, y: e.clientY };
      apply();
    });
    ["pointerup", "pointercancel", "pointerleave"].forEach(function (t) { stage.addEventListener(t, function () { drag = null; }); });
    stage.addEventListener("keydown", function (e) {
      var step = { ArrowLeft: [0, -15], ArrowRight: [0, 15], ArrowUp: [10, 0], ArrowDown: [-10, 0] }[e.key];
      if (!step) return;
      e.preventDefault();
      turn.x = Math.max(-70, Math.min(70, turn.x + step[0]));
      turn.y += step[1];
      apply();
    });
    apply();
    var buttons = node("div", { class: "fl-turn" }, [["Turn left", -30], ["Turn right", 30], ["Show the back", 180]].map(function (b) {
      var btn = node("button", { type: "button", text: b[0] });
      btn.addEventListener("click", function () { turn.y += b[1]; apply(); });
      return btn;
    }));
    return node("div", {}, [stage, buttons,
      sk.headline ? node("p", { class: "fl-caption", text: sk.headline }) : null,
      node("p", { class: "fl-caption", text: "A 3D mockup: " + (m.shape_words || "a simple shape") + ", in your colours. Drag it to turn it. A simple shape, not the real product." })]);
  }

  var VISUALS = { website: website, app: app, agent: agent, "physical product": model3d };
  var VISUAL_TITLES = { website: "A landing page mock", app: "A home-screen mock", agent: "One example exchange (sample)",
    "physical product": "A 3D mockup you can turn" };

  function draw(root, m) {
    if (!root || !m) return;
    ensureStyle(root.ownerDocument || document);
    root.textContent = "";
    root.classList.add("fl");
    root.setAttribute("data-first-look", m.state);
    root.appendChild(node("div", {}, [node("span", { class: "fl-chip", text: "A first look" }),
      node("span", { class: "fl-chip", text: "Sketch, from " + m.from })]));
    root.appendChild(node("p", { class: "fl-note", text: m.label }));
    if (m.state === "pick") {
      root.appendChild(node("div", { class: "fl-grid" }, m.options.map(function (o) {
        return node("div", { class: "fl-card", "data-look": o.label }, [node("h4", { text: o.label + ": " + o.name }),
          wordmark(m.name, o), swatches(o)]);
      })));
      root.appendChild(node("p", { class: "fl-caption", text: "Two looks for " + m.name + ". Pick A or B in the chat: the first look is drawn in the one you pick." }));
      return;
    }
    var look = m.look, sk = m.sketch || {};
    root.appendChild(node("div", { class: "fl-grid" }, [
      node("div", { class: "fl-card", "data-part": "wordmark" }, [node("h4", { text: "Your name as a wordmark" }), wordmark(m.name, look), swatches(look)]),
      node("div", { class: "fl-card", "data-part": "visual", "data-kind": m.kind }, [node("h4", { text: VISUAL_TITLES[m.kind] || "" }),
        (VISUALS[m.kind] || website)(m, look, sk)])
    ]));
  }

  return { draw: draw };
})();
