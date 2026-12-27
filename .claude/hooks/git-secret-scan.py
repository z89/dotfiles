#!/usr/bin/env python3
"""PreToolUse hook for Bash: an agent never goes around repo-guard.

The scan itself is ~/.local/bin/repo-guard. git runs it for every commit and push on this
machine through the hook.repo-guard-* entries in ~/.gitconfig, and ~/.local/bin/gh runs it
for gh commands. This file only refuses the ways to skip it: --no-verify, switching the
hook settings off, a different git config file, and calling /usr/bin/gh directly.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.expanduser("~/.claude/hooks"))
from _cmdparse import invocations  # noqa: E402

VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env", "--exec-path", "--super-prefix"}
HOOKED = {"commit", "push", "merge", "pull", "am", "rebase", "cherry-pick", "revert"}
SWAP = r"(?:GIT_CONFIG(?:_[A-Z0-9_]+)?|HOME)"
ENV = re.compile(rf"(?:^|[\s;&|(]){SWAP}=\S*\s+(?:[^;&|\n]*\s)?(?:\S*/)?(?:git|gh)\b|\bexport\s[^;&|\n]*\b{SWAP}=|"
                 rf"\bunset\s[^;&|\n]*\b{SWAP}\b|"
                 rf"\benv\s[^;&|\n]*?(?:-\w*i\b|--ignore-environment|-u\s*{SWAP}\b|--unset[= ]{SWAP}\b)[^;&|\n]*\b(?:git|gh)\b")
RAWGH = re.compile(r"/usr/bin/gh[\"']?\s+(?:pr|issue|release|gist|repo|label|project|discussion)\s+(?!view|list|status|checks|diff|clone|download|checkout)|/usr/bin/gh[\"']?\s+api\b(?=.*(?:\s-X|--method|\s-[fF]\b|--field|--raw-field|--input))")


def deny(why):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny",
        "permissionDecisionReason": f"Blocked, this goes around repo-guard: {why}. Run the plain command and fix what the "
        "scan reports. A false alarm goes in the allow list in ~/.config/repo-guard/config.toml, after the user agrees."}}))
    sys.exit(0)


def short_n(args):
    """True when a commit or am carries -n, alone or inside a group such as -anm."""
    for a in args:
        if a == "--":
            return False
        if re.match(r"-[A-Za-z]", a):
            for ch in a[1:]:
                if ch == "n":
                    return True
                if ch in "mFCctSu":
                    break
    return False


def main():
    try:
        cmd = json.load(sys.stdin)["tool_input"]["command"]
        cmd = cmd if isinstance(cmd, str) else " ".join(cmd)
    except Exception:
        return
    if "git" not in cmd and "gh" not in cmd:
        return
    found, blobs, _ = invocations(cmd)
    writes = False
    for base, args in found:
        if base == "gh":
            writes = True
        if base != "git":
            continue
        i = 0
        while i < len(args) and args[i].startswith("-"):
            v = args[i + 1] if args[i] in VALUE and i + 1 < len(args) else args[i].split("=", 1)[-1]
            if args[i].split("=")[0] in ("-c", "--config-env") and v.lower().startswith(("hook.", "include.", "includeif.")):
                deny("it changes the hook settings for one command")
            i += 2 if args[i] in VALUE else 1
        sub, rest = (args[i], args[i + 1:]) if i < len(args) else ("", [])
        writes |= sub in HOOKED
        if sub in HOOKED and any(len(a) > 8 and "--no-verify".startswith(a) for a in rest) or sub in ("commit", "am") and short_n(rest):
            deny("--no-verify skips the scan")
        if sub in ("send-pack", "http-push"):
            deny(f"git {sub} runs no hooks")
        if sub == "config" and any(a.lower().startswith("hook.") for a in rest) and not any(a in ("get", "list") or a.startswith(("--get", "--list")) for a in rest):
            deny("it changes the hook settings")
    inner = [m[2] for m in re.finditer(r"\b(?:(?:ba|z|da)?sh\s+(?:-\w+\s+)*-\w*c|eval)\s+(['\"])(.*?)\1", cmd, re.S)]
    if writes and any(ENV.search(re.sub(r"'[^']*'|\"(?:[^\"\\]|\\.)*\"", "", c)) for c in [cmd, *inner]):
        deny("it swaps the git settings that hold the hooks")
    if RAWGH.search(cmd):
        deny("use gh, not /usr/bin/gh")
    if any(re.search(r"\bgit\b", b) and "--no-verify" in b for b in blobs):
        deny("--no-verify skips the scan")


if __name__ == "__main__":
    main()
