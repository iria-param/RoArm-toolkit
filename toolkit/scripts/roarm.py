"""RoArm-M2 toolkit: guarded XYZ and trajectory control over Wi-Fi.

Python 3.8+, standard library only (the arm's Wi-Fi has no internet).
Units: millimetres, mm/s. Origin = shoulder joint. +x forward, +y left, +z up.

    from roarm import connect
    arm = connect("sim")                      # practise without the arm
    arm = connect("192.168.4.1")              # laptop joined to the arm's Wi-Fi
    arm = connect("http://HUB_IP:8000", code="1234")   # through the event hub
"""
import contextlib, json, math, os, sys, threading, time, urllib.error, urllib.parse, urllib.request

CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config.json")

# --- geometry, copied from Waveshare firmware (RoArm-M2_config.h) -------------
L2A, L2B, L3A, L3B = 236.82, 30.00, 280.15, 1.73
L2, T2 = math.hypot(L2A, L2B), math.atan2(L2B, L2A)
L3, T3 = math.hypot(L3A, L3B), math.atan2(L3B, L3A)
HOME = (310.0, 0.0, 235.0)
GRIP_OPEN, GRIP_CLOSED = 1.60, 3.14          # radians
STEP_MM, TICK_S = 3.0, 0.025                  # streaming step and pace


class SafetyError(Exception):
    """The move was refused. Nothing was sent to the arm."""


class ArmError(Exception):
    """The arm or hub could not be reached, or replied with something unexpected."""


def inverse(x, y, z):
    """Joint angles (base, shoulder, elbow) for a tip position, or None."""
    r = math.hypot(x, y)
    d = math.hypot(r, z)
    if d < 1e-6:
        return None
    a = (L2 * L2 + d * d - L3 * L3) / (2 * L2 * d)
    b = (L3 * L3 + d * d - L2 * L2) / (2 * d * L3)
    if abs(a) > 1 or abs(b) > 1:
        return None
    psi = math.acos(a) + T2
    shoulder = math.pi / 2 - math.atan2(z, r) - psi
    elbow = psi + math.acos(b) - T3
    return math.atan2(y, x), shoulder, elbow


def elbow_height(shoulder):
    return L2 * math.cos(shoulder + T2)


def load_config(path=None):
    with open(path or CONFIG_PATH) as f:
        return json.load(f)


class Guard:
    """Every point of every path goes through check() before anything moves."""

    def __init__(self, cfg):
        self.cfg = cfg

    @property
    def floor(self):
        c = self.cfg
        base = (c["uncalibrated_floor_z"] if c["table_z"] is None
                else c["table_z"] + c["clearance_mm"])
        return base + c["tool_drop_mm"]

    def problem(self, x, y, z):
        c = self.cfg
        if not all(math.isfinite(v) for v in (x, y, z)):
            return "not a number"
        if z < self.floor:
            return "too low: z=%.0f, floor is %.0f (table protection)" % (z, self.floor)
        if z > c["z_max"]:
            return "too high: z=%.0f, limit %.0f" % (z, c["z_max"])
        r = math.hypot(x, y)
        if not c["radius_min"] <= r <= c["radius_max"]:
            return "distance from base %.0f is outside %s-%s" % (r, c["radius_min"], c["radius_max"])
        ang = math.degrees(math.atan2(y, x))
        lo, hi = c["base_angle_deg"]
        if not lo <= ang <= hi:
            return "base angle %.0f deg is outside %s to %s" % (ang, lo, hi)
        for b in c["keep_out"]:
            if all(b[k][0] <= v <= b[k][1] for k, v in zip("xyz", (x, y, z))):
                return "inside keep-out box '%s'" % b.get("name", "unnamed")
        j = inverse(x, y, z)
        if j is None:
            return "out of reach"
        _, s, e = j
        if not -math.pi / 2 <= s <= math.pi / 2:
            return "shoulder joint limit"
        if not -0.78 <= e <= 3.13:
            return "elbow joint limit"
        if c["table_z"] is not None and elbow_height(s) < c["table_z"] + c["clearance_mm"]:
            return "elbow would come too close to the table"
        return None

    def check_path(self, start, points):
        """Sample straight segments from start through points. Raise if any sample is bad.

        If the arm is already outside the limits (pushed by hand, sagging), it may
        leave that area only without going any lower than where it is now.
        """
        samples, prev = [], start
        for n, p in enumerate(points, 1):
            why = self.problem(*p)
            if why:
                raise SafetyError("point %d %s: %s" % (n, _fmt(p), why))
            count = max(1, int(math.ceil(math.dist(prev, p) / STEP_MM)))
            for i in range(1, count + 1):
                samples.append((n, tuple(a + (b - a) * i / count for a, b in zip(prev, p))))
            prev = p
        escaping = self.problem(*start) is not None
        for n, q in samples:
            why = self.problem(*q)
            if why is None:
                escaping = False
            elif not (escaping and q[2] >= start[2] - 0.5 and inverse(*q)):
                raise SafetyError("path to point %d passes through %s: %s. "
                                  "Add a waypoint to go around or over." % (n, _fmt(q), why))
        return [q for _, q in samples]


def _fmt(p):
    return "(%.0f, %.0f, %.0f)" % tuple(p)


class HttpLink:
    """Talks to the arm. Only well-formed JSON is ever sent: the firmware reads a
    broken command as T:0, which releases all motors and drops the arm."""

    def __init__(self, ip):
        self.url = "http://%s/js?json=" % ip.replace("http://", "").strip("/")

    def send(self, cmd):
        text = json.dumps(cmd, separators=(",", ":"), allow_nan=False)
        try:
            with urllib.request.urlopen(self.url + urllib.parse.quote(text), timeout=4) as r:
                body = r.read().decode("utf-8", "replace")
        except (urllib.error.URLError, OSError) as e:
            raise ArmError("Cannot reach the arm. Are you on its Wi-Fi? (%s)" % e)
        try:
            return json.loads(body)
        except ValueError:
            return {}


class SimLink:
    """A pretend arm, for developing without hardware."""

    def __init__(self):
        self.pos, self.grip, self.log = HOME, GRIP_CLOSED, []

    def send(self, cmd):
        self.log.append(cmd)
        if cmd["T"] == 105:
            x, y, z = self.pos
            return {"T": 1051, "x": x, "y": y, "z": z, "t": self.grip}
        if cmd["T"] == 1041:
            self.pos, self.grip = (cmd["x"], cmd["y"], cmd["z"]), cmd["t"]
        if cmd["T"] == 106:
            self.grip = cmd["cmd"]
        return {}


class Arm:
    """Guarded control of one arm. All motion is streamed as small steps, so
    stop() takes effect at once and the arm stays powered where it is."""

    def __init__(self, link, cfg=None, realtime=True):
        self.link, self.guard = link, Guard(cfg or load_config())
        self.realtime = realtime
        self._stop, self._moving = threading.Event(), threading.RLock()
        self._depth = 0
        self._io = threading.Lock()
        self._grip = None

    def _send(self, cmd):
        with self._io:                      # the arm handles one request at a time
            return self.link.send(cmd)

    @contextlib.contextmanager
    def _job(self):
        """One user's move at a time; a multi-step job keeps the arm until it ends."""
        if not self._moving.acquire(blocking=False):
            raise ArmError("The arm is busy with another move.")
        if self._depth == 0:
            self._stop.clear()
        self._depth += 1
        try:
            yield
        finally:
            self._depth -= 1
            self._moving.release()

    def position(self):
        fb = self._send({"T": 105})
        try:
            p = {k: float(fb[k]) for k in ("x", "y", "z", "t")}
        except (KeyError, TypeError, ValueError):
            raise ArmError("No position feedback (is this a RoArm-M2?): %r" % fb)
        return {"x": p["x"], "y": p["y"], "z": p["z"], "grip": p["t"]}

    def path(self, points, speed=None):
        """Trajectory: straight lines through a list of (x, y, z). All-or-nothing check."""
        c = self.guard.cfg
        points = [tuple(float(v) for v in p) for p in points]
        speed = float(c["default_speed"] if speed is None else speed)
        if not points or any(len(p) != 3 for p in points):
            raise SafetyError("points must be a non-empty list of (x, y, z)")
        if not speed > 0:
            raise SafetyError("speed must be above 0")
        speed = min(speed, c["max_speed"])
        with self._job():
            now = self.position()
            if self._grip is None:
                self._grip = min(max(now["grip"], GRIP_OPEN), GRIP_CLOSED)
            prev = (now["x"], now["y"], now["z"])
            for q in self.guard.check_path(prev, points):
                if self._stop.is_set():
                    return "stopped"
                t0 = time.monotonic()
                self._send({"T": 1041, "x": round(q[0], 1), "y": round(q[1], 1),
                            "z": round(q[2], 1), "t": round(self._grip, 2)})
                if self.realtime:
                    # never catch up after a slow reply: that would speed the arm up
                    wait = max(math.dist(prev, q) / speed, TICK_S)
                    time.sleep(max(0.0, wait - (time.monotonic() - t0)))
                prev = q
            return "done"

    def check(self, points):
        """Would this trajectory be allowed from here? Raises SafetyError if not. Moves nothing."""
        p = self.position()
        self.guard.check_path((p["x"], p["y"], p["z"]), [tuple(map(float, q)) for q in points])
        return "ok"

    def limits(self):
        """The safety limits in force (read only)."""
        return dict(self.guard.cfg, floor=self.guard.floor)

    def move(self, x, y, z, speed=None):
        """Straight line to one XYZ point."""
        return self.path([(x, y, z)], speed)

    def jog(self, dx=0, dy=0, dz=0, speed=None):
        p = self.position()
        return self.move(p["x"] + dx, p["y"] + dy, p["z"] + dz, speed)

    def home(self, speed=None):
        return self.path([HOME], speed)

    def circle(self, center, radius, plane="xy", speed=None, turns=1):
        """Circle in the 'xy' (flat), 'xz' or 'yz' (upright) plane."""
        if plane not in ("xy", "xz", "yz"):
            raise SafetyError("plane must be xy, xz or yz")
        if not (0 < radius <= 250 and 0 < turns <= 10):
            raise SafetyError("radius must be 0-250 mm and turns 0-10")
        i, j = ("xyz".index(a) for a in plane)
        n = max(24, int(2 * math.pi * radius / STEP_MM))
        pts = []
        for k in range(int(n * turns) + 1):
            a = 2 * math.pi * k / n
            p = list(center)
            p[i] += radius * math.cos(a)
            p[j] += radius * math.sin(a)
            pts.append(p)
        return self.path(pts, speed)

    def pick_and_place(self, pick, place, lift=80, speed=None):
        """Go above, open, lower, close, lift, carry, lower, open, lift."""
        above = lambda p: (p[0], p[1], p[2] + lift)
        for p in (pick, place, above(pick), above(place)):     # refuse before starting
            why = self.guard.problem(*p)
            if why:
                raise SafetyError("%s: %s" % (_fmt(p), why))
        steps = [lambda: self.path([above(pick)], speed), self.open,
                 lambda: self.path([pick], speed), self.close,
                 lambda: self.path([above(pick), above(place), place], speed), self.open,
                 lambda: self.path([above(place)], speed)]
        with self._job():
            for step in steps:
                if step() == "stopped" or self._stop.is_set():
                    return "stopped"
        return "done"

    def gripper(self, amount):
        """0 = closed, 1 = fully open."""
        amount = float(amount)
        if not 0 <= amount <= 1:
            raise SafetyError("gripper amount must be 0 to 1")
        with self._job():
            self._grip = GRIP_CLOSED - amount * (GRIP_CLOSED - GRIP_OPEN)
            self._send({"T": 106, "cmd": round(self._grip, 2), "spd": 800, "acc": 10})
            if self.realtime:
                time.sleep(0.8)
        return "done"

    def open(self):
        return self.gripper(1)

    def close(self):
        return self.gripper(0)

    def light(self, level):
        """LED, 0-255 (only if your arm has the LED fitted)."""
        self._send({"T": 114, "led": int(min(max(level, 0), 255))})
        return "done"

    def stop(self):
        """Freeze where it is. Motors stay powered, so nothing falls."""
        self._stop.set()
        return "stopped"


class HubArm:
    """Same methods as Arm, sent to the event hub (hub.py), which holds the limits."""

    def __init__(self, url, code=""):
        self.url, self.code = url.rstrip("/"), str(code)

    def _call(self, name, **args):
        req = urllib.request.Request(
            self.url + "/api/" + name, data=json.dumps(args).encode(),
            headers={"Content-Type": "application/json", "X-Event-Code": self.code})
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return json.load(r)["result"]
        except urllib.error.HTTPError as e:
            msg = json.load(e).get("error", str(e))
            raise (SafetyError if e.code == 422 else ArmError)(msg)
        except (urllib.error.URLError, OSError) as e:
            raise ArmError("Cannot reach the hub at %s (%s)" % (self.url, e))

    def position(self): return self._call("position")
    def check(self, points): return self._call("check", points=points)
    def limits(self): return self._call("limits")
    def path(self, points, speed=None): return self._call("path", points=points, speed=speed)
    def move(self, x, y, z, speed=None): return self._call("move", x=x, y=y, z=z, speed=speed)
    def jog(self, dx=0, dy=0, dz=0, speed=None): return self._call("jog", dx=dx, dy=dy, dz=dz, speed=speed)
    def home(self, speed=None): return self._call("home", speed=speed)
    def circle(self, center, radius, plane="xy", speed=None, turns=1):
        return self._call("circle", center=center, radius=radius, plane=plane, speed=speed, turns=turns)
    def pick_and_place(self, pick, place, lift=80, speed=None):
        return self._call("pick_and_place", pick=pick, place=place, lift=lift, speed=speed)
    def gripper(self, amount): return self._call("gripper", amount=amount)
    def open(self): return self.gripper(1)
    def close(self): return self.gripper(0)
    def light(self, level): return self._call("light", level=level)
    def stop(self): return self._call("stop")


def connect(target="sim", code="", config=None):
    if str(target).startswith("http://") and str(target).rstrip("/").count(":") == 2:
        return HubArm(target, code)
    if target == "sim":
        return Arm(SimLink(), load_config(config))
    return Arm(HttpLink(target), load_config(config))


def read_points(path):
    """CSV trajectory: one 'x,y,z' per line; header and # lines are skipped."""
    pts = []
    with open(path) as f:
        for line in f:
            parts = line.split("#")[0].strip().split(",")
            try:
                pts.append([float(v) for v in parts[:3]])
            except ValueError:
                continue
    return [p for p in pts if len(p) == 3]


def calibrate(arm, config=CONFIG_PATH):
    """Organiser only. Measure the table by resting the gripper tip on it."""
    print("The motors will RELEASE and the arm will drop.\nHOLD THE ARM with your hand now.")
    if input("Type HOLDING to continue: ").strip() != "HOLDING":
        return print("Cancelled.")
    arm._send({"T": 210, "cmd": 0})
    try:
        input("Guide the closed gripper tip until it just touches the table. Keep holding, press Enter. ")
        p = arm.position()
    finally:
        # hold exactly where it is (not the old target), then switch torque on
        now = arm.position()
        arm._send({"T": 1041, "x": round(now["x"], 1), "y": round(now["y"], 1),
                   "z": round(now["z"], 1), "t": round(now["grip"], 2)})
        arm._send({"T": 210, "cmd": 1})
    if not -250 < p["z"] < 0:
        return print("Reading z=%.0f does not look like the table. Nothing saved." % p["z"])
    cfg = load_config(config)
    cfg["table_z"] = round(p["z"], 1)
    with open(config, "w") as f:
        json.dump(cfg, f, indent=2)
    arm.guard.cfg = cfg
    print("Saved table_z=%.1f, floor is now %.1f" % (cfg["table_z"], arm.guard.floor))
    arm.jog(dz=cfg["clearance_mm"] + 60, speed=40)


USAGE = """python roarm.py TARGET COMMAND [numbers]
  TARGET: sim | 192.168.4.1 | http://HUB_IP:8000 (set ROARM_CODE for the hub)
  position | home | move X Y Z | jog DX DY DZ | path FILE.csv
  circle X Y Z RADIUS | open | close | light 0-255 | calibrate"""


def main(argv):
    if len(argv) < 2:
        sys.exit(USAGE)
    arm = connect(argv[0], os.environ.get("ROARM_CODE", ""))
    cmd, rest = argv[1], argv[2:]
    try:
        if cmd == "path":
            print(arm.path(read_points(rest[0])))
            return
        n = [float(v) for v in rest]
        if cmd == "calibrate":
            if not isinstance(arm, Arm) or argv[0] == "sim":
                sys.exit("Calibrate from a laptop connected directly to the arm.")
            calibrate(arm)
        elif cmd == "circle":
            print(arm.circle(n[:3], n[3]))
        elif cmd in ("position", "home", "move", "jog", "open", "close", "light"):
            print(getattr(arm, cmd)(*n))
        else:
            sys.exit(USAGE)
    except KeyboardInterrupt:
        arm.stop()
        print("\nStopped. The arm is holding its position.")
    except (SafetyError, ArmError) as e:
        sys.exit("Refused: %s" % e)


if __name__ == "__main__":
    main(sys.argv[1:])
