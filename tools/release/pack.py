"""Packs the folder of a lobby server, with the rights that the programs need on Linux: pack.py <folder> <folder with the installation> <where to> <system>"""
import io
import sys
import tarfile
import zipfile
from pathlib import Path

folder, install, out, system = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]
files = {p.name: p.read_bytes() for p in sorted(folder.iterdir()) if p.is_file()}
if system == "windows":
    with zipfile.ZipFile(out / f"{folder.name}.zip", "w", zipfile.ZIP_DEFLATED, compresslevel=9) as pack:
        for name, data in files.items():
            pack.writestr(f"{folder.name}/{name}", data)
else:
    files |= {p.name: p.read_bytes().replace(b"\r\n", b"\n") for p in sorted(install.iterdir())}
    with tarfile.open(out / f"{folder.name}.tar.gz", "w:gz") as pack:
        for name, data in files.items():
            info = tarfile.TarInfo(f"{folder.name}/{name}")
            info.size, info.mode, info.mtime = len(data), 0o755 if name in ("zero-aeterna-lobby", "install.sh") else 0o644, int((folder / name if (folder / name).exists() else install / name).stat().st_mtime)
            pack.addfile(info, io.BytesIO(data))
