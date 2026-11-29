#!/usr/bin/env python3
"""Setup va don dep cho bo tao video. Chay: python setup_video.py"""
from __future__ import annotations
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import venv

ROOT = Path(__file__).resolve().parent
ENGINE = ROOT / '2d-long-form'
MODEL_NAME = 'sherpa-onnx-zipformer-vi-int8-2025-04-20'
MODEL = ENGINE / 'models' / MODEL_NAME
URL = f'https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/{MODEL_NAME}.tar.bz2'
ENGINE_ENV = ROOT / 'local-tts' / 'venv'
TTS_ENV = ROOT / 'korva-tts' / 'venv'
PACKAGES = {'skia':'skia-python', 'numpy':'numpy', 'scipy':'scipy', 'soundfile':'soundfile', 'sherpa_onnx':'sherpa-onnx'}
IS_WIN = os.name == 'nt'


def python_in(env):
    return env / ('Scripts/python.exe' if IS_WIN else 'bin/python')


def run(args, **kw):
    print('>', ' '.join(map(str, args)), flush=True)
    return subprocess.run([str(x) for x in args], check=True, **kw)


def executable(p):
    try:
        return p.is_file() and subprocess.run([str(p), '-c', 'import sys; print(sys.version_info >= (3,10))'], capture_output=True, text=True, timeout=10).stdout.strip() == 'True'
    except (OSError, subprocess.TimeoutExpired):
        return False


def module_ok(env, name):
    p = python_in(env)
    if not executable(p): return False
    try:
        return subprocess.run([str(p), '-c', f'import {name}'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30).returncode == 0
    except (OSError, subprocess.TimeoutExpired): return False


def model_ok():
    return all(any(MODEL.glob(f'{part}*.onnx')) for part in ('encoder', 'decoder', 'joiner')) and (MODEL / 'tokens.txt').is_file()


def tts_model_ok():
    bases = [ROOT / 'korva-tts' / 'assets']
    for hub in (ROOT / 'korva-tts' / 'hf-cache' / 'hub', Path.home() / '.cache' / 'huggingface' / 'hub'):
        bases.extend((hub / 'models--dogenthq--KorvaTTS' / 'snapshots').glob('*'))
    names = ('duration_predictor.onnx', 'text_encoder.onnx', 'vector_estimator.onnx', 'vocoder.onnx', 'tts.json', 'unicode_indexer.json')
    return any(all((base / 'onnx' / n).is_file() for n in names) and (base / 'voice_styles' / 'hoang_nam.json').is_file() for base in bases)


def check():
    result = {}
    result['Python >= 3.10'] = sys.version_info >= (3, 10)
    result['Engine source'] = (ENGINE / 'engine' / '__main__.py').is_file()
    result['ffmpeg'] = shutil.which('ffmpeg') is not None
    result['ffprobe'] = shutil.which('ffprobe') is not None
    result['Moi truong engine'] = executable(python_in(ENGINE_ENV))
    for name in PACKAGES: result[f'engine: {name}'] = module_ok(ENGINE_ENV, name)
    result['Model canh loi tieng Viet'] = model_ok()
    result['Moi truong TTS'] = executable(python_in(TTS_ENV))
    for name in ('korvatts', 'onnxruntime', 'numpy', 'soundfile'): result[f'TTS: {name}'] = module_ok(TTS_ENV, name)
    result['Model TTS va giong hoang_nam'] = tts_model_ok()
    print('\n--- KET QUA KIEM TRA ---')
    for key, ok in result.items(): print(f"[{'OK' if ok else 'THIEU'}] {key}")
    print('GPU NVIDIA:', 'co nvidia-smi' if shutil.which('nvidia-smi') else 'khong phat hien nvidia-smi')
    print('Chu y: kiem tra import khong dam bao CUDA chay duoc.')
    return result


def ensure_env(path):
    if executable(python_in(path)): return
    if path.exists() and any(path.iterdir()):
        raise RuntimeError(f'Moi truong {path} hong hoac khac he dieu hanh. Hay doi ten thu muc nay roi chay lai; script khong tu xoa.')
    path.parent.mkdir(parents=True, exist_ok=True)
    print('Tao moi truong:', path)
    venv.EnvBuilder(with_pip=True).create(path)


def install_ffmpeg():
    if IS_WIN:
        if not shutil.which('winget'): raise RuntimeError('Khong tim thay winget; cai FFmpeg thu cong roi mo terminal moi.')
        run(['winget', 'install', '--id', 'Gyan.FFmpeg', '--exact', '--accept-package-agreements', '--accept-source-agreements'])
        print('Neu ffmpeg chua nhan duoc, hay mo terminal moi roi chay lai.')
        return
    if not sys.platform.startswith('linux'): raise RuntimeError('He dieu hanh chua duoc ho tro.')
    prefix = [] if hasattr(os, 'geteuid') and os.geteuid() == 0 else ['sudo']
    if shutil.which('apt-get'):
        run(prefix + ['apt-get', 'update']); run(prefix + ['apt-get', 'install', '-y', 'ffmpeg', 'python3-venv'])
    elif shutil.which('dnf'): run(prefix + ['dnf', 'install', '-y', 'ffmpeg', 'python3'])
    elif shutil.which('pacman'): run(prefix + ['pacman', '-S', '--needed', 'ffmpeg', 'python'])
    else: raise RuntimeError('Khong tim thay apt, dnf hoac pacman; hay cai ffmpeg thu cong.')


def download_asr():
    MODEL.parent.mkdir(parents=True, exist_ok=True)
    if MODEL.exists(): raise RuntimeError(f'Model chua day du tai {MODEL}; hay doi ten thu muc de giu lai truoc khi tai lai.')
    print('Tai model ASR tieng Viet (~60 MB):', URL)
    with tempfile.TemporaryDirectory(dir=MODEL.parent) as td:
        temp = Path(td); archive = temp / 'model.tar.bz2'
        urllib.request.urlretrieve(URL, archive)
        with tarfile.open(archive, 'r:bz2') as tf:
            for member in tf.getmembers():
                target = (temp / member.name).resolve()
                if not target.is_relative_to(temp.resolve()) or member.issym() or member.islnk() or not (member.isfile() or member.isdir()):
                    raise RuntimeError('File nen co duong dan hoac lien ket khong an toan.')
            tf.extractall(temp)
        source = temp / MODEL_NAME
        if not source.is_dir() or not all(any(source.glob(f'{x}*.onnx')) for x in ('encoder','decoder','joiner')) or not (source/'tokens.txt').is_file():
            raise RuntimeError('Model tai ve khong day du.')
        source.rename(MODEL)


def install(full):
    if sys.version_info < (3, 10): raise RuntimeError('Can Python 3.10 tro len.')
    if not (ENGINE/'engine'/'__main__.py').is_file(): raise RuntimeError('Khong tim thay source 2d-long-form ben canh script.')
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'): install_ffmpeg()
    for env in (ENGINE_ENV, TTS_ENV): ensure_env(env)
    todo = list(PACKAGES.values()) if full else [pkg for mod,pkg in PACKAGES.items() if not module_ok(ENGINE_ENV, mod)]
    if todo: run([python_in(ENGINE_ENV), '-m', 'pip', 'install', *todo])
    if full or not all(module_ok(TTS_ENV, m) for m in ('korvatts','onnxruntime','numpy','soundfile')):
        run([python_in(TTS_ENV), '-m', 'pip', 'install', 'korvatts'])
    if not model_ok(): download_asr()
    if not tts_model_ok():
        print('Tai model Korva TTS va giong ve korva-tts/assets...')
        code = "from huggingface_hub import snapshot_download; snapshot_download(repo_id='dogenthq/KorvaTTS', allow_patterns=['onnx/*','voice_styles/*'], local_dir=" + repr(str(ROOT / 'korva-tts' / 'assets')) + ")"
        run([python_in(TTS_ENV), '-c', code])
        if not tts_model_ok(): raise RuntimeError('Model TTS tai ve chua day du; hay chay lai.')
    print('\nCPU la mac dinh; GPU NVIDIA can runtime CUDA/cuDNN tuong thich.')
    print('Cai GPU la tuy chon rieng, khong tu thay runtime dang co.')
    check()


def projects():
    found=[]
    for parent in (ROOT / 'work', ROOT, ENGINE):
        if not parent.is_dir(): continue
        for p in parent.iterdir():
            if p.is_dir() and not p.is_symlink() and (p/'story.json').is_file() and (p/'script.txt').is_file(): found.append(p)
    return sorted(set(found))


def safe_path(path):
    path = Path(path)
    if path.is_symlink() or not path.resolve().is_relative_to(ROOT.resolve()) or path.resolve() == ROOT.resolve():
        raise RuntimeError(f'Duong dan khong an toan: {path}')
    # Khong di qua symlink/junction ben trong workspace.
    current = path
    while current != ROOT:
        if current.is_symlink() or (hasattr(current, 'is_junction') and current.is_junction()): raise RuntimeError(f'Khong xu ly lien ket: {current}')
        current = current.parent
    return path


def size(path):
    if path.is_file(): return path.stat().st_size
    return sum(f.stat().st_size for f in path.rglob('*') if f.is_file() and not f.is_symlink())


def select(items):
    for i,p in enumerate(items,1):
        try: print(f'{i}. {p.relative_to(ROOT)} ({size(p)/1048576:.1f} MB)')
        except OSError: print(f'{i}. {p.relative_to(ROOT)} (khong doc duoc kich thuoc)')
    if not items: print('Khong co muc phu hop.'); return []
    answer=input('Nhap so cach nhau bang dau phay, all de chon tat ca, Enter de huy: ').strip().lower()
    if not answer: return []
    if answer == 'all': return items
    try:
        nums = [int(n.strip()) for n in answer.split(',')]
        if not nums or any(n < 1 or n > len(items) for n in nums): raise ValueError()
        return [items[n-1] for n in sorted(set(nums))]
    except ValueError:
        print('Lua chon khong hop le.'); return []


def cleanup():
    ps=projects()
    print('\n1. File tam render (work cua project)\n2. Video dau ra trong out (tu chon video da dang)\n3. File ung vien giong TTS (voice_candidates)\n0. Quay lai')
    choice=input('Chon: ').strip()
    if choice == '1': items=[p/'work' for p in ps if (p/'work').is_dir()]
    elif choice == '2': items=[f for p in ps if (p/'out').is_dir() for f in (p/'out').iterdir() if f.is_file() and f.suffix.lower() in ('.mp4','.mov','.mkv','.webm')]
    elif choice == '3': items=[p/'voice_candidates' for p in ps if (p/'voice_candidates').is_dir()]
    else: return
    items=[safe_path(p) for p in items]
    picked=select(items)
    if not picked: return
    print('\nSe xoa vinh vien:')
    for p in picked: print(' -',p.relative_to(ROOT))
    if input('Nhap XOA de xac nhan: ').strip() != 'XOA': print('Da huy.'); return
    for p in picked:
        safe_path(p)
        if p.is_dir(): shutil.rmtree(p)
        else: p.unlink()
        print('Da xoa:',p.relative_to(ROOT))


def main():
    print('THIET LAP VIDEO | thu muc:', ROOT)
    while True:
        try:
            print('\n1. Kiem tra / cai cong cu\n2. Don dep source va video\n0. Thoat')
            c=input('Chon: ').strip()
            if c == '0': break
            if c == '1':
                check(); print('\n1. Cai day du\n2. Chi cai thu con thieu\n0. Quay lai')
                c2=input('Chon: ').strip()
                if c2 in ('1','2'): install(c2=='1')
            elif c == '2': cleanup()
        except (RuntimeError, OSError, subprocess.CalledProcessError, tarfile.TarError, ValueError) as e:
            print('\nLOI:',e)
        except (EOFError, KeyboardInterrupt): print('\nDa thoat.'); break

if __name__ == '__main__': main()
