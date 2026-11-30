"""Genre templates and story-to-visual semantic lints for 2d-long-form."""
from __future__ import annotations

ALL_KINDS = {
    "wide", "dialogue", "walk", "medium", "closeup", "ots", "pov", "split",
    "floorplan", "ui_screen",
    "insert", "skyline", "crowd", "table", "map", "chart", "counter", "icon",
    "list", "versus", "title", "letter_scene",
}

TEMPLATES = {
    "legacy": {
        "allowed_kinds": None,  # allow all kinds for backwards compatibility
        "poplabels": True,
        "stamps": True,
        "check_actions": False,
    },
    "explainer": {
        "allowed_kinds": ALL_KINDS,
        "poplabels": True,
        "stamps": True,
        "check_actions": False,
    },
    "story": {
        "allowed_kinds": {
            "wide", "dialogue", "walk", "medium", "closeup",
            "ots", "pov", "split", "floorplan", "ui_screen", "insert", "skyline", "map", "title",
        },
        "poplabels": False,
        "stamps": False,
        "check_actions": True,
    },
    "essay": {
        "allowed_kinds": {
            "wide", "dialogue", "walk", "medium", "closeup",
            "ots", "pov", "split", "floorplan", "ui_screen", "insert", "skyline", "map", "title",
            "versus", "list", "icon",
        },
        "poplabels": False,
        "stamps": False,
        "check_actions": True,
    },
}

ACTION_WORDS = {
    # Vietnamese (accent-stripped via timing.norm)
    "keo", "roi", "dat", "dua", "tha", "viet", "mo", "ngoi", "sua", "cam", "nhat", "vuot", "bo", "dan",
    # English
    "pull", "pulled", "drop", "dropped", "place", "placed", "hand", "handed", "write", "wrote", "open", "opened", "sat", "sit", "fix", "fixing",
}


def template_name(story: dict) -> str:
    raw = story.get("template")
    if not raw:
        return "legacy"
    name = str(raw).strip().lower()
    if name not in TEMPLATES:
        raise SystemExit(f"unknown template '{raw}'. Choose from: {', '.join(k for k in TEMPLATES if k != 'legacy')}")
    return name


def template_spec(story: dict) -> dict:
    return TEMPLATES[template_name(story)]


def allow_poplabels(story: dict) -> bool:
    return bool(template_spec(story)["poplabels"])


def _has_physical_motion(spec: dict) -> bool:
    if spec.get("interactions"):
        return True
    if spec.get("beats"):
        return True
    for ch in spec.get("chars", []):
        if any(ch.get(k) for k in ("walk", "enter", "exit", "beats", "seat")) or ch.get("posture") in ("sit", "kneel") or ch.get("view") == "back":
            return True
    return False


def validate_timeline(tl) -> None:
    """Append template and action-alignment warnings to tl.warn."""
    tname = template_name(tl.story)
    if tname == "legacy":
        return
    cfg = TEMPLATES[tname]
    allowed = cfg["allowed_kinds"]
    for i, s in enumerate(tl.shots):
        spec = s["spec"]
        kind = spec.get("kind", "wide")
        if allowed is not None and kind not in allowed:
            tl.warn.append(
                f"shot {s['k']}: kind '{kind}' is discouraged in template '{tname}' "
                f"(use physical staging/insert instead of infographic kinds)"
            )
        if not cfg["poplabels"] and spec.get("labels") and not spec.get("allow_labels"):
            tl.warn.append(
                f"shot {s['k']}: poplabel in template '{tname}' is suppressed by default "
                f"(show diegetic text in world/insert or set allow_labels: true)"
            )
        if not cfg["stamps"] and spec.get("stamp"):
            tl.warn.append(
                f"shot {s['k']}: overlay stamp in template '{tname}' breaks cinema grammar "
                f"(use insert action='envelope' postmarks instead)"
            )
        if cfg["check_actions"] and kind in ("wide", "dialogue", "closeup") and not _has_physical_motion(spec):
            found = []
            for si in s["sents"]:
                if si not in tl.S:
                    continue
                for w in tl.S[si].get("words", []):
                    if w.get("n") in ACTION_WORDS:
                        found.append(w.get("w", w["n"]))
                        break
                if found:
                    break
            if found:
                tl.warn.append(
                    f"shot {s['k']}: sentence has physical action '{found[0]}' but shot is static "
                    f"(use 'insert', 'interactions', 'posture', or 'beats')"
                )
