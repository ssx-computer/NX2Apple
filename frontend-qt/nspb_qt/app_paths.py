"""One portable folder for everything the launcher writes.

The Windows front end used to spread its state over `%LOCALAPPDATA%\\NS Port Builder`:
downloaded toolchains (LLVM-MinGW, the .NET SDK, Python, PortableGit), the iPhoneOS SDK,
the build venv, logs, the shim files and every temporary build file. On a machine with a
small system drive that fills C: before a first build finishes, and it makes a checkout
impossible to move or back up as one unit.

Everything now lives under a single root, next to the app:

    <root>\\data\\tools              LLVM-MinGW, .NET SDK, Python, PortableGit, downloads
    <root>\\data\\sdks               iPhoneOS*.sdk
    <root>\\data\\venv               the Python venv a build runs in
    <root>\\data\\logs               last-run.log
    <root>\\data\\tmp                temporary files (also exported as TEMP/TMP)
    <root>\\data\\shim               the Windows shims
    <root>\\data\\toolchain.json     the tool overrides the Dependencies page writes

`<root>` is the folder holding the executable for a packaged build, and the repository
checkout for a source run (`frontend-qt`'s parent), so a checkout keeps its own toolchain
and runtime state in the checkout. Nothing is written to `%LOCALAPPDATA%` or any other
system-drive user folder unless `NSPB_DATA_DIR` points there.

Moving it: set `NSPB_DATA_DIR` to an absolute path, or to a path relative to the current
directory. The old layout can be kept with
`NSPB_DATA_DIR=%LOCALAPPDATA%\\NS Port Builder` (macOS: `~/Library/Application Support/NS Port Builder`).
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

APP_NAME = 'NS Port Builder'
#: Folder created inside the install root unless `NSPB_DATA_DIR` says otherwise.
DATA_DIR_NAME = 'data'


def install_root() -> Path:
    """The folder the portable data root hangs off.

    A packaged (PyInstaller) build: the folder holding the executable, so re-extracting the
    zip does not take the toolchain with it.
    A source run: the repository checkout, which is `frontend-qt`'s parent (this file lives at
    `frontend-qt/nspb_qt/app_paths.py`), so `python -m nspb_qt` from any directory still keeps
    its data beside the checkout.
    """
    if getattr(sys, 'frozen', False):
        return Path(sys.executable).resolve().parent
    meipass = getattr(sys, '_MEIPASS', None)
    if meipass:
        # PyInstaller 6 onedir: `_internal` is what _MEIPASS points at; the app folder is above it.
        return Path(meipass).resolve().parent
    return Path(__file__).resolve().parents[2]


def data_root() -> Path:
    """The portable data folder, honouring `NSPB_DATA_DIR` when it is set.

    Default: `<install_root>/data`. A packaged build must never start with its data *inside* the
    app folder itself (`<app>/_internal`), because PyInstaller copies `nspb_qt` there and a user's
    data would then live among read-only bundle files. For a source run the install root is the
    checkout, so the data sits beside `frontend-qt/`.
    """
    override = (os.environ.get('NSPB_DATA_DIR') or '').strip()
    if override:
        p = Path(os.path.expandvars(override)).expanduser()
        return p if p.is_absolute() else (Path.cwd() / p)
    return install_root() / DATA_DIR_NAME


def tools_dir() -> Path:
    """Downloaded toolchains and their archives (LLVM-MinGW, .NET, Python, git, downloads/)."""
    return data_root() / 'tools'


def sdk_cache_dir() -> Path:
    """Extracted iPhoneOS SDKs."""
    return data_root() / 'sdks'


def venv_dir() -> Path:
    """The Python venv the launcher creates and the build runs in."""
    return data_root() / 'venv'


def logs_dir() -> Path:
    return data_root() / 'logs'


def tmp_dir() -> Path:
    """Temporary build files, kept with the rest instead of on the system drive."""
    return data_root() / 'tmp'


def shim_dir() -> Path:
    return data_root() / 'shim'


def git_dir() -> Path:
    """PortableGit, when the app downloaded its own."""
    return data_root() / 'git'


def dotnet_dir() -> Path:
    """The .NET SDK the S2Arm bootstrap installs itself (when it cannot use a tools/ copy)."""
    return data_root() / 'dotnet'


def toolchain_config_path() -> Path:
    """`toolchain.json`, the folder overrides the Dependencies panel writes."""
    return data_root() / 'toolchain.json'


def state_dir() -> Path:
    """Library state, the iOS shell cache and the app's own settings files."""
    return data_root()


def make_dir(path: Path) -> Path:
    """`mkdir -p` that tolerates a read-only or missing parent (callers fall back)."""
    try:
        path.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
    return path


def configure_process_temp() -> Path | None:
    """Point `tempfile` at the portable tmp folder for this process, when that is safe.

    Apple's `metal.exe` (and the shim's path rewriting) cannot open a non-ASCII path, so a
    checkout under a non-ASCII folder keeps the system TEMP and lets `toolchain.ascii_temp_dir`
    pick its own fallback. `child_env()` exports the same folder as TEMP/TMP to every child.
    """
    path = tmp_dir()
    try:
        os.fspath(path).encode('ascii')
    except UnicodeEncodeError:
        return None
    make_dir(path)
    if not path.is_dir():
        return None
    tempfile.tempdir = str(path)
    for key in ('TMPDIR', 'TEMP', 'TMP'):
        os.environ[key] = str(path)
    return path
