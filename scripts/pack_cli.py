"""Build pokeldn for PKForge (github.com/ArchieDxncan/PKForge): the launchers alone, as `pokeldn.exe --run bin/....py`,
with no desktop app, Flet client or ESP32 firmware. The layout under dist/pokeldn matches scripts/pack_app.py's, so
the launchers find bin/, the PKHeX helper and Unicorn where they always do (pokeldn.app.paths.ROOT)."""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from pokeldn import __version__  # noqa: E402
import pack_app  # noqa: E402

ROOT = pack_app.ROOT
ENTRY = ROOT / "pokeldn" / "app" / "entry.py"
# What only the desktop app or the boards use; the launchers PKForge runs import none of it.
EXCLUDED = ("flet", "flet_desktop", "flet_cli", "gui", "esptool", "esp_pylib", "bleak")


def main() -> int:
    argparse.ArgumentParser(description=__doc__).parse_args()
    if not (pack_app.UNICORN / pack_app.MARKER_UNICORN).is_file():
        raise SystemExit("Missing the ARM-only Unicorn. Build it with python scripts/build_unicorn.py (needs CMake).")
    service = ROOT / "services" / "pkhex"
    subprocess.run(["dotnet", "publish", str(service), "-c", "Release", "-r", pack_app.runtime_id(),
                    "-o", str(service / "dist"), "-warnaserror"], check=True)
    helper = service / "dist" / ("pokeldn-pkhex.exe" if sys.platform == "win32" else "pokeldn-pkhex")
    with tempfile.TemporaryDirectory(prefix="pokeldn-cli-") as folder:
        stage = Path(folder) / "files"
        for name in pack_app.runtime_files():
            if name.startswith(("gui/", "docs/")):
                continue
            dest = stage / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / name, dest)
        data = [(stage / name, name) for name in ("bin", "pokeldn", "vendor/LDN/ldn", "config") if (stage / name).exists()]
        data += [(helper, "services/pkhex/dist"), (stage / "LICENSE", "."), (stage / "vendor/LDN/LICENSE", "vendor/LDN")]
        data += [(path, "unicorn/lib") for path in (pack_app.UNICORN / "lib").iterdir()]
        scripts = sorted(p.stem for p in (stage / "bin").glob("*.py"))
        args = [sys.executable, "-m", "PyInstaller", str(ENTRY), "--name", "pokeldn", "--onedir", "--console", "-y",
                "--distpath", str(ROOT / "dist"), "--workpath", str(Path(folder) / "build"), "--specpath", folder,
                f"--paths={ROOT}", f"--paths={ROOT / 'bin'}", f"--paths={ROOT / 'vendor' / 'LDN'}",
                *[f"--hidden-import={s}" for s in scripts],
                *[f"--collect-submodules={m}" for m in pack_app.PLUGIN_PACKAGES if m != "serial"],
                "--collect-binaries=Crypto", "--collect-data=certifi", "--copy-metadata=websockets",
                "--collect-submodules=pokeldn", "--collect-submodules=unicorn", "--collect-submodules=ldn",
                *[f"--exclude-module={m}" for m in (*pack_app.platform_excludes(), *EXCLUDED)],
                *[f"--add-data={src}{os.pathsep}{dest}" for src, dest in data]]
        if sys.platform == "win32":
            args += ["--icon", str(ROOT / "gui" / "assets" / "icon.ico")]
        env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(ROOT), *filter(None, [os.environ.get("PYTHONPATH")])]))
        result = subprocess.run(args, cwd=folder, env=env).returncode
    if result != 0:
        return result
    exe = ROOT / "dist" / "pokeldn" / ("pokeldn.exe" if sys.platform == "win32" else "pokeldn")
    if not exe.is_file():
        raise SystemExit("PyInstaller produced no pokeldn executable.")
    if sys.platform == "win32":
        # Unicorn faults in a Control Flow Guard process (pack_app.clear_cfg).
        pack_app.clear_cfg(exe)
    print(f"pokeldn {__version__} for PKForge: {exe}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
