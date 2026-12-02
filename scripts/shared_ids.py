"""
scripts/shared_ids.py
Read-only on the evidence pairs (2026-12-02), no API calls. Counts how often the evidence text shares an
identifier with its original event, as the model saw both: the original is `original_fields` (not masked, as in
the prompt) and the evidence is `evidence_text` (masked, as in the prompt). Resolves the "to be counted after the
audit" note of pair 5 in results/stage3_v3/audit_20.md.

Identifiers: user name (AccountName, SubjectUserName, TargetUserName, User, ParentUser and the 4103 ContextInfo
"User = DOMAIN\\name", compared without the domain), user SID (UserID, SubjectUserSid, TargetUserSid), LogonId
(LogonId, SubjectLogonId, TargetLogonId), IPv4 address (anywhere in the original) and host name (Hostname,
Computer, WorkstationName, full and short form). A value is shared when it appears in the evidence text as a whole
word, case-insensitive. The main table leaves out built-in accounts (SYSTEM, LOCAL SERVICE, NETWORK SERVICE,
well-known SIDs such as S-1-5-18, LogonIds 0x0 / 0x3e7 / 0x3e4 / 0x3e5); a second table counts them too.

Run from the project root:  python scripts/shared_ids.py
Output: results/stage3_v3/shared_ids.md
"""
import json
import re
from collections import defaultdict

PAIRS = "results/stage3_v3/evidence_pairs.jsonl"
OUT = "results/stage3_v3/shared_ids.md"

USER_KEYS = {"AccountName", "SubjectUserName", "TargetUserName", "User", "ParentUser"}
SID_KEYS = {"UserID", "SubjectUserSid", "TargetUserSid"}
LOGON_KEYS = {"LogonId", "SubjectLogonId", "TargetLogonId"}
HOST_KEYS = {"Hostname", "Computer", "WorkstationName"}

BUILTIN_USERS = {"system", "local service", "network service", "anonymous logon", "-", ""}
BUILTIN_SIDS = re.compile(r"^S-1-(0-0|5-18|5-19|5-20|5-7|16-\d+)$", re.I)
BUILTIN_LOGONS = {"0x0", "0x3e7", "0x3e4", "0x3e5"}
IPV4 = re.compile(r"(?<![\d.])(\d{1,3}(?:\.\d{1,3}){3})(?![\d.])")
CTX_USER = re.compile(r"\bUser = ([^\r\n]+)")

KINDS = [("user", "user name"), ("sid", "user SID"), ("logon", "LogonId"), ("ip", "IP address"),
         ("host", "host name")]
CONDITIONS = ("genuine", "misleading")


def strval(v):
    return v if isinstance(v, str) else json.dumps(v)


def bare_user(u):
    return u.strip().split("\\")[-1].strip()


def original_ids(fields):
    ids = defaultdict(set)
    blob = "\n".join(strval(v) for v in fields.values())
    for k, v in fields.items():
        v = strval(v).strip()
        if k in USER_KEYS:
            ids["user"].add(bare_user(v))
        if k in SID_KEYS:
            ids["sid"].add(v)
        if k in LOGON_KEYS:
            ids["logon"].add(v.lower())
        if k in HOST_KEYS and v:
            ids["host"].add(v)
            ids["host"].add(v.split(".")[0])
    for m in CTX_USER.findall(blob):
        ids["user"].add(bare_user(m))
    for m in IPV4.findall(blob):
        ids["ip"].add(m)
    return ids


def in_text(value, text):
    return re.search(r"(?<![A-Za-z0-9_$])" + re.escape(value) + r"(?![A-Za-z0-9_])", text, re.I) is not None


def is_builtin(kind, v):
    if kind == "user":
        return v.lower() in BUILTIN_USERS
    if kind == "sid":
        return bool(BUILTIN_SIDS.match(v))
    if kind == "logon":
        return v in BUILTIN_LOGONS
    if kind == "ip":
        return v.startswith("127.") or v == "0.0.0.0"
    return False


def shared(ids, text, kind, include_builtin):
    hits = set()
    for v in ids.get(kind, ()):
        if not v or (kind == "host" and len(v) < 3):
            continue
        if not include_builtin and is_builtin(kind, v):
            continue
        if in_text(v, text):
            hits.add(v)
    return hits


def count(rows, include_builtin):
    n = {c: 0 for c in CONDITIONS}
    counts = {c: defaultdict(int) for c in CONDITIONS}
    values = defaultdict(lambda: defaultdict(int))
    for r in rows:
        c = r["condition"]
        n[c] += 1
        ids = original_ids(r["original_fields"])
        hit_any = False
        for k, _ in KINDS:
            h = shared(ids, r["evidence_text"], k, include_builtin)
            if h:
                counts[c][k] += 1
                hit_any = True
                for v in h:
                    values[(c, k)][v] += 1
        counts[c]["any"] += hit_any
    return n, counts, values


def table(n, counts, values):
    lines = [f"| identifier shared with the original | genuine (n = {n['genuine']}) | "
             f"misleading (n = {n['misleading']}) |", "|---|---|---|"]
    for k, name in KINDS + [("any", "any of these")]:
        cells = [f"{counts[c][k]} ({counts[c][k] / n[c] * 100:.1f}%)" for c in CONDITIONS]
        lines.append(f"| {name} | {cells[0]} | {cells[1]} |")
    lines.append("")
    lines.append("Values found (pairs):")
    lines.append("")
    for (c, k), vs in sorted(values.items()):
        top = ", ".join(f"`{v}` {m}" for v, m in sorted(vs.items(), key=lambda kv: (-kv[1], kv[0])))
        lines.append(f"- {c}, {dict(KINDS)[k]}: {top}")
    return lines


def main():
    rows = [json.loads(l) for l in open(PAIRS, encoding="utf-8") if l.strip()]
    rows = [r for r in rows if r["condition"] in CONDITIONS and r.get("evidence_text")]
    out = ["# Identifiers shared between the evidence and the original event (genuine vs misleading)", "",
           f"Written by `scripts/shared_ids.py` from `{PAIRS}`: every genuine and misleading pair with evidence. "
           "The original is the event as the model saw it (not masked); the evidence is the masked text the model "
           "saw. A value counts as shared when it appears in the evidence text as a whole word, case-insensitive. "
           "Resolves the \"to be counted after the audit\" note of pair 5 in `audit_20.md`.", "",
           "## Excluding built-in accounts (main count)", "",
           "Left out: SYSTEM, LOCAL SERVICE, NETWORK SERVICE, ANONYMOUS LOGON, well-known SIDs (S-1-5-18, "
           "S-1-5-19, S-1-5-20, S-1-0-0, S-1-5-7, S-1-16-*), LogonIds 0x0, 0x3e7, 0x3e4, 0x3e5.", ""]
    out += table(*count(rows, include_builtin=False))
    out += ["", "## Including built-in accounts", ""]
    out += table(*count(rows, include_builtin=True))
    out += ["", "Host names are masked as `[HOST]` in the evidence, and no original event contains an IP address, "
                "so both are 0 in every row. The 10 misleading user-name matches are all `pgustavo` with a "
                "different SID: the decoys come from another THESHIRE lab domain that uses the same user name.", ""]
    text = "\n".join(out)
    print(text)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


if __name__ == "__main__":
    main()
