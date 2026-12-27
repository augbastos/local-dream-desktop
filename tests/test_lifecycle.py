"""Real loopback lifecycle checks with no browser, adb, or phone interaction."""
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

import paths
import sdgen
import studio


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        studio.st.update(busy=None, job=None, error=None, diagnosis=None, last=None,
                         phones={"phones": [], "usb_new": False, "usb_waiting": False})
        self.server = studio.Server((studio.HOST, 0))
        self.thread = threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
        self.thread.start()
        self.addCleanup(self.close)
        self.server.quit_with_page = True
        grace = patch.object(studio, "PAGE_GRACE", 0.5)
        grace.start()
        self.addCleanup(grace.stop)

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(2)

    def request(self, method, path, body=None, headers=None):
        conn = http.client.HTTPConnection(studio.HOST, self.server.server_port, timeout=5)
        try:
            conn.request(method, path, None if body is None else json.dumps(body), headers or {})
            response = conn.getresponse()
            return response.status, json.loads(response.read())
        finally:
            conn.close()

    def test_status_identity_and_quit_capability(self):
        code, payload = self.request("GET", "/api/status")
        self.assertEqual(code, 200)
        self.assertEqual((payload["app"], payload["version"]), (paths.APP_ID, paths.__version__))
        self.assertTrue(payload["capabilities"]["quit"])

    def test_page_quit_control_accepts_real_status_response(self):
        code, payload = self.request("GET", "/api/status")
        self.assertEqual(code, 200)
        node = shutil.which("node")
        self.assertIsNotNone(node, "node is required for the server/page contract test")
        result = subprocess.run(
            [node, str(Path(__file__).with_name("check_page.js")), "--status-contract"],
            input=json.dumps(payload), capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_quit_rejects_foreign_requests_and_malformed_body(self):
        for headers in ({"Host": "foreign.example"}, {"Origin": "https://foreign.example"},
                        {"Sec-Fetch-Site": "cross-site"}, {"Sec-Fetch-Site": "same-site"}):
            self.assertEqual(self.request("POST", "/api/quit", headers=headers)[0], 403)   # no body: Windows may reset an unread one
            self.assertFalse(self.server.quitting)
        for body in ([], {"after_job": "true"}, {"after_job": 1}):
            self.assertEqual(self.request("POST", "/api/quit", body)[0], 400)
            self.assertFalse(self.server.quitting)

    def test_idle_quit_exits_server(self):
        status, body = self.request("POST", "/api/quit", {}, {"Sec-Fetch-Site": "same-origin"})
        self.assertEqual(status, 202)
        self.assertEqual(body, {"quitting": True, "after_job": False})
        self.thread.join(5)
        self.assertFalse(self.thread.is_alive())

    def test_running_job_requires_explicit_after_job_and_waits_for_save(self):
        release, saved = threading.Event(), threading.Event()
        scratch = Path(__file__).resolve().parents[1] / ".test-tmp"
        scratch.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as tmp:
            target = Path(tmp) / "saved.png"

            def generate():
                release.wait(5)
                target.write_bytes(b"saved image")
                saved.set()

            self.assertIsNotNone(studio.run("generating", generate, server=self.server))
            try:
                code, body = self.request("POST", "/api/quit", {})
                self.assertEqual((code, body["error"]), (409, "job_running"))
                self.assertFalse(self.server.quitting)
                code, body = self.request("POST", "/api/quit", {"after_job": True}, {"Sec-Fetch-Site": "none"})
                self.assertEqual((code, body["after_job"]), (202, True))
                self.assertTrue(self.thread.is_alive())
                self.assertFalse(target.exists())
                code, body = self.request("POST", "/api/connect", {})
                self.assertEqual((code, body["error"]), (409, "shutting_down"))
                self.assertIsNone(studio.run("connecting", lambda: None, server=self.server))
            finally:
                release.set()
                self.assertTrue(saved.wait(5))
                self.thread.join(5)
            self.assertFalse(self.thread.is_alive())
            self.assertEqual(target.read_bytes(), b"saved image")

    def test_failed_job_also_completes_scheduled_shutdown(self):
        release = threading.Event()

        def fail():
            release.wait(5)
            raise sdgen.PhoneError("timeout")

        with patch.object(studio, "log"):
            studio.run("generating", fail, server=self.server)
            try:
                self.assertEqual(self.request("POST", "/api/quit", {"after_job": True})[0], 202)
            finally:
                release.set()
                self.thread.join(5)
        self.assertFalse(self.thread.is_alive())
        self.assertEqual(studio.st["error"]["code"], "timeout")

    def test_after_job_also_waits_for_catalog_write_lock(self):
        studio.lock.acquire()
        try:
            code, body = self.request("POST", "/api/quit", {"after_job": True})
            self.assertEqual((code, body["after_job"]), (202, True))
            self.assertTrue(self.thread.is_alive())
        finally:
            studio.lock.release()
            self.thread.join(5)
        self.assertFalse(self.thread.is_alive())

    # The program stops with its last page, unless nobody opened one from here.
    def page(self, page_id, is_open, **more):
        body = {"id": page_id, "open": is_open, **more}
        self.assertEqual(self.request("POST", "/api/page", body, {"Sec-Fetch-Site": "same-origin"})[0], 200)

    def stays(self):
        self.thread.join(1)
        return self.thread.is_alive()

    def stops(self):
        self.thread.join(5)
        return not self.thread.is_alive()

    def test_closing_the_last_page_quits(self):
        self.page("one", True)
        self.page("two", True)
        self.page("one", False)
        self.assertTrue(self.stays())
        closed = time.monotonic()
        self.page("two", False)
        self.assertTrue(self.stops())
        self.assertGreaterEqual(time.monotonic() - closed, studio.PAGE_GRACE)

    def test_reload_keeps_the_program(self):
        for order in ((("old", False), ("new", True)), (("newer", True), ("new", False))):
            self.page("old", True)
            for page_id, is_open in order:
                self.page(page_id, is_open)
            self.page("old", False)
            self.assertTrue(self.stays())

    def test_a_page_the_browser_put_to_sleep_is_replaced(self):
        self.page("asleep", True)
        self.page("awake", True, replaces="asleep")
        self.page("awake", False)
        self.assertTrue(self.stops())

    def test_a_running_image_is_saved_first(self):
        release, saved = threading.Event(), threading.Event()
        self.page("one", True)
        studio.run("generating", lambda: (release.wait(5), saved.set()), server=self.server)
        self.page("one", False)
        self.assertTrue(self.stays())
        self.page("two", True)                   # opened again meanwhile: nothing was refused or stopped
        self.assertFalse(self.server.quitting)
        self.page("two", False)
        self.assertTrue(self.stays())
        release.set()
        self.assertTrue(self.stops())
        self.assertTrue(saved.is_set())

    def test_a_new_launch_finds_the_program_still_there(self):
        self.page("one", True)
        self.page("one", False)
        for _ in range(8):                       # the launch asks for the status, then opens the page
            self.assertEqual(self.request("GET", "/api/status")[0], 200)
            self.thread.join(0.1)
        self.assertTrue(self.thread.is_alive())
        self.assertTrue(self.stops())

    def test_a_program_started_without_a_page_stays(self):
        self.server.quit_with_page = False
        self.page("one", True)
        self.page("one", False)
        self.assertTrue(self.stays())

    def test_malformed_or_foreign_notice_changes_nothing(self):
        self.page("one", True)
        for body in ({}, {"id": []}):
            self.assertEqual(self.request("POST", "/api/page", body)[0], 400)
        self.assertEqual(self.request("POST", "/api/page", headers={"Origin": "http://example.invalid"})[0], 403)
        self.assertTrue(self.stays())


@unittest.skipUnless(sys.platform == "win32", "window mode is Windows only")
class OpenPageTests(unittest.TestCase):
    def open_with(self, default, error=None):
        def associate(_flags, _kind, _name, _verb, path, _size):
            path.value = default
            return 0

        with patch.object(studio.ctypes.windll.shlwapi, "AssocQueryStringW", side_effect=associate), \
                patch.object(studio.os, "startfile", side_effect=error) as start, \
                patch.object(studio.webbrowser, "open") as tab:
            studio.open_page()
        return start.call_args.args, tab.call_args

    def test_own_window_in_the_default_browser_or_edge(self):
        for name in ("Brave", "chrome", "msedge", "firefox", ""):
            default = rf"C:\My Apps\{name}.exe" if name else ""
            used = default if name in ("Brave", "chrome", "msedge") else "msedge.exe"
            start, tab = self.open_with(default)
            self.assertEqual(start, (used, "open", f"--app={studio.URL} --no-first-run"))
            self.assertIsNone(tab)

    def test_a_tab_when_no_window_can_open(self):
        _, tab = self.open_with("", FileNotFoundError())
        self.assertEqual(tab.args, (studio.URL,))


class ReadinessTests(unittest.TestCase):
    def test_startup_confirms_identity_before_browser_and_exits_cleanly(self):
        seen = []
        real_status = studio.status_at

        def status(port, timeout):
            payload = real_status(port, timeout)
            seen.append(studio.is_our_status(payload))
            return payload

        def browser():
            self.assertEqual(seen, [True])
            self.assertTrue(studio._active_server.quit_with_page)
            studio._active_server.begin_shutdown()

        # Server binding is assigned an ephemeral port; all readiness probes follow it.
        real_server = studio.Server

        def server(address):
            instance = real_server((address[0], 0))
            studio.PORT = instance.server_port
            return instance

        with patch.object(studio, "PORT", 0), patch.object(studio, "Server", side_effect=server), \
                patch.object(studio, "watch"), patch.object(studio, "log"), \
                patch.object(studio, "status_at", side_effect=status), \
                patch.object(studio, "open_page", side_effect=browser):
            self.assertEqual(studio.main(), 0)
        self.assertIsNone(studio._active_server)

    def test_launch_waits_for_a_program_that_is_stopping(self):
        real_server, real_status, started = studio.Server, studio.status_at, []
        answers = [{"app": studio.APP_ID, "quitting": True}, OSError("closed")]

        def server(address):
            if answers:
                raise OSError("still taken")
            started.append(real_server((address[0], 0)))
            studio.PORT = started[0].server_port
            return started[0]

        def status(port, timeout):
            answer = answers.pop(0) if answers else real_status(port, timeout)
            if isinstance(answer, OSError):
                raise answer
            return answer

        with patch.object(studio, "PORT", 0), patch.object(studio, "Server", side_effect=server), \
                patch.object(studio, "watch", side_effect=lambda _: started[0].begin_shutdown()), \
                patch.object(studio, "log"), patch.object(studio, "open_page") as browser, \
                patch.object(studio, "status_at", side_effect=status):
            self.assertEqual(studio.main(open_browser=False), 0)
        browser.assert_not_called()
        self.assertFalse(started[0].quit_with_page, "without a page of its own it keeps running")

    def test_readiness_timeout_never_opens_browser(self):
        real_server = studio.Server
        with patch.object(studio, "Server", side_effect=lambda _: real_server((studio.HOST, 0))), \
                patch.object(studio, "status_at", return_value={"app": "foreign"}), \
                patch.object(studio, "log"), patch.object(studio, "open_page") as browser:
            with self.assertRaisesRegex(studio.StartupError, "did not become ready"):
                studio.main(readiness_timeout=0)
            browser.assert_not_called()
        self.assertIsNone(studio._active_server)

    def test_foreign_service_is_not_reopened(self):
        class Foreign(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'{"app":"some-other-program","version":"0.1.0"}')

            def log_message(self, *_):
                pass

        with ThreadingHTTPServer((studio.HOST, 0), Foreign) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                with patch.object(studio, "PORT", server.server_port), patch.object(studio, "open_page") as browser:
                    with self.assertRaisesRegex(studio.StartupError, "Another program"):
                        studio.main()
                    browser.assert_not_called()
            finally:
                server.shutdown()
                thread.join(2)
