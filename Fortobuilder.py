import configparser
from pathlib import Path

project_root = Path.cwd()

def parse_gitmodules():
    parser = configparser.ConfigParser(interpolation=None)
    parser.read(project_root / ".gitmodules", encoding="utf-8")

    path_to_url = {}
    for section in parser.sections():
        path = parser.get(section, "path", fallback="").strip()
        url = parser.get(section, "url", fallback="").strip()
        if path != "" and url != "":
            path_to_url[path] = url

    return path_to_url