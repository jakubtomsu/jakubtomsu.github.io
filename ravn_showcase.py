from pathlib import Path
import html
import os
import shutil
import subprocess
import sys

RAVN_DIR = Path("ravn")
SITE_DIR = Path("_ravn_site")
TEMPLATE_PATH = Path(__file__).with_name("ravn_index_template.html")

EXAMPLES = [
    "triangle",
    "debugdraw",
]


def fail(msg: str, code: int = 1) -> None:
    print(f"[ERROR] {msg}", file=sys.stderr)
    sys.exit(code)


def run(cmd: list[str]) -> None:
    print(f"> {' '.join(cmd)}", flush=True)
    res = subprocess.run(cmd)
    if res.returncode != 0:
        fail(f"Command failed (exit {res.returncode}): {' '.join(cmd)}", res.returncode)


def render_card(name: str, has_thumb: bool) -> str:
    safe = html.escape(name)
    if has_thumb:
        thumb = f'<img src="./{safe}/preview.png" alt="{safe} preview" loading="lazy">'
    else:
        thumb = f'<div class="placeholder">{safe}</div>'

    return f"""    <a class="card" href="./{safe}/">
      <div class="thumb">{thumb}</div>
      <div class="meta"><span class="name">{safe}</span></div>
    </a>"""


def main() -> None:
    if not RAVN_DIR.is_dir():
        fail(f"Missing directory: {RAVN_DIR.resolve()}")

    if not TEMPLATE_PATH.is_file():
        fail(f"Missing template: {TEMPLATE_PATH}")

    if shutil.which("odin") is None:
        fail("'odin' not found on PATH")

    slang_lib = "slang-compiler.dll" if os.name == "nt" else "libslang.so"
    if not Path(slang_lib).is_file():
        fail(f"Missing {slang_lib} in {Path.cwd()}")

    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    if "__cards" not in template:
        fail(f"Template {TEMPLATE_PATH} is missing __cards placeholder")

    if SITE_DIR.exists():
        shutil.rmtree(SITE_DIR)
    SITE_DIR.mkdir(parents=True)

    shaderc_pkg = (RAVN_DIR / "shaderc").as_posix()
    web_export_pkg = (RAVN_DIR / "web_export").as_posix()

    cards = []
    for name in EXAMPLES:
        example_dir = RAVN_DIR / "examples" / name
        if not example_dir.is_dir():
            fail(f"Example directory not found: {example_dir}")

        target = example_dir.as_posix()
        dest = (SITE_DIR / name).resolve()

        run(["odin", "run", shaderc_pkg, "--", target, "-targets:WGSL", "-release"])
        run([
            "odin", "run", web_export_pkg, "--", target,
            f"-out:{dest}", f"-title:RAVN - {name}",
        ])

        thumb_src = example_dir / "preview.png"
        has_thumb = thumb_src.is_file()
        if has_thumb:
            shutil.copy2(thumb_src, dest / "preview.png")

        cards.append(render_card(name, has_thumb))

    index_html = template.replace("__cards", "\n".join(cards))
    (SITE_DIR / "index.html").write_text(index_html, encoding="utf-8")
    print(f"Done building site: {SITE_DIR.resolve()}")


if __name__ == "__main__":
    main()
