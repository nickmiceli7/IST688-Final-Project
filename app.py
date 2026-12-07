"""Grubbz AI - Part D (Host): conversation and memory.

Run with:  streamlit run app.py

What the Host does
- Intake form and chat; follow-ups ("cheaper", "pickup", "vegetarian") reuse
  the stored request (short-term memory = recent messages + running summary).
- Calls Part B (find_restaurants) then Part C (check_candidates).
- Shows each result with dishes, prices, hours, menu date, inspection, one
  action link, and Part C's statements word for word.
- Sign-in with name + passcode and consent; saved profile (view and delete).
- Follow-up question about the last choice; report-a-problem form that writes
  reports.csv for the Auditor.

Needs OPENAI_API_KEY (Part B) and GOOGLE_PLACES_API_KEY (Part C) in the
environment or Streamlit secrets. Never commit keys.
Profiles are stored in profiles.json next to this file (not committed).
"""
import csv
import datetime
import hashlib
import hmac
import json
import os

import streamlit as st

HERE = os.path.dirname(os.path.abspath(__file__))
PROFILE_FILE = os.path.join(HERE, "profiles.json")
REPORTS_FILE = os.path.join(HERE, "reports.csv")


# ---------------------------------------------------------------
# Profile storage (local file; Supabase was planned but not built)
# ---------------------------------------------------------------
def _read_all() -> dict:
    if os.path.exists(PROFILE_FILE):
        with open(PROFILE_FILE) as f:
            return json.load(f)
    return {}


def _write_all(data: dict) -> None:
    with open(PROFILE_FILE, "w") as f:
        json.dump(data, f, indent=2)


def _hash(passcode: str, salt: bytes = None):
    salt = salt or os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", passcode.encode(), salt, 100_000)
    return salt.hex(), digest.hex()


def sign_in(name: str, passcode: str):
    """Returns (ok, message). Creates the account if the name is new."""
    data = _read_all()
    key = name.strip().lower()
    rec = data.get(key)
    if rec:
        if "salt" in rec:
            _, digest = _hash(passcode, bytes.fromhex(rec["salt"]))
            ok = hmac.compare_digest(digest, rec["passcode"])
        else:  # older accounts made before salting
            ok = rec["passcode"] == hashlib.sha256(passcode.encode()).hexdigest()
        return (True, "Welcome back.") if ok else (False, "Wrong passcode.")
    salt, digest = _hash(passcode)
    data[key] = {"salt": salt, "passcode": digest, "profile": {}}
    _write_all(data)
    return True, "New account created."


def load_profile(name: str) -> dict:
    return _read_all().get(name.strip().lower(), {}).get("profile", {})


def save_profile(name: str, profile: dict) -> None:
    data = _read_all()
    key = name.strip().lower()
    if key in data:
        data[key]["profile"] = profile
        _write_all(data)


def delete_profile(name: str) -> None:
    data = _read_all()
    data.pop(name.strip().lower(), None)
    _write_all(data)


# ---------------------------------------------------------------
# Search: Part B (Scout) then Part C (Checker)
# ---------------------------------------------------------------
def request_text(req: dict) -> str:
    """Turn the stored request into one sentence for the Scout."""
    parts = []
    if req.get("party"):
        parts.append(f"Party of {req['party']}")
    if req.get("when"):
        parts.append(str(req["when"]))
    if req.get("mode"):
        parts.append(str(req["mode"]))
    if req.get("budget"):
        parts.append(f"about ${req['budget']} each")
    for key in ("cuisine", "diet", "extra"):
        if req.get(key):
            parts.append(str(req[key]))
    return ", ".join(parts) or "dinner downtown"


def run_search(req: dict):
    """Returns (found, checked). Imports are lazy so a missing file or key
    shows a readable error in the chat instead of crashing the page."""
    from find_restaurants import find_restaurants
    from check_candidates import check_candidates

    budget = req.get("budget")
    found = find_restaurants(request_text(req), max_price=budget or None)
    checked = check_candidates(found, req)
    return found, checked


def _md(text) -> str:
    """Escape characters Streamlit would read as Markdown or math."""
    out = str(text)
    for ch in ("\\", "*", "_", "$", "`"):
        out = out.replace(ch, "\\" + ch)
    return out


def format_reply(found: dict, checked: dict):
    """Returns (markdown, picks). picks = [{"id", "name"}] for follow-ups."""
    picks = checked.get("restaurants", [])[:3]
    lines = []
    if not picks:
        lines.append("I couldn't find a match. Try a different cuisine, time or budget.")
    else:
        lines.append("Here are my top picks:")
    for r in picks:
        c = r.get("checks") or {}
        dishes = "; ".join(
            f"{_md(d.get('name'))} ({_md(d.get('price'))}"
            + (f", menu says {_md(d['menu_says'])}" if d.get("menu_says") else "")
            + ")"
            for d in r.get("dishes", [])
        )
        link = c.get("action_link")
        link_text = f"[{link['label']}]({link['url']})" if link else ""
        hours = _md("; ".join(c.get("hours_text") or []) or "hours not listed")
        lines.append(
            f"- **{_md(r.get('name'))}**: {dishes}. Hours: {hours}. "
            f"Menu collected {r.get('menu_collected')}. {link_text}"
        )
        if c.get("verified") is False:
            lines.append("  - Live check unavailable, so this restaurant is not verified.")
        ins = c.get("inspection")
        if ins:
            crit = ins.get("critical_count")
            crit_text = f", {crit} critical" if crit is not None else ""
            rec = f" [record]({ins['record_url']})" if ins.get("record_url") else ""
            lines.append(f"  - Last county inspection {ins.get('date')}{crit_text}.{rec}")
        if c.get("last_verified"):
            lines.append(f"  - Last verified by our team: {c['last_verified']}.")
        for note in c.get("notes") or []:
            if note != checked.get("when_note"):  # shown once at the end
                lines.append(f"  - {_md(note)}")
    removed = checked.get("removed") or []
    if removed:
        lines.append("")
        lines.append("Removed after live checks:")
        for x in removed:
            lines.append(f"- {_md(x.get('name'))}: {_md(x.get('reason'))}")
    if found.get("relaxed"):
        lines += ["", f"Note: {_md(found['relaxed'])}"]
    lines.append("")
    for key in ("when_note", "source_note", "allergy_note", "inspection_note"):
        if checked.get(key):
            lines.append(_md(checked[key]))
    picks_out = [{"id": r.get("restaurant_id"), "name": r.get("name")} for r in picks]
    return "\n".join(lines), picks_out


def build_reply(req: dict):
    try:
        found, checked = run_search(req)
        return format_reply(found, checked)
    except (Exception, SystemExit) as exc:  # B exits if the OpenAI key is missing
        return _md(f"Search failed: {type(exc).__name__}: {exc}"), []


# ---------------------------------------------------------------
# Short-term memory: how a chat message changes the stored request
# ---------------------------------------------------------------
def refine_request(req: dict, prompt: str) -> dict:
    new = dict(req)
    new.setdefault("mode", "Dine in")
    low = prompt.lower()
    changed = False
    if "cheaper" in low or "less expensive" in low:
        new["budget"] = max(5, int(new.get("budget") or 20) - 5)
        changed = True
    if "pickup" in low or "pick up" in low or "takeout" in low:
        new["mode"], changed = "Pickup", True
    elif "delivery" in low:
        new["mode"], changed = "Delivery", True
    elif "dine in" in low or "dine-in" in low:
        new["mode"], changed = "Dine in", True
    for word, label in (("vegetarian", "vegetarian"), ("vegan", "vegan"),
                        ("gluten", "gluten-free")):
        if word in low and label not in (new.get("diet") or "").lower():
            new["diet"] = f"{new.get('diet', '')}, {label}".strip(", ")
            changed = True
    if not changed:  # anything else becomes extra wording for the search
        new["extra"] = f"{new.get('extra', '')}; {prompt}".strip("; ")
    return new


# ---------------------------------------------------------------
# Reports for the Auditor
# ---------------------------------------------------------------
def add_report(restaurant_id, text: str) -> None:
    new_file = not os.path.exists(REPORTS_FILE)
    with open(REPORTS_FILE, "a", newline="") as f:
        w = csv.writer(f)
        if new_file:
            w.writerow(["restaurant_id", "reported_on", "text"])
        w.writerow([restaurant_id, datetime.date.today().isoformat(), text.strip()])


# ---------------------------------------------------------------
# App
# ---------------------------------------------------------------
def persist(ss) -> None:
    if ss.user:
        save_profile(ss.user, {
            "request": ss.summary,
            "last_picks": [p["name"] for p in ss.last_picks],
            "last_choice": ss.last_choice,
        })


def main():
    st.set_page_config(page_title="Grubbz AI", page_icon="🍽️")
    st.title("🍽️ Grubbz AI")
    st.caption("Downtown Syracuse restaurant picks for your request.")
    ss = st.session_state
    for key, default in (("user", None), ("messages", []), ("summary", {}),
                         ("last_picks", []), ("prev_picks", []),
                         ("last_choice", None)):
        ss.setdefault(key, default)

    # ---- Sidebar: sign-in, consent, profile ----
    with st.sidebar:
        st.header("Account")
        if ss.user is None:
            name = st.text_input("Name")
            passcode = st.text_input("Passcode", type="password")
            consent = st.checkbox("I agree to save my preferences (you can "
                                  "view and delete them anytime).")
            if st.button("Sign in / Create"):
                if not name or not passcode:
                    st.warning("Enter a name and passcode.")
                elif not consent:
                    st.warning("Please tick the consent box to save a profile.")
                else:
                    ok, msg = sign_in(name, passcode)
                    if ok:
                        prof = load_profile(name)
                        ss.user = name
                        # older profiles were the request itself, not nested
                        ss.summary = prof["request"] if "request" in prof else dict(prof)
                        ss.prev_picks = prof.get("last_picks", [])
                        ss.last_choice = prof.get("last_choice")
                        st.rerun()
                    else:
                        st.error(msg)
            st.info("Or use the app without signing in; nothing is saved.")
        else:
            st.success(f"Signed in as {ss.user}")
            st.subheader("My saved profile")
            st.json(load_profile(ss.user) or {"info": "Nothing saved yet."})
            if st.button("Delete my profile"):
                delete_profile(ss.user)
                for key, default in (("user", None), ("messages", []),
                                     ("summary", {}), ("last_picks", []),
                                     ("prev_picks", []), ("last_choice", None)):
                    ss[key] = default
                st.rerun()
            if st.button("Sign out"):
                for key, default in (("user", None), ("messages", []),
                                     ("summary", {}), ("last_picks", []),
                                     ("prev_picks", []), ("last_choice", None)):
                    ss[key] = default
                st.rerun()
        st.divider()
        st.caption("Privacy: your request text is sent to OpenAI to search "
                   "menus. Restaurant checks send Google only the restaurant, "
                   "never your details. Signed-in profiles are stored in a "
                   "local file on this app's server.")

    # ---- Follow-up on the last choice ----
    if ss.user and ss.prev_picks and not ss.last_choice:
        st.info("Last time we suggested: " + ", ".join(ss.prev_picks))
        pick = st.selectbox("Which one did you choose?",
                            ss.prev_picks + ["None of them"], key="followup_pick")
        if st.button("Save my choice"):
            ss.last_choice = pick
            persist(ss)
            st.rerun()
    elif ss.user and ss.last_choice:
        st.caption(f"Your last choice: {ss.last_choice}")

    # ---- Intake form ----
    s = ss.summary
    with st.form("intake"):
        st.subheader("Tell me what you need")
        c1, c2 = st.columns(2)
        party = c1.number_input("Party size", 1, 30, int(s.get("party", 2)))
        when = c2.text_input("Day and time", s.get("when", ""),
                             placeholder="Friday 7 PM")
        modes = ["Dine in", "Pickup", "Delivery"]
        mode = c1.selectbox("Mode", modes,
                            index=modes.index(s["mode"]) if s.get("mode") in modes else 0)
        budget = c2.number_input("Budget per person ($)", 0, 200,
                                 int(s.get("budget", 20)))
        cuisine = st.text_input("Cuisine", s.get("cuisine", ""),
                                placeholder="Thai or Vietnamese")
        diet = st.text_input("Diet or limits", s.get("diet", ""),
                             placeholder="1 vegetarian")
        go = st.form_submit_button("Find restaurants")

    if go:
        req = {"party": party, "when": when.strip(), "mode": mode,
               "budget": budget, "cuisine": cuisine.strip(), "diet": diet.strip()}
        ss.summary = {k: v for k, v in req.items() if v not in ("", None)}
        ss.messages.append({"role": "user", "content": _md(request_text(ss.summary))})
        with st.spinner("Searching and checking restaurants..."):
            text, picks = build_reply(ss.summary)
        ss.messages.append({"role": "assistant", "content": text})
        ss.last_picks, ss.last_choice = picks, None
        persist(ss)

    # ---- Chat (follow-ups reuse the stored request) ----
    for m in ss.messages[-10:]:  # short-term buffer
        with st.chat_message(m["role"]):
            st.markdown(m["content"])

    if prompt := st.chat_input("Refine it: cheaper, vegetarian, pickup..."):
        ss.messages.append({"role": "user", "content": _md(prompt)})
        ss.summary = refine_request(ss.summary, prompt)
        with st.spinner("Searching and checking restaurants..."):
            text, picks = build_reply(ss.summary)
        ss.messages.append({"role": "assistant", "content": text})
        ss.last_picks, ss.last_choice = picks, None
        persist(ss)
        st.rerun()

    with st.expander("What the Host remembers right now"):
        st.json(ss.summary)

    # ---- Report a problem (feeds the Auditor via reports.csv) ----
    if ss.last_picks:
        with st.expander("Report a problem with a result"):
            names = [p["name"] for p in ss.last_picks]
            which = st.selectbox("Restaurant", names, key="report_which")
            note = st.text_area("What is wrong? (closed, wrong price, wrong menu...)",
                                key="report_text")
            if st.button("Send report"):
                if note.strip():
                    rid = next(p["id"] for p in ss.last_picks if p["name"] == which)
                    add_report(rid, note)
                    st.success("Thanks. The team will check it in the next audit.")
                else:
                    st.warning("Please describe the problem.")


if __name__ == "__main__":
    main()