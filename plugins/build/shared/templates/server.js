// Build's tiny local server, for the live AI key add-on. Build's page script wrote this file from its live AI table
// (checked {{checked}}; check it again before class). /build-make may change the prompt the page sends, never where the
// key lives, nor the provider, model or address below.
//
// Run it from the idea folder:  node --env-file-if-exists=product/.env product/server.js <port> [<app port>]
// It serves product/'s public files on http://localhost:<port> (this laptop only) and answers POST /api/ai. It is the
// only part that talks to the AI model. The key stays in product/.env, which git ignores; the page never sees it.
//
// Use case: {{use}}. Provider: {{provider}}. Model: {{model}}.
// product/.env holds {{env_lines}}, which the student pastes in themselves (never in a chat).
const http = require("http");
const fs = require("fs");
const path = require("path");

const ROOT = __dirname;
const PORT = Number(process.argv[2]) || 3000;
const APP_PORT = Number(process.argv[3]) || 0;  // the Phone app's web preview, when it runs beside this server
const PROVIDER = { call: "{{call}}", model: "{{model}}", address: "{{base_url}}", env: {{env}} };
const TYPES = { ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
  ".json": "application/json; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg", ".webp": "image/webp", ".ico": "image/x-icon", ".txt": "text/plain; charset=utf-8",
  ".woff2": "font/woff2", ".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".webm": "audio/webm", ".wav": "audio/wav" };
const NEVER_SERVED = ["server.js", "package.json", "package-lock.json"];
const ORIGINS = APP_PORT ? ["http://localhost:" + APP_PORT, "http://127.0.0.1:" + APP_PORT] : [];

function send(res, status, type, body, origin) {
  const headers = { "Content-Type": type, "Cache-Control": "no-store" };
  if (origin && ORIGINS.includes(origin)) headers["Access-Control-Allow-Origin"] = origin;
  res.writeHead(status, headers);
  res.end(body);
}

function keyLines() {
  const missing = PROVIDER.env.filter((name) => !(process.env[name] || "").trim());
  return missing.length ? "No key yet: fill in " + missing.join(" and ") + " in product/.env, then start the server again." : "";
}

async function askModel(input) {
  const missing = keyLines();
  if (missing) return { status: 503, body: { answer: missing } };
  if (PROVIDER.call === "chat") {
    // Groq's OpenAI-style chat: a question, and for a photo or a page, one picture as a data URL.
    const content = input.image
      ? [{ type: "text", text: String(input.question || "").slice(0, 4000) }, { type: "image_url", image_url: { url: String(input.image) } }]
      : String(input.question || "").slice(0, 4000);
    const reply = await fetch(PROVIDER.address + "/chat/completions", {
      method: "POST",
      headers: { "Content-Type": "application/json", "Authorization": "Bearer " + process.env[PROVIDER.env[0]] },
      body: JSON.stringify({ model: PROVIDER.model, messages: [{ role: "user", content: content }] }),
    });
    if (!reply.ok) return { status: 502, body: { answer: "The AI service said no (" + reply.status + "). Check the key in product/.env." } };
    const data = await reply.json();
    return { status: 200, body: { answer: (((data.choices || [])[0] || {}).message || {}).content || "" } };
  }
  if (PROVIDER.call === "transcribe") {
    // Groq's speech to text: the page sends the recording as base64, with its type (audio/webm, audio/mp4 ...).
    const audio = Buffer.from(String(input.audio || ""), "base64");
    if (!audio.length) return { status: 400, body: { answer: "Record something first." } };
    const form = new FormData();
    form.append("model", PROVIDER.model);
    form.append("file", new Blob([audio], { type: String(input.type || "audio/webm") }), "recording.webm");
    const reply = await fetch(PROVIDER.address + "/audio/transcriptions", {
      method: "POST", headers: { "Authorization": "Bearer " + process.env[PROVIDER.env[0]] }, body: form,
    });
    if (!reply.ok) return { status: 502, body: { answer: "The AI service said no (" + reply.status + "). Check the key in product/.env." } };
    const data = await reply.json();
    return { status: 200, body: { answer: data.text || "" } };
  }
  // Cloudflare Workers AI: the page sends the model's own input ({ "text": [...] } to search, { "prompt": "..." } for a
  // picture), and gets back the model's result.
  const address = PROVIDER.address.replace("{ACCOUNT_ID}", encodeURIComponent(process.env[PROVIDER.env[0]].trim()));
  const reply = await fetch(address, {
    method: "POST",
    headers: { "Content-Type": "application/json", "Authorization": "Bearer " + process.env[PROVIDER.env[1]] },
    body: JSON.stringify(input.model_input || {}),
  });
  if (!reply.ok) return { status: 502, body: { answer: "The AI service said no (" + reply.status + "). Check the two lines in product/.env." } };
  const data = await reply.json();
  return { status: 200, body: { result: data.result || null } };
}

function publicFile(url) {
  // Only product/'s public files: no folder or file starting with a dot (.git, .env), no installed packages, no server.
  let name;
  try { name = decodeURIComponent((url || "/").split("?")[0]); } catch (error) { return null; }
  const parts = name.split("/").filter(Boolean);
  if (parts.some((part) => part.startsWith(".") || part === "node_modules")) return null;
  const file = path.normalize(path.join(ROOT, parts.length ? parts.join(path.sep) : "index.html"));
  if (!file.startsWith(ROOT + path.sep) || NEVER_SERVED.includes(path.basename(file))) return null;
  return TYPES[path.extname(file).toLowerCase()] ? file : null;
}

http.createServer(async (req, res) => {
  const origin = req.headers.origin || "";
  if (req.method === "OPTIONS") {
    res.writeHead(204, { "Access-Control-Allow-Origin": ORIGINS.includes(origin) ? origin : "",
      "Access-Control-Allow-Methods": "POST", "Access-Control-Allow-Headers": "Content-Type" });
    return res.end();
  }
  if (req.method === "POST" && req.url === "/api/ai") {
    let body = "";
    req.on("data", (chunk) => { body += chunk; if (body.length > 30000000) req.destroy(); });
    req.on("end", async () => {
      try {
        const out = await askModel(JSON.parse(body || "{}"));
        send(res, out.status, "application/json", JSON.stringify(out.body), origin);
      } catch (error) {
        send(res, 500, "application/json", JSON.stringify({ answer: "Something went wrong on the local server." }), origin);
      }
    });
    return;
  }
  const file = publicFile(req.url);
  if (!file) return send(res, 404, "text/plain", "Not found");
  fs.readFile(file, (error, data) => {
    if (error) return send(res, 404, "text/plain", "Not found");
    send(res, 200, TYPES[path.extname(file).toLowerCase()], data);
  });
}).listen(PORT, "127.0.0.1", () => {
  console.log("Serving product/ on http://localhost:" + PORT + " (this laptop only). Stop it with Ctrl+C.");
});
