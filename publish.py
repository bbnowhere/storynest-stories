#!/usr/bin/env python3
"""
StoryNest story publisher.

  python3 publish.py check stories/my-story.json [more.json ...]   # validate only
  python3 publish.py publish stories/my-story.json                 # validate, bump version, update catalog.json
  python3 publish.py list                                          # show what's in catalog.json
  python3 publish.py unpublish my-story-id                         # remove from catalog (file is kept)

The validation rules mirror the app (storynest/src/lib/validate.ts), so a story
that passes here will be accepted by the app. No third-party packages needed.
"""
import datetime as _dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CATALOG = os.path.join(HERE, "catalog.json")
APP_EMOJI_MAP = os.path.join(HERE, "..", "storynest", "src", "content", "emojiAssets.ts")

# Keep in sync with storynest/src/components/scene/backgrounds.tsx
BACKGROUNDS = {
    "meadow", "path", "farm", "field", "forest", "camp", "night", "snow", "beach", "sea", "pond",
    "park", "city", "room", "kitchen", "cottage", "school", "clouds", "autumn", "orchard", "space", "moon", "mars",
}
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,63}$")
COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
SUFFIXES = ["", "s", "es", "ed", "d", "ing", "ly", "er", "est"]


def _s(v, mx=5000):
    return isinstance(v, str) and v.strip() != "" and len(v) <= mx


def _n(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def normalize(word):
    w = word.lower()
    w = re.sub(r"[’']s$", "", w)
    w = re.sub(r"[^a-z'’-]", "", w)
    return re.sub(r"^['’-]+|['’-]+$", "", w)


def word_in_text(word, pages):
    base = word.lower()
    stem = re.sub(r"y$", "i", re.sub(r"e$", "", base))
    for p in pages:
        for tok in p.get("text", "").split():
            c = normalize(tok)
            if any(c == base + s for s in SUFFIXES):
                return True
            if len(stem) >= 3 and any(s and c == stem + s for s in SUFFIXES):
                return True
    return False


def load_app_emoji():
    try:
        with open(APP_EMOJI_MAP, encoding="utf-8") as f:
            return set(json.loads('"' + m + '"') for m in re.findall(r'^\s*"((?:[^"\\]|\\.)*)":', f.read(), re.M))
    except OSError:
        return None


def validate_story(s):
    """Returns (errors, warnings)."""
    e, w = [], []
    if not isinstance(s, dict):
        return ["story must be a JSON object"], w
    if not (_s(s.get("id"), 64) and ID_RE.match(s["id"])):
        e.append("id: lowercase letters, digits and dashes only (e.g. 'brave-little-fox')")
    v = s.get("version")
    if not (isinstance(v, int) and not isinstance(v, bool) and v >= 1):
        e.append("version: whole number ≥ 1")
    if not _s(s.get("title"), 80):
        e.append("title: required, max 80 characters")
    if s.get("level") not in ("little", "big"):
        e.append('level: "little" or "big"')
    if not isinstance(s.get("premium"), bool):
        e.append("premium: true or false")
    if not (_s(s.get("coverColor"), 7) and COLOR_RE.match(s["coverColor"])):
        e.append('coverColor: like "#FFD6A5"')
    if "coverEmoji" in s and not _s(s.get("coverEmoji"), 16):
        e.append("coverEmoji: a single emoji")
    if s.get("language", "en-US") not in ("en-US", "en-GB"):
        e.append('language: "en-US" or "en-GB"')
    if not _s(s.get("moral"), 400):
        e.append('moral: required ("What did we learn? …")')
    elif not s["moral"].startswith("What did we learn?"):
        w.append('moral should start with "What did we learn?"')

    credits = s.get("credits")
    if not isinstance(credits, list):
        e.append("credits: must be a list (can be empty)")
    else:
        for i, c in enumerate(credits):
            if not (isinstance(c, dict) and _s(c.get("label"), 300)):
                e.append(f"credits[{i}].label: required")

    pages = s.get("pages")
    emoji_seen = set()
    if not (isinstance(pages, list) and 3 <= len(pages) <= 30):
        e.append("pages: 3–30 pages")
        pages = pages if isinstance(pages, list) else []
    for i, p in enumerate(pages):
        where = f"pages[{i}]"
        if not (isinstance(p, dict) and _s(p.get("text"), 1500)):
            e.append(f"{where}.text: required, max 1500 characters")
            continue
        if "chapter" in p and not _s(p["chapter"], 80):
            e.append(f"{where}.chapter: max 80 characters")
        ill = p.get("illustration")
        if not isinstance(ill, dict):
            e.append(f"{where}.illustration: required")
            continue
        if ill.get("type") == "image":
            url = ill.get("url")
            if not _s(url, 500):
                e.append(f"{where}.illustration.url: required")
            elif url.startswith("http://") or url.startswith("//") or ".." in url:
                e.append(f"{where}.illustration.url: use a path relative to your site, e.g. images/pic.png (or an https URL under STORY_BASE_URL)")
            elif url.startswith("https://"):
                w.append(f"{where}: absolute image URL must start with the app's STORY_BASE_URL or it will be rejected")
            elif not os.path.exists(os.path.join(HERE, url)):
                w.append(f"{where}: image file '{url}' not found in story-publisher/ — remember to add it")
        elif ill.get("type") == "scene":
            if ill.get("background") not in BACKGROUNDS:
                w.append(f"{where}: unknown background '{ill.get('background')}' (app will use 'meadow'). Options: {', '.join(sorted(BACKGROUNDS))}")
            els = ill.get("elements")
            if not (isinstance(els, list) and len(els) <= 6):
                e.append(f"{where}.illustration.elements: list of up to 6")
                continue
            for j, el in enumerate(els):
                if not (isinstance(el, dict) and _s(el.get("emoji"), 16) and _n(el.get("x")) and _n(el.get("y")) and _n(el.get("size"))):
                    e.append(f"{where}.elements[{j}]: needs emoji, x, y, size")
                    continue
                emoji_seen.add(el["emoji"].replace("️", ""))
                for k, lo, hi in (("x", 0, 1), ("y", 0, 1), ("size", 0.05, 0.8)):
                    if not lo <= el[k] <= hi:
                        w.append(f"{where}.elements[{j}].{k}={el[k]} will be clamped to {lo}–{hi}")
        else:
            e.append(f'{where}.illustration.type: "scene" or "image"')

    level = s.get("level")
    if level == "little":
        for i, p in enumerate(pages):
            parts = re.split(r"[.!?]+[\"”’)]*(?:\s+|$)", p.get("text", ""))
            n = sum(1 for x in parts if len(x.split()) >= 3)  # ignore "Too hot!"-style fragments
            if n > 4:
                w.append(f"pages[{i}]: Little Reader pages work best with 1–3 short sentences (found ~{n})")
        if not 5 <= len(pages) <= 12:
            w.append(f"Little Reader stories work best with 5–12 pages (found {len(pages)})")
    if level == "big" and not 8 <= len(pages) <= 15:
        w.append(f"Big Reader stories work best with 8–15 pages (found {len(pages)})")

    sw = s.get("starWords")
    if not (isinstance(sw, list) and len(sw) <= 10):
        e.append("starWords: list of up to 10")
        sw = []
    for i, x in enumerate(sw):
        if not (isinstance(x, dict) and all(_s(x.get(k), mx) for k, mx in (("word", 30), ("meaning", 200), ("example", 300), ("synonym", 60)))):
            e.append(f"starWords[{i}]: needs word, meaning, example, synonym")
            continue
        if re.search(r"\s", x["word"].strip()):
            e.append(f"starWords[{i}].word: must be a single word")
        elif not word_in_text(x["word"], pages):
            w.append(f"starWords[{i}] '{x['word']}' doesn't appear in the story text, so it can't be tapped")
    if level == "big" and not 5 <= len(sw) <= 8:
        w.append(f"Big Reader stories should have 5–8 Star Words (found {len(sw)})")

    quiz = s.get("quiz")
    if not (isinstance(quiz, list) and 1 <= len(quiz) <= 8):
        e.append("quiz: 1–8 questions")
        quiz = []
    for i, q in enumerate(quiz):
        if not isinstance(q, dict):
            e.append(f"quiz[{i}]: must be an object")
            continue
        if q.get("type") not in ("meaning", "fill", "picture"):
            e.append(f'quiz[{i}].type: "meaning", "fill" or "picture"')
        if not _s(q.get("prompt"), 300):
            e.append(f"quiz[{i}].prompt: required")
        ch = q.get("choices")
        if not (isinstance(ch, list) and 2 <= len(ch) <= 4 and all(isinstance(c, dict) and _s(c.get("text"), 120) for c in ch)):
            e.append(f"quiz[{i}].choices: 2–4 choices, each with text")
            continue
        a = q.get("answer")
        if not (isinstance(a, int) and not isinstance(a, bool) and 0 <= a < len(ch)):
            e.append(f"quiz[{i}].answer: index of the right choice (0 = first)")
        if q.get("type") == "fill" and "___" not in q.get("prompt", ""):
            w.append(f"quiz[{i}]: fill-in-the-blank prompts should contain ___")
        for c in ch:
            if c.get("emoji"):
                emoji_seen.add(c["emoji"].replace("️", ""))
    need = 3 if level == "little" else 5
    if len(quiz) < need:
        w.append(f"{'Little' if level == 'little' else 'Big'} Reader quizzes show {need} questions (found {len(quiz)})")

    if s.get("coverEmoji"):
        emoji_seen.add(s["coverEmoji"].replace("️", ""))
    bundled = load_app_emoji()
    if bundled is not None:
        missing = sorted(x for x in emoji_seen if x not in bundled)
        if missing:
            w.append("these emoji have no bundled Fluent art in the app yet and will show as system emoji: "
                     + " ".join(missing) + "  (fix: run `npm run sync-emoji` in storynest/ and ship an app update — optional)")
    return e, w


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def check_file(path, quiet=False):
    try:
        story = read_json(path)
    except (OSError, json.JSONDecodeError) as ex:
        print(f"✗ {path}: cannot read JSON — {ex}")
        return None
    errors, warnings = validate_story(story)
    name = os.path.relpath(path)
    if errors:
        print(f"✗ {name}")
        for x in errors:
            print(f"    error: {x}")
    elif not quiet:
        print(f"✓ {name}  ({story.get('level')}, {len(story.get('pages', []))} pages, v{story.get('version')})")
    for x in warnings:
        print(f"    warning: {x}")
    return None if errors else story


def load_catalog():
    if not os.path.exists(CATALOG):
        return {"schemaVersion": 1, "updated": "", "stories": []}
    return read_json(CATALOG)


def cmd_check(paths):
    if not paths:
        print("usage: publish.py check FILE.json [...]")
        return 2
    bad = sum(1 for p in paths if check_file(p) is None)
    print(f"\n{len(paths) - bad}/{len(paths)} valid")
    return 1 if bad else 0


def cmd_publish(paths):
    if len(paths) != 1:
        print("usage: publish.py publish stories/my-story.json")
        return 2
    path = os.path.abspath(paths[0])
    rel = os.path.relpath(path, HERE).replace(os.sep, "/")
    if rel.startswith(".."):
        print("✗ The story file must be inside the story-publisher folder (e.g. stories/my-story.json).")
        return 1
    story = check_file(path)
    if story is None:
        print("\nFix the errors above, then run publish again.")
        return 1

    catalog = load_catalog()
    entries = catalog.setdefault("stories", [])
    existing = next((x for x in entries if x["id"] == story["id"]), None)
    today = _dt.date.today().isoformat()
    if existing:
        new_version = max(story["version"], existing["version"] + 1)
        action = f"updated v{existing['version']} → v{new_version}"
    else:
        new_version = story["version"]
        action = f"added as v{new_version}"
    story["version"] = new_version
    write_json(path, story)

    entry = {
        "id": story["id"],
        "title": story["title"],
        "level": story["level"],
        "version": new_version,
        "premium": story["premium"],
        "coverColor": story["coverColor"],
        "url": rel,
        "publishedDate": existing["publishedDate"] if existing else today,
    }
    if story.get("coverEmoji"):
        entry["coverEmoji"] = story["coverEmoji"]
    if existing:
        entries[entries.index(existing)] = entry
    else:
        entries.append(entry)
    catalog["schemaVersion"] = 1
    catalog["updated"] = _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    write_json(CATALOG, catalog)

    print(f"\n★ “{story['title']}” {action} in catalog.json\n")
    print("Now push it to GitHub Pages:\n")
    print(f"  cd {HERE}")
    print(f"  git add catalog.json {rel}" + (" images/" if os.path.isdir(os.path.join(HERE, "images")) else ""))
    print(f'  git commit -m "Publish {story["id"]} v{new_version}"')
    print("  git push\n")
    print("GitHub Pages updates in about a minute. In the app: pull down on the bookshelf,")
    print("or Grown-ups → Stories & updates → Check for new stories.")
    return 0


def cmd_list(_):
    cat = load_catalog()
    if not cat.get("stories"):
        print("catalog.json is empty.")
        return 0
    for x in cat["stories"]:
        print(f"{x['id']:<32} v{x['version']:<3} {x['level']:<7} {'premium' if x['premium'] else 'free':<8} {x['publishedDate']}  {x['title']}")
    return 0


def cmd_unpublish(ids):
    if len(ids) != 1:
        print("usage: publish.py unpublish STORY_ID")
        return 2
    cat = load_catalog()
    before = len(cat.get("stories", []))
    cat["stories"] = [x for x in cat.get("stories", []) if x["id"] != ids[0]]
    if len(cat["stories"]) == before:
        print(f"'{ids[0]}' is not in catalog.json")
        return 1
    write_json(CATALOG, cat)
    print(f"Removed '{ids[0]}' from catalog.json (devices that already downloaded it keep their copy).")
    print('Then: git add catalog.json && git commit -m "Unpublish" && git push')
    return 0


def main(argv):
    if len(argv) < 2 or argv[1] not in ("check", "publish", "list", "unpublish"):
        print(__doc__)
        return 2
    return {"check": cmd_check, "publish": cmd_publish, "list": cmd_list, "unpublish": cmd_unpublish}[argv[1]](argv[2:])


if __name__ == "__main__":
    sys.exit(main(sys.argv))
