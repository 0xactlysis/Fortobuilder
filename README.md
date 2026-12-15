# Fortobuilder

**Stop burning mobile data and waiting forever to re-download the same Foundry libraries.**

Every time you clone a new repo, start a tutorial, or spin up an audit contest codebase, `forge` re-downloads heavy dependencies like `forge-std` and `openzeppelin-contracts` from scratch. On metered data or slow connections, that means wasted megabytes, hanging terminals, and failed builds.

**Fortobuilder** caches your Foundry Git submodules locally the first time you pull them, then restores exact pinned commits straight from disk—even when you are completely offline.

```bash
$ forge build
[Fortobuilder] Restore 2 missing submodule(s) from local cache? [y/N]: y
[Fortobuilder] Restored lib/forge-std (pinned @ a1b2c3d) from ~/.Fortobuilder/libs
[Fortobuilder] Restored lib/openzeppelin-contracts (pinned @ 9f8e7d6) from ~/.Fortobuilder/libs
[⠢] Compiling...
```

---

## Why Use Fortobuilder?

- **Save your data bundle:** Download `forge-std`, `openzeppelin-contracts`, or `solmate` once on good Wi-Fi, then reuse them across every future project without hitting GitHub again.
- **Work offline anywhere:** No internet or flaky hotspot? Restore missing dependencies from `~/.Fortobuilder/libs` and run `forge build` or `forge test` locally.
- **Exact commit accuracy:** Reads `.gitmodules` and `HEAD` (up to 10 nested levels deep) and checks out the exact pinned commit hash each project expects.
- **Zero lock-in or config edits:** Never touches `foundry.toml`, your global Git config, or existing non-empty folders.

---

## Guide to Install it on Ubuntu or WSL on Windows 

Requires **Python 3**, **Git**, and **Foundry (`forge`)**—no extra Python packages needed.

```bash
git clone [https://github.com/0xactlysis/Fortobuilder.git](https://github.com/0xactlysis/Fortobuilder.git)
cd Fortobuilder
bash scripts/install.sh
```

Reload your shell to activate it:

```bash
source ~/.bashrc   # or: source ~/.zshrc
```

---

## How It Works

Fortobuilder sits cleanly in front of `forge` as a lightweight `PATH` shim:

1. **Caches automatically when you're online:** Whenever `forge build`, `test`, `script`, `coverage`, `install`, or `update` succeeds, Fortobuilder saves any newly resolved submodules into `~/.Fortobuilder/libs/<name>-<hash>/` and indexes them in `~/.Fortobuilder/registry.json`.
2. **Restores locally before hitting the network:** Next time you run any of those 6 commands in a project with missing or empty submodule folders, Fortobuilder prompts `y/N` to restore them straight from disk.
3. **Minimal fallback when needed:** If you already have a library cached but a new project pins a different commit hash, Fortobuilder only runs a shallow `git fetch --depth 1 origin <commit>` instead of cloning the full repo history.
4. **Stays out of your way:** Other `forge` subcommands pass straight through untouched, and non-interactive/CI shells skip the prompt automatically.

---

## What Gets Changed & How to Uninstall

Running `bash scripts/install.sh` only does two things:
- Copies `Fortobuilder.py` to `~/.Fortobuilder/bin/forge`
- Adds `export PATH="$HOME/.Fortobuilder/bin:$PATH"` to your `~/.bashrc` or `~/.zshrc`

To remove the shim and clean your `PATH` anytime:

```bash
bash scripts/uninstall.sh
```

Your cached libraries in `~/.Fortobuilder/libs` are kept by default so you never lose your downloaded data. To wipe everything completely:

```bash
rm -rf ~/.Fortobuilder
```
