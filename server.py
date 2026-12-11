import http.server
import json
import mimetypes
import os
import pathlib
import queue
import socketserver
import threading
import time
from typing import Dict

_ASSETS_BIN = pathlib.Path(__file__).resolve().parent / "assets" / "bin"
if _ASSETS_BIN.is_dir():
    os.environ["PATH"] = f"{_ASSETS_BIN}{os.pathsep}{os.environ.get('PATH', '')}"

from core.adb_tools import adb_connect, adb_devices, probe_device, run
from core.magisk_ops import (
    ToolkitConfig,
    disable_all_modules,
    list_modules,
    restore_stock_boot,
    stage1_unlock_and_permissive,
    stage2_backup_boot,
    stage3_patch_and_flash_magisk,
    stage4_install_modules,
)
from core.micro_acs import MicroACSManager

ROOT = pathlib.Path(__file__).resolve().parent
UI_DIR = ROOT / "ui"
CFG = ToolkitConfig(ROOT)

_log_lock = threading.Lock()
_log_history = []
_subscribers = []


def emit_log(msg: str) -> None:
    ts = time.strftime("%H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    with _log_lock:
        _log_history.append(line)
        if len(_log_history) > 1000:
            del _log_history[:200]
        for q in list(_subscribers):
            try:
                q.put_nowait(line)
            except Exception:
                pass


ACS = MicroACSManager(CFG.work_dir, CFG.ota_dir, emit_log)

_task_lock = threading.Lock()
_active_task: Dict[str, object] = {"running": False, "stage": None, "error": None, "result": None}


def _run_bg(name: str, fn):
    with _task_lock:
        if _active_task["running"]:
            raise RuntimeError(f"Task '{_active_task['stage']}' is already running.")
        _active_task.update({"running": True, "stage": name, "error": None, "result": None})

    def worker():
        try:
            res = fn()
            _active_task.update({"running": False, "result": res, "error": None})
            emit_log(f"=== {name} finished: {res.get('status', 'ok')} ===")
        except Exception as e:
            _active_task.update({"running": False, "error": str(e), "result": None})
            emit_log(f"ERROR {name}: {e}")

    threading.Thread(target=worker, daemon=True).start()


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, format, *args):
        return

    def handle(self):
        try:
            super().handle()
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
            pass

    def _send_json(self, code: int, obj: object):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict:
        ln = int(self.headers.get("Content-Length", "0") or 0)
        if ln <= 0:
            return {}
        return json.loads(self.rfile.read(ln).decode("utf-8"))

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/api/devices":
            return self._send_json(200, {"devices": adb_devices(), "acs": ACS.status(), "task": _active_task})
        if path == "/api/modules":
            return self._send_json(200, {"modules": list_modules(CFG)})
        if path == "/api/logs":
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "keep-alive")
            self.end_headers()
            q: queue.Queue = queue.Queue(maxsize=300)
            with _log_lock:
                hist = list(_log_history[-150:])
                _subscribers.append(q)
            try:
                for line in hist:
                    self.wfile.write(f"data: {line}\n\n".encode("utf-8"))
                self.wfile.flush()
                while True:
                    try:
                        line = q.get(timeout=15)
                        self.wfile.write(f"data: {line}\n\n".encode("utf-8"))
                        self.wfile.flush()
                    except queue.Empty:
                        self.wfile.write(b": keepalive\n\n")
                        self.wfile.flush()
            except Exception:
                pass
            finally:
                with _log_lock:
                    if q in _subscribers:
                        _subscribers.remove(q)
            return

        rel = "index.html" if path == "/" else path.lstrip("/")
        target = (UI_DIR / rel).resolve()
        if not str(target).startswith(str(UI_DIR.resolve())) or not target.is_file():
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        ctype = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
        data = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        try:
            if path == "/api/install_apk":
                serial = str(self.headers.get("X-Serial", "")).strip()
                fname = pathlib.Path(str(self.headers.get("X-Filename", "custom.apk"))).name
                ln = int(self.headers.get("Content-Length", "0") or 0)
                if not serial or ln <= 0:
                    raise RuntimeError("Missing device serial or APK payload.")
                apk_path = CFG.work_dir / fname
                apk_path.write_bytes(self.rfile.read(ln))
                def _do_install():
                    emit_log(f"Installing {fname} on {serial}...")
                    rc, out, err = run(["adb", "-s", serial, "install", "-r", "-d", "-g", str(apk_path)], timeout=180)
                    apk_path.unlink(missing_ok=True)
                    if rc != 0:
                        raise RuntimeError(err or out or f"adb install failed (rc={rc})")
                    emit_log(out or f"Installed {fname}")
                    return {"status": "ok", "file": fname}
                _run_bg(f"Install {fname}", _do_install)
                return self._send_json(200, {"started": True})

            body = self._read_json()
            if path == "/api/connect":
                ip = str(body.get("ip", "")).strip()
                ok, msg = adb_connect(ip)
                emit_log(f"adb connect {ip} -> {msg}")
                return self._send_json(200, {"ok": ok, "message": msg})
            if path == "/api/probe":
                serial = str(body.get("serial", "")).strip()
                return self._send_json(200, probe_device(serial))
            if path == "/api/acs/start":
                res = ACS.start(
                    series=str(body.get("series", "JMS")),
                    pc_ip=str(body.get("pc_ip", "192.168.10.1")),
                    stb_ip=str(body.get("stb_ip", "192.168.10.2")),
                )
                return self._send_json(200, res)
            if path == "/api/acs/stop":
                return self._send_json(200, ACS.stop())
            if path == "/api/stage1":
                serial = str(body.get("serial", "")).strip()
                force_asb = bool(body.get("force_asb", False))
                _run_bg("Stage 1", lambda: stage1_unlock_and_permissive(CFG, serial, force_asb, emit_log))
                return self._send_json(200, {"started": True})
            if path == "/api/stage2":
                serial = str(body.get("serial", "")).strip()
                _run_bg("Stage 2", lambda: stage2_backup_boot(CFG, serial, emit_log))
                return self._send_json(200, {"started": True})
            if path == "/api/stage3":
                serial = str(body.get("serial", "")).strip()
                _run_bg("Stage 3", lambda: stage3_patch_and_flash_magisk(CFG, serial, emit_log))
                return self._send_json(200, {"started": True})
            if path == "/api/stage4":
                serial = str(body.get("serial", "")).strip()
                mods = body.get("modules", None)
                _run_bg("Stage 4", lambda: stage4_install_modules(CFG, serial, mods, emit_log))
                return self._send_json(200, {"started": True})
            if path == "/api/recover/disable_modules":
                serial = str(body.get("serial", "")).strip()
                _run_bg("Disable Modules", lambda: disable_all_modules(serial, emit_log))
                return self._send_json(200, {"started": True})
            if path == "/api/recover/restore_boot":
                serial = str(body.get("serial", "")).strip()
                _run_bg("Restore Stock Boot", lambda: restore_stock_boot(CFG, serial, emit_log))
                return self._send_json(200, {"started": True})
            if path == "/api/reboot":
                serial = str(body.get("serial", "")).strip()
                mode = str(body.get("mode", "normal")).strip().lower()
                if not serial:
                    raise RuntimeError("Select a device first.")
                if mode not in ("normal", "recovery", "fastboot", "bootloader"):
                    raise RuntimeError(f"Invalid reboot mode: {mode}")
                _, fb_out, _ = run(["fastboot", "devices"], timeout=5)
                fb_serials = {ln.split()[0] for ln in fb_out.splitlines() if ln.strip()}
                tool = "fastboot" if serial in fb_serials else "adb"
                cmd = [tool, "-s", serial, "reboot"] if mode == "normal" else [tool, "-s", serial, "reboot", mode]
                emit_log(f"Reboot ({mode}) via {tool}: {' '.join(cmd)}")
                rc, out, err = run(cmd, timeout=20)
                if rc != 0:
                    raise RuntimeError(err or out or f"{tool} reboot failed (rc={rc})")
                return self._send_json(200, {"ok": True, "message": out or "OK"})
            return self._send_json(404, {"error": "Unknown endpoint"})
        except Exception as e:
            return self._send_json(400, {"error": str(e)})


class ReusableServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    allow_reuse_address = True
    daemon_threads = True


if __name__ == "__main__":
    srv = ReusableServer(("127.0.0.1", 8766), Handler)
    emit_log("OpenJioSTB-Systemless ready at http://127.0.0.1:8766")
    srv.serve_forever()
