#!/usr/bin/env python3
"""Telegram bot for portfolio alerts.

The token is read from the environment variable TELEGRAM_BOT_TOKEN, never from a file
and never printed. Chat id and the last processed update are kept in
/mnt/project-files/app-data/telegram_state.json.

Usage (run with: cd /mnt/project-files/app-data/lib && python3 -I tg.py <command> ...):
  setup                 Find the chat where the user pressed Start, save its chat id, send a welcome.
  send TEXT [--done ID] [--silent]  Send TEXT (HTML allowed: <b>, <i>). With --done ID, add the buttons
                        "✅ בוצע" / "❌ לא בוצע" whose replies come back from `poll` with that ID
                        (use the pulse/calTask doc id, e.g. --done pulses/S2). --silent delivers
                        without a sound or banner (for the daily digest).
  poll                  Read new button presses and text messages from the user. Prints JSON:
                        {"presses":[{"id":..,"answer":"done"|"notdone","read_at":..,"msg_sent":..}] (last tap per id),
                         "messages":[{"text":..,"at":..}]}. Each press is acknowledged in Telegram
                        and the button message is marked. Only the saved chat is accepted.
  test                  Send a test message.
Exit code 2 = no token in the environment; 3 = no chat yet (run setup after the user presses Start).
"""
import json, os, ssl, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone

STATE = "/mnt/project-files/app-data/telegram_state.json"
API = "https://api.telegram.org/bot{tok}/{method}"


def _ctx():
    ca = os.path.expanduser("~/.ccr/ca-bundle.crt")
    return ssl.create_default_context(cafile=ca) if os.path.exists(ca) else ssl.create_default_context()


def call(method, **params):
    tok = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not tok:
        print(json.dumps({"ok": False, "error": "TELEGRAM_BOT_TOKEN is not set"})); sys.exit(2)
    data = json.dumps(params).encode()
    req = urllib.request.Request(API.format(tok=tok, method=method), data=data,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30, context=_ctx()) as r:
            out = json.load(r)
    except urllib.error.HTTPError as e:
        out = json.loads(e.read() or b"{}") or {"ok": False}
        out.setdefault("error_code", e.code)
    except Exception as e:  # network: never echo the URL (it holds the token)
        out = {"ok": False, "error": type(e).__name__}
    return out


def load():
    try:
        with open(STATE) as f:
            return json.load(f)
    except Exception:
        return {}


def save(st):
    tmp = STATE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(st, f, ensure_ascii=False, indent=1)
    os.replace(tmp, STATE)


def need_chat(st):
    if not st.get("chat_id"):
        print(json.dumps({"ok": False, "error": "no chat yet: the user must press Start, then run setup"})); sys.exit(3)
    return st["chat_id"]


def send(text, done=None, silent=False):
    st = load(); chat = need_chat(st)
    p = {"chat_id": chat, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True}
    if silent:
        p["disable_notification"] = True
    if done:
        p["reply_markup"] = {"inline_keyboard": [[{"text": "✅ בוצע", "callback_data": ("d|" + done)[:64]},
                                                 {"text": "❌ לא בוצע", "callback_data": ("n|" + done)[:64]}]]}
    r = call("sendMessage", **p)
    if not r.get("ok") and p.get("parse_mode"):  # bad HTML: resend as plain text
        p.pop("parse_mode"); r = call("sendMessage", **p)
    print(json.dumps({"ok": bool(r.get("ok")), "message_id": (r.get("result") or {}).get("message_id"),
                      "error": r.get("description")}, ensure_ascii=False))
    return r


def updates(st):
    r = call("getUpdates", offset=int(st.get("last_update", 0)) + 1, timeout=0,
             allowed_updates=["message", "callback_query"])
    return r.get("result") or [] if r.get("ok") else []


def setup():
    st = load()
    for u in updates(st):
        st["last_update"] = max(int(st.get("last_update", 0)), u["update_id"])
        m = u.get("message") or {}
        if m.get("chat", {}).get("type") == "private" and (m.get("text") or "").startswith("/start"):
            st["chat_id"] = m["chat"]["id"]
    save(st)
    if not st.get("chat_id"):
        print(json.dumps({"ok": False, "error": "no /start found yet"})); sys.exit(3)
    send("שלום 👋\nהבוט של <b>התיק שלי</b> מחובר. מכאן יגיעו ההתראות הדחופות, ועל הוראות קנייה או מכירה יופיעו כפתורי ✅ בוצע / ❌ לא בוצע.")


def poll():
    st = load(); chat = need_chat(st)
    out = {"presses": [], "messages": []}
    for u in updates(st):
        st["last_update"] = max(int(st.get("last_update", 0)), u["update_id"])
        cq = u.get("callback_query")
        if cq:
            msg = cq.get("message") or {}
            if msg.get("chat", {}).get("id") != chat:
                continue
            kind, _, ref = (cq.get("data") or "").partition("|")
            ans = "done" if kind == "d" else "notdone"
            at = datetime.fromtimestamp(msg.get("date", time.time()), timezone.utc).isoformat()
            out["presses"].append({"id": ref, "answer": ans, "read_at": datetime.now(timezone.utc).isoformat(), "msg_sent": at})
            call("answerCallbackQuery", callback_query_id=cq["id"], text="נרשם, תודה")
            mark = "\n\n— סומן: ✅ בוצע" if ans == "done" else "\n\n— סומן: ❌ לא בוצע"
            call("editMessageText", chat_id=chat, message_id=msg.get("message_id"),
                 text=(msg.get("text") or "")[:4000] + mark)
            continue
        m = u.get("message") or {}
        if m.get("chat", {}).get("id") == chat and m.get("text") and not m["text"].startswith("/start"):
            out["messages"].append({"text": m["text"], "at": datetime.fromtimestamp(m["date"], timezone.utc).isoformat()})
    save(st)
    last = {}
    for pr in out["presses"]:  # several taps on one message: the last one counts
        last[pr["id"]] = pr
    out["presses"] = list(last.values())
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] not in ("setup", "send", "poll", "test"):
        print(__doc__); sys.exit(1)
    if a[0] == "setup": setup()
    elif a[0] == "poll": poll()
    elif a[0] == "test": send("🔔 בדיקה: הבוט של התיק עובד.")
    else:
        done, silent = None, "--silent" in a
        a = [x for x in a if x != "--silent"]
        if "--done" in a:
            i = a.index("--done"); done = a[i + 1]; a = a[:i] + a[i + 2:]
        send(" ".join(a[1:]).replace("\\n", "\n"), done, silent)
