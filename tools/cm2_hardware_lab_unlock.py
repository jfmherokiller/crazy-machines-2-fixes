#!/usr/bin/env python3
"""Crazy Machines 2 (Steam 1.06.0385, cm2.dll sha256 2045a8f9...): let the labs flagged "needs PhysX hardware" start without a PPU.

CM2MenuMode::PlayLab / EditLab call StaticIsPhysicsHardwarePresent (0x1014f2d0) only for labs with flag 0x800000 and refuse to start
them when it returns 0. Nothing else uses the probe. Each `test eax,eax; jne +0x60` after the call becomes `test eax,eax; jmp +0x60`,
so the lab starts as if the probe had said yes. The physics setup is not touched: the hardware fluid (CM2FluidShowerHead) is then
created and simulated on the CPU by the PhysX core.

Found and written by darknetcs (villevu/UnhobbleX#4), who offered it for this repository.

usage: cm2_hardware_lab_unlock.py GAME_DIR [--restore]     (keeps cm2.dll.orig)
"""
import hashlib, os, shutil, sys

SITES = [(0xcbd18, "85c07560"), (0xcc038, "85c07560")]          # PlayLab 0x100ccc38 / EditLab 0x100cc918 (file offsets)
SHA = "2045a8f98f308123be562c46211a8d7b8de3348f41d77b47be06c357bee975d5"

game = next((a for a in sys.argv[1:] if not a.startswith("--")), ".")
path = os.path.join(game, "cm2.dll"); orig = path + ".orig"
if "--restore" in sys.argv:
    if os.path.exists(orig): shutil.copy2(orig, path); os.remove(orig); print("cm2.dll restored")
    else: print("no cm2.dll.orig: nothing to restore")
    sys.exit(0)
data = bytearray(open(path, "rb").read())
have = [data[o:o + 4].hex() for o, _ in SITES]
if all(h == w[:4] + "eb" + w[6:] for h, (_, w) in zip(have, SITES)): sys.exit("cm2.dll: already patched")
if hashlib.sha256(data).hexdigest() != SHA: sys.exit("cm2.dll is not the 1.06.0385 Steam build this was made for; nothing written")
for (o, want), h in zip(SITES, have):
    if h != want: sys.exit("cm2.dll+%#x: unexpected bytes %s; nothing written" % (o, h))
if not os.path.exists(orig): shutil.copy2(path, orig)
for o, _ in SITES: data[o + 2] = 0xEB
open(path, "wb").write(data)
print("cm2.dll: hardware labs unlocked (2 jumps); sha256 %s" % hashlib.sha256(data).hexdigest()[:16])
