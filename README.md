# Fortobuilder

**Fortobuilder** is a lightweight `PATH` shim for Foundry's `forge` CLI that caches Git submodule dependencies locally so you can build, test, and develop smart contract projects offline or across repositories without repeatedly re-downloading the same libraries.

## How It Works

Fortobuilder wraps your `forge` executable and transparently intercepts dependency-sensitive commands (`build`, `test`, `script`, `coverage`, `install`, and `update`). All other `forge` commands pass straight through to the underlying Foundry binary untouched.

1. **Interactive Resolution Prompt:** When you run an intercepted `forge` command in an interactive terminal, Fortobuilder asks if you want to resolve missing dependencies from your local cache before running Foundry.
2. **Commit-Exact Local Restoration:** If approved, Fortobuilder inspects your project's `.gitmodules` and `HEAD` tree to determine the exact commit hash pinned for each submodule (including nested submodules up to 10 levels deep). Empty or missing submodule directories are populated from `~/.Fortobuilder/libs` and checked out to the exact commit your project expects.
3. **Targeted Fallback Fetch:** If a library is already cached locally but lacks the specific commit hash your project pins, Fortobuilder performs a shallow single-commit fetch (`git fetch --depth 1`) for just that commit rather than cloning the entire repository.
4. **Automatic Cache Sync:** Whenever an intercepted `forge` command finishes successfully (`exit code 0`), Fortobuilder scans your project for any newly resolved submodules, clones them as standalone repositories into `~/.Fortobuilder/libs`, and indexes them in `~/.Fortobuilder/registry.json` for future projects.

## Key Features

- **Zero-Config Drop-In Shim:** Works seamlessly with existing `forge` workflows—no changes to `foundry.toml` or project structure required.
- **Deterministic Version Pinning:** Restores dependencies at the exact Git commit recorded in your repository, preventing version drift across projects.
- **Nested Submodule Support:** Recursively resolves and caches transitive dependencies (e.g., libraries that depend on `forge-std` or OpenZeppelin internally).
- **URL Normalization & Deduplication:** Normalizes repository URLs (stripping `.git` suffixes, trailing slashes, and casing differences) so the same library is cached once and shared across all local projects.
- **CI/Non-Interactive Safe:** Automatically bypasses prompts when `stdin` is not a TTY, allowing automated scripts and CI pipelines to run uninterrupted.

## Installation

Install Python 3 and Git first. Foundry (`forge`) should also be installed to use Fortobuilder with Foundry projects.

```bash
git clone https://github.com/0xactlysis/Fortobuilder.git
cd Fortobuilder
bash scripts/install.sh
```

The installer copies the shim to `~/.Fortobuilder/bin/forge` and adds that directory to your `PATH` in `~/.bashrc` or `~/.zshrc`. Restart your terminal or source the shell configuration file to use it.

## Local Storage Layout

Fortobuilder stores all cached libraries and metadata inside `~/.Fortobuilder`:

```text
~/.Fortobuilder/
├── bin/
│   └── forge          # Fortobuilder CLI shim
├── libs/
│   └── <name>-<hash>/ # Standalone cached Git repositories
└── registry.json      # Maps normalized Git URLs to local cache paths
```

## Shell Support

The installer adds Fortobuilder to `PATH` in `~/.bashrc` or `~/.zshrc`, depending on your current shell.
