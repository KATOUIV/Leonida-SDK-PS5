"""Assert both rows of Truce indicators as well as action completion and refusal."""


def verify_truce(trace):
    def check(value, problem):
        if not value:
            raise ValueError(f"Truce: {problem}")

    expected = [
        ("CAP OFF", 3, 5), ("CAP PENDING", 3, 5), ("CAP ON", 3, 0), ("CAP ON", 3, 0),
        ("CLEAR PENDING", 3, 0), ("CLEARED", 0, 0), ("CAP ON", 0, 0), ("RELEASED", 0, 0),
        ("RELEASED", 0, 5), ("CAP OFF", 4, 5), ("DENIED", 4, 5), ("CAP OFF", 4, 5),
        ("NOT_READY", 4, 5), ("CAP OFF", 4, 5), ("CAP PENDING", 4, 5), ("CAP ON", 4, 0),
        ("CAP OFF", 4, 4), ("CAP PENDING", 4, 4), ("CAP ON", 4, 0), ("UNAVAILABLE", 4, 4)]
    check(len(trace["frames"]) == len(expected), "wrong frame count")
    for index, (frame, (mode, level, maximum)) in enumerate(zip(trace["frames"], expected)):
        commands = frame["commands"]
        check(len(commands) == 23 and frame["hud"]["rejectedCalls"] == 0, f"frame {index} budget")
        labels = [c["text"] for c in commands if c["op"] == "text"]
        check(labels == ["TRUCE", mode, "WANTED", str(level), "LIMIT", str(maximum),
                         "L1 + R1", "TRIANGLE   CAP", "CIRCLE   CLEAR"], f"frame {index} labels")
        for i in range(6):
            for row, count, color in [(0, level, (255,180,101)), (1, maximum, (103,242,211))]:
                rect = commands[8 + 2*i + row]
                expected_color = color if i < count else (52,69,96)
                check(rect["op"] == "rect" and tuple(rect["color"][k] for k in "rgb") == expected_color,
                      f"frame {index}, row {row}, indicator {i}")
    cap, clear = "Player.limitWanted", "Player.clearPursuit"
    for kind in ("request", "completion"):
        events = [e["data"] for e in trace["events"] if e["kind"] == kind]
        check([d["operation"] for d in events] == [cap, clear, cap, cap], f"unexpected {kind}")
        if kind == "completion":
            check(all(d["state"] == "succeeded" for d in events), "action failed")
    check(not any(e["kind"] in ("fault", "cleanupError") for e in trace["events"]), "cleanup")
