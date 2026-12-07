# Fortobuilder

**Fortobuilder** is a lightweight, standard-library Python `PATH` shim for Foundry's `forge` CLI. It caches Git submodule dependencies locally in `~/.Fortobuilder` so you can restore pinned libraries offline or reuse them across projects without re-cloning.

## What Gets Installed & Modified

Running `bash scripts/install.sh` makes only two changes to your system:
1. Copies `Fortobuilder.py` to `~/.Fortobuilder/bin/forge`.
2. Appends `export PATH="$HOME/.Fortobuilder/bin:$PATH"` to your `~/.bashrc` or `~/.zshrc`.

It does not modify `foundry.toml`, global Git config, or existing non-empty directories in your projects.

## How It Works

When you run `forge`:
- **Pass-through commands:** Any command other than `build`, `test`, `script`, `coverage`, `install`, or `update` goes straight to the real `forge` binary untouched.
- **Before running intercepted commands:** In an interactive terminal, Fortobuilder asks (`y/N`) if you want to restore missing dependencies from your local cache. (In non-interactive/CI shells, it skips the prompt and passes through to `forge`.)
- **Local restoration:** If confirmed, it reads `.gitmodules` and `HEAD` (including nested submodules up to 10 levels deep), copies matching libraries from `~/.Fortobuilder/libs/` into any missing or empty submodule folders, and checks out the exact pinned commit hash.
- **Network behavior:** Fortobuilder only makes a network call (`git fetch --depth 1 origin <commit>`) if a library is already in your local cache but is missing the specific commit hash your project requires.
- **Caching after success:** Whenever an intercepted `forge` command exits with code `0`, Fortobuilder clones any newly resolved submodules into `~/.Fortobuilder/libs/<name>-<hash>/` and records them in `~/.Fortobuilder/registry.json`.

## Requirements

- Python 3
- Git
- Foundry (`forge`)

## Installation

```bash
git clone [https://github.com/0xactlysis/Fortobuilder.git](https://github.com/0xactlysis/Fortobuilder.git)
cd Fortobuilder
bash scripts/install.sh
```

Restart your terminal or run source ~/.bashrc (or source ~/.zshrc).

## Uninstall

To remove the forge shim and clean the PATH entry from ~/.bashrc and ~/.zshrc:

Run
```bash
bash scripts/uninstall.sh
```

Your cached libraries in ~/.Fortobuilder/libs are preserved by default. To remove everything:

```bash
rm -rf ~/.Fortobuilder
```
