"""Local, advisory checks for concrete objects, physical actions and framing.

This is a small phrase lexicon, not semantic understanding. Findings need visual
review; a clean report never replaces the props and stills contact sheets.
"""
from pathlib import Path
import re
import unicodedata

from .assets import collect_story_props, resolve_prop_source
from .render import load_project
from .timing import sentences
from .templates import _has_physical_motion


OBJECT_KEYWORDS = {
    "đồng hồ": {"clock", "wristwatch", "pocket_watch"},
    "clock": {"clock", "wristwatch", "pocket_watch"},
    "watch": {"clock", "wristwatch", "pocket_watch"},
    "montre": {"clock", "wristwatch", "pocket_watch"},
    "horloge": {"clock", "wristwatch", "pocket_watch"},
    "uhr": {"clock", "wristwatch", "pocket_watch"},
    "cà phê": {"coffee", "coffee_mug", "mug", "cup"},
    "ly": {"coffee", "coffee_mug", "mug", "cup"},
    "cốc": {"coffee", "coffee_mug", "mug", "cup"},
    "mug": {"coffee", "coffee_mug", "mug", "cup"},
    "cup": {"coffee", "coffee_mug", "mug", "cup"},
    "tasse": {"coffee", "coffee_mug", "mug", "cup"},
    "phong bì": {"envelope", "letter"}, "lá thư": {"envelope", "letter"},
    "bức thư": {"envelope", "letter"}, "envelope": {"envelope", "letter"},
    "letter": {"envelope", "letter"}, "lettre": {"envelope", "letter"},
    "brief": {"envelope", "letter"},
    "vé tàu": {"train_ticket", "ticket"}, "train ticket": {"train_ticket", "ticket"},
    "billet de train": {"train_ticket", "ticket"}, "fahrkarte": {"train_ticket", "ticket"},
    "xe buýt": {"bus", "vehicle"}, "bus": {"bus", "vehicle"},
    "xe đẩy": {"shopping_cart", "cart"}, "shopping cart": {"shopping_cart", "cart"},
    "chariot": {"shopping_cart", "cart"}, "einkaufswagen": {"shopping_cart", "cart"},
    "điện thoại": {"phone", "screen"}, "phone": {"phone", "screen"},
    "téléphone": {"phone", "screen"}, "telefon": {"phone", "screen"},
    "chìa khóa": {"blue_key", "key"}, "key": {"blue_key", "key"},
    "clé": {"blue_key", "key"}, "schlüssel": {"blue_key", "key"},
    "chiếc ô": {"umbrella"}, "cái ô": {"umbrella"}, "cây dù": {"umbrella"},
    "chiếc dù": {"umbrella"}, "cái dù": {"umbrella"}, "umbrella": {"umbrella"},
    "parapluie": {"umbrella"}, "regenschirm": {"umbrella"},
    "vali": {"suitcase"}, "va li": {"suitcase"}, "suitcase": {"suitcase"},
    "valise": {"suitcase"}, "koffer": {"suitcase"},
}
_ACTIONS = ("cầm", "trượt", "đổ", "rót", "ấn", "bấm", "mở", "kéo", "nhặt", "viết",
            "hold", "holds", "held", "slide", "slides", "slid", "pour", "pours", "spill", "spills",
            "press", "presses", "open", "opens", "opened", "pull", "pulled", "write", "wrote",
            "verse", "ouvre", "appuie", "schiebt", "öffnet", "gießt")


def _text(value):
    return " ".join(unicodedata.normalize("NFC", value).casefold().split())


def _contains(text, phrase):
    return re.search(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", text) is not None


def _drawn_objects(spec):
    """Coverage of known internal drawings, without requiring registry assets."""
    kind, action = spec.get("kind"), spec.get("action")
    names = set()
    if kind == "insert":
        if action in ("drawer_pull", "envelope", "note_read", "hand_write", "slot_drop"):
            names.add("envelope")
        elif action == "bench_work":
            names.add("clock" if spec.get("prop", "radio") == "clock" else "radio")
        elif action == "counter_item":
            names.add("envelope")
    if kind == "letter_scene" and action in (
        "drawer_drop", "drawer", "fall", "address", "stamp", "return", "mountain", "write", "open",
        "post", "receive", "handover", "vanish", "storm", "reply", "read",
    ):
        names.add("envelope")
    for inter in spec.get("interactions") or []:
        if inter.get("kind") in ("place", "handover"):
            name = inter.get("item") or "envelope"
            if name in ("envelope", "photo", "key", "book"):
                names.add(name)
        if inter.get("tool") in ("screwdriver", "cloth", "pen"):
            names.add(inter["tool"])
    if kind == "split":
        for key in ("left", "right", "top", "bottom"):
            if isinstance(spec.get(key), dict):
                names.update(_drawn_objects(spec[key]))
    return names


def audit_project(project_dir: str) -> dict:
    story, tl, _ = load_project(project_dir)
    script = Path(project_dir, "script.txt")
    spoken = sentences(script.read_text(encoding="utf-8")) if script.exists() else []
    report = dict(missing_props=[], noun_gaps=[], static_actions=[], monotony=[], summary={})
    refs = collect_story_props(story, tl.T)
    visible = [_drawn_objects(s["spec"]) for s in tl.shots]
    for entry in refs:
        name = entry["name"]
        try:
            kind, _ = resolve_prop_source(name, project_dir)
        except ValueError:
            kind = "missing"
        if kind == "missing":
            report["missing_props"].append(dict(name=name, shots=entry["shots"]))
        else:
            for k in entry["shots"]:
                visible[k].add(name)
    for i, shot in enumerate(tl.shots):
        text = _text(" ".join(spoken[si] if 0 <= si < len(spoken) else tl.S.get(si, {}).get("text", "")
                              for si in shot["sents"]))
        nearby = set().union(*visible[max(0, i - 1):i + 2])
        # Synonyms map to one group so a phrase does not produce duplicate gaps.
        seen = set()
        for phrase, names in OBJECT_KEYWORDS.items():
            group = frozenset(names)
            if group not in seen and _contains(text, phrase):
                seen.add(group)
                if not nearby.intersection(names):
                    report["noun_gaps"].append(dict(shot=i, phrase=phrase, expected=sorted(names)))
        spec = shot["spec"]
        kind = spec.get("kind", "wide")
        moving = kind in ("insert", "walk", "split") or (kind == "letter_scene" and spec.get("action")) or _has_physical_motion(spec)
        if kind == "pov" and spec.get("item"):
            moving = True
        if not moving:
            verb = next((v for v in _ACTIONS if _contains(text, v)), None)
            if verb:
                report["static_actions"].append(dict(shot=i, action=verb))
    report["monotony"] = [w for w in tl.warn if any(term in w for term in
        ("three consecutive", "two consecutive", "four consecutive"))]
    report["summary"] = dict(shots=len(tl.shots), props=len(refs),
        **{key: len(report[key]) for key in ("missing_props", "noun_gaps", "static_actions", "monotony")})
    return report
