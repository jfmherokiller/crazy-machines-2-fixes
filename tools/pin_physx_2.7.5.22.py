#!/usr/bin/env python3
"""Pin the PhysX 2.7.5.22 core (from NVIDIA PhysX System Software 9.09.1112) for Crazy Machines 2.

Crazy Machines 2 asks for PhysX SDK 2.7.5. Newer 2.7.5 cores, including the 2.7.5.43 build in the
9.13.1220 installer that Steam runs, change the simulation, and some experiments can no longer be solved.
The community fix is a system-wide downgrade to 9.09.1112, which breaks other PhysX games.

This script gives the game the old core privately instead:
  1. downloads the official installer from NVIDIA (or uses --installer FILE) and checks its SHA-256
  2. pulls the embedded MSI out of the installer and extracts it with 7-Zip
  3. copies the 2.7.5.22 core, cooking library and physxcudart_20.dll into <game>/UnhobbleX_PhysX/v2.7.5/
  4. renames the game's own 2.8.4.4 PhysXCore.dll / PhysXCooking.dll to *.orig, because a loader that
     looks next to itself first would otherwise pick them up

The private folder is read by the UnhobbleX PhysXLoader.dll (https://github.com/villevu/UnhobbleX).
The stock 2.8.3 loader the game ships does not look there: install UnhobbleX's loader first.

Nothing from NVIDIA is redistributed here; everything is downloaded from NVIDIA's own server.
Requires Python 3.8+ and 7-Zip (7z / 7zz on PATH, or the default Windows install location).

usage: pin_physx_2.7.5.22.py GAME_DIR [--installer PhysX_9.09.1112_SystemSoftware.exe] [--restore]
"""
import argparse, hashlib, os, shutil, subprocess, sys, tempfile, urllib.request

URL = "https://us.download.nvidia.com/Windows/9.09.1112/PhysX_9.09.1112_SystemSoftware.exe"
INSTALLER_SHA256 = "04ff724f80576c7bd070a4f9f0bce29021e132584469aab410012dd62ecfa199"
OLE_MAGIC = bytes.fromhex("d0cf11e0a1b11ae1")
MSI_OFFSET = 0x5DE2D3   # the first OLE header in the Wise installer is the MSI

# (file name inside the MSI, name in UnhobbleX_PhysX/v2.7.5, SHA-256)
FILES = [
    ("PhysXCore.dll.242632C8_8886_3E94_B29E_3E1B5BF2CC41", "PhysXCore.dll",
     "bf85b66d3a8ca3b202d104e807278679b7c5b3ec88dbe3046a9c1c2bcaab0ee1"),   # 2.7.5.22, 4,789,528 bytes
    ("NxCooking.dll.242632C8_8886_3E94_B29E_3E1B5BF2CC41", "PhysXCooking.dll",
     "36b97030110176a4310d7ccd7eae7456c4850760ab7fe35eb520974658956ebb"),   # 2.7.5.22, 390,424 bytes
    ("physxcudart_20.dll.8411CAB1_77D8_41F8_B107_07F845725F8D", "physxcudart_20.dll",
     "e7b1965ab2ba441c2f4040f6203c10e7d9f02bfbb794a25d2a022d95b6f01c70"),   # imported by the 2.7.5.22 core
]
PIN_DIR = os.path.join("UnhobbleX_PhysX", "v2.7.5")
GAME_CORES = ["PhysXCore.dll", "PhysXCooking.dll"]   # the game's 2.8.4.4 files


def sha256(path_or_bytes):
    h = hashlib.sha256()
    if isinstance(path_or_bytes, (bytes, bytearray)):
        h.update(path_or_bytes)
    else:
        with open(path_or_bytes, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
    return h.hexdigest()


def find_7z():
    for name in ("7z", "7zz", "7za"):
        p = shutil.which(name)
        if p:
            return p
    for p in (r"C:\Program Files\7-Zip\7z.exe", r"C:\Program Files (x86)\7-Zip\7z.exe"):
        if os.path.exists(p):
            return p
    sys.exit("7-Zip not found: install it (7z on PATH) and run again")


def restore(game):
    pin = os.path.join(game, PIN_DIR)
    if os.path.isdir(pin):
        shutil.rmtree(pin)
        print(f"removed {PIN_DIR}")
    for name in GAME_CORES:
        orig = os.path.join(game, name + ".orig")
        if os.path.exists(orig):
            os.replace(orig, os.path.join(game, name))
            print(f"restored {name}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("game", help="Crazy Machines 2 folder (contains cm2.exe)")
    ap.add_argument("--installer", help="already downloaded PhysX_9.09.1112_SystemSoftware.exe")
    ap.add_argument("--restore", action="store_true", help="undo: remove the pinned core, put the game's files back")
    a = ap.parse_args()
    if not os.path.exists(os.path.join(a.game, "cm2.exe")):
        sys.exit(f"{a.game}: cm2.exe not found")
    if a.restore:
        return restore(a.game)

    with tempfile.TemporaryDirectory() as tmp:
        exe = a.installer
        if not exe:
            exe = os.path.join(tmp, "PhysX_9.09.1112_SystemSoftware.exe")
            print(f"downloading {URL}")
            urllib.request.urlretrieve(URL, exe)
        if sha256(exe) != INSTALLER_SHA256:
            sys.exit(f"{exe}: SHA-256 mismatch, not the expected 9.09.1112 installer")
        with open(exe, "rb") as f:
            data = f.read()
        if data[MSI_OFFSET:MSI_OFFSET + 8] != OLE_MAGIC:
            sys.exit("embedded MSI not found at the expected offset")
        msi = os.path.join(tmp, "PhysX-9.09.1112.msi")
        with open(msi, "wb") as f:
            f.write(data[MSI_OFFSET:])
        out = os.path.join(tmp, "msi")
        names = [n for n, _, _ in FILES]
        r = subprocess.run([find_7z(), "x", "-y", f"-o{out}", msi] + names, capture_output=True, text=True)
        if r.returncode not in (0, 1):   # 1 = warnings (trailing data after the MSI)
            sys.exit(f"7-Zip failed:\n{r.stdout}\n{r.stderr}")

        pin = os.path.join(a.game, PIN_DIR)
        os.makedirs(pin, exist_ok=True)
        for src, dst, want in FILES:
            p = os.path.join(out, src)
            if not os.path.exists(p) or sha256(p) != want:
                sys.exit(f"{src}: missing or wrong SHA-256 after extraction")
            shutil.copyfile(p, os.path.join(pin, dst))
            print(f"{PIN_DIR}{os.sep}{dst}  ok")

    for name in GAME_CORES:
        p = os.path.join(a.game, name)
        if os.path.exists(p) and not os.path.exists(p + ".orig"):
            os.replace(p, p + ".orig")
            print(f"{name} -> {name}.orig")
    print("done: the UnhobbleX loader now loads PhysX 2.7.5.22 from", PIN_DIR)


if __name__ == "__main__":
    main()
