# Linux / Proton notes

Tested with Proton 11 (DXVK 3.1.x) on an NVIDIA RTX 40-series card with the proprietary driver.

- **The game runs under Proton as is.** It's a 32-bit D3D9 game, and DXVK handles it.
- **Physics runs on the CPU.** The 2.7.5 core reports `getHWVersion 0` in a Proton prefix, and that's fine for this game.
- **The PhysX installer step:** Steam runs `PhysX-9.13.1220.msi` on first launch. It doesn't leave a PhysX runtime in the prefix. With the [pinned core](physx.md) the game doesn't need one.
- **UnhobbleX overlay under DXVK:** DXVK's `IDirect3DDevice9::Present` starts `55 89 E5 …` (built with GCC), which UnhobbleX 0.0.1 can't hook. [villevu/UnhobbleX#3](https://github.com/villevu/UnhobbleX/pull/3) fixes it (the prologue is moved to a trampoline) and was tested with this game. A vtable-slot fallback was also proposed in that PR's comments.
- **Crashes after Start in Back to the Shop labs are not Proton-specific.** See [addon-crash.md](addon-crash.md). With DXVK the garbage return address can land in the NVIDIA driver's shader compiler, which makes it look like a driver bug. It isn't one, and `dxvk.conf` changes don't help.
- **Windowed mode** for testing: set `FullScreen = false` in `cm2.ini`. The game saves its settings to this file on exit, so check the value again after a session.

## Slow fluid labs under Proton

**Fix:** put [`dxvk.conf`](../dxvk.conf) in the game folder (next to `cm2.exe`), or add the line to your own `dxvk.conf`:

```
d3d9.cachedWriteOnlyBuffers = True
```

Measured in Ageia Liquid Lab 1-2/1-3 with the solution running (RTX 4060 Ti, i7-14700F): **5–8 FPS → 200+ FPS**. It only changes where DXVK places buffers in memory, so physics and puzzle outcomes are untouched.

**Why:** with ~2,500–3,800 water particles on screen, ~93% of the main thread's engine time was a 64-byte copy, `faktum.dll+0x39E50`. Its only callers are in `FGraphicsDeviceD3D9::DrawCluster` (the fluid particle renderer; `faktum.dll` still has its symbol names).

- Per particle, `DrawCluster` locks a dynamic vertex buffer and writes 6 vertices (384 bytes).
- It then copies two of those vertices *from the locked buffer itself* into the next slots, so it reads back memory it just wrote.
- On 2008 Windows drivers that buffer was ordinary system memory, so the reads were cheap.
- DXVK places write-only dynamic buffers in uncached (or GPU-mapped) memory, where every CPU read stalls: 32 stalled reads per particle per frame.
- `d3d9.cachedWriteOnlyBuffers` puts them in cached memory instead. DXVK already uses this option for The Sims 2.

Found with the sampling profiler in the UnhobbleX loader branch above (`par_sample.txt` naming `faktum.dll`).

## Crash on quit

Every session ends with an access violation at `faktum.dll+0x21239f` during "Shutting down faktum core", after the plugins are unloaded and the settings saved. The player sees nothing and nothing is lost. With UnhobbleX installed, it means the loader's detach summary is never written. Seen on two systems (CachyOS / proton-cachyos and Ubuntu / GE-Proton, reported by darknetcs). Whether it also happens without the UnhobbleX loader hasn't been checked.

## Getting a useful crash log

Launch with `PROTON_LOG=1 %command%` (Steam launch options). Wine's `+seh` and `+loaddll` output in `~/steam-18400.log` shows the faulting address with the ELF/PE module it falls in. With UnhobbleX's loader installed, `physx_loader.log` in the game folder also records the exception and registers.
