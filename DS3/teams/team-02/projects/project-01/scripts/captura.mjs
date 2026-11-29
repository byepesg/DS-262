// Arnes de capturas para revisar el front: abre Chromium headless local (perfil temporal, NO el tuyo), emula tema y tamano, ejecuta JS opcional y guarda un PNG.
// Uso: node scripts/captura.mjs --out ruta.png [--tema dark|light] [--w 1440] [--h 900] [--url http://127.0.0.1:8000/] [--js "codigo"] [--espera 800] [--scroll selector]
// Imprime los errores de consola y excepciones de la pagina (si los hay).
import { spawn } from "node:child_process";
import { writeFileSync, mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const a = Object.fromEntries(process.argv.slice(2).reduce((acc, v, i, arr) => (v.startsWith("--") ? [...acc, [v.slice(2), arr[i + 1]]] : acc), []));
const out = a.out; if (!out) { console.error("falta --out"); process.exit(2); }
const W = +(a.w || 1440), H = +(a.h || 900), url = a.url || "http://127.0.0.1:8000/", puerto = 9333 + Math.floor(Math.random() * 500);
const perfil = mkdtempSync(join(tmpdir(), "aegis-chr-"));
const proc = spawn("chromium", ["--headless=new", "--no-sandbox", "--disable-gpu", `--user-data-dir=${perfil}`, `--remote-debugging-port=${puerto}`, "--hide-scrollbars", "about:blank"], { stdio: "ignore" });
const dormir = (ms) => new Promise(r => setTimeout(r, ms));
const limpiar = () => { try { proc.kill("SIGKILL"); } catch {} try { rmSync(perfil, { recursive: true, force: true }); } catch {} };
process.on("exit", limpiar);

let lista = null;
for (let i = 0; i < 50 && !lista; i++) { try { lista = await (await fetch(`http://127.0.0.1:${puerto}/json/list`)).json(); } catch { await dormir(200); } }
if (!lista) { console.error("Chromium no arranco"); process.exit(1); }
const ws = new WebSocket(lista.find(t => t.type === "page").webSocketDebuggerUrl);
await new Promise(r => ws.addEventListener("open", r));
let id = 0; const pend = new Map(), errores = [];
ws.addEventListener("message", (m) => {
  const d = JSON.parse(m.data);
  if (d.id && pend.has(d.id)) { pend.get(d.id)(d); pend.delete(d.id); }
  if (d.method === "Runtime.exceptionThrown") errores.push("EXCEPCION: " + (d.params.exceptionDetails.exception?.description || d.params.exceptionDetails.text));
  if (d.method === "Runtime.consoleAPICalled" && ["error", "warning"].includes(d.params.type)) errores.push(`consola.${d.params.type}: ` + d.params.args.map(x => x.value ?? x.description).join(" "));
  if (d.method === "Log.entryAdded" && d.params.entry.level === "error") errores.push("log: " + d.params.entry.text + " " + (d.params.entry.url || ""));
});
const cdp = (method, params = {}) => new Promise((res) => { const i = ++id; pend.set(i, res); ws.send(JSON.stringify({ id: i, method, params })); });
await cdp("Runtime.enable"); await cdp("Log.enable"); await cdp("Page.enable");
await cdp("Emulation.setDeviceMetricsOverride", { width: W, height: H, deviceScaleFactor: 1, mobile: W < 700 });
await cdp("Emulation.setEmulatedMedia", { features: [{ name: "prefers-color-scheme", value: a.tema === "dark" ? "dark" : "light" }] });
await cdp("Page.navigate", { url }); await dormir(1800);
if (a.js) { const r = await cdp("Runtime.evaluate", { expression: a.js, awaitPromise: true, returnByValue: true }); if (r.result?.result?.value !== undefined) console.log("js =>", r.result.result.value); if (r.result?.exceptionDetails) errores.push("js: " + JSON.stringify(r.result.exceptionDetails.exception?.description || r.result.exceptionDetails.text)); await dormir(+(a.espera || 800)); }
if (a.scroll) { await cdp("Runtime.evaluate", { expression: `document.querySelector(${JSON.stringify(a.scroll)})?.scrollIntoView({block:'center'})` }); await dormir(300); }
const shot = await cdp("Page.captureScreenshot", { format: "png" });
writeFileSync(out, Buffer.from(shot.result.data, "base64"));
console.log("captura:", out, `${W}x${H}`, a.tema || "light");
console.log(errores.length ? "ERRORES DE LA PAGINA:\n" + [...new Set(errores)].join("\n") : "sin errores de consola");
ws.close(); limpiar(); process.exit(0);
