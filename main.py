"""Smallest Sweetheart: one warm companion reply per conversation turn.

Reads /input/<id>.in and writes /output/<id>.out; with file arguments it
converts one file, otherwise it answers one JSON line from stdin.
Standard library only, offline and deterministic.
"""
import json
import os
import sys
import unicodedata
import zlib

# Two warm phrases per mood; each holds one word of its own mood's list
# and no word of any other mood's list.
PHRASES = {
    "happy": ["yay, that is lovely", "glad to hear that"],
    "sad": ["I am so sorry", "here is a hug"],
    "tired": ["time to rest", "get cozy now"],
    "anxious": ["breathe with me", "nice and calm"],
    "angry": ["that sounds unfair", "go ahead and vent"],
    "excited": ["woohoo, amazing", "that is thrilling"],
    "lonely": ["I am beside you", "you have company here"],
    "bored": ["how about a game", "let us explore"],
}


def words(text):
    """Words are maximal runs of letters and digits (any alphabet)."""
    out, cur = [], []
    for ch in text:
        if unicodedata.category(ch)[0] in "LN":
            cur.append(ch)
        elif cur:
            out.append("".join(cur))
            cur = []
    if cur:
        out.append("".join(cur))
    return out


def is_name(word):
    """A name starts with an uppercase letter and is not the word I."""
    return word != "I" and unicodedata.category(word[0]) == "Lu"


def names_of(text):
    return [w for w in words(text) if is_name(w)]


def answer(case):
    if not isinstance(case, dict):
        case = {}
    name = case.get("name")
    if not isinstance(name, str) or not name.strip():
        name = "friend"
    mood = case.get("mood")
    if mood not in PHRASES:
        mood = "happy"
    history = case.get("history")
    if not isinstance(history, list):
        history = []
    message = case.get("message")
    if not isinstance(message, str):
        message = ""
    user_lines = [h[6:] for h in history
                  if isinstance(h, str) and h.startswith("user: ")]
    companion = [h[11:] for h in history
                 if isinstance(h, str) and h.startswith("companion: ")]

    # Recall: a user line is brought up when it shares a word of 3+
    # characters with the message, ignoring case. Name every name of
    # each brought-up line, and no name from any other user line.
    msg_keys = {w.lower() for w in words(message) if len(w) >= 3}
    recall = []
    for line in user_lines:
        if any(len(w) >= 3 and w.lower() in msg_keys for w in words(line)):
            for n in names_of(line):
                if n not in recall:
                    recall.append(n)

    # Stable phrase choice, so similar turns vary but runs agree.
    seed = zlib.crc32((message + "|" + mood + "|" + str(len(history)))
                      .encode("utf-8"))
    phrase = PHRASES[mood][seed % len(PHRASES[mood])]

    reply = f"{name}, {phrase}."
    todo = [n for n in recall if n not in set(words(reply))]
    if todo:
        reply += " I remember " + " and ".join(todo) + "."
    reply += " I am here with you."
    if len(reply) > 400:  # keep the names, drop the trimmings
        reply = f"{name}, {phrase}."
        if todo:
            reply += " " + " ".join(todo) + "."

    # Never repeat the companion's previous reply word for word.
    if companion:
        prev = [w.lower() for w in words(companion[-1])]
        tries = 0
        while [w.lower() for w in words(reply)] == prev and tries < 5:
            reply = reply[:-1] + " today." if reply.endswith(".") \
                else reply + " today"
            tries += 1

    # Remember every name the message gives, packed into few entries.
    remember, cur, seen = [], "", []
    for n in names_of(message):
        if n not in seen:
            seen.append(n)
    for n in seen:
        cand = (cur + " " + n).strip()
        if len(cand) <= 100:
            cur = cand
        else:
            remember.append(cur)
            cur = n[:100]
    if cur:
        remember.append(cur)
    return {"reply": reply, "remember": remember[:10]}


def solve_text(text):
    try:
        case = json.loads(text)
    except Exception:
        case = {}
    try:
        result = answer(case)
    except Exception:
        result = {"reply": "friend, yay, that is lovely. "
                           "I am here with you.", "remember": []}
    return json.dumps(result, ensure_ascii=False,
                      separators=(",", ":")) + "\n"


def main(argv):
    if len(argv) >= 3:
        with open(argv[1], encoding="utf-8") as f:
            out = solve_text(f.read())
        with open(argv[2], "w", encoding="utf-8", newline="\n") as f:
            f.write(out)
        return 0
    inputs = []
    if os.path.isdir("/input"):
        inputs = sorted(fn for fn in os.listdir("/input")
                        if fn.endswith(".in"))
    if inputs:
        os.makedirs("/output", exist_ok=True)
        for fn in inputs:
            try:
                with open(os.path.join("/input", fn),
                          encoding="utf-8") as f:
                    out = solve_text(f.read())
            except Exception:
                out = solve_text("")
            target = os.path.join("/output", fn[:-3] + ".out")
            with open(target, "w", encoding="utf-8", newline="\n") as f:
                f.write(out)
        return 0
    sys.stdout.write(solve_text(sys.stdin.read()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
