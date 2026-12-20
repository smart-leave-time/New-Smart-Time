"""Developer browser verification through Chrome/Edge DevTools.

Uses an isolated database/profile and random throw-away passwords kept in memory.
Requires websocket-client as an external verification tool, not an app dependency.
Run: python browser_workflow.py --browser chrome --evidence <directory>
"""
import argparse
import base64
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen

import websocket

ROOT = Path(__file__).resolve().parents[4]


class Browser:
    def __init__(self, socket):
        self.socket = socket
        self.sequence = 0
        self.errors = []
        for name in ("Page.enable", "Runtime.enable", "Log.enable"):
            self.call(name)

    def call(self, method, params=None):
        self.sequence += 1
        key = self.sequence
        self.socket.send(json.dumps({"id": key, "method": method, "params": params or {}}))
        while True:
            reply = json.loads(self.socket.recv())
            if reply.get("method") == "Runtime.exceptionThrown":
                self.errors.append(reply["params"]["exceptionDetails"].get("text", "script error"))
            if reply.get("id") == key:
                if "error" in reply:
                    raise RuntimeError(reply["error"])
                return reply.get("result", {})

    def js(self, expression):
        reply = self.call("Runtime.evaluate", {"expression": expression, "awaitPromise": True, "returnByValue": True})
        if "exceptionDetails" in reply:
            raise RuntimeError(reply["exceptionDetails"].get("text", "JavaScript evaluation failed"))
        return reply.get("result", {}).get("value")

    def wait(self, expression, timeout=15):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            if self.js(expression):
                return
            time.sleep(0.08)
        raise AssertionError("Browser condition did not become true: " + expression)

    def open(self, url):
        self.call("Page.navigate", {"url": url})
        time.sleep(0.2)
        self.wait("document.readyState === 'complete' && !document.body.hidden")

    def fill(self, selector, value):
        self.js(f"document.querySelector({json.dumps(selector)}).value = {json.dumps(value)}")

    def submit(self, selector, button=None):
        self.js(f"document.querySelector({json.dumps(selector)}).requestSubmit(" +
                (f"document.querySelector({json.dumps(button)})" if button else "") + ")")
        time.sleep(0.2)
        self.wait("document.readyState === 'complete' && !document.body.hidden")

    def body(self):
        return self.js("document.body.innerText")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", choices=("chrome", "edge"), required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    args = parser.parse_args()
    evidence = args.evidence.resolve()
    evidence.mkdir(parents=True, exist_ok=True)
    executable = (Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe") if args.browser == "chrome"
                  else Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"))
    checks = []
    server = browser_process = socket = None
    def check(name, condition):
        checks.append({"check": name, "passed": bool(condition)})
        if not condition:
            raise AssertionError(name)
    with tempfile.TemporaryDirectory(prefix="pb05-browser-", ignore_cleanup_errors=True) as folder:
        temporary = Path(folder)
        password = secrets.token_urlsafe(24)
        database = temporary / "browser.sqlite3"
        (temporary / "pb05_browser_settings.py").write_text(
            "from config.settings import *\nDATABASES['default']['NAME'] = " + repr(str(database)) +
            "\nALLOWED_HOSTS = ['127.0.0.1', 'localhost']\n", encoding="utf-8")
        environment = {**os.environ, "PYTHONPATH": str(temporary) + os.pathsep + str(ROOT),
                       "DJANGO_SETTINGS_MODULE": "pb05_browser_settings"}
        setup = """
import sys, django
django.setup()
from django.core.management import call_command
from django.contrib.auth import get_user_model
from io import StringIO
for command in ('migrate','load_demo_data','load_pb02_data'):
    call_command(command, stdout=StringIO(), verbosity=0)
password = sys.stdin.read()
for user in get_user_model().objects.all():
    user.set_password(password)
    user.save(update_fields=['password'])
"""
        subprocess.run([sys.executable, "-c", setup], cwd=ROOT, env=environment,
                       input=password, text=True, check=True, capture_output=True, timeout=90)
        server_log = (temporary / "server.log").open("w", encoding="utf-8")
        browser_log = (temporary / "browser.log").open("w", encoding="utf-8")
        port = 8775 if args.browser == "chrome" else 8776
        base = f"http://127.0.0.1:{port}"
        try:
            server = subprocess.Popen([sys.executable, "manage.py", "runserver", f"127.0.0.1:{port}", "--noreload"],
                cwd=ROOT, env=environment, stdout=server_log, stderr=server_log,
                creationflags=subprocess.CREATE_NO_WINDOW)
            for _ in range(100):
                try:
                    urlopen(base, timeout=1).close()
                    break
                except OSError:
                    time.sleep(0.1)
            profile = temporary / "profile"
            browser_process = subprocess.Popen([str(executable), "--headless=new", "--remote-debugging-port=0",
                "--no-first-run", "--no-default-browser-check", "--disable-extensions", "--disable-background-networking",
                "--disable-sync", "--disable-gpu", "--user-data-dir=" + str(profile), "about:blank"],
                stdout=browser_log, stderr=browser_log, creationflags=subprocess.CREATE_NO_WINDOW)
            for _ in range(150):
                active = profile / "DevToolsActivePort"
                if active.exists():
                    break
                if browser_process.poll() is not None:
                    raise RuntimeError("Browser exited before opening DevTools")
                time.sleep(0.1)
            debugger_port = active.read_text().splitlines()[0]
            targets = json.load(urlopen(f"http://127.0.0.1:{debugger_port}/json"))
            target = next(t for t in targets if t["type"] == "page")
            socket = websocket.create_connection(target["webSocketDebuggerUrl"], timeout=15, suppress_origin=True)
            page = Browser(socket)
            version = json.load(urlopen(f"http://127.0.0.1:{debugger_port}/json/version"))["Browser"]

            def open_path(path):
                page.open(base + path)
            def login(code):
                open_path("/")
                if page.js("!!document.querySelector('form[action=\"/sign-out/\"]')"):
                    page.submit('form[action="/sign-out/"]')
                page.fill("#id_username", code)
                page.fill("#id_password", password)
                page.submit("form")
                page.wait("document.querySelector('.identity') !== null")
                check(code + " sign in", code in page.body())
            def week():
                open_path("/employee/my-timesheet/?date=2026-12-07")
            def row(ref, source="Jira"):
                return "Array.from(document.querySelectorAll('tr.suggestion')).find(r => r.closest('tbody').querySelector('time').dateTime === '2026-12-07' && r.querySelector('.source').innerText.includes(" + json.dumps(source + " / " + ref) + "))"
            def act(ref, action, source="Jira"):
                expression = row(ref, source)
                page.js(f"(()=>{{const r={expression}; const f=r.querySelector('form'); f.requestSubmit(r.querySelector('button[value={action}]'));}})()")
                time.sleep(0.2)
                page.wait("document.readyState === 'complete' && !document.body.hidden")
            def total(value):
                check("Recorded total " + value, page.js("document.querySelector('.week-metrics').innerText").find(value) >= 0)
            def layout(label):
                for width in (375, 768, 1024, 1366, 1440):
                    page.call("Emulation.setDeviceMetricsOverride", {"width": width, "height": 900, "deviceScaleFactor": 1, "mobile": False})
                    check(f"{label}: no horizontal overflow at {width}px", page.js("document.documentElement.scrollWidth <= innerWidth + 1"))
                    if width in (375, 1366):
                        shot = page.call("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": True})
                        (evidence / f"{args.browser}-{label}-{width}.png").write_bytes(base64.b64decode(shot["data"]))
            def review(decision, reason=""):
                page.fill("#id_decision", decision)
                page.fill("#id_reason", reason)
                page.js("document.querySelector('#id_confirm').checked = true")
                page.submit(".review-form")
            def send():
                href = page.js("document.querySelector('a[href$=\"/send/\"]').getAttribute('href')")
                open_path(href)
                check("Submission warnings are shown", "Check before sending" in page.body())
                page.submit(".send-confirm form")
                check("Employee sees Pending review", "Pending review" in page.body())

            login("E01")
            week()
            page.fill("#id_date", "2026-12-07")
            page.submit("#week-form")
            check("Suggestions loaded", "Suggestions" in page.body())
            reference = page.js("document.querySelector('.week-reference a').getAttribute('href').split('/')[2]")
            detail = "/timesheets/" + reference + "/"
            act("MT01", "confirm", "Calendar")
            check("Confirm suggestion feedback", "Suggestion confirmed" in page.body())
            href = page.js(row("JT01") + ".querySelector('a').getAttribute('href')")
            open_path(href)
            page.fill("#id_hours", "2.50")
            page.fill("#id_project_name", "Portal")
            page.submit("#entry-editor form")
            check("Edited suggestion confirmed", "Suggestion confirmed" in page.body())
            act("JT02", "reject")
            check("Rejected suggestion excluded", "Suggestion rejected" in page.body())
            open_path("/employee/my-timesheet/?date=2026-12-07&add=1")
            page.fill("#id_activity_date", "2026-12-08")
            page.fill("#id_project_name", "Portal")
            page.fill("#id_hours", "1.25")
            page.submit("#entry-editor form")
            total("4.25")
            send()
            check("Pending sheet has no editor", not page.js("!!document.querySelector('#entry-editor')"))

            login("M02")
            open_path(detail)
            check("Wrong manager denied", "Access denied" in page.body())
            login("M01")
            check("Current manager pending list", reference in page.body())
            open_path(detail)
            old_cycle = page.js("document.querySelector('#id_submission_id').value")
            check("Manager sees individual entries", "Manual entry" in page.body() and "2.50 h" in page.body())
            check("Manager sees unconfirmed exclusion", "unconfirmed" in page.body())
            check("Manager sees submission warnings", "Submission warnings" in page.body())
            layout("manager-review")
            review("rejected", "   ")
            check("Blank return reason rejected", "Enter a correction reason" in page.body())
            review("rejected", "Correct the task hours and manual entry.")
            check("Return success feedback", "Needs correction" in page.body())
            check("Returned sheet leaves pending list", reference not in page.js("document.querySelector('table').innerText"))
            open_path(detail)
            check("Manager cannot open returned sheet", "Access denied" in page.body())

            login("E01")
            week()
            check("Owner sees return reason", "Correct the task hours and manual entry." in page.body())
            check("Needs correction status label", "Needs correction" in page.body())
            layout("employee-correction")
            expression = "Array.from(document.querySelectorAll('.correction-action')).find(f => f.innerText.includes('Reopen JT01 on Mon'))"
            page.js(expression + ".requestSubmit(" + expression + ".querySelector('button'))")
            time.sleep(0.2)
            page.wait("document.body.innerText.includes('Suggestion reopened')")
            total("1.75")
            href = page.js(row("JT01") + ".querySelector('a').getAttribute('href')")
            open_path(href)
            page.fill("#id_hours", "2.00")
            page.fill("#id_project_name", "Portal")
            page.submit("#entry-editor form")
            total("3.75")
            manual_href = page.js("document.querySelector('a[href*=\"/manual/\"]').getAttribute('href')")
            open_path(manual_href)
            page.fill("#id_hours", "1.50")
            page.submit(".review-form", '.review-form button[value="edit"]')
            total("4.00")
            open_path("/employee/my-timesheet/?date=2026-12-07&add=1")
            page.fill("#id_activity_date", "2026-12-08")
            page.fill("#id_project_name", "Portal")
            page.fill("#id_hours", "0.50")
            page.submit("#entry-editor form")
            total("4.50")
            links = page.js("Array.from(document.querySelectorAll('a[href*=\"/manual/\"]')).map(a=>a.getAttribute('href'))")
            open_path(links[-1])
            page.submit(".correction-action", '.correction-action button[value="delete"]')
            total("4.00")
            send()

            login("M01")
            open_path(detail)
            check("Earlier submission total preserved", "Submission 1 · 4.25 h" in page.body())
            check("Earlier return reason preserved", "Correct the task hours and manual entry." in page.body())
            # Send the original manager form's cycle ID against the new pending cycle.
            stale = page.js("""(async()=>{
                const token=document.querySelector('[name=csrfmiddlewaretoken]').value;
                const r=await fetch(%s,{method:'POST',body:new URLSearchParams({
                  csrfmiddlewaretoken:token,submission_id:%s,decision:'approved',confirm:'on'})});
                return (await r.text()).includes('already changed or been reviewed');
            })()""" % (json.dumps("/manager/timesheets/" + reference + "/review/"), json.dumps(old_cycle)))
            check("Stale manager form refused after resubmission", stale)
            open_path(detail)
            check("New submission still pending", "Pending review" in page.body())
            review("rejected", "Second correction: include missing task work.")
            check("Second return succeeds", "Needs correction" in page.body())
            login("E01")
            week()
            expression = "Array.from(document.querySelectorAll('.correction-action')).find(f => f.innerText.includes('Reopen JT02 on Mon'))"
            page.js(expression + ".requestSubmit(" + expression + ".querySelector('button'))")
            time.sleep(0.2)
            page.wait("document.body.innerText.includes('Suggestion reopened')")
            href = page.js(row("JT02") + ".querySelector('a').getAttribute('href')")
            open_path(href)
            page.fill("#id_hours", "0.25")
            page.fill("#id_project_name", "Portal")
            page.submit("#entry-editor form")
            total("4.25")
            send()

            login("M01")
            open_path(detail)
            check("Third submission history visible", "Submission 3 · 4.25 h" in page.body())
            review("approved")
            check("Approval feedback displayed", reference + ": Approved." in page.body())
            check("Manager approved total counted once", "Approved hours: 4.25" in page.body())
            open_path(detail)
            check("Manager cannot reopen approved sheet", "Access denied" in page.body())
            login("E01")
            open_path(detail)
            check("Employee sees approved hours", "Approved hours: 4.25" in page.body())
            check("Original and second reasons retained", "Correct the task hours and manual entry." in page.body() and "Second correction" in page.body())
            check("Approved detail has no correction form", not page.js("!!document.querySelector('.review-form')"))
            page.js("document.querySelector('details').open = true")
            check("Original snapshot contains original final hours", "2.50 h" in page.body())
            layout("approved-history")
            week()
            check("Approved week is read-only", "read-only" in page.body() and not page.js("!!document.querySelector('#entry-editor')"))
            open_path("/employee/")
            check("Employee approved total counted once", "Approved hours: 4.25" in page.body())
            page.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Tab", "code": "Tab", "windowsVirtualKeyCode": 9})
            page.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Tab", "code": "Tab", "windowsVirtualKeyCode": 9})
            check("Keyboard focus reaches a control", page.js("['A','BUTTON','INPUT'].includes(document.activeElement.tagName)"))
            check("No browser JavaScript exceptions", not page.errors)
            audit = """
import django,json
django.setup()
from portal.models import TimesheetReview,TimesheetSubmission,SubmissionSnapshot
from django.core.management import call_command
from io import StringIO
assert TimesheetSubmission.objects.count()==3
assert TimesheetReview.objects.count()==3
assert SubmissionSnapshot.objects.count()==3
out=StringIO();call_command('check_records',stdout=out)
print(out.getvalue())
"""
            result = subprocess.run([sys.executable, "-c", audit], cwd=ROOT, env=environment,
                                    capture_output=True, text=True, check=True, timeout=30)
            check("Database has exactly three immutable submissions and reviews", "No differences found" in result.stdout)
            report = {"browser": version, "mode": "Developer automation in a real headless browser",
                      "independent_qa": "Pending", "checks": checks, "passed": len(checks),
                      "failed": 0, "javascript_errors": page.errors, "database_audit": result.stdout.strip()}
            (evidence / f"{args.browser}-verification.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
            print(json.dumps({"browser": version, "passed": len(checks), "failed": 0}))
        except Exception as error:
            (evidence / f"{args.browser}-failure.json").write_text(json.dumps({"checks": checks, "error": str(error)}, indent=2), encoding="utf-8")
            raise
        finally:
            if socket:
                try:
                    page.call("Browser.close")
                except (OSError, websocket.WebSocketException):
                    pass
                socket.close()
            for process in (browser_process, server):
                if process and process.poll() is None:
                    process.terminate()
                    process.wait(timeout=15)
            server_log.close()
            browser_log.close()


if __name__ == "__main__":
    main()
