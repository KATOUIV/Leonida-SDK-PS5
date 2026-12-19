"""Read the public motion directory. Host implementation details stay outside this tree."""
import re
from registry import ROOT, load

ALIASES = {"GET_ENTITY_ANIM_CURRENT_TIME", "IS_ENTITY_PLAYING_ANIM"}


def motion_directory(data):
    record = load(ROOT/"spec/motion-catalog.json")
    if (type(record) is not dict or set(record) != {"assets", "aliases"}
            or type(record["assets"]) is not list or type(record["aliases"]) is not list):
        raise ValueError("invalid motion catalog")
    assets, aliases = {}, {}
    for item in record["assets"]:
        if (type(item) is not dict or set(item) != {"kind", "id", "label", "tags"}
                or item["kind"] != "animation" or type(item["id"]) is not str
                or not re.fullmatch(r"(fitness|gesture|dance)(?:\.[a-z]+)+", item["id"])
                or len(item["id"]) > 96 or item["id"] in assets
                or type(item["label"]) is not str or not re.fullmatch(r"[a-zA-Z][a-zA-Z -]{0,47}", item["label"])
                or item["tags"] != [item["id"].partition(".")[0], "fullBody"]):
            raise ValueError("invalid or duplicate motion entry")
        assets[item["id"]] = item
    if len(assets) != 40 or list(assets) != sorted(assets):
        raise ValueError("expected 40 sorted motion IDs")
    op = data["operations"]["Animation.current"]
    for entry in record["aliases"]:
        name = entry.get("name") if type(entry) is dict else None
        if (type(name) is not str or name not in ALIASES or name in aliases
                or entry != dict(name=name, operation="Animation.current", capability=op["capability"],
                                 since=data["profile"]["version"])):
            raise ValueError("invalid motion alias")
        aliases[name] = entry
    if set(aliases) != ALIASES:
        raise ValueError("incomplete motion aliases")
    return list(assets.values()), aliases
