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
    if REGISTRY_FILE.exists():
        with REGISTRY_FILE.open("r", encoding="utf-8") as file:
            registry = json.load(file)
    else:
        registry = {}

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

    with MISSING_FILE.open("w", encoding="utf-8") as file:
        json.dump(missing_submodules, file, indent=2)

    return missing_submodules


def collect_missing_submodules():
    submodules = parse_gitmodules()
    check_tracked(submodules)
    missing_submodules = save_missing(submodules)
    return missing_submodules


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
    missing_submodules = collect_missing_submodules()

    if should_resolve is True:
        exit_code = run_forge(forge_args)
    else:
        exit_code = run_forge(forge_args)

    sys.exit(exit_code)


if __name__ == "__main__":
    main()