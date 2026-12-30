// Снимки страницы просмотра магазина (scripts/store/preview.py): каждый блок .shot — отдельный PNG вдвое чётче
// (deviceScaleFactor 2). Сначала ждёт window.ready страницы: шрифты не загрузились, текст вылез или поле у надписи мало —
// печатает причину и выходит с ошибкой, снимков не оставляет.
// Запуск: node scripts/store/shoot.mjs <index.html> <папка>. Нужен Node 22+ (WebSocket) и установленный Chrome или Edge:
// свой, без окна, со своим временным профилем — браузер владельца не трогает.
import { spawn } from "node:child_process";
import { existsSync, mkdtempSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

const [page, out] = process.argv.slice(2).map((p) => resolve(p));
const BROWSERS = [
	"C:/Program Files/Google/Chrome/Application/chrome.exe",
	"C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
];
const exe = BROWSERS.find(existsSync);
if (!exe) throw new Error("нет ни Chrome, ни Edge");
for (const f of readdirSync(out)) if (f.endsWith(".png")) rmSync(join(out, f));

const profile = mkdtempSync(join(tmpdir(), "store-preview-"));
const browser = spawn(
	exe,
	["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${profile}`, "--no-first-run", "--hide-scrollbars", "about:blank"],
	{ stdio: ["ignore", "ignore", "pipe"] },
);
const closed = new Promise((done) => browser.once("exit", done));
const giveUp = setTimeout(() => {
	console.error("ОШИБКА: браузер не ответил за 2 минуты");
	browser.kill();
	process.exit(1);
}, 120000);

const address = await new Promise((done) => {
	let text = "";
	browser.stderr.on("data", (part) => {
		text += part;
		const found = /DevTools listening on (ws:\S+)/.exec(text);
		if (found) done(found[1]);
	});
});
const socket = new WebSocket(address);
await new Promise((done) => (socket.onopen = done));
let last = 0;
const waiting = new Map();
socket.onmessage = ({ data }) => {
	const message = JSON.parse(data);
	const one = waiting.get(message.id);
	if (!one) return;
	waiting.delete(message.id);
	if (message.error) one.fail(new Error(message.error.message));
	else one.done(message.result);
};
let session;
const send = (method, params = {}) =>
	new Promise((done, fail) => {
		waiting.set(++last, { done, fail });
		socket.send(JSON.stringify({ id: last, method, params, sessionId: session }));
	});
const run = async (expression) => {
	const { result, exceptionDetails } = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
	if (exceptionDetails) throw new Error(exceptionDetails.exception?.description ?? exceptionDetails.text);
	return result.value;
};

let failed = false;
try {
	const { targetId } = await send("Target.createTarget", { url: "about:blank" });
	session = (await send("Target.attachToTarget", { targetId, flatten: true })).sessionId;
	await send("Page.enable");
	await send("Emulation.setDeviceMetricsOverride", { width: 1400, height: 1000, deviceScaleFactor: 2, mobile: false });
	await send("Page.navigate", { url: pathToFileURL(page).href });
	while (!(await run("location.protocol === 'file:' && document.readyState === 'complete' && !!window.ready"))) {
		await new Promise((done) => setTimeout(done, 100));
	}
	const { fonts, problems, notes, least } = await run("window.ready");
	for (const note of notes) console.log("  · " + note);
	for (const [name, [value, where]] of Object.entries(least ?? {})) console.log(`  поле «${name}»: не меньше ${value} (${where})`);
	for (const font of fonts) console.error("ОШИБКА: шрифт не загрузился — " + font);
	for (const problem of problems) console.error("ОШИБКА: " + problem);
	failed = fonts.length + problems.length > 0;
	if (!failed) {
		const shots = await run(
			`[...document.querySelectorAll(".shot")].map((d) => { const r = d.getBoundingClientRect();
			return [d.id, r.x + scrollX, r.y + scrollY, r.width, r.height]; })`,
		);
		for (const [id, x, y, width, height] of shots) {
			const { data } = await send("Page.captureScreenshot", {
				format: "png",
				captureBeyondViewport: true,
				// блок начинается между пикселями — без крайнего ряда, иначе виден фон страницы
				clip: { x: Math.ceil(x), y: Math.ceil(y), width: Math.floor(width) - 1, height: Math.floor(height) - 1, scale: 1 },
			});
			writeFileSync(join(out, id + ".png"), Buffer.from(data, "base64"));
		}
		console.log(`СНИМКИ: ${shots.length}, шрифты проверены`);
	}
} catch (error) {
	console.error("ОШИБКА: " + error.message);
	failed = true;
}
clearTimeout(giveUp);
send("Browser.close").catch(() => {});
await closed;
rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
process.exit(failed ? 1 : 0);
