#!/usr/bin/env python3
import configparser
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

project_root = Path.cwd()
REGISTRY_FILE = Path.home() / ".Fortobuilder" / "registry.json"
LIBS_DIR = Path.home() / ".Fortobuilder" / "libs"
INTERCEPTED_SUBCOMMANDS = {"build", "test", "script", "coverage", "install", "update"}


def normalize_url(url):
    cleaned_url = url.strip().lower().rstrip("/")
    if cleaned_url.endswith(".git"):
        cleaned_url = cleaned_url[:-4]
    return cleaned_url


def confirm_local_resolution(subcommand):
    #means you must be on a live terminal (typing directly into the terminal yourself) for the yes/no prompt to ask you
    if not sys.stdin.isatty():
        return False

    prompt_message = (
        f"A foundry command intercepted 'forge {subcommand}' which requires an active "
        "internet connection. Do you want to resolve dependencies locally using fortobuilder: "
    )
    user_answer = input(prompt_message).strip().lower()

    if user_answer == "yes" or user_answer == "y":
        return True
    else:
        print("[Fortobuilder] Cancelled.")
        return False


def parse_gitmodules(repo_dir):
    gitmodules_path = repo_dir / ".gitmodules"
    if not gitmodules_path.exists():
        return {}

    parser = configparser.ConfigParser(interpolation=None)
    parser.read(gitmodules_path, encoding="utf-8")

    path_to_url = {}
    for section in parser.sections():
        path = parser.get(section, "path", fallback="").strip().rstrip("/")
        url = parser.get(section, "url", fallback="").strip()
        if path != "" and url != "":
            path_to_url[path] = normalize_url(url)

    return path_to_url


def get_commit_hash_for_path(repo_dir, stored_path):
    clean_path = stored_path.strip().rstrip("/")
    result = subprocess.run(
        ["git", "rev-parse", f"HEAD:{clean_path}"],
        cwd=repo_dir,
        capture_output=True,
        text=True,
    )
    if result.returncode == 0:
        return result.stdout.strip()

    return None


def collect_submodules(repo_dir):
    path_to_url = parse_gitmodules(repo_dir)
    submodules = {}
    for stored_path, url in path_to_url.items():
        commit_hash = get_commit_hash_for_path(repo_dir, stored_path)
        submodules[stored_path] = {
            "url": url,
            "commit": commit_hash,
        }

    return submodules


def load_registry():
    if not REGISTRY_FILE.exists():
        return {}

    with REGISTRY_FILE.open("r", encoding="utf-8") as file:
        raw_registry = json.load(file)

    normalized_registry = {}
    for raw_url, entry in raw_registry.items():
        clean_url = normalize_url(raw_url)
        normalized_registry[clean_url] = entry

    return normalized_registry


def save_registry(registry):
    REGISTRY_FILE.parent.mkdir(parents=True, exist_ok=True)
    with REGISTRY_FILE.open("w", encoding="utf-8") as file:
        json.dump(registry, file, indent=2)


def is_library_resolved(source_dir, expected_url):
    if not source_dir.exists():
        return False

    if not any(source_dir.iterdir()):
        return False

    result = subprocess.run(
        ["git", "remote", "get-url", "origin"],
        cwd=source_dir,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return False

    actual_url = normalize_url(result.stdout)
    if actual_url != normalize_url(expected_url):
        return False

    return True


def has_commit(repo_dir, commit_hash):
    result = subprocess.run(
        ["git", "cat-file", "-e", f"{commit_hash}^{{commit}}"],
        cwd=repo_dir,
        capture_output=True,
    )
    return result.returncode == 0


def ensure_commit_in_cache(cached_dir, commit_hash):
    if not commit_hash:
        return True

    if has_commit(cached_dir, commit_hash):
        return True

    print(f"[Fortobuilder] Commit {commit_hash[:7]} missing from cache, fetching target commit...")
    targeted = subprocess.run(
        ["git", "fetch", "--depth", "1", "origin", commit_hash],
        cwd=cached_dir,
        capture_output=True,
        text=True,
    )
    if targeted.returncode != 0:
        print(f"[Fortobuilder] Targeted fetch failed for {cached_dir.name}: {targeted.stderr.strip()}")
        return False

    return has_commit(cached_dir, commit_hash)


def copy_library_to_cache(source_dir, url):
    url = normalize_url(url)
    if not url:
        print(f"[Fortobuilder] Aborting cache for {source_dir}: no URL supplied.")
        return None

    LIBS_DIR.mkdir(parents=True, exist_ok=True)
    lib_name = source_dir.name
    url_hash = hashlib.sha256(url.encode("utf-8")).hexdigest()[:8]
    dest_dir = LIBS_DIR / f"{lib_name}-{url_hash}"

    if dest_dir.exists() and any(dest_dir.iterdir()):
        return dest_dir

    if dest_dir.exists():
        shutil.rmtree(dest_dir)

    # 1. Clone from local disk (resolves submodule .git pointer into a real standalone .git dir)
    clone_res = subprocess.run(
        ["git", "clone", "--no-local", str(source_dir), str(dest_dir)],
        capture_output=True,
        text=True,
    )
    if clone_res.returncode != 0:
        shutil.rmtree(dest_dir, ignore_errors=True)
        print(f"[Fortobuilder] Failed to cache {lib_name}: {clone_res.stderr.strip()}")
        return None

    # 2. Point origin back to the real GitHub URL so future `git fetch origin` works
    remote_res = subprocess.run(
        ["git", "remote", "set-url", "origin", url],
        cwd=dest_dir,
        capture_output=True,
        text=True,
    )
    if remote_res.returncode != 0:
        shutil.rmtree(dest_dir, ignore_errors=True)
        print(f"[Fortobuilder] Failed to set origin for {lib_name}: {remote_res.stderr.strip()}")
        return None

    print(f"[Fortobuilder] Cached {lib_name} -> {dest_dir}")
    return dest_dir


def restore_from_cache(repo_dir, registry=None, depth=0, max_depth=10):
    if depth > max_depth:
        return

    if registry is None:
        registry = load_registry()

    submodules = collect_submodules(repo_dir)

    for stored_path, info in submodules.items():
        url = info["url"]
        commit_hash = info["commit"]
        target_dir = repo_dir / stored_path

        #If target_dir exists and has at least one item inside (any(...) is True), skip restoring it and leave your existing files alone.
        if not (target_dir.exists() and any(target_dir.iterdir())):
            if url in registry:
                cached_dir = Path(registry[url]["cache_path"])
                if cached_dir.exists() and any(cached_dir.iterdir()):
                    if not ensure_commit_in_cache(cached_dir, commit_hash):
                        print(f"[Fortobuilder] Skipping {stored_path}: commit {commit_hash[:7]} unavailable.")
                        continue

                    #If we reach this line, target_dir is not non-empty. If it still exists, it is an empty folder, so shutil.rmtree(target_dir) removes it cleanly before shutil.copytree creates it fresh.
                    if target_dir.exists():
                        shutil.rmtree(target_dir)

                    target_dir.parent.mkdir(parents=True, exist_ok=True)
                    #shutil.copytree(src, dst) creates the destination folder using the exact name in dst, not the name of src. It does not nest the hashed folder inside target_dir
                    shutil.copytree(cached_dir, target_dir, symlinks=True)

                    if commit_hash:
                        checkout_res = subprocess.run(
                            ["git", "checkout", "--quiet", commit_hash],
                            cwd=target_dir,
                            capture_output=True,
                            text=True,
                        )
                        if checkout_res.returncode != 0:
                            print(
                                f"[Fortobuilder] Warning: restored {cached_dir.name} but failed to checkout "
                                f"{commit_hash[:7]}: {checkout_res.stderr.strip()}"
                            )
                            continue

                    rel_display = target_dir.relative_to(project_root)
                    print(f"[Fortobuilder] Restored {cached_dir.name} -> {rel_display}")

        # Recurse into nested submodules if this folder has its own .gitmodules
        if (target_dir / ".gitmodules").exists():
            restore_from_cache(target_dir, registry=registry, depth=depth + 1, max_depth=max_depth)


def sync_registry_with_resolved(repo_dir, registry=None, depth=0, max_depth=10):
    if depth > max_depth:
        return False

    is_root_call = registry is None
    if is_root_call:
        registry = load_registry()

    registry_updated = False
    submodules = collect_submodules(repo_dir)

    for stored_path, info in submodules.items():
        url = info["url"]
        source_dir = repo_dir / stored_path

        if not is_library_resolved(source_dir, url):
            continue

        # Case 1: Library is in registry.json, but its folder is missing from ~/.Fortobuilder/libs
        if url in registry:
            cached_dir = Path(registry[url]["cache_path"])
            if not cached_dir.exists() or not any(cached_dir.iterdir()):
                new_cache_path = copy_library_to_cache(source_dir, url)
                if new_cache_path is not None:
                    registry[url]["cache_path"] = str(new_cache_path)
                    registry_updated = True

        # Case 2: Library was resolved on disk, but is not in registry.json yet
        else:
            cached_path = copy_library_to_cache(source_dir, url)
            if cached_path is not None:
                registry[url] = {
                    "name": source_dir.name,
                    "cache_path": str(cached_path),
                }
                registry_updated = True

        # Recurse to cache any nested submodules inside this library
        if (source_dir / ".gitmodules").exists():
            if sync_registry_with_resolved(source_dir, registry=registry, depth=depth + 1, max_depth=max_depth):
                registry_updated = True

    if is_root_call and registry_updated is True:
        save_registry(registry)

    return registry_updated


def find_real_forge():
    current_script = Path(__file__).resolve()
    raw_path = os.environ.get("PATH", "")
    path_entries = raw_path.split(os.pathsep)

    for entry in path_entries:
        if entry == "":
            continue
        candidate = Path(entry) / "forge"
        if candidate.is_file() and os.access(candidate, os.X_OK):
            if candidate.resolve() != current_script:
                return str(candidate)

    return None


def run_forge(forge_args):
    forge_binary = find_real_forge()
    if forge_binary is None:
        print("[Fortobuilder] Error: real forge executable not found in PATH.")
        return 127

    try:
        result = subprocess.run([forge_binary] + forge_args)
        return result.returncode
    except KeyboardInterrupt:
        return 130


def main():
    forge_args = sys.argv[1:]
    if forge_args:
        subcommand = forge_args[0]
    else:
        subcommand = ""

    if subcommand not in INTERCEPTED_SUBCOMMANDS:
        exit_code = run_forge(forge_args)
        sys.exit(exit_code)

    should_resolve = confirm_local_resolution(subcommand)

    if should_resolve is True:
        restore_from_cache(project_root)

    exit_code = run_forge(forge_args)

    if exit_code == 0:
        sync_registry_with_resolved(project_root)

    sys.exit(exit_code)


if __name__ == "__main__":
    main()