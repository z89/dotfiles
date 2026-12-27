#!/usr/bin/env python3
"""Claude Code statusline: model, dir, git, context, rate limits, effort, cost, cache hit rate."""
import datetime, json, os, re, shutil, subprocess, sys, time, urllib.request

C = lambda n: f"\033[38;5;{n}m"
R, B, D = "\033[0m", "\033[1m", "\033[2m"
SEP = f"{C(240)} · {R}"

def term_width():
    """Take the SMALLEST credible signal - an overlarge guess gets truncated."""
    cands = []
    pin = os.environ.get("CLAUDE_STATUSLINE_COLUMNS")
    if pin and pin.isdigit(): return int(pin)
    v = os.environ.get("COLUMNS")
    if v and v.isdigit() and int(v) > 20: cands.append(int(v))
    try:
        with open("/dev/tty") as tty:
            w = int(subprocess.run(["tput", "cols"], stdin=tty, capture_output=True,
                                   text=True, timeout=1).stdout)
        if w > 20: cands.append(w)
    except Exception:
        pass
    try:
        w = shutil.get_terminal_size().columns
        if w > 20: cands.append(w)
    except Exception:
        pass
    return min(cands) if cands else 80

W = term_width()
BW = 8 if W >= 110 else 6 if W >= 80 else 4
ANSI = re.compile(r"\x1b\[[0-9;]*m")
vlen = lambda s: len(ANSI.sub("", s))

def wrap(parts, width):
    lines, cur = [], ""
    for p in parts:
        cand = p if not cur else cur + SEP + p
        if cur and vlen(cand) > width:
            lines.append(cur); cur = p
        else:
            cur = cand
    if cur: lines.append(cur)
    return "\n".join(lines)

def git_info(d):
    try:
        br = subprocess.run(["git", "-C", d, "rev-parse", "--abbrev-ref", "HEAD"],
                            capture_output=True, text=True, timeout=1)
        if br.returncode: return ""
        st = subprocess.run(["git", "-C", d, "status", "--porcelain"],
                            capture_output=True, text=True, timeout=1).stdout
        dirty = f"{C(215)}*{R}" if st.strip() else ""
        return f"{C(140)} {br.stdout.strip()}{R}{dirty}"
    except Exception:
        return ""

def bar(pct, w=None):
    w = BW if w is None else w
    filled = min(w, int(pct / 100 * w + 0.5))
    col = C(114) if pct < 50 else C(221) if pct < 75 else C(203)
    return f"{col}{'█' * filled}{C(238)}{'░' * (w - filled)}{R}"

AUD_CACHE = os.path.expanduser("~/.claude/cache/usd-aud.json")
AUD_FALLBACK = 1.52

def aud_rate():
    try:
        c = json.load(open(AUD_CACHE))
        if time.time() - c["at"] < 43200: return c["rate"], True
    except Exception:
        c = None
    try:
        with urllib.request.urlopen("https://open.er-api.com/v6/latest/USD", timeout=1.2) as r:
            rate = json.load(r)["rates"]["AUD"]
        os.makedirs(os.path.dirname(AUD_CACHE), exist_ok=True)
        json.dump({"at": time.time(), "rate": rate}, open(AUD_CACHE, "w"))
        return rate, True
    except Exception:
        if c: return c["rate"], True
        return AUD_FALLBACK, False

def human(n):
    return f"{n/1_000_000:.1f}M" if n >= 1_000_000 else f"{n/1000:.0f}k" if n >= 1000 else str(n)

def until(ts):
    s = int(ts - time.time())
    if s <= 0: return "now"
    h, m = divmod(s // 60, 60)
    return f"{h}h{m:02d}m" if h else f"{m}m"

def reset_at(ts, day=False):
    """Local clock time of a reset, e.g. '6:10pm' or 'sat 6:10pm'. Epoch or ISO-8601."""
    if not ts: return ""
    try:
        if isinstance(ts, str):
            t = datetime.datetime.fromisoformat(ts.replace("Z", "+00:00"))
            if t.tzinfo is None: t = t.replace(tzinfo=datetime.timezone.utc)
            t = t.astimezone()
        else:
            t = datetime.datetime.fromtimestamp(float(ts))
    except Exception:
        return ""
    fmt = "%a %-I:%M%p" if day else "%-I:%M%p"
    return t.strftime(fmt).lower()

def meter(label, pct, resets, col, show_reset=False, day=False):
    txt = f"{col}{label}{R} {bar(pct)} {C(252)}{pct:.0f}%{R}"
    if show_reset:
        at = reset_at(resets, day)
        if at: txt += f" {D}{at}{R}"
    return txt


CACHE_DIR = os.path.expanduser("~/.claude/cache/statusline-cache-hit")
READ_MAX = 64 << 20   # bytes per refresh: a huge transcript catches up over several refreshes

def cache_totals(path):
    """Session-wide (read, total input) summed from the transcript, parsed incrementally.
    One state file per transcript so parallel sessions don't reset each other."""
    if not path or not os.path.exists(path): return None
    state = os.path.join(CACHE_DIR, os.path.basename(path) + ".json")
    try: st = json.load(open(state))
    except Exception:
        st = {}
        try:   # new session: drop state files untouched for a week
            for f in os.listdir(CACHE_DIR):
                fp = os.path.join(CACHE_DIR, f)
                if time.time() - os.path.getmtime(fp) > 7 * 86400: os.remove(fp)
        except Exception:
            pass
    size = os.path.getsize(path)
    if st.get("path") != path or st.get("off", 0) > size:
        st = {"path": path, "off": 0, "read": 0, "total": 0, "last": None}
    try:
        with open(path, "rb") as f:
            f.seek(st["off"]); chunk = f.read(READ_MAX)
    except Exception:
        return None
    end = chunk.rfind(b"\n") + 1   # skip a half-written trailing line
    for line in chunk[:end].splitlines():
        if b'"cache_read_input_tokens"' not in line: continue
        try: msg = json.loads(line).get("message") or {}
        except Exception: continue
        mid, u = msg.get("id"), msg.get("usage") or {}
        if not u or (mid and mid == st["last"]): continue   # one entry per content block
        st["last"] = mid
        rd = u.get("cache_read_input_tokens", 0) or 0
        st["read"] += rd
        st["total"] += rd + (u.get("cache_creation_input_tokens", 0) or 0) + (u.get("input_tokens", 0) or 0)
    st["off"] += end
    try:
        os.makedirs(CACHE_DIR, exist_ok=True)
        json.dump(st, open(state, "w"))
    except Exception:
        pass
    return st["read"], st["total"]

def hit_col(p):
    return C(114) if p >= 80 else C(221) if p >= 50 else C(203)

def cache_part(d):
    """'cache 94%' for the session, plus the last request's rate when it differs."""
    txt = ""
    tot = cache_totals(d.get("transcript_path"))
    if tot and tot[1]:
        p = tot[0] / tot[1] * 100
        txt = f"{C(81)}cache{R} {hit_col(p)}{p:.0f}%{R}"
    cu = (d.get("context_window") or {}).get("current_usage") or {}
    rd = cu.get("cache_read_input_tokens", 0) or 0
    t = rd + (cu.get("cache_creation_input_tokens", 0) or 0) + (cu.get("input_tokens", 0) or 0)
    if t:
        lp = rd / t * 100
        if not txt: txt = f"{C(81)}cache{R} {hit_col(lp)}{lp:.0f}%{R}"
        elif abs(lp - p) >= 1: txt += f" {D}last{R} {hit_col(lp)}{lp:.0f}%{R}"
    return txt

d = json.load(sys.stdin)
cwd = d.get("workspace", {}).get("current_dir") or os.getcwd()
parts = [f"{C(39)}{B}{d.get('model', {}).get('display_name', 'claude')}{R}"]
g = git_info(cwd)
if g: parts.append(g)

cw = d.get("context_window") or {}
if cw.get("context_window_size"):
    used = cw.get("total_input_tokens", 0) + cw.get("total_output_tokens", 0)
    size = cw["context_window_size"]
    pct = cw.get("used_percentage", used / size * 100)
    parts.append(f"{C(45)}ctx{R} {bar(pct)} {C(252)}{pct:.0f}%{R} "
                 f"{D}{human(used)}/{human(size)}{R}")

rl = d.get("rate_limits") or {}
KNOWN = {"five_hour": ("5h", C(147)), "seven_day": ("wk", C(176)),
         "seven_day_opus": ("opus", C(212))}
def short(k):
    return k.replace("seven_day", "wk").replace("five_hour", "5h").replace("_", " ")
for key in list(KNOWN) + [k for k in rl if k not in KNOWN]:
    m = rl.get(key)
    if not isinstance(m, dict): continue
    pct = m.get("used_percentage")
    if pct is None: continue
    label, col = KNOWN.get(key, (short(key), C(213)))
    parts.append(meter(label, pct, m.get("resets_at"), col, key in ("five_hour", "seven_day"),
                             key != "five_hour"))

head, parts = parts, []   # line 1 = model/ctx/limits, line 2 = effort onward

eff = (d.get("effort") or {}).get("level")
ultra = bool(d.get("ultracode") or d.get("ultra_code")
             or (d.get("mode") or "") == "ultracode" or eff == "ultracode")
LEVELS = ["low", "medium", "high", "xhigh", "max", "ultracode"]
ECOL = {"low": C(114), "medium": C(150), "high": C(221), "xhigh": C(208),
        "max": C(203), "ultracode": C(171)}
if ultra: eff = "ultracode"
if eff:
    n = len(LEVELS)
    lvl = LEVELS.index(eff) + 1 if eff in LEVELS else 0
    ecol = ECOL.get(eff, C(250))
    on, off = "\u25c6" * lvl, "\u25c7" * (n - lvl)
    parts.append(f"{ecol}{on}{C(238)}{off} {ecol}{eff}{R}")
if d.get("fast_mode"): parts.append(f"{C(226)}⚡fast{R}")

cost = d.get("cost") or {}
usd = cost.get("total_cost_usd")
if usd:
    rate, live = aud_rate()
    tag = "" if live else "~"
    parts.append(f"{C(108)}${usd:.2f}{R} {D}/{R} {C(107)}A${usd * rate:.2f}{tag}{R}")
cp = cache_part(d)
if cp: parts.append(cp)
add, rem = cost.get("total_lines_added", 0), cost.get("total_lines_removed", 0)
if add or rem: parts.append(f"{C(114)}+{add}{R}{D}/{R}{C(203)}-{rem}{R}")

out = (d.get("output_style") or {}).get("name")
if out and out != "default": parts.append(f"{C(180)}{out}{R}")

def squeeze(line, w):
    """Shave a cell off each bar until the line fits, rather than wrapping it."""
    while vlen(line) > w:
        new = re.sub("(?<=\u2591)\u2591(?!\u2591)", "", line)
        if new == line: break
        line = new
    return line

w = max(30, W - 2)
top = squeeze(SEP.join(head), w)
if vlen(top) > w: top = wrap(head, w)
sys.stdout.write("\n".join(x for x in (top, wrap(parts, w)) if x))
