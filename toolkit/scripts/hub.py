"""Event hub: one laptop holds the safety limits; everyone else uses a web page or API.

    python hub.py --arm 192.168.4.1 --code 1234     (--arm sim to rehearse)
"""
import argparse, json, os, socket, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from roarm import Arm, ArmError, SafetyError, HttpLink, SimLink, load_config

HERE = os.path.dirname(os.path.abspath(__file__))
ALLOWED = {"position", "path", "move", "jog", "home", "circle", "pick_and_place",
           "gripper", "light", "stop", "check", "limits"}          # no raw commands, no torque release


def make_server(arm, code, port=8000, host="0.0.0.0"):
    class Handler(BaseHTTPRequestHandler):
        def _reply(self, status, body, kind="application/json"):
            data = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path != "/":
                return self._reply(404, {"error": "not found"})
            with open(os.path.join(HERE, "pad.html"), "rb") as f:
                self._reply(200, f.read(), "text/html; charset=utf-8")

        def do_POST(self):
            name = self.path.replace("/api/", "", 1)
            try:
                size = int(self.headers.get("Content-Length", 0))
                if size > 200_000:
                    return self._reply(413, {"error": "request too large"})
                args = json.loads(self.rfile.read(size) or b"{}")
                # anyone may stop; everything else needs the event code
                if name != "stop" and self.headers.get("X-Event-Code", "") != code:
                    return self._reply(401, {"error": "wrong event code"})
                if name not in ALLOWED:
                    return self._reply(404, {"error": "unknown command"})
                if name not in ("position", "check", "limits"):
                    print(self.client_address[0], name, str(args)[:100])
                self._reply(200, {"result": getattr(arm, name)(**args)})
            except SafetyError as e:
                self._reply(422, {"error": str(e)})
            except ArmError as e:
                self._reply(409, {"error": str(e)})
            except (ValueError, TypeError, KeyError, IndexError) as e:
                self._reply(400, {"error": "bad request: %s" % e})

        def log_message(self, *a):
            pass

    return ThreadingHTTPServer((host, port), Handler)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", default="192.168.4.1", help="arm IP, or 'sim'")
    ap.add_argument("--code", required=True, help="event code participants must type")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--open", action="store_true", help="open the planner in this laptop's browser")
    a = ap.parse_args()
    arm = Arm(SimLink() if a.arm == "sim" else HttpLink(a.arm), load_config())
    server = make_server(arm, a.code, a.port)
    cfg = arm.guard.cfg
    if cfg["table_z"] is None:
        print("Table NOT calibrated: tip is kept above z=%.0f (shoulder height)." % arm.guard.floor)
    try:
        ip = socket.gethostbyname(socket.gethostname())
    except OSError:
        ip = "THIS-LAPTOP-IP"
    print("Hub ready. Participants open  http://%s:%d  (code %s)" % (ip, a.port, a.code))
    if a.open:
        webbrowser.open("http://localhost:%d/#%s" % (a.port, a.code))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        arm.stop()
