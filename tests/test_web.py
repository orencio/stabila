"""Exercise the calculator in an isolated Chromium profile using only local test data."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import threading
import unittest
from urllib.parse import urljoin


ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "html"
CHROMIUM = shutil.which("chromium") or shutil.which("chromium-browser")
CSV = """\ufeffyear;model_index_base100;indices_used;monetary_index_base100
2000;100;"m3;-1";12,5
2008;90;"m3;-1";10
2025;85;"m3;-1";5
2026;80;"m3;-1";
"""

# A frame allows testing below Chromium's minimum window width without altering the app.
HARNESS = """
<title>Calculator did not finish loading</title>
<iframe src="index.html" width="360" height="800"></iframe>
<script>
window.onload = async () => {
    const frame = document.querySelector("iframe");
    let app = frame.contentDocument;
    const field = id => app.getElementById(id);
    const language = navigator.language.split("-")[0];
    const decimal = language === "es" ? "," : ".";
    function check(ok, message) {
        if (!ok) throw new Error(message);
    }
    async function ready() {
        while (field("eurA").disabled || field("refresh").disabled)
            await new Promise(resolve => setTimeout(resolve, 20));
    }
    function edit(id, value) {
        const input = field(id);
        input.focus();
        input.value = value.replace(".", decimal);
        input.dispatchEvent(new Event(input.tagName === "SELECT" ? "change" : "input",
                                      {bubbles: true}));
        input.blur();
    }
    function amounts(a, stb, b) {
        for (const [id, number] of Object.entries({eurA: a, stb, eurB: b})) {
            const expected = number.toLocaleString(navigator.language, {
                minimumFractionDigits: 2, maximumFractionDigits: 2, useGrouping: true
            });
            const actual = field(id).value;
            check(actual === expected, id + " expected " + expected + ", got " + actual);
        }
    }
    try {
        await ready();
        const base = new URL("./", location.href).href;
        check(app.querySelector('link[rel="manifest"]').href === base + "manifest.webmanifest",
              "Incorrect manifest path");
        check(app.querySelector('link[rel="apple-touch-icon"]').href === base + "icon-192.png",
              "Incorrect home screen icon path");
        check(app.documentElement.lang === language, "Incorrect language");
        check(field("yearA").value === "2000" && field("yearB").value === "2025",
              "Incorrect default years");
        amounts(1000, 1000, 2500);
        for (const id of ["yearA", "yearB"])
            check(Array.from(field(id).options).some(o => o.value === "2026" && o.disabled),
                  "Missing or selectable pending year in " + id);

        edit("eurA", "40.12");
        amounts(40.12, 40.12, 100.30);
        const label = language === "es" ? "Más información sobre el cálculo en GitHub"
                                        : "Learn more about the calculation on GitHub";
        for (const width of [360, 1100]) {
            frame.width = width;
            check(app.documentElement.scrollWidth <= app.documentElement.clientWidth,
                  "Overflow at " + width);
            field("help").click();
            const dialog = field("about");
            const bounds = dialog.getBoundingClientRect();
            check(dialog.open && bounds.left >= 0 && bounds.right <= width &&
                  dialog.scrollWidth <= dialog.clientWidth, "Help does not fit at " + width);
            check(app.activeElement === field("aboutTitle"), "Help should open at its heading");
            const link = dialog.querySelector("a[href]");
            check(link?.href === "https://github.com/orencio/stabila" &&
                  link.innerText.trim() === label, "Incorrect calculation link");
            check(link.target === "_blank" && link.relList.contains("noopener") &&
                  link.relList.contains("noreferrer"), "Incorrect external link attributes");
            check(link.querySelector('svg[aria-hidden="true"]'), "Missing decorative icon");
            const hint = field(link.getAttribute("aria-describedby"));
            check(hint?.textContent === (language === "es" ? "Se abre en una pestaña nueva." : "Opens in a new tab."),
                  "Missing localised new-tab description");
            link.focus();
            check(link.tabIndex >= 0 && app.activeElement === link, "Cannot focus help link");
            const close = dialog.querySelector('form[method="dialog"] button');
            check(link.getBoundingClientRect().bottom <= close.getBoundingClientRect().top,
                  "Help link must appear above Close");
            close.click();
            check(!dialog.open, "Help did not close");
            amounts(40.12, 40.12, 100.30);
        }
        edit("yearA", "2008");
        amounts(40.12, 32.10, 80.24);  // Compute B from unrounded 32.096 STB.
        edit("yearA", "2000");
        edit("eurB", "100.20");
        amounts(40.08, 40.08, 100.20);
        edit("stb", "100.40");
        amounts(100.40, 100.40, 251);
        edit("yearA", "2008");
        amounts(125.50, 100.40, 251);
        edit("yearB", "2000");
        amounts(125.50, 100.40, 100.40);

        field("swap").click();
        amounts(100.40, 100.40, 125.50);
        edit("yearB", "2000");
        amounts(100.40, 100.40, 100.40);
        edit("stb", "0");
        amounts(0, 0, 0);
        edit("eurA", "-1");
        check(field("eurB").value === "" && field("stb").value === "", "Stale amounts");
        field("reset").click();
        amounts(1000, 1000, 2500);
        edit("yearA", "2008");
        edit("yearB", "2000");
        edit("stb", "100.40");

        // The first refresh updates the 2008 index. The second lacks the anchor.
        for (let i = 0; i < 2; i++) {
            field("refresh").click();
            await ready();
            amounts(200.80, 100.40, 100.40);
        }

        // On reopening, an unavailable CSV must leave the last valid update usable.
        await new Promise(resolve => {
            frame.onload = resolve;
            frame.src = "index.html";
        });
        app = frame.contentDocument;
        await ready();
        edit("yearA", "2008");
        edit("yearB", "2000");
        edit("stb", "100.40");
        amounts(200.80, 100.40, 100.40);
        document.title = "Passed " + language;
    } catch (error) {
        document.title = error.message;
    }
};
</script>
"""


class InstallationTests(unittest.TestCase):
    def test_project_assets(self):
        self.assertFalse(WEB.is_symlink())
        for name in ("index.html", "manifest.webmanifest", "sw.js", "icon-192.png", "icon-512.png"):
            self.assertFalse((ROOT / name).exists(), name)
            self.assertFalse((WEB / name).is_symlink(), name)
            self.assertTrue((WEB / name).is_file(), name)

        base = "https://example.org/stabila/html/"
        manifest = json.loads((WEB / "manifest.webmanifest").read_text(encoding="utf-8"))
        self.assertEqual(urljoin(base, manifest["scope"]), base)
        self.assertIn(urljoin(base, manifest["start_url"]), (base, base + "index.html"))
        self.assertCountEqual(
            [urljoin(base, icon["src"]) for icon in manifest["icons"]],
            [base + "icon-192.png", base + "icon-512.png"],
        )
        self.assertIn('navigator.serviceWorker.register("./sw.js")',
                      (WEB / "index.html").read_text(encoding="utf-8"))


class FixtureHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == self.server.prefix + "/html/index.html?test":
            content, mime = HARNESS, "text/html"
        elif self.path == self.server.prefix + "/html/index.html":
            content, mime = self.server.page, "text/html"
        elif self.path == self.server.prefix + "/data/depreciation.csv":
            content, mime = next(self.server.responses, None), "text/csv"
            if content is None:
                self.send_error(503)
                return
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.end_headers()
        self.wfile.write(content.encode())

    def log_message(self, *args):
        pass


@unittest.skipUnless(CHROMIUM, "browser smoke test requires Chromium")
class CalculatorTests(unittest.TestCase):
    def test_english_local(self):
        self.check_calculator("en-US", "")

    def test_spanish_project(self):
        self.check_calculator("es-ES", "/stabila")

    def check_calculator(self, locale, prefix):
        profiles = ROOT / "tmp" / "tests"
        for directory in (profiles.parent, profiles):
            self.assertFalse(directory.is_symlink())
            directory.mkdir(exist_ok=True)
        self.assertFalse(WEB.is_symlink())
        self.assertFalse((WEB / "index.html").is_symlink())
        server = ThreadingHTTPServer(("127.0.0.1", 0), FixtureHandler)
        self.addCleanup(server.server_close)
        server.prefix = prefix
        server.page = (WEB / "index.html").read_text(encoding="utf-8")
        server.responses = iter((
            CSV, CSV.replace(";10\n", ";6,25\n"), CSV.replace("2000;", "1999;"), None,
        ))
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(server.shutdown)

        with tempfile.TemporaryDirectory(dir=profiles, prefix="web-") as profile:
            result = subprocess.run([
                CHROMIUM, "--headless", "--no-first-run",
                "--disable-background-networking", "--disable-component-update",
                "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
                f"--user-data-dir={profile}/browser", f"--lang={locale}", f"--accept-lang={locale}",
                "--virtual-time-budget=5000", "--dump-dom",
                f"http://127.0.0.1:{server.server_port}{prefix}/html/index.html?test",
            ], env={"HOME": profile, "TMPDIR": profile}, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        title = re.search(r"<title>(.*?)</title>", result.stdout)
        self.assertIsNotNone(title, "Browser did not load test page")
        self.assertEqual(title[1], "Passed " + locale[:2])
        self.assertEqual(list(server.responses), [])
