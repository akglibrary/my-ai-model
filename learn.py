#!/usr/bin/env python3
"""Read one project or a folder of Mezzio projects, and save their conventions in a model."""
import argparse, json, os, re, subprocess, sys, urllib.request
from pathlib import Path

HOME = Path(__file__).resolve().parent          # folder that holds the Modelfile
BASE = "qwen3.5:4b"
URL = "http://localhost:11434/api/generate"
SKIP = {"vendor", "node_modules", ".git", "data", "cache", "dist", "build",
        ".angular", ".venv", "venv", "env", "__pycache__", "test", "tests"}
SAMPLES = [
    # PHP
    "*Handler.php", "*HandlerFactory.php", "*Controller.php", "*Repository.php",
    "ConfigProvider.php", "routes.php",
    # Angular
    "*.component.ts", "*.service.ts", "app.routes.ts", "app.config.ts",
    # Python
    "views.py", "models.py", "main.py", "app.py",
    # JavaScript
    "index.js", "app.js",
]
MANIFESTS = ["composer.json", "package.json", "requirements.txt", "pyproject.toml"]
MAX_SAMPLES = 6
SUMMARIES = HOME / "summaries"               # one saved summary per project
OPTIONS = {"num_ctx": 8192, "temperature": 0.1}
SECRET = re.compile(r"""((?:password|passwd|secret|token|api_?key)\w*['"]?\s*(?:=>|=|:)\s*)(['"]).*?\2""", re.I)


def read(path, limit):
    # hide obvious hard-coded passwords and keys
    return SECRET.sub(r"\1\2***\2", path.read_text(errors="ignore"))[:limit]
START, END = "[LEARNED PROJECT RULES]", "[END PROJECT RULES]"


def files(root):
    for folder, dirs, names in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP)
        for name in sorted(names):
            # never read secrets: local config and .env files
            if name.startswith(".env") or ".local." in name or name.endswith("local.php"):
                continue
            path = Path(folder, name)
            if not path.is_symlink():
                yield path


def is_mezzio(folder):
    manifest = folder / "composer.json"
    return manifest.is_file() and '"mezzio/' in manifest.read_text(errors="ignore")


def find_projects(folder):
    # a folder without composer.json may hold many Mezzio projects
    if not (folder / "composer.json").is_file():
        children = sorted(p for p in folder.iterdir() if p.is_dir() and is_mezzio(p))
        if children:
            return children
    return [folder]


def collect(root):
    # src/App holds skeleton files, so pick samples from the real code first
    found = sorted(files(root), key=lambda p: p.relative_to(root).as_posix().startswith("src/App/"))
    tree = "\n".join(str(p.relative_to(root)) for p in found
                     if p.suffix in (".php", ".js", ".ts", ".py"))
    parts = ["FILE LIST:\n" + tree[:3000]]
    for name in MANIFESTS:
        if (root / name).is_file():
            parts.append(f"{name}:\n{read(root / name, 1200)}")
    samples = []
    for pattern in SAMPLES:
        match = next((p for p in found if p.match(pattern)), None)
        if match and match not in samples:
            samples.append(match)
    for path in samples[:MAX_SAMPLES]:
        parts.append(f"{path.relative_to(root)}:\n{read(path, 1800)}")
    return "\n\n".join(parts)


def ask(prompt, limit):
    body = json.dumps({"model": BASE, "prompt": prompt, "stream": False, "think": False,
                       "options": OPTIONS}).encode()
    request = urllib.request.Request(URL, body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=1800) as response:
        text = json.load(response)["response"].replace('"""', "").strip()
    # cut at the end of a line, never in the middle of a word
    return text if len(text) <= limit else text[:limit].rsplit("\n", 1)[0]


def summarise(text, limit=2500):
    return ask("Below are parts of a software project. List its coding conventions as at most "
               "15 short bullet points: language and framework version, folder layout, "
               "naming, structure of classes or components, data access, responses. Only state what you can see.\n\n" + text,
               limit)


def merge(summaries):
    text = "\n\n".join(f"PROJECT {name}:\n{rules}" for name, rules in summaries)
    return ask("Below are the coding conventions of several projects of one team. Merge them into "
               "one short list. First the rules common to most projects, then the differences, "
               "with the project name, at most 2 short bullets for each project. Every project must be listed. "
               "Do not add anything new.\n\n" + text, 6000)


def update_modelfile(content, rules):
    content = re.sub(rf"\n*{re.escape(START)}.*?{re.escape(END)}", "", content, flags=re.S)
    match = re.search(r'SYSTEM\s+"""(.*?)"""', content, flags=re.S)
    if not match:
        sys.exit('No SYSTEM """ ... """ block found in Modelfile.')
    system = f"{match.group(1).rstrip()}\n\n{START}\n{rules}\n{END}\n"
    return content[:match.start(1)] + system + content[match.end(1):]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", help="a project, or a folder of Mezzio projects")
    parser.add_argument("--summary", action="store_true", help="only summarise this project and save it")
    parser.add_argument("--merge", action="store_true", help="make the model from the saved summaries")
    parser.add_argument("--threads", type=int, help="CPU threads to use (fewer = less load)")
    parser.add_argument("--name", help="model name (default: my-<folder name>)")
    args = parser.parse_args()
    if args.threads:
        OPTIONS["num_thread"] = args.threads
    if args.merge:
        saved = sorted(SUMMARIES.glob("*.md"))
        if not args.name or args.folder or args.summary or not saved:
            parser.error("Use: --merge --name NAME, after running --summary for your projects")
        folder, projects = None, []
    elif not args.folder or not args.folder.is_dir():
        parser.error(f"Folder not found: {args.folder}")
    else:
        folder = args.folder.resolve()
        projects = find_projects(folder)
    if args.summary:
        if len(projects) != 1:
            parser.error("--summary needs one project folder")
        print(f"Summarising {folder.name}...")
        rules = summarise(collect(folder), 1500)
        SUMMARIES.mkdir(exist_ok=True)
        (SUMMARIES / f"{folder.name}.md").write_text(rules)
        print(f"\n{rules}\n\nSaved: summaries/{folder.name}.md")
        return
    model = args.name or "my-" + (re.sub(r"[^a-z0-9]+", "-", folder.name.lower()).strip("-") or "project")
    base = (HOME / "Modelfile").read_text()
    if args.merge:
        print(f"Merging {len(saved)} saved summaries...")
        rules = merge([(path.stem, path.read_text()) for path in saved])
    elif len(projects) == 1:
        print("Reading project and summarising. This can take a few minutes...")
        rules = summarise(collect(projects[0]))
    else:
        print(f"Reading {len(projects)} projects. This can take a long time...")
        summaries = []
        for number, project in enumerate(projects, 1):
            print(f"[{number}/{len(projects)}] {project.name}")
            summaries.append((project.name, summarise(collect(project), 1500)))
        print("Merging the rules...")
        rules = merge(summaries)
    print("\n" + rules + "\n")
    if input(f"Create the model '{model}' with these rules? (y/n): ").strip().lower() != "y":
        sys.exit("Nothing changed.")
    target = HOME / f"Modelfile.{model}"      # your main Modelfile is not changed
    target.write_text(update_modelfile(base, rules))
    subprocess.run(["ollama", "create", model, "-f", str(target)], check=True)
    print(f"""Done. Add this under 'models:' in ~/.continue/config.yaml (only once):

  - name: {model}
    provider: ollama
    model: {model}
    roles:
      - chat
      - edit
      - apply
""")


if __name__ == "__main__":
    main()
