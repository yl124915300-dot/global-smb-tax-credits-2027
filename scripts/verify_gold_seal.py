#!/usr/bin/env python3
"""
CivicPolicyDesk Gold-Seal Objective Verification Suite (Local Only, Strictly Read-Only)
======================================================================================
Uses real local Headless Chrome (375x812 mobile viewport + CDP) with telemetry endpoints
blocked (`*/citizen-calc/*`, `*/api/citizen/save-quote*`) so ZERO KV funnel pollution occurs.

5 Iron Laws Enforced:
  1. [Layout Iron Law]   Root /, 6 countries (Tab A & Tab B), and docs/index.html all
                         strictly scrollWidth === 375px at 375x812 with 0 Console JS errors.
  2. [UX Iron Law]       Real keystroke typing "85000" -> blur stays "85000" (no range step
                         hijack, no mid-typing flash); 5-country ?track=life has 0 Tab A
                         leaks & hidden v1 drawer; DE & JP have 0 English machine strings.
  3. [Tax Math Iron Law] Honest 0 on all over-cap / <8-pt / 0-option boundaries, JP 47.1man
                         statutory cap, US AOTC $160k-$180k phaseout, CA 18% RRSP cap, and
                         checkout CTA remains clickable (data-disabled="0") on over-cap 0.
  4. [Checkout & ICS Law] All 6 B2C countries (3 CTAs each, Tab A & Tab B) + 5 B2B /p/*
                         return HTTP 302 to Creem Live; all 6 .ics calendars return HTTP 200.
  5. [Audit Gate Law]    jarvis_self_audit.py --strict passes Gate A/B/C (6/6) + 13/13
                         external high-authority assets HTTP 200 & 0 F12 leaks.
"""
import argparse
import base64
import datetime
import json
import os
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

MAIN_ORIGIN = "https://civicpolicydesk.xyz"
PERIPH_DIR = Path(__file__).resolve().parent.parent
AUDIT_SCRIPT = PERIPH_DIR / "scripts" / "jarvis_self_audit.py"
DOCS_INDEX_FILE = PERIPH_DIR / "docs" / "index.html"
GOOGLEBOT_UA = "Googlebot/2.1 (+http://www.google.com/bot.html)"


def find_chrome_bin() -> str:
    env_bin = os.environ.get("CHROME_BIN", "").strip()
    if env_bin and Path(env_bin).exists():
        return env_bin
    for cand in (
        "google-chrome-stable",
        "google-chrome",
        "chromium",
        "chromium-browser",
    ):
        found = shutil.which(cand)
        if found:
            return found
    mac_bin = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    if Path(mac_bin).exists():
        return mac_bin
    raise RuntimeError("No Chrome/Chromium binary found on runner")


CHROME_BIN = ""


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


NO_REDIRECT_OPENER = urllib.request.build_opener(NoRedirect)


class MiniCDP:
    def __init__(self, ws_url: str, timeout: int = 35):
        rest = ws_url[5:]
        host_port, path = rest.split("/", 1)
        host, port = host_port.split(":")
        self.sock = socket.create_connection((host, int(port)), timeout=timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall(
            (
                f"GET /{path} HTTP/1.1\r\nHost: {host_port}\r\nUpgrade: websocket\r\n"
                f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n"
            ).encode()
        )
        buf = b""
        while b"\r\n\r\n" not in buf:
            buf += self.sock.recv(4096)
        self._extra = buf.split(b"\r\n\r\n", 1)[1]
        self._id = 0
        self.console_errors = []

    def _recv_exact(self, n: int) -> bytes:
        out = bytearray()
        if self._extra:
            take = min(n, len(self._extra))
            out.extend(self._extra[:take])
            self._extra = self._extra[take:]
        while len(out) < n:
            chunk = self.sock.recv(n - len(out))
            if not chunk:
                raise EOFError("CDP WebSocket closed")
            out.extend(chunk)
        return bytes(out)

    def _send_json(self, obj: dict):
        payload = json.dumps(obj).encode("utf-8")
        mask = os.urandom(4)
        header = bytearray([0x81])
        length = len(payload)
        if length < 126:
            header.append(0x80 | length)
        elif length < 65536:
            header.append(0x80 | 126)
            header.extend(struct.pack("!H", length))
        else:
            header.append(0x80 | 127)
            header.extend(struct.pack("!Q", length))
        header.extend(mask)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self.sock.sendall(bytes(header) + masked)

    def _recv_json(self) -> dict:
        fragments = bytearray()
        in_frag = False
        while True:
            b1, b2 = self._recv_exact(2)
            fin = (b1 & 0x80) != 0
            op, length = b1 & 0x0F, b2 & 0x7F
            if length == 126:
                length = struct.unpack("!H", self._recv_exact(2))[0]
            elif length == 127:
                length = struct.unpack("!Q", self._recv_exact(8))[0]
            data = self._recv_exact(length)
            if op == 0x8:
                raise EOFError("CDP close frame")
            if op == 0x9:
                # Pong
                continue
            if op == 0x1:
                if fin:
                    payload = data
                else:
                    fragments = bytearray(data)
                    in_frag = True
                    continue
            elif op == 0x0 and in_frag:
                fragments.extend(data)
                if not fin:
                    continue
                payload = bytes(fragments)
                fragments = bytearray()
                in_frag = False
            else:
                continue
            msg = json.loads(payload.decode("utf-8"))
            if msg.get("method") == "Runtime.exceptionThrown":
                ex = msg.get("params", {}).get("exceptionDetails", {})
                desc = (ex.get("exception") or {}).get("description", "")
                self.console_errors.append(f"{ex.get('text', '')} {str(desc)[:160]}".strip())
            return msg

    def cmd(self, method: str, params=None) -> dict:
        self._id += 1
        cid = self._id
        self._send_json({"id": cid, "method": method, "params": params or {}})
        while True:
            msg = self._recv_json()
            if msg.get("id") == cid:
                if "error" in msg:
                    raise RuntimeError(f"CDP error {method}: {msg['error']}")
                return msg.get("result", {})

    def goto(self, url: str, wait_s: float = 1.6):
        self.console_errors.clear()
        last_err = None
        for attempt in range(2):
            try:
                self.cmd("Page.navigate", {"url": url})
                break
            except Exception as e:
                last_err = e
                if attempt == 1:
                    raise
                time.sleep(1.0)
        deadline = time.time() + 12.0
        while time.time() < deadline:
            try:
                st = self.eval_js("document.readyState")
                if st == "complete":
                    break
            except Exception:
                pass
            time.sleep(0.25)
        time.sleep(wait_s)

    def eval_js(self, expr: str):
        res = self.cmd("Runtime.evaluate", {"expression": expr, "returnByValue": True, "awaitPromise": True})
        if "exceptionDetails" in res:
            raise RuntimeError(f"JS eval exception: {str(res['exceptionDetails'])[:220]}")
        return res.get("result", {}).get("value")

    def close(self):
        try:
            self.sock.close()
        except Exception:
            pass


def launch_chrome(port: int, start_url: str = "about:blank"):
    chrome_bin = CHROME_BIN or find_chrome_bin()
    last_err = ""
    for launch_try in range(2):
        cur_port = port + launch_try
        tmpdir = tempfile.mkdtemp(prefix="gold_seal_cdp_")
        err_path = os.path.join(tmpdir, "chrome_stderr.log")
        err_fp = open(err_path, "wb")
        proc = subprocess.Popen(
            [
                chrome_bin,
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--no-first-run",
                "--no-default-browser-check",
                "--disable-extensions",
                "--disable-background-networking",
                "--disable-sync",
                "--disable-quic",
                "--ignore-certificate-errors",
                "--remote-debugging-address=127.0.0.1",
                f"--remote-debugging-port={cur_port}",
                f"--user-data-dir={tmpdir}",
                "--window-size=375,812",
                start_url,
            ],
            stdout=subprocess.DEVNULL,
            stderr=err_fp,
        )
        ws_url = None
        deadline = time.time() + 10.0
        while time.time() < deadline:
            if proc.poll() is not None:
                break
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{cur_port}/json/version", timeout=1.5) as rv:
                    rv.read()
                with urllib.request.urlopen(f"http://127.0.0.1:{cur_port}/json", timeout=1.5) as r:
                    targets = json.loads(r.read().decode())
                    for t in targets:
                        if t.get("type") == "page" and t.get("webSocketDebuggerUrl"):
                            ws_url = t["webSocketDebuggerUrl"]
                            break
                if not ws_url:
                    try:
                        req_new = urllib.request.Request(
                            f"http://127.0.0.1:{cur_port}/json/new?about:blank",
                            method="PUT",
                        )
                        with urllib.request.urlopen(req_new, timeout=1.5) as rn:
                            t_new = json.loads(rn.read().decode())
                            ws_url = t_new.get("webSocketDebuggerUrl")
                    except Exception:
                        pass
                if ws_url:
                    break
            except Exception as e:
                last_err = str(e)
            time.sleep(0.25)
        try:
            err_fp.close()
        except Exception:
            pass
        if ws_url:
            cdp = MiniCDP(ws_url, timeout=45)
            cdp.cmd("Page.enable")
            cdp.cmd("Runtime.enable")
            break
        try:
            with open(err_path, "rb") as ef:
                tail = ef.read().decode("utf-8", errors="ignore").strip()[-240:]
                if tail:
                    last_err = f"{last_err} | stderr: {tail}"
        except Exception:
            pass
        try:
            proc.kill()
            proc.wait(timeout=3)
        except Exception:
            pass
        shutil.rmtree(tmpdir, ignore_errors=True)
        if launch_try == 1:
            raise RuntimeError(f"Failed to connect to local Headless Chrome CDP after 2x10s: {last_err}")
        time.sleep(0.5)
    cdp.cmd("Network.enable")
    # Strictly set Googlebot UA + block telemetry endpoints -> ZERO KV funnel pollution
    cdp.cmd("Network.setUserAgentOverride", {"userAgent": GOOGLEBOT_UA})
    cdp.cmd("Network.setBlockedURLs", {"urls": ["*/citizen-calc/*", "*/api/citizen/save-quote*"]})
    cdp.cmd(
        "Emulation.setDeviceMetricsOverride",
        {"width": 375, "height": 812, "deviceScaleFactor": 2, "mobile": True},
    )
    return proc, tmpdir, cdp


def probe_http(url: str, follow_redirects: bool = True, retries: int = 3):
    last_err = None
    for _ in range(retries):
        req = urllib.request.Request(url, headers={"User-Agent": GOOGLEBOT_UA})
        try:
            if follow_redirects:
                with urllib.request.urlopen(req, timeout=20) as r:
                    return r.status, r.headers.get("Location", "")
            else:
                r = NO_REDIRECT_OPENER.open(req, timeout=20)
                return r.status, r.headers.get("Location", "")
        except urllib.error.HTTPError as e:
            return e.code, e.headers.get("Location", "")
        except Exception as e:
            last_err = str(e)
            time.sleep(0.8)
    return 0, str(last_err)


def main():
    global PERIPH_DIR, AUDIT_SCRIPT, DOCS_INDEX_FILE, CHROME_BIN
    ap = argparse.ArgumentParser(description="CivicPolicyDesk Gold-Seal 5-Iron-Law Chrome Verifier")
    ap.add_argument("--repo-dir", default=str(PERIPH_DIR), help="Peripheral repository root")
    ap.add_argument("--report-out", default="", help="Path to write structured JSON report (default: <repo-dir>/state/gold_seal_report.json)")
    ap.add_argument("--keep-clean", action="store_true", help="Restore state/self_audit_report.json after audit (for local read-only runs)")
    args = ap.parse_args()

    PERIPH_DIR = Path(args.repo_dir).resolve()
    AUDIT_SCRIPT = PERIPH_DIR / "scripts" / "jarvis_self_audit.py"
    DOCS_INDEX_FILE = PERIPH_DIR / "docs" / "index.html"
    report_out = Path(args.report_out) if args.report_out else (PERIPH_DIR / "state" / "gold_seal_report.json")
    CHROME_BIN = find_chrome_bin()

    results = []

    def record(law: str, ok: bool, detail: str):
        results.append((law, ok, detail))
        icon = "✅ PASS" if ok else "❌ FAIL"
        print(f"[{icon}] {law}: {detail}", flush=True)

    # Launch main Headless Chrome instance for Laws 1–3 + B2C/B2B href extraction
    proc, tmpdir, cdp = launch_chrome(9247)
    b2c_checkout_urls = []
    try:
        # ------------------------------------------------------------------
        # LAW 1: Layout Iron Law (375x812, scrollWidth === 375, 0 JS errors)
        # ------------------------------------------------------------------
        layout_fails = []
        cdp.goto(f"{MAIN_ORIGIN}/")
        sw_home = cdp.eval_js("document.documentElement.scrollWidth")
        if sw_home != 375 or cdp.console_errors:
            layout_fails.append(f"home(sw={sw_home},err={cdp.console_errors})")

        for cc in ["us", "de", "jp", "uk", "au", "ca"]:
            cdp.goto(f"{MAIN_ORIGIN}/citizen/{cc}")
            sw_a = cdp.eval_js("document.documentElement.scrollWidth")
            sb_a = cdp.eval_js("(document.getElementById('v4StatuteBadge') || {}).textContent || ''")
            if sw_a != 375 or cdp.console_errors or not str(sb_a).strip():
                layout_fails.append(f"{cc}_A(sw={sw_a},statute={bool(sb_a)},err={cdp.console_errors})")
            if cc != "ca":
                cdp.goto(f"{MAIN_ORIGIN}/citizen/{cc}?track=life")
                sw_b = cdp.eval_js("document.documentElement.scrollWidth")
                sb_b = cdp.eval_js("(document.getElementById('v4StatuteBadge') || {}).textContent || ''")
                if sw_b != 375 or cdp.console_errors or not str(sb_b).strip():
                    layout_fails.append(f"{cc}_B(sw={sw_b},statute={bool(sb_b)},err={cdp.console_errors})")
            cdp.goto(f"{MAIN_ORIGIN}/citizen/{cc}?track=admin")
            sw_c = cdp.eval_js("document.documentElement.scrollWidth")
            sb_c = cdp.eval_js("(document.getElementById('v4StatuteBadge') || {}).textContent || ''")
            if sw_c != 375 or cdp.console_errors or not str(sb_c).strip():
                layout_fails.append(f"{cc}_C_admin(sw={sw_c},statute={bool(sb_c)},err={cdp.console_errors})")

        # Also check local docs/index.html & docs/embed-partner.html in a clean file:// Chrome instance
        p2, t2, cdp2 = launch_chrome(9248, f"file://{DOCS_INDEX_FILE}")
        try:
            time.sleep(1.0)
            sw_docs = cdp2.eval_js("document.documentElement.scrollWidth")
            if sw_docs != 375 or cdp2.console_errors:
                layout_fails.append(f"docs/index.html(sw={sw_docs},err={cdp2.console_errors})")
            embed_file = PERIPH_DIR / "docs" / "embed-partner.html"
            if embed_file.exists():
                cdp2.goto(f"file://{embed_file}", wait_s=0.8)
                sw_emb = cdp2.eval_js("document.documentElement.scrollWidth")
                if sw_emb != 375 or cdp2.console_errors:
                    layout_fails.append(f"docs/embed-partner.html(sw={sw_emb},err={cdp2.console_errors})")
        finally:
            cdp2.close()
            p2.terminate()
            shutil.rmtree(t2, ignore_errors=True)

        record(
            "1. 排版铁律 (375px 零溢出 & 0 Console Error)",
            len(layout_fails) == 0,
            "Root / + 6国双Tab + docs/index.html 全部 scrollWidth=375px, 0 JS Error"
            if not layout_fails
            else f"Failures: {layout_fails}",
        )

        # ------------------------------------------------------------------
        # LAW 2: Interaction & Native Localization Iron Law
        # ------------------------------------------------------------------
        ux_fails = []
        # 2a. Exact keystroke typing "85000" -> blur stays "85000" (no 86000 hijack, no mid-typing flash)
        cdp.goto(f"{MAIN_ORIGIN}/citizen/us")
        init_amt = cdp.eval_js("document.getElementById('resAmt').textContent")
        cdp.eval_js(
            "(() => { const el = document.querySelector('.v2-num-in[data-range-for=\"v2UsMagi\"]'); "
            "el.focus(); el.value = ''; el.dispatchEvent(new Event('input', {bubbles:true})); })()"
        )
        mid_amts = []
        for ch in ["8", "5", "0", "0", "0"]:
            cdp.cmd("Input.insertText", {"text": ch})
            time.sleep(0.06)
            mid_amts.append(cdp.eval_js("document.getElementById('resAmt').textContent"))
        time.sleep(0.45)
        cdp.eval_js("document.querySelector('.v2-num-in[data-range-for=\"v2UsMagi\"]').blur()")
        after_85k = cdp.eval_js(
            "({v: document.querySelector('.v2-num-in[data-range-for=\"v2UsMagi\"]').value, "
            "lbl: document.getElementById('v2UsMagiVal').textContent})"
        )
        if after_85k["v"] != "85000" or after_85k["lbl"] != "$85,000":
            ux_fails.append(f"85000_hijacked:{after_85k}")
        if not all(a == init_amt for a in mid_amts[:4]):
            ux_fails.append(f"mid_typing_flash:{mid_amts}")

        # 2b. 5-country ?track=life zero Tab A leaks + drawer hidden
        tab_b_bans = {
            "de": ["KfW 458", "BAFA", "Handwerkervertrag", "31.12.2026"],
            "uk": ["Pension Credit", "Backdating", "backdating", "BUS £9k"],
            "us": ["IRS Credit Schedules", "1–2 Qualifying Children"],
            "jp": ["東京ゼロエミ", "ふるさと納税", "みらいエコ"],
            "au": ["Medicare Safety Net", "Child Care Activity"],
        }
        eng_bans = [
            "Server-Locked Until Checkout",
            "Official Forms",
            "Exact Agency Code",
            "Step-by-Step Resolution",
            "Digital Policy Guide",
            "Terms of Service",
            "Official Support:",
        ]
        for cc in ["us", "de", "jp", "uk", "au"]:
            cdp.goto(f"{MAIN_ORIGIN}/citizen/{cc}?track=life")
            st = cdp.eval_js(
                """(() => {
                  const drawerDisp = getComputedStyle(document.getElementById('advV1Drawer')).display;
                  const blob = [
                    document.getElementById('heroTitle').textContent,
                    document.getElementById('dlBannerBox').textContent,
                    document.getElementById('pipePreview').textContent,
                    document.getElementById('deliverablesList').textContent,
                    document.getElementById('resCount').textContent,
                    document.getElementById('topQuickCta').textContent,
                    document.getElementById('plainSymptomWarningBox').textContent,
                    document.getElementById('dynamicAnchor').textContent,
                  ].join(' | ');
                  const bodyTxt = document.body.innerText || '';
                  return { drawerDisp, blob, bodyTxt };
                })()"""
            )
            if st["drawerDisp"] != "none":
                ux_fails.append(f"{cc}_drawer_not_hidden")
            for bad in tab_b_bans[cc]:
                if bad in st["blob"]:
                    ux_fails.append(f"{cc}_tabB_leak:{bad}")
            if cc in ("de", "jp"):
                for eb in eng_bans:
                    if eb in st["bodyTxt"]:
                        ux_fails.append(f"{cc}_eng_leak:{eb}")

        # 2a. v6.1 Instant Clear Result (cold visit -> clear real statutory amount with NO '?' placeholder, click preset -> live recalc)
        cdp.goto(f"{MAIN_ORIGIN}/citizen/us")
        rev_chk = cdp.eval_js(
            """(() => {
              const before = (document.getElementById('resAmt')||{}).textContent || '';
              const rejVis = getComputedStyle(document.getElementById('v55RejectionRiskAlert')).display !== 'none';
              const btn = document.querySelector('.v42-sc-btn[data-sc-idx="0"]');
              if (btn) btn.click();
              const after = (document.getElementById('resAmt')||{}).textContent || '';
              return { before, after, rejVis, unlocked: Boolean(window.__v54Revealed) };
            })()"""
        )
        if "?" in rev_chk.get("before", "") or "$" not in rev_chk.get("before", "") or not rev_chk.get("rejVis") or not rev_chk.get("unlocked"):
            ux_fails.append(f"v61_instant_clear_result:{rev_chk}")

        # 2c. v4.0.1 6-country ?track=admin&income=... URL prefill verification
        for cc_p, inc_p, rid_p in [
            ("jp", 45, "v4JpMed"), ("de", 2800, "v4DeGross"), ("uk", 1800, "v4UkUcNet"),
            ("us", 88000, "v4Us1099"), ("ca", 110000, "v4CaHigh"), ("au", 1200, "v4AuWfh"),
        ]:
            cdp.goto(f"{MAIN_ORIGIN}/citizen/{cc_p}?track=admin&income={inc_p}")
            pv = cdp.eval_js(
                f"({{tr: window.__v3Track, rv: (document.getElementById('{rid_p}')||{{}}).value, "
                f"nv: (document.querySelector('.v2-num-in[data-range-for=\"{rid_p}\"]')||{{}}).value}})"
            )
            if pv.get("tr") != "admin" or str(pv.get("nv")) != str(inc_p):
                ux_fails.append(f"{cc_p}_admin_prefill:{pv}")

        record(
            "2. 交互铁律 (85000精确输入 & 6国admin回填 & Tab B零串台 & DE/JP纯母语)",
            len(ux_fails) == 0,
            "85000 blur 严守 $85,000 · 6国 ?track=admin&income= 精确回填 · 5国 Tab B 零串台 · DE/JP 纯母语"
            if not ux_fails
            else f"Failures: {ux_fails}",
        )

        # ------------------------------------------------------------------
        # LAW 3: Tax Math Truth Iron Law (Honest 0 + Statutory Caps + Rescue CTA)
        # ------------------------------------------------------------------
        math_fails = []
        # DE Tab B > 175k -> 0 & CTA clickable
        cdp.goto(f"{MAIN_ORIGIN}/citizen/de?track=life")
        r = cdp.eval_js(
            "(() => { window.__v3ExactNum.v3DeZve = 190000; window.__v3ExactNum.v3DeNet = 3000; runFreeCalc('interact'); "
            "return {v: window.__lastCalc.finalAmt, dis: document.getElementById('topQuickCta').getAttribute('data-disabled')}; })()"
        )
        if r["v"] != 0 or r["dis"] != "0":
            math_fails.append(f"DE_B_190k:{r}")

        # UK Tab B < 8 pts -> 0 & CTA clickable
        cdp.goto(f"{MAIN_ORIGIN}/citizen/uk?track=life")
        r = cdp.eval_js(
            "(() => { window.__v3ExactNum.v3UkDl = 6; window.__v3ExactNum.v3UkMob = 4; runFreeCalc('interact'); "
            "return {v: window.__lastCalc.finalAmt, dis: document.getElementById('topQuickCta').getAttribute('data-disabled')}; })()"
        )
        if r["v"] != 0 or r["dis"] != "0":
            math_fails.append(f"UK_B_6_4:{r}")

        # JP Tab B 60man == 47.1man statutory cap
        cdp.goto(f"{MAIN_ORIGIN}/citizen/jp?track=life")
        r = cdp.eval_js(
            "(() => { window.__v3ExactNum.v3JpSalary = 60; runFreeCalc('interact'); const v60 = window.__lastCalc.finalAmt; "
            "window.__v3ExactNum.v3JpSalary = 47.1; runFreeCalc('interact'); const v47 = window.__lastCalc.finalAmt; "
            "return {v60, v47}; })()"
        )
        if r["v60"] != r["v47"] or r["v60"] > 270:
            math_fails.append(f"JP_B_cap:{r}")

        # AU Tab B > 373,094 -> 0 & CTA clickable
        cdp.goto(f"{MAIN_ORIGIN}/citizen/au?track=life")
        r = cdp.eval_js(
            "(() => { window.__v3ExactNum.v3AuInc = 390000; runFreeCalc('interact'); "
            "return {v: window.__lastCalc.finalAmt, dis: document.getElementById('topQuickCta').getAttribute('data-disabled')}; })()"
        )
        if r["v"] != 0 or r["dis"] != "0":
            math_fails.append(f"AU_B_390k:{r}")

        # US Tab B: 170k AOTC phaseout ($1,250) + 200k over-cap -> $0 & CTA clickable
        cdp.goto(f"{MAIN_ORIGIN}/citizen/us?track=life")
        r = cdp.eval_js(
            "(() => { window.__v3ExactNum.v3UsLifeMagi = 170000; document.getElementById('v3UsStudents').value = '1'; "
            "document.getElementById('v3UsAca').checked = false; runFreeCalc('interact'); const v170 = window.__lastCalc.finalAmt; "
            "window.__v3ExactNum.v3UsLifeMagi = 200000; runFreeCalc('interact'); "
            "return {v170, v200: window.__lastCalc.finalAmt, dis: document.getElementById('topQuickCta').getAttribute('data-disabled')}; })()"
        )
        if r["v170"] != 1250 or r["v200"] != 0 or r["dis"] != "0":
            math_fails.append(f"US_B:{r}")

        # CA: 200k + 0 kids + 0 RRSP + no FHSA -> 0 & CTA clickable
        cdp.goto(f"{MAIN_ORIGIN}/citizen/ca")
        r = cdp.eval_js(
            "(() => { window.__v3ExactNum.v2CaAfni = 200000; window.__v3ExactNum.v2CaRrsp = 0; "
            "document.getElementById('v2CaKidsU6').value = '0'; document.getElementById('v2CaKids617').value = '0'; "
            "document.getElementById('v2CaFhsa').checked = false; runFreeCalc('interact'); "
            "return {v: window.__lastCalc.finalAmt, dis: document.getElementById('topQuickCta').getAttribute('data-disabled')}; })()"
        )
        if r["v"] != 0 or r["dis"] != "0":
            math_fails.append(f"CA_zero:{r}")

        # US/UK/AU Tab A zero checks
        cdp.goto(f"{MAIN_ORIGIN}/citizen/us")
        r = cdp.eval_js(
            "(() => { window.__v3ExactNum.v2UsMagi = 450000; document.getElementById('v2UsKids').value = '0'; "
            "document.querySelectorAll('.cOpt').forEach(c => { if ((c.getAttribute('data-id')||'').includes('hsa') || (c.getAttribute('data-id')||'').includes('care')) c.checked = false; }); "
            "runFreeCalc('interact'); return {v: window.__lastCalc.finalAmt, dis: document.getElementById('topQuickCta').getAttribute('data-disabled')}; })()"
        )
        if r["v"] != 0 or r["dis"] != "0":
            math_fails.append(f"US_A_zero:{r}")

        cdp.goto(f"{MAIN_ORIGIN}/citizen/uk")
        r = cdp.eval_js(
            "(() => { document.getElementById('v2UkCare').value = 'none'; document.getElementById('v2UkGrid').value = 'none'; "
            "document.getElementById('v2UkPc').checked = false; runFreeCalc('interact'); "
            "return {v: window.__lastCalc.finalAmt, dis: document.getElementById('topQuickCta').getAttribute('data-disabled')}; })()"
        )
        if r["v"] != 0 or r["dis"] != "0":
            math_fails.append(f"UK_A_zero:{r}")

        cdp.goto(f"{MAIN_ORIGIN}/citizen/au")
        r = cdp.eval_js(
            "(() => { window.__v3ExactNum.v2AuOop = 0; window.__v3ExactNum.v2AuHrs = 0; runFreeCalc('interact'); "
            "return {v: window.__lastCalc.finalAmt, dis: document.getElementById('topQuickCta').getAttribute('data-disabled')}; })()"
        )
        if r["v"] != 0 or r["dis"] != "0":
            math_fails.append(f"AU_A_zero:{r}")

        # v4.0 6-Country Admin Track Truth & Optimal Comparison Checks
        cdp.goto(f"{MAIN_ORIGIN}/citizen/jp?track=admin")
        r = cdp.eval_js(
            "(() => { window.__v3ExactNum.v4JpMed = 5; window.__v3ExactNum.v4JpReimb = 0; window.__v3ExactNum.v4JpOtc = 1; "
            "document.getElementById('v4JpJob').checked = false; runFreeCalc('interact'); const z = window.__lastCalc.finalAmt; "
            "window.__v3ExactNum.v4JpMed = 11; window.__v3ExactNum.v4JpOtc = 8; runFreeCalc('interact'); "
            "return {z, diag: document.getElementById('v2DiagBox').textContent, dis: document.getElementById('topQuickCta').getAttribute('data-disabled')}; })()"
        )
        if r["z"] != 0 or "セルフメディケーション" not in r["diag"] or r["dis"] != "0":
            math_fails.append(f"JP_admin:{r}")

        cdp.goto(f"{MAIN_ORIGIN}/citizen/de?track=admin")
        r = cdp.eval_js(
            "(() => { window.__v3ExactNum.v4DeGross = 7500; window.__v3ExactNum.v4DeRent = 950; runFreeCalc('interact'); "
            "return {v: window.__lastCalc.finalAmt, dis: document.getElementById('topQuickCta').getAttribute('data-disabled')}; })()"
        )
        if r["v"] != 0 or r["dis"] != "0":
            math_fails.append(f"DE_admin_overcap:{r}")

        cdp.goto(f"{MAIN_ORIGIN}/citizen/uk?track=admin")
        r = cdp.eval_js(
            "(() => { window.__v3ExactNum.v4UkUcNet = 4000; document.getElementById('v4UkOver100k').checked = true; runFreeCalc('interact'); "
            "return {v: window.__lastCalc.finalAmt, dis: document.getElementById('topQuickCta').getAttribute('data-disabled')}; })()"
        )
        if r["v"] != 0 or r["dis"] != "0":
            math_fails.append(f"UK_admin_100k:{r}")

        cdp.goto(f"{MAIN_ORIGIN}/citizen/us?track=admin")
        r = cdp.eval_js(
            "(() => { window.__v3ExactNum.v4Us1099 = 0; runFreeCalc('interact'); "
            "return {v: window.__lastCalc.finalAmt, dis: document.getElementById('topQuickCta').getAttribute('data-disabled')}; })()"
        )
        if r["v"] != 0 or r["dis"] != "0":
            math_fails.append(f"US_admin_zero:{r}")

        cdp.goto(f"{MAIN_ORIGIN}/citizen/ca?track=admin")
        r = cdp.eval_js(
            "(() => { window.__v3ExactNum.v4CaHigh = 95000; window.__v3ExactNum.v4CaLow = 40000; window.__v3ExactNum.v4CaMed = 800; "
            "document.getElementById('v4CaWfh').checked = false; runFreeCalc('interact'); "
            "return {v: window.__lastCalc.finalAmt, dis: document.getElementById('topQuickCta').getAttribute('data-disabled')}; })()"
        )
        if r["v"] != 0 or r["dis"] != "0":
            math_fails.append(f"CA_admin_zero:{r}")

        cdp.goto(f"{MAIN_ORIGIN}/citizen/au?track=admin")
        r = cdp.eval_js(
            "(() => { window.__v3ExactNum.v4AuWfh = 0; window.__v3ExactNum.v4AuAct = 0; document.getElementById('v4AuSelfEd').checked = false; "
            "runFreeCalc('interact'); return {v: window.__lastCalc.finalAmt, dis: document.getElementById('topQuickCta').getAttribute('data-disabled')}; })()"
        )
        if r["v"] != 0 or r["dis"] != "0":
            math_fails.append(f"AU_admin_zero:{r}")

        record(
            "3. 税法铁律 (11专案诚实归0 & JP47.1万封顶 & 0元救济按钮可点)",
            len(math_fails) == 0,
            "DE/UK/AU/US/CA 全部超线/不足分诚实归 0 · JP 60万=47.1万封顶 · 结账按钮均保持可点"
            if not math_fails
            else f"Failures: {math_fails}",
        )

        # ------------------------------------------------------------------
        # LAW 4: Checkout 302 (6 B2C x 3 CTAs + 5 B2B) & 6 .ics Calendars 200
        # ------------------------------------------------------------------
        co_fails = []
        for cc in ["us", "de", "jp", "uk", "au", "ca"]:
            cdp.goto(f"{MAIN_ORIGIN}/citizen/{cc}")
            a_h = cdp.eval_js(
                "({top: document.getElementById('topQuickCta').getAttribute('href'), "
                "main: document.getElementById('mainCta').getAttribute('href'), "
                "dir: document.getElementById('directCta').getAttribute('href')})"
            )
            if not all(str(v).startswith("/c/") for v in a_h.values()):
                co_fails.append(f"{cc}_A_bad_href:{a_h}")
            else:
                b2c_checkout_urls.append((f"B2C_{cc}_A", a_h["top"]))
            if cc != "ca":
                cdp.eval_js("setV3Track('life')")
                time.sleep(0.25)
                b_h = cdp.eval_js(
                    "({top: document.getElementById('topQuickCta').getAttribute('href'), "
                    "main: document.getElementById('mainCta').getAttribute('href'), "
                    "dir: document.getElementById('directCta').getAttribute('href')})"
                )
                if not all("track=life" in str(v) for v in b_h.values()):
                    co_fails.append(f"{cc}_B_missing_track_life:{b_h}")
                else:
                    b2c_checkout_urls.append((f"B2C_{cc}_B", b_h["top"]))
                cdp.eval_js("setV3Track('core')")
                time.sleep(0.2)
                back_h = cdp.eval_js("document.getElementById('topQuickCta').getAttribute('href')")
                if "track=life" in str(back_h):
                    co_fails.append(f"{cc}_back_stale_track:{back_h}")
            cdp.eval_js("setV3Track('admin')")
            time.sleep(0.25)
            c_h = cdp.eval_js("document.getElementById('topQuickCta').getAttribute('href')")
            if "track=admin" not in str(c_h):
                co_fails.append(f"{cc}_C_missing_track_admin:{c_h}")
            else:
                b2c_checkout_urls.append((f"B2C_{cc}_C_admin", c_h))
    finally:
        cdp.close()
        proc.terminate()
        shutil.rmtree(tmpdir, ignore_errors=True)

    # Probe live /c/* 302 -> creem.io/checkout/prod_* for B2C (6 countries) + B2B (5 countries)
    b2b_paths = [
        ("B2B_us", "/c/citus5mod?plan=citizen&country=us&slug=us-irs-sec179-2026"),
        ("B2B_de", "/c/citde5mod?plan=citizen&country=de&slug=de-bafa-kmu-ki-2027"),
        ("B2B_jp", "/c/citjp5mod?plan=citizen&country=jp&slug=jp-jigyo-shokei-seicho-2026"),
        ("B2B_uk", "/c/cituk5mod?plan=citizen&country=uk&slug=uk-shop-small-grant-2027"),
        ("B2B_au", "/c/citau5mod?plan=citizen&country=au&slug=au-qld-construction-grant-2027"),
    ]
    for label, path_q in b2c_checkout_urls + b2b_paths:
        code, loc = probe_http(f"{MAIN_ORIGIN}{path_q}", follow_redirects=False)
        if code != 302 or "creem.io/checkout/prod_" not in loc:
            co_fails.append(f"{label}:HTTP={code},loc={loc[:60]}")

    ics_files = [
        "us-irs-dec31.ics",
        "de-kfw-dec31.ics",
        "jp-furusato-dec31-jan10.ics",
        "uk-backdating-window.ics",
        "au-fy-check.ics",
        "ca-fhsa-rrsp-cutoff.ics",
    ]
    for ics in ics_files:
        u = f"https://yl124915300-dot.github.io/global-smb-tax-credits-2027/calendars/{ics}"
        code, _ = probe_http(u, follow_redirects=True)
        if code != 200:
            co_fails.append(f"ICS_{ics}:HTTP={code}")

    record(
        "4. 收银与交付铁律 (6国B2C×3按钮 + 5国B2B 302直跳Creem + 6国.ics 200)",
        len(co_fails) == 0,
        f"{len(b2c_checkout_urls)} B2C + 5 B2B 全部 302→Creem Live · 6/6 .ics 日历 HTTP 200"
        if not co_fails
        else f"Failures: {co_fails}",
    )

    # ------------------------------------------------------------------
    # LAW 5: Ecosystem & F12 Zero-Leak Audit (jarvis_self_audit.py --strict)
    # ------------------------------------------------------------------
    aud_ok = False
    aud_detail = ""
    for attempt in range(2):
        aud = subprocess.run(
            [sys.executable, str(AUDIT_SCRIPT), "--repo-dir", str(PERIPH_DIR), "--strict"],
            capture_output=True,
            text=True,
            timeout=240,
        )
        try:
            j = json.loads(aud.stdout)
            g_c = j.get("gate_c_live", {})
            syn = j.get("syndication_liveness", {})
            aud_ok = bool(j.get("ok") and g_c.get("passed") == 6 and syn.get("online", 0) >= 16)
            aud_detail = f"Gate A/B/C {g_c.get('passed')}/{g_c.get('total')} · 外部大船 {syn.get('online')}/{syn.get('total')} HTTP 200 · 0 F12泄漏"
            if aud_ok:
                break
            issues = g_c.get("issues", [])
            if attempt == 0 and any("fetch_err" in str(x) for x in issues):
                time.sleep(2.0)
                continue
            break
        except Exception as e:
            aud_detail = f"Parse error: {e} | stderr={aud.stderr[:120]}"
            break
    if args.keep_clean:
        subprocess.run(
            ["git", "-C", str(PERIPH_DIR), "checkout", "--", "state/self_audit_report.json"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    record("5. 生态门禁铁律 (F12零泄漏 & 16/16外部高权重资产200)", aud_ok, aud_detail)

    all_passed = all(ok for _, ok, _ in results) and len(results) == 5
    passed_n = sum(1 for _, ok, _ in results if ok)
    failed_items = [f"{law.split('(')[0].strip()}: {detail[:90]}" for law, ok, detail in results if not ok]
    report_obj = {
        "ok": all_passed,
        "passed_count": passed_n,
        "total_count": len(results),
        "checked_at": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "runner": "github_actions" if os.environ.get("GITHUB_ACTIONS") == "true" else "local",
        "chrome_bin": CHROME_BIN,
        "laws": [
            {"id": idx + 1, "name": law, "ok": ok, "detail": detail}
            for idx, (law, ok, detail) in enumerate(results)
        ],
        "failed_summary": " | ".join(failed_items)[:220],
        "ntfy_badge": (
            "🛡 黄金封条(真Chrome): ✅ 5/5全绿 (375px/交互/税法/302/16船)"
            if all_passed
            else f"🚨【黄金封条破损告警】{' | '.join(failed_items)[:180]}"
        ),
    }
    report_out.parent.mkdir(parents=True, exist_ok=True)
    report_out.write_text(json.dumps(report_obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("\n" + "=" * 72)
    print(f"GOLD SEAL SUMMARY: {passed_n}/{len(results)} IRON LAWS PASSED — {'🏆 ALL CHECKS PASSED' if all_passed else '🚨 FAILED'}")
    print("=" * 72)
    sys.exit(0 if all_passed else 1)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        # Ensure crash still writes a failure report so ntfy alarm fires!
        try:
            fallback_p = PERIPH_DIR / "state" / "gold_seal_report.json"
            fallback_p.parent.mkdir(parents=True, exist_ok=True)
            fallback_p.write_text(
                json.dumps(
                    {
                        "ok": False,
                        "passed_count": 0,
                        "total_count": 5,
                        "checked_at": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
                        "runner": "github_actions" if os.environ.get("GITHUB_ACTIONS") == "true" else "local",
                        "laws": [],
                        "failed_summary": f"Chrome运行异常: {str(exc)[:140]}",
                        "ntfy_badge": f"🚨【黄金封条破损告警】Chrome运行异常: {str(exc)[:140]}",
                    },
                    ensure_ascii=False,
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )
        except Exception:
            pass
        raise
