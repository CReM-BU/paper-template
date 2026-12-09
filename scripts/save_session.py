"""save_session.py -- record the Python and package versions a script or notebook used.

The README's "Environment" section is built from the files this writes, so
nobody has to look up versions by hand at submission time.

Use (run from the repository root):

    import sys; sys.path.insert(0, "scripts")
    from save_session import save_session
    ...                       # your analysis
    save_session("fig4d")     # last line: writes env/sessionInfo_fig4d.txt

Commit that file with the script. Re-running the script overwrites it.
"""
from __future__ import annotations

import datetime
import platform
import sys
from importlib import metadata
from pathlib import Path


def save_session(name: str, dir: str = "env") -> Path:
    if not name:
        raise ValueError('give save_session() a name, e.g. save_session("fig4d")')
    safe = "".join(c if c.isalnum() or c in "._-" else "_" for c in name)
    # Packages that are imported in this session, mapped to their installed versions
    top = {m.split(".")[0] for m in list(sys.modules)}
    dists = metadata.packages_distributions()
    used = sorted({d for mod in top for d in dists.get(mod, [])}, key=str.lower)
    lines = [
        f"# Written by save_session() on {datetime.datetime.now():%Y-%m-%d %H:%M}",
        f"Python {platform.python_version()}",
        f"Platform: {platform.platform()}",
        "",
        "Imported packages:",
    ]
    for d in used:
        try:
            lines.append(f"{d}=={metadata.version(d)}")
        except metadata.PackageNotFoundError:
            pass
    out = Path(dir)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"sessionInfo_{safe}.txt"
    path.write_text("\n".join(lines) + "\n")
    print(f"Saved package versions to {path}")
    return path


if __name__ == "__main__":
    save_session(sys.argv[1] if len(sys.argv) > 1 else "session")
