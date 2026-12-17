# PhysX in Crazy Machines 2

## What the game uses

- `cm2.dll` calls `NxCreatePhysicsSDK(0x02070500)`: **PhysX SDK 2.7.5**.
- The game folder also has `PhysXLoader.dll` 2.8.3.37, `PhysXCore.dll` / `PhysXCooking.dll` 2.8.4.4 and `PhysXDevice.dll` 10.7.1.0. The 2.8.4.4 core does not match the 2.7.5 request. NVIDIA's own 2.8.3 loader ignores it and loads `<runtime>\v2.7.5\PhysXCore.dll` from the installed PhysX System Software.
- Steam's install script runs `PhysX\PhysX-9.13.1220.msi` from the game folder.

## Core versions

| Source | `v2.7.5\PhysXCore.dll` | Size | SHA-256 |
|---|---|---|---|
| PhysX System Software **9.09.1112** | **2.7.5.22** | 4,789,528 | `bf85b66d3a8ca3b202d104e807278679b7c5b3ec88dbe3046a9c1c2bcaab0ee1` |
| `PhysX-9.13.1220.msi` (bundled with the game) | 2.7.5.43 | 7,465,792 | `1054c54cea84d04a0c8bcc07671fcb195a046aceaaee644ae077ebba6bb12f44` |

Matching files from 9.09.1112: `NxCooking.dll` 2.7.5.22 (`36b97030…`) and `physxcudart_20.dll` (`e7b1965a…`), which the core imports.

9.09.1112 is still on NVIDIA's server: `https://us.download.nvidia.com/Windows/9.09.1112/PhysX_9.09.1112_SystemSoftware.exe` (35,989,856 bytes, SHA-256 `04ff724f80576c7bd070a4f9f0bce29021e132584469aab410012dd62ecfa199`). It is a Wise installer with the MSI embedded at offset `0x5DE2D3`.

## Which version is "right"?

The [PCGamingWiki fix](https://www.pcgamingwiki.com/wiki/Crazy_Machines_2#Broken_physics) and a [Steam thread](https://steamcommunity.com/app/18400/discussions/0/350542145710699514/) say to install 9.09.1112. Other forum posts say the 9.13.1220 runtime shipped with the game works. Some players reported Back to the Shop levels broken with either runtime. Part of that was the add-on crash ([addon-crash.md](addon-crash.md)), not physics.

Verified so far, with 2.7.5.22 pinned and the add-on patch applied:

| Level | Result |
|---|---|
| Back to the Shop 1-1 | **Completes** with the author's solution (revealed with hints) |
| Back to the Shop 1-2 | **Completes** |
| Ageia Liquid Lab, objective 2 | **Completes**, but slowly: about 8 FPS (1% low 5, 127 ms frames) during the fluid simulation on an i7-14700F, all on the CPU ([screenshot](img/ageia-liquid-lab-fps.png)) |

Other levels have not been checked yet.

## Pinning it privately

A system-wide downgrade breaks other PhysX games, and driver updates undo it. [UnhobbleX](https://github.com/villevu/UnhobbleX) ships a replacement `PhysXLoader.dll` that, for SDKs before 2.8.4, loads `<game>\UnhobbleX_PhysX\v<major.minor.bugfix>\PhysXCore.dll` before anything installed. Its search order is:

1. `PhysXCore.dll` next to the loader (so the game's 2.8.4.4 copy must be moved away)
2. `UnhobbleX_PhysX\v2.7.5\` (the pinned core)
3. the installed runtime

[`tools/pin_physx_2.7.5.22.py`](../tools/pin_physx_2.7.5.22.py) downloads 9.09.1112, checks it, extracts the three files into `UnhobbleX_PhysX\v2.7.5\` and renames the game's 2.8.4.4 core and cooking library to `.orig`. With UnhobbleX's loader installed, `physx_loader.log` then shows:

```
NxCreatePhysicsSDK ver=0x02070500
load ...\UnhobbleX_PhysX\v2.7.5\PhysXCore.dll (pinned) -> ... (err 0)
  -> sdk=... errorCode=0
  PhysX processor: CPU (getHWVersion 0)
NxGetCookingLib ver=0x02070500
load ...\UnhobbleX_PhysX\v2.7.5\PhysXCooking.dll (pinned) -> ... (err 0)
```

UnhobbleX 0.0.1 doesn't recognise this core (`par: core is not a fluid build we know`), so it runs as stock single-threaded CPU PhysX. The branch [`jfmherokiller/UnhobbleX@cm2-physx275`](https://github.com/jfmherokiller/UnhobbleX/tree/cm2-physx275) adds it ([villevu/UnhobbleX#4](https://github.com/villevu/UnhobbleX/issues/4)): an exact table CRC and SSE4.1 floor, and the particle collision on several threads, checked byte for byte against the serial result. In the Ageia Liquid Lab the physics thread drops from ~56% to ~15% busy.

Most of the remaining 5–8 FPS under Proton was not physics at all: see [slow fluid labs under Proton](linux-proton.md#slow-fluid-labs-under-proton).

## Reported broken experiments (from the forums, to re-check with 2.7.5.22)

- ~~**Back to the Shop 1-1**~~: reported as the C4 blowing the truck's wheels off on current runtimes, and nothing reaching the touch switch on 9.13.1220. **Works with 2.7.5.22 plus the add-on patch** (see above).
- ~~**Back to the Shop 1-2**~~: the paddle wheel missed the second domino. **Works with 2.7.5.22.**
- ~~**Ageia Liquid Lab, objective 2**~~: the crankshaft never connected the pulleys. **Works with 2.7.5.22.**
- **World Tour 1-4**: the wagon wheel stops dead instead of rolling down the second ramp.
- **World Tour 1-7**: barrels fall the wrong way.
