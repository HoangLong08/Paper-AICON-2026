"""Sinh một Kaggle script TỰ CHỨA từ mã nguồn trong repo.

Port từ 4-/scripts/build_kaggle_script.py (paper #4), thêm:
  --cpu            bỏ ensure_gpu() + probe resnet (notebook CPU cho E1–E5)
  --pip "a b c"    pip install trước khi chạy entry (skyfield, sgp4, tifffile)
  nhúng thêm data/tle/*.txt|json và configs/*.yaml (text) để E0 chạy được trên Kaggle
  ghép /kaggle/input/<notebook-trước>/results/<x> -> repo/results/<x> (cache đặc trưng, lịch pass)

    python scripts/build_kaggle_script.py --entry scripts/run_features.py --config configs/feat.yaml
    python scripts/build_kaggle_script.py --cpu --pip "skyfield==1.55 sgp4==2.27" \
        --entry scripts/run_fl.py --entry-args "--config configs/e3_sched.yaml --shard 0/3" --name e3_shard0

Vì sao sinh tự động: mã trên Kaggle PHẢI là bản sao NGUYÊN VĂN của repo tại một
commit; script in ra commit + sha12 từng file để đối chiếu (CLAUDE.md §5.3).
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import lzma
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def repo_files() -> list[str]:
    out = [p.relative_to(ROOT).as_posix() for p in (ROOT / "src").rglob("*.py") if "__pycache__" not in p.parts]
    out += [p.relative_to(ROOT).as_posix() for p in (ROOT / "configs").rglob("*.yaml")]
    if (ROOT / "configs" / "journal" / "_plan.json").exists():   # plan journal (Amendment 4)
        out += ["configs/journal/_plan.json"]
    out += [p.relative_to(ROOT).as_posix() for p in (ROOT / "data" / "tle").glob("*") if p.suffix in (".txt", ".json")]
    out += ["scripts/run_orbit.py"]  # run_fl.py gọi nó khi thiếu lịch pass
    return sorted(set(out))


def git_commit() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, stderr=subprocess.DEVNULL).decode().strip()
    except Exception:
        return "no-git"


def git_dirty() -> bool:
    try:
        return bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT).decode().strip())
    except Exception:
        return True


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--entry", default="scripts/run_fl.py")
    ap.add_argument("--entry-args", default="")
    ap.add_argument("--config", default=None, help="chỉ để đặt tên + ghi vào docstring; config đã nhúng sẵn")
    ap.add_argument("--name", default=None)
    ap.add_argument("--cpu", action="store_true")
    ap.add_argument("--pip", default="", help="gói pip cài trước entry")
    ap.add_argument("--out", default=None)
    ap.add_argument("--env", default="", help='biến môi trường thêm cho entry, "K=V;K2=V2" (vd. nấc leo thang tất định)')
    args = ap.parse_args()

    commit, dirty = git_commit(), git_dirty()
    files = repo_files() + [args.entry]
    payload, digests = {}, {}
    for rel in sorted(set(files)):
        t = (ROOT / rel).read_text(encoding="utf-8")
        payload[rel] = t
        digests[rel] = hashlib.sha256(t.encode("utf-8")).hexdigest()[:12]
    exp_name = args.name or (Path(args.config).stem if args.config else Path(args.entry).stem)

    L: list[str] = []
    add = L.append
    add('"""Kaggle runner — SINH TỰ ĐỘNG bởi scripts/build_kaggle_script.py. KHÔNG SỬA TAY.')
    add("")
    add(f"Commit nguồn : {commit}")
    add(f"Working tree : {'DIRTY — có thay đổi chưa commit' if dirty else 'sạch'}")
    add(f"Entry        : {args.entry} {args.entry_args}")
    add(f"Chế độ       : {'CPU' if args.cpu else 'GPU'}   pip: {args.pip or '(không)'}")
    add(f"Env thêm     : {args.env or '(không)'}")
    add('"""')
    add("")
    add("import base64, hashlib, lzma, os, shutil, subprocess, sys")
    add("from pathlib import Path")
    add("")
    add(f'SOURCE_COMMIT = "{commit}"')
    add(f"SOURCE_DIRTY = {dirty}")
    add(f"ENTRY = {args.entry!r}")
    add(f"ENTRY_ARGS = {args.entry_args.split()!r}")
    add(f"NEED_GPU = {not args.cpu}")
    add(f"PIP = {args.pip.split()!r}")
    extra_env = dict(kv.split("=", 1) for kv in args.env.split(";") if kv.strip())
    add(f"EXTRA_ENV = {extra_env!r}")
    add('REPO = Path("/kaggle/working/repo")')
    add("")
    add("FILES = {")
    for rel, text in payload.items():
        blob = base64.b85encode(lzma.compress(text.encode("utf-8"), preset=9)).decode("ascii")
        add(f'    "{rel}": (')
        for i in range(0, len(blob), 120):
            add(f'        "{blob[i:i+120]}"')
        add("    ),")
    add("}")
    add("")
    add("EXPECTED_SHA12 = {")
    for rel, d in digests.items():
        add(f'    "{rel}": "{d}",')
    add("}")
    add("")
    add("")
    add("def materialize():")
    add("    for rel, blob in FILES.items():")
    add("        p = REPO / rel")
    add("        p.parent.mkdir(parents=True, exist_ok=True)")
    add("        text = lzma.decompress(base64.b85decode(blob)).decode('utf-8')")
    add("        got = hashlib.sha256(text.encode('utf-8')).hexdigest()[:12]")
    add("        if got != EXPECTED_SHA12[rel]:")
    add("            raise SystemExit(f'sha không khớp cho {rel}: {got} != {EXPECTED_SHA12[rel]}')")
    add("        p.write_text(text, encoding='utf-8')")
    add("        print(f'[file] {rel:40s} sha12={got}')")
    add("")
    add("")
    add("LINKED = []")
    add("")
    add("")
    add("def link_inputs():")
    add('    """Output của notebook trước (kernel_sources) -> repo/results/<x>. Không copy lại ra output.')
    add("    Kaggle mount ở /kaggle/input/datasets/<owner>/<slug>/ và /kaggle/input/notebooks/<owner>/<slug>/")
    add("    (layout 2026) hoặc /kaggle/input/<slug>/ (cũ) -> tìm đệ quy thư mục tên 'results' tới độ sâu 4.\"\"\"")
    add("    root = Path('/kaggle/input')")
    add("    if not root.exists(): return")
    add("    print('[in  ] /kaggle/input:', [p.name for p in root.iterdir()])")
    add("    found = []")
    add("    for depth in range(1, 5):")
    add("        found += [p for p in root.glob('/'.join(['*'] * depth) + '/results') if p.is_dir()]")
    add("    for res in sorted(set(found)):")
    add("        for p in sorted(res.iterdir()):")
    add("            dst = REPO / 'results' / p.name")
    add("            if p.is_dir() and not dst.exists():")
    add("                shutil.copytree(p, dst)")
    add("                LINKED.append(p.name)")
    add("                print(f'[in  ] {p} -> results/{p.name}')")
    add("")
    add("")
    add("def ensure_gpu():")
    add('    """P100 = sm_60; torch mặc định (cu12x) có thể không hỗ trợ -> thử matmul THẬT (paper #4)."""')
    add("    import torch")
    add("    if not torch.cuda.is_available():")
    add("        raise SystemExit('[gpu ] KHÔNG có GPU — dừng.')")
    add("    cap = torch.cuda.get_device_capability(0)")
    add("    print(f'[gpu ] {torch.cuda.get_device_name(0)} sm_{cap[0]}{cap[1]}, torch {torch.__version__}')")
    add("    try:")
    add("        a = torch.randn(64, 64, device='cuda'); _ = (a @ a).sum().item(); torch.cuda.synchronize()")
    add("        print('[gpu ] matmul thật: OK'); return")
    add("    except Exception as e:")
    add("        print(f'[gpu ] matmul thật: HỎNG ({type(e).__name__}) -> cài torch cu118')")
    add("    r = subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'torch==2.7.1', 'torchvision==0.22.1',")
    add("                        '--index-url', 'https://download.pytorch.org/whl/cu118'], capture_output=True, text=True, timeout=1800)")
    add("    if r.returncode != 0:")
    add("        print('\\n'.join(r.stderr.splitlines()[-15:])); raise SystemExit('[gpu ] cài torch cu118 thất bại')")
    add("    print('[gpu ] đã cài torch cu118 (process con sẽ dùng bản mới)')")
    add("")
    add("")
    add("def main():")
    add("    print('=' * 72); print(f'commit nguồn : {SOURCE_COMMIT}'); print(f'working tree : {\"DIRTY\" if SOURCE_DIRTY else \"sạch\"}'); print('=' * 72)")
    add("    materialize()")
    add("    link_inputs()")
    add("    if PIP:")
    add("        r = subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', *PIP], capture_output=True, text=True, timeout=1200)")
    add("        print(f'[pip ] {PIP} rc={r.returncode}'); ")
    add("        if r.returncode != 0: print(r.stderr[-2000:]); raise SystemExit('[pip ] thất bại')")
    add("    if NEED_GPU:")
    add("        ensure_gpu()")
    add("    env = dict(os.environ, PYTHONPATH=str(REPO), TORCH_HOME='/kaggle/working/torchhub',")
    add("               SOURCE_COMMIT=SOURCE_COMMIT, SOURCE_DIRTY=str(SOURCE_DIRTY), **EXTRA_ENV)")
    add("    print(f'[env ] EXTRA_ENV={EXTRA_ENV}', flush=True)")
    add("    if NEED_GPU:")
    add("        probe = (\"import torch, torchvision; print(f'[env ] torch {torch.__version__} torchvision {torchvision.__version__}');\"")
    add("                 \"a=torch.randn(8,8,device='cuda'); (a@a).sum().item(); torch.cuda.synchronize(); print('[env ] matmul con: OK');\"")
    add("                 \"from torchvision.models import resnet18, ResNet18_Weights; m=resnet18(weights=ResNet18_Weights.IMAGENET1K_V1);\"")
    add("                 \"print(f'[env ] resnet18 IMAGENET1K_V1 loaded, {sum(p.numel() for p in m.parameters()):,} params')\")")
    add("        subprocess.run([sys.executable, '-c', probe], env=env, check=True)")
    add("    cmd = [sys.executable, str(REPO / ENTRY), *ENTRY_ARGS]")
    add("    print(f'[run ] {\" \".join(cmd[1:])}', flush=True)")
    add("    r = subprocess.run(cmd, cwd=str(REPO), env=env)")
    add("    src = REPO / 'results'")
    add("    if src.exists():")
    add("        dst = Path('/kaggle/working/results')")
    add("        if dst.exists(): shutil.rmtree(dst)")
    add("        shutil.copytree(src, dst, ignore=lambda d, names: [n for n in names if Path(d) == src and n in LINKED])")
    add("        for f in sorted(dst.rglob('*')):")
    add("            if f.is_file() and 'curves' not in f.parts: print(f'[out ] {f.relative_to(dst)}  {f.stat().st_size:,} B')")
    add("    shutil.rmtree(REPO, ignore_errors=True)  # không đẩy mã nguồn + input đã copy vào output")
    add("    raise SystemExit(r.returncode)")
    add("")
    add("")
    add("if __name__ == '__main__':")
    add("    main()")

    out = Path(args.out) if args.out else ROOT / "notebooks" / f"kaggle_{exp_name}.py"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"commit {commit}  dirty={dirty}")
    print(f"{len(payload)} file nhúng, {out.stat().st_size:,} B -> {out}")
    for rel, d in digests.items():
        print(f"  {d}  {rel}")


if __name__ == "__main__":
    main()
