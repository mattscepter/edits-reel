#!/usr/bin/env python3
"""Only when transcribing in Edits instead of Whisper: save the transcripts it returned in this session, so they never have to be copied by hand.
Usage: collect_transcripts.py <work_dir>
       collect_transcripts.py --captions <captions.json>    saves the last mcp__edits__captions result for the review page
Reads this session's own log on this Mac (or --log <file> for an earlier session of the same reel), follows import path -> library id -> transcribeClip -> jobStatus,
and writes listen/<name>.json for every wav imported from <work_dir>/listen/ or <work_dir>/audio/ (as clip_<id>.json)."""
import glob, json, os, re, sys
# This session's log only. Another session may be another client, and its captions must never end up here.
me = os.environ.get("CLAUDE_CODE_SESSION_ID"); logs = glob.glob(os.path.expanduser(f"~/.claude/projects/*/{me}.jsonl")) if me else []
if "--log" in sys.argv: i = sys.argv.index("--log"); logs = [os.path.expanduser(sys.argv[i + 1])]; del sys.argv[i:i + 2]
if not logs: sys.exit("can't tell which session this is. Call the Edits tool again in this session, or name the log with --log <file.jsonl>")
want_caps = sys.argv[1] == "--captions"; work = os.path.abspath(os.path.expanduser(sys.argv[-1]))
def body(c):
    t = c if isinstance(c, str) else "".join(x.get("text", "") for x in c or [] if isinstance(x, dict))
    m = re.search(r"Full output saved to: (.+?)\s*(?:\n|$)", t)
    if m and os.path.exists(m.group(1)): t = open(m.group(1)).read()
    try: d = json.loads(t)
    except ValueError: return {}
    if isinstance(d, list) and d and "text" in d[0]: d = json.loads(d[0]["text"])
    return d if isinstance(d, dict) else {}
found = {}; caps = None
for log in logs:
    use, alias, job = {}, {}, {}
    for l in open(log, errors="ignore"):
        if "edits__" not in l and "tool_result" not in l: continue
        try: c = (json.loads(l).get("message") or {}).get("content")
        except ValueError: continue
        for b in c if isinstance(c, list) else []:
            if b.get("type") == "tool_use" and "edits__" in b["name"]: use[b["id"]] = (b["name"].split("__")[-1], b["input"])
            elif b.get("type") == "tool_result" and b.get("tool_use_id") in use:
                n, i = use[b["tool_use_id"]]
                if want_caps and n == "captions": caps = body(b.get("content")).get("captions") or caps
                if n not in ("importToMediaBin", "transcribeClip", "jobStatus"): continue
                d = body(b.get("content"))
                if n == "importToMediaBin" and d.get("aliasId"): alias[d["aliasId"]] = i.get("path", "")
                else:
                    p = alias.get(i.get("id")) if n == "transcribeClip" else job.get(i.get("id"))
                    if not p: continue
                    if d.get("jobId") and "words" not in d: job[d["jobId"]] = p
                    elif d.get("ok") and "words" in d: found[p] = d
if want_caps:
    if not caps: sys.exit("no captions result in the log; call mcp__edits__captions first")
    json.dump([dict(id=c["id"], s=round(c["startTime"], 3), e=round(c["endTime"], 3), text=c["text"]) for c in caps], open(work, "w"), ensure_ascii=False, indent=1); print(len(caps), "captions saved"); sys.exit()
n = 0
for p, d in found.items():
    k = os.path.splitext(os.path.basename(p))[0]; f = os.path.dirname(os.path.realpath(p))
    if f == os.path.realpath(work + "/listen"): name = k
    elif f == os.path.realpath(work + "/audio"): name = "clip_" + k
    else: continue
    json.dump(d, open(f"{work}/listen/{name}.json", "w"), ensure_ascii=False); n += 1; print(name, len(d["words"]), "words")
print(n, "transcripts saved")
