#!/usr/bin/env python3
"""Crazy Machines 2 (Steam 1.06.0385, cm2.dll 2014-09-29): fix crashes in the old add-ons (Back to the Shop, Stone Age).

Root cause: cm2.dll 1.06 inserted CM2PlayMode::CreatePendingElement(CM2ElementDesc*) at vtable slot 48 (+0xC0),
moving IsExperimentEditor() to slot 49 (+0xC4). addon01.dll (2011-02-28) and addon02.dll (2011-03-08) were built
against the old header and still call slot 48 expecting IsExperimentEditor(). They actually call CreatePendingElement
with no argument; it pops 4 bytes (ret 4), the caller restores the wrong registers and returns to a garbage address.
Example: CM2ForceFieldBridge::GetTagCount, run every frame once a lab with a Force Field Bridge starts (Shop 1-1).

Fix: redirect those eight 0-argument virtual calls from +0xC0 to +0xC4. Each site is verified before it is written;
the originals are kept as <dll>.orig next to the plugin. Run again with --restore to undo.

usage: cm2_addon_vtable_fix.py GAME_DIR [--restore]

Tested input files (Steam build 641086):
  addon01.dll  sha256 0daf7d2bdbd58d882d2f1f6159ba6aad51765d78ab8557138c04343bdcf1c8e0 -> 1143ee827fb5434f...
  addon02.dll  sha256 735d20ee3e49c372675d6f7517ce925cfbdee2bc2cfde1c3d27867e42383dd7d -> d4e573ee2790d3bf...
"""
import sys, os, shutil, hashlib

# (dll, file offset of the 6-byte `mov r32,[r32+0xC0]`, expected bytes)
SITES = [
    ("addon01.dll", 0x1985c, "8b82c0000000"),  # 0x1001a45c
    ("addon01.dll", 0x1c21c, "8b82c0000000"),  # 0x1001ce1c
    ("addon01.dll", 0x2c4ee, "8b90c0000000"),  # 0x1002d0ee CM2ForceFieldBridge::GetTagCount
    ("addon01.dll", 0x3101e, "8b90c0000000"),  # 0x10031c1e
    ("addon01.dll", 0x31174, "8b90c0000000"),  # 0x10031d74
    ("addon01.dll", 0x32029, "8b90c0000000"),  # 0x10032c29
    ("addon01.dll", 0x37f42, "8b82c0000000"),  # 0x10038b42
    ("addon02.dll", 0x26a92, "8b82c0000000"),  # 0x10027692
]

def main():
    game = next((a for a in sys.argv[1:] if not a.startswith("--")), ".")
    plugins = os.path.join(game, "plugins")
    restore = "--restore" in sys.argv
    for dll in sorted({s[0] for s in SITES}):
        path = os.path.join(plugins, dll); orig = path + ".orig"
        if restore:
            if os.path.exists(orig): shutil.copy2(orig, path); print(f"{dll}: restored")
            continue
        data = bytearray(open(path, "rb").read())
        todo = []
        for d, off, want in SITES:
            if d != dll: continue
            have = data[off:off + 6].hex()
            patched = want[:4] + "c4" + want[6:]
            if have == patched: continue
            if have != want: sys.exit(f"{dll}+{off:#x}: unexpected bytes {have} (expected {want}); not a 1.06 Steam build? nothing written")
            todo.append(off)
        if not todo: print(f"{dll}: already patched"); continue
        if not os.path.exists(orig): shutil.copy2(path, orig)
        for off in todo: data[off + 2] = 0xC4
        open(path, "wb").write(data)
        print(f"{dll}: {len(todo)} call(s) redirected to IsExperimentEditor (+0xC4); sha256 {hashlib.sha256(data).hexdigest()[:16]}")

main()
