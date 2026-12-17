# Crazy Machines 2: fixes

Fixes and notes for **Crazy Machines 2** (FAKT Software, 2008), the Steam release ([app 18400](https://store.steampowered.com/app/18400/Crazy_Machines_2/), build 641086, game version 1.06.0385, `cm2.dll` dated 2014-09-29).

Nothing here redistributes game or NVIDIA files. The tools patch your own install, or download from NVIDIA directly.

| Problem | Fix | Status |
|---|---|---|
| Back to the Shop / Stone Age labs crash as soon as you press **Start**, even with nothing placed (e.g. Shop 1-1, anything with a Force Field Bridge) | [`tools/cm2_addon_vtable_fix.py`](tools/cm2_addon_vtable_fix.py): 8 one-byte patches in `addon01.dll` / `addon02.dll` ([write-up](docs/addon-crash.md)) | **Fixed**: root cause confirmed from a crash dump; Shop 1-1 runs past Start without crashing (Proton, PhysX 2.7.5.22 pinned) |
| Experiments behave wrongly or can't be solved on modern PhysX | [`tools/pin_physx_2.7.5.22.py`](tools/pin_physx_2.7.5.22.py): gives the game the PhysX 2.7.5.22 core privately, without a system-wide downgrade (needs the [UnhobbleX](https://github.com/villevu/UnhobbleX) loader) ([notes](docs/physx.md)) | Verified: Back to the Shop 1-1 and 1-2, Ageia Liquid Lab objective 2 complete |
| NVIDIA bonus labs refuse to start ("needs PhysX accelerator") | [`tools/cm2_hardware_lab_unlock.py`](tools/cm2_hardware_lab_unlock.py): 2 jumps in `cm2.dll` skip the hardware probe; the fluid then runs on the CPU (by [darknetcs](https://github.com/villevu/UnhobbleX/issues/4)) | Labs start and play (their test); being retested here |
| Out of solve hints | Type `frogs` in-game ([all cheats](docs/cheats.md)) | Verified in the code |
| Fluid labs crawl at 5–8 FPS under Proton | [`dxvk.conf`](dxvk.conf) in the game folder (`d3d9.cachedWriteOnlyBuffers = True`): the fluid renderer reads back its own vertex buffer, which is uncached memory under DXVK ([why](docs/linux-proton.md#slow-fluid-labs-under-proton)) | **Fixed**: Ageia Liquid Lab 200+ FPS (was 5–8) |
| Fluid physics single-threaded | Threaded collision for the 2.7.5.22 core in the UnhobbleX loader ([villevu/UnhobbleX#5](https://github.com/villevu/UnhobbleX/pull/5), background in [#4](https://github.com/villevu/UnhobbleX/issues/4)) | Checked against the original PhysX byte for byte; one 16-bit stack-residue half differs in ~4% of particles (see the PR). Physics thread ~56% → ~15% busy; the 1-7 Grecian Bath duck floats |
| Running on Linux / Proton | [notes](docs/linux-proton.md) | Works under Proton with DXVK |

## Quick start

Requirements: Python 3.8+, and [7-Zip](https://www.7-zip.org/) for the PhysX step.

```sh
# 1. Fix the add-on crash (keeps plugins/addon01.dll.orig and addon02.dll.orig)
python3 tools/cm2_addon_vtable_fix.py "<path to>/Crazy Machines 2"

# 2. Optional: pin PhysX 2.7.5.22. First install UnhobbleX's PhysXLoader.dll into the game folder.
python3 tools/pin_physx_2.7.5.22.py "<path to>/Crazy Machines 2"

# 3. Optional: let the NVIDIA bonus labs start without PhysX hardware (keeps cm2.dll.orig)
python3 tools/cm2_hardware_lab_unlock.py "<path to>/Crazy Machines 2"
```

All tools take `--restore` to undo. Steam's "Verify integrity of game files" also puts the original files back, after which the patch needs re-running.

## Why the add-on labs crash (short version)

The 2014 update to `cm2.dll` added a virtual function, `CM2PlayMode::CreatePendingElement`, in the middle of the game-mode class. The 2011 add-on DLLs were never rebuilt, so where they mean to call `IsExperimentEditor()` they call `CreatePendingElement()` with a missing argument. That corrupts the stack and the game returns into random memory. The Force Field Bridge makes this call every frame once the simulation runs, so any lab containing one crashes almost immediately. The full analysis is in [docs/addon-crash.md](docs/addon-crash.md).

This also explains the old Steam forum reports: "crashes after switching on physics in levels from older add-ons, such as Back to the Shop or Time Travel" and "clicking Start with a Force Field Bridge crashes the game". Disabling the Anniversary DLC, the publisher's 2016 workaround, does not help: the crash still happens with `AddOn09.dll` removed.

## License

MIT, see [LICENSE](LICENSE). Crazy Machines is a trademark of its owners; this project is not affiliated with them.
