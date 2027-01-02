"""Deterministic minimal contexts, both at startup and for on-demand builds."""
import io, os, sys, subprocess, tarfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SPECS={
    "linux":("forge-linux:1","Dockerfile",()),
    "backend":("forge-backend:2","Dockerfile.backend",("backend-requirements.txt",)),
    "go":("forge-go:4","Dockerfile.go",("sdk/go.mod","sdk/go.sum","sdk/warm.go")),
    "engine":("forge-engine:3","Dockerfile.engine",())
}

def context(name,root=ROOT):
    tag,recipe,files=SPECS[name]
    buf=io.BytesIO()
    with tarfile.open(fileobj=buf,mode='w',format=tarfile.USTAR_FORMAT) as tar:
        for src in (recipe,*files):
            path=root/src
            if not path.is_file() or path.is_symlink() or not path.stat().st_size:
                raise ValueError(f"Не найден или пуст файл {path}. Распакуй весь архив в новую папку.")
            raw=path.read_bytes()
            info=tarfile.TarInfo("Dockerfile" if src==recipe else src)
            info.size=len(raw)
            tar.addfile(info,io.BytesIO(raw))
    return buf.getvalue()

def args(name):
    flags=["--build-arg","BASE="+(os.getenv("FORGE_BASE") or "debian:bookworm-slim")] if name=="linux" else []
    return ["build",*flags,"-t",SPECS[name][0],"-"]

def check():
    for name in SPECS:
        with tarfile.open(fileobj=io.BytesIO(context(name))) as tar:
            paths=tar.getnames()
            for line in tar.extractfile("Dockerfile").read().decode().splitlines():
                if not line.startswith("COPY ") or "--from=" in line: continue
                source=line.split()[-2]
                if not any(p==source or (source.endswith("/") and p.startswith(source)) for p in paths):
                    raise ValueError(f"{name}: нет {source} для COPY")
            print(f"{name} ✓ {', '.join(paths)}")

if __name__=="__main__":
    try:
        if sys.argv[1:]==["--check"]: check()
        elif sys.argv[1:] and sys.argv[1] in SPECS:
            name=sys.argv[1]
            raise SystemExit(subprocess.run(["docker",*args(name)],input=context(name)).returncode)
        else: raise SystemExit("Используй --check, linux, backend, go или engine")
    except (ValueError,OSError) as exc: raise SystemExit(str(exc))
