import configparser
import json
import shutil
import subprocess
import sys
from pathlib import Path

project_root = Path.cwd()
REGISTRY_FILE = Path.home() / ".Fortobuilder" / "registry.json"
MISSING_FILE = Path.home() / ".Fortobuilder" / "missing.json"
LIBS_DIR = Path.home() / ".Fortobuilder" / "libs"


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


def parse_gitmodules():
    gitmodules_path = project_root / ".gitmodules"
    if not gitmodules_path.exists():
        return {}

    parser = configparser.ConfigParser(interpolation=None)
    parser.read(gitmodules_path, encoding="utf-8")

    path_to_url = {}
    for section in parser.sections():
        path = parser.get(section, "path", fallback="").strip()
        url = parser.get(section, "url", fallback="").strip()
        if path != "" and url != "":
            path_to_url[path] = url

    return path_to_url


def get_commit_hash_for_path(stored_path):
    result = subprocess.run(
        ["git", "rev-parse", f"HEAD:{stored_path}"],
        cwd=project_root,
        capture_output=True,
        text=True,
    )
    if result.returncode == 0:
        return result.stdout.strip()

    return None


def attach_commit_hashes(path_to_url):
    submodules = {}
    for stored_path, url in path_to_url.items():
        commit_hash = get_commit_hash_for_path(stored_path)
        submodules[stored_path] = {
            "url": url,
            "commit": commit_hash,
        }

    return submodules


def check_tracked(submodules):
    registry = load_registry()

    for stored_path, info in submodules.items():
        if info["url"] in registry:
            info["is_tracked"] = True
        else:
            info["is_tracked"] = False

    return submodules


def save_missing(submodules):
    missing_submodules = {}

    for stored_path, info in submodules.items():
        if info["is_tracked"] is False:
            url = info["url"]
            missing_submodules[url] = {
                "path": stored_path,
            }

    MISSING_FILE.parent.mkdir(parents=True, exist_ok=True)
    with MISSING_FILE.open("w", encoding="utf-8") as file:
        json.dump(missing_submodules, file, indent=2)

    return missing_submodules


def collect_missing_submodules():
    path_to_url = parse_gitmodules()
    submodules = attach_commit_hashes(path_to_url)
    check_tracked(submodules)
    missing_submodules = save_missing(submodules)
    return submodules, missing_submodules


def load_registry():
    if REGISTRY_FILE.exists():
        with REGISTRY_FILE.open("r", encoding="utf-8") as file:
            return json.load(file)
    else:
        return {}


def save_registry(registry):
    REGISTRY_FILE.parent.mkdir(parents=True, exist_ok=True)
    with REGISTRY_FILE.open("w", encoding="utf-8") as file:
        json.dump(registry, file, indent=2)


def is_library_resolved(stored_path, expected_url):
    source_dir = project_root / stored_path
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

    actual_url = result.stdout.strip()
    if actual_url != expected_url:
        return False

    return True


def copy_library_to_cache(stored_path):
    LIBS_DIR.mkdir(parents=True, exist_ok=True)

    source_dir = project_root / stored_path
    lib_name = Path(stored_path).name
    dest_dir = LIBS_DIR / lib_name

    # If the library already exists and is non-empty in libs, skip copying
    if dest_dir.exists() and any(dest_dir.iterdir()):
        return dest_dir

    # Clean up an empty leftover folder before copying
    if dest_dir.exists():
        shutil.rmtree(dest_dir)

    shutil.copytree(source_dir, dest_dir, symlinks=True)
    print(f"[Fortobuilder] Cached {lib_name} -> {dest_dir}")
    return dest_dir


def restore_from_cache(submodules):
    registry = load_registry()

    for stored_path, info in submodules.items():
        url = info["url"]

        if url not in registry:
            continue

        cached_dir = Path(registry[url]["cache_path"])
        if not cached_dir.exists() or not any(cached_dir.iterdir()):
            continue

        target_dir = project_root / stored_path
#If target_dir exists and has at least one item inside (any(...) is True), skip it and leave your existing files alone.
        if target_dir.exists() and any(target_dir.iterdir()):
            continue
#If we reach this line, target_dir is not non-empty. If it still exists, it is an empty folder, so shutil.rmtree(target_dir) removes it cleanly before shutil.copytree creates it fresh.
        if target_dir.exists():
            shutil.rmtree(target_dir)

        target_dir.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(cached_dir, target_dir, symlinks=True)
        print(f"[Fortobuilder] Restored {cached_dir.name} -> {stored_path}")


def cache_resolved_missing(missing_submodules):
    registry = load_registry()
    registry_updated = False

    for url, info in missing_submodules.items():
        stored_path = info["path"]

        if not is_library_resolved(stored_path, url):
            continue

        if url in registry:
            existing_cache = Path(registry[url]["cache_path"])
            if existing_cache.exists() and any(existing_cache.iterdir()):
                continue

        dest_dir = copy_library_to_cache(stored_path)
        registry[url] = {
            "name": Path(stored_path).name,
            "cache_path": str(dest_dir),
        }
        registry_updated = True

    if registry_updated is True:
        save_registry(registry)


def sync_registry_with_resolved(submodules):
    registry = load_registry()
    registry_updated = False
\
    for stored_path, info in submodules.items():
        url = info["url"]

        if not is_library_resolved(stored_path, url):
            continue

        # Case 1: Library is in registry.json, but its folder is missing from ~/.Fortobuilder/libs
        if url in registry:
            cached_dir = Path(registry[url]["cache_path"])
            if not cached_dir.exists() or not any(cached_dir.iterdir()):
                new_cache_path = copy_library_to_cache(stored_path)
                registry[url]["cache_path"] = str(new_cache_path)
                registry_updated = True

        # Case 2: Library was resolved on disk, but is not in registry.json yet
        else:
            cached_path = copy_library_to_cache(stored_path)
            registry[url] = {
                "name": Path(stored_path).name,
                "cache_path": str(cached_path),
            }
            registry_updated = True

    if registry_updated is True:
        save_registry(registry)


def run_forge(forge_args):
    forge_binary = shutil.which("forge")
    if forge_binary is None:
        print("[Fortobuilder] Error: forge executable not found.")
        return 127

    try:
        result = subprocess.run([forge_binary] + forge_args)
        return result.returncode
    except KeyboardInterrupt:
        return 130


def main():
    forge_args = sys.argv[1:]
    subcommand = forge_args[0]

    should_resolve = confirm_local_resolution(subcommand)
    submodules, missing_submodules = collect_missing_submodules()

    if should_resolve is True:
        restore_from_cache(submodules)
        exit_code = run_forge(forge_args)
    else:
        exit_code = run_forge(forge_args)

    if exit_code == 0:
        cache_resolved_missing(missing_submodules)
        sync_registry_with_resolved(submodules)

    sys.exit(exit_code)


if __name__ == "__main__":
    main()