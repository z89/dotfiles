# agent notes

read this before changing anything in this repo, whichever agent you are. it holds the documentation style, the decisions already settled here and any work left uncommitted, so a later change keeps the earlier work instead of undoing it.

## 🧭 before you edit

- run `git status` and `git log -3` first. uncommitted changes you did not make belong to the owner or to another session. leave them in place, and never stash, reset, check out, reformat or commit them as part of an unrelated task.
- stage the paths you changed by name, never `git add -A` or `git add .`.
- keep documentation changes and code changes in separate commits.
- commit messages are `changelog:`, a blank line, then one to four short bullets with no full stop.
- when a change touches anything this file describes, update this file in the same commit.

## ✍️ documentation style

this covers every markdown file (readme, changelog and docs). code blocks, inline code, URLs and literal values are exempt.

- the readme opens with the title in a centred `h1` and the badge row straight after it, with nothing in between. one or two neutral paragraphs then say what the project is and what it does. no pitch and no opinion words such as best, cheap, robust or seamless.
- badges are static shields.io badges with `style=flat-square&labelColor=1b1a20` in the repo colour. tech and platform badges come first and the license badge is always last, linked to `LICENSE` with `alt="license MIT"`. no stars or last-commit badges. a version on a badge is the version actually tested.
- sections run in this order, skipping any that do not apply. highlights, install, usage, settings, requirements, troubleshooting, tests, layout or architecture, docs, license. headings are lowercase with one emoji.
- highlights follow `- 🌙 **bold phrase** flows straight into the sentence.` and never `**label**: text`.
- prose has no em dashes, en dashes, double hyphens, colons or semicolons. use a comma, a full stop, parentheses, or "to" for a range. a line that would end in a colon before a list or code block ends in a full stop or is reworded. colons stay only in code, URLs, clock times and literal values.
- no filler, hedging or summary phrases ("it's worth noting", "importantly", "in summary").
- write DankMaterialShell in full once per document, followed by (DMS), then DMS from there on. the badge label is `DMS`.
- tool names are lowercase in prose (rust, cargo, bluez, pipewire, wireplumber, linux, systemd, qt, quickshell, hyprland, kitty, zsh, lua). acronyms stay uppercase (CLI, JSON, MIT). Apple names keep Apple's casing (AirPods, macOS).
- units take no space (`400ms`, `640px`).
- `LICENSE` is the standard MIT text with `Copyright (c) 2026 z89` and no trailing blank line. the readme ends with `## 📄 license` and the word MIT.

before committing a doc, `grep -nP '—|–| -- |;' <file>` should print nothing outside code, and every line `grep -n ':' <file>` prints should be code, a URL, a table of literal values or a clock time.

## ⏱ never wait, hard rule

- never `sleep`, poll loops, or blocking timeouts to "wait" for anything. fire the command and end the turn if results are not ready yet.
- long operations run detached (`setsid nohup ... < /dev/null &`) and get checked with a fast state query on a later call.
- when something genuinely needs wall-clock time, hand the user the exact one-liner so they can run it themselves instead of making them watch an agent sleep.

## 📌 settled in this repo

- this repo is public. nothing secret, private or identifying is committed (tokens, keys, private hostnames, email addresses, account names other than z89). run `claude-prune-settings` before committing `.claude/settings.json`.
- the root `.gitignore` is a whitelist, so a newly tracked file needs its own `!path` line.
- the 2026-10-01 restyle is commit f77599b.
- that restyle covers `README.md`, `LICENSE`, `.config/DankMaterialShell/plugins/persona/README.md` and `.config/hypr/tests/README.md`. keep their wording, the badge order (arch linux, hyprland, DMS, then the license, all in `7ee0d6`) and the 400ms theme fade figure.
- `.config/DankMaterialShell/README.md` got the same restyle on 2026-10-02. its spare adapter steps use `<uuid>` in place of the real profile, the connection name and the interface, since the repo is public.
- auris and ember are separate repos linked into `.config/DankMaterialShell/plugins/`, each with its own `AGENTS.md`.
- eco (video wallpapers, formerly livewall) is a separate private repo at `~/Documents/Github-Projects/eco`. its `bin/eco-install` writes `.config/systemd/user/dms.service.d/zz-eco.conf`, which is ignored here because it points at a checkout a fresh install may not have. never track it.
- DMS startup only selects verified local core and shell bundles through `dms-bundle-state`. downloads and compilation belong to explicit `dms-network-build` runs, never login.
- keep published shell trees unchanged. a failed build keeps the previous release, and a package upgrade without a verified matching bundle uses stock DMS.
- preparing bundles and headless tests does not switch the desktop. stopping the recovery shell and starting `dms.service` needs its own desktop guard approval.
- nautilus extras are tracked as plain files. `.local/share/nautilus-python/extensions/nautilus-media-columns.py` is a vendored copy of the upstream extension (MIT) with durations written as fixed width `HH:MM:SS`, since nautilus compares extension columns with strcmp and the upstream `M:SS` format sorts wrongly. `.local/share/nautilus/scripts/Play by duration` builds an ffprobe sorted `by-duration.m3u` and opens it in vlc. keep both with their `.gitignore` lines when changing them.
- DMS patch and bundle sources live in `.config/DankMaterialShell/tooling/`. `dms-network-build`, `dms-shell-patch`, `dms-run-patched`, `dms-bundle-state` and the two `dms-shim` commands link there from `.local/bin/`. keep their targets and headless tests together when changing them.
- the hyprland boot staging calls `desktop-stage`, `desktop-gate` and `boot-cover`. keep those scripts and `.config/quickshell/boot-cover/` tracked with the caller. generated `hypr/dms/windowrules.lua` stays ignored.
- mullvad and spotify startup windows receive a static `startup-quiet` tag from the hyprland window open handler. pending apps are saved under `XDG_RUNTIME_DIR` with `HYPRLAND_INSTANCE_SIGNATURE` in the filename so DMS startup config reloads cannot erase them. the first actual focus removes that app from the saved state and removes its window tags. the DMS shell patch filters only those tagged windows. keep the event handlers and shell filter together. exec rules did not deliver the launch tags reliably, and `focusHistoryID` includes windows that have never received focus, so neither establishes first focus.
- the LUKS unlock screen is the plymouth theme `dank-unlock`, rendered from the DMS wallpaper by `plymouth-dank-theme` and its user `.path` and `.service` units, then installed by `luks-boot-setup`. the initcpio hook `.local/share/initcpio/install/plymouth-esp-theme` loads the theme from the ESP at boot, drops the plymouth label plugin so the screen shows no text, and must be listed after the `plymouth` hook. the theme is plymouth's two-step module, so the passphrase field is four images (`box`, `lock`, `entry`, `bullet`) that the generator sizes, colours and positions from the DMS lock screen field (`LockScreenContent.qml`, `LockMetrics.qml`, the Theme singleton) with transparent padding standing in for the layout two-step cannot express. keep the ESP sync allowlist in `luks-boot-setup` in step with the image names the generator writes. the boot cover plays the same throbber at the same spot (`Cover.qml` mirrors the alignments and frame count), and the rendered frame doubles as `/usr/share/hypr/wall0.png` so the first hyprland frame matches. plymouth is only deactivated before greetd and stays on screen until `desktop-stage` touches `/run/boot-handoff/cover-mapped` after the boot cover layer is mapped (or on `dms:bar`, the cap, or exit), which the root hand-off units kept outside this repo watch to quit it. greetd itself is a locally patched build (also kept outside this repo) that leaves tty1 in graphics mode instead of forcing text mode and clearing it, because that unblank hands the display to the kernel console before hyprland is DRM master and a text frame flashes. hyprland is a locally patched build too (same place), loading its background texture before the first frame at full opacity, because the stock compositor paints `misc:background_color` and fades the picture in, which shows as a black flash after plymouth. change these together.
- warden was uninstalled on 2026-11-03. `claude`, `codex` and `opencode` run as the operator, commit with the operator's signing key and push only when the user approves. the guards in `.claude/settings.json` are the only agent controls left. the old bot publishers, token helpers and bot keys stay retired.
- `repo-guard` is the only privacy and secret scanner. the `hook.repo-guard-*` entries in `.gitconfig` run it for every commit and push in every repository, beside a repository's own hooks, and `.local/bin/gh` is a link to it that checks `gh` commands before `/usr/bin/gh` runs them. never replace this with a global `core.hooksPath`, since that switches off git LFS and every repository's own hooks. its settings and word lists are in `~/.config/repo-guard`, which stays untracked. without that folder, python or gitleaks every commit is stopped on purpose, so copy it first on a new machine.
- ssh keys load on first use, never at shell start. `ssh-unlock` asks for the passphrase in a zenity window and loads a key for 4h. `ssh-sign` (git's `gpg.ssh.program`) runs it for the signing key, and a `Match host github.com exec` line in the untracked `~/.ssh/config` runs it for the GitHub key. an ssh started with `BatchMode=yes` gets no window, so background GitHub checks at login (os3d's headless claude session) fail quietly instead of asking. `ssh-agent.service` caps every key at 4h and `ssh-lock-wipe.service` empties the agent on lock and suspend. keep `ssh-add` out of `.zshrc`, since it prompts in the terminal.
