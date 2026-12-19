"""Confirm one-shot actions and the actual day/night dial drawn by Hourglass."""
import math


def verify_hourglass(trace):
    def check(value, problem):
        if not value:
            raise ValueError(f"Hourglass: {problem}")

    hint = "L1 + L2 + DOWN"
    states = [hint, "PENDING", "+1 HOUR", "+1 HOUR", hint, "CONFLICT", "CONFLICT",
              hint, "PENDING", "+1 HOUR", hint, "PENDING", "CONFLICT", "READ ONLY"]
    times = (["23:30:00"] * 2 + ["00:30:00"] * 2 + ["00:30:02"] * 3 +
             ["11:45:00"] * 2 + ["12:45:00"] + ["12:45:02"] * 4)
    check(len(trace["frames"]) == len(states), "frame count")
    for i, (frame, time, state) in enumerate(zip(trace["frames"], times, states)):
        cmds = frame["commands"]
        night = i < 7
        check(len(cmds) == (22 if night else 21) and not frame["hud"]["rejectedCalls"], f"budget {i}")
        labels = [c["text"] for c in cmds if c["op"] == "text"]
        check(labels == ["HOURGLASS", "NIGHT" if night else "DAY", time, state], f"labels {i}")
        dot, = (c for c in cmds if c.get("radius") == 7)
        rgb = tuple(dot["color"][k] for k in "rgb")
        check(rgb == ((181, 217, 250) if night else (255, 179, 76)), f"color {i}")
        hour, minute, _ = map(int, time.split(":"))
        angle = math.pi * (hour + minute / 60) / 12
        check(abs(dot["rect"]["x"] + 7 - (165 - 54 * math.sin(angle))) < .001 and
              abs(dot["rect"]["y"] + 7 - (150 + 54 * math.cos(angle))) < .001, f"dial {i}")
    events = trace["events"]
    actions = [e["data"] for e in events if e["kind"] == "gameplay"]
    check(actions == [{"operation": "World.advance", "effect": {"days": d, "seconds": 3600}}
                      for d in (1, 0)], "expected exactly two changes, one across midnight")
    done = [e["data"] for e in events if e["kind"] == "completion"]
    check([d["operation"] for d in done] == ["World.advance"] * 3 and
          [d["state"] for d in done] == ["succeeded", "succeeded", "failed"] and
          done[-1]["code"] == "CONFLICT", "unexpected completion")
    check(not any(e["kind"] in ("fault", "cleanupError") for e in events), "cleanup")
