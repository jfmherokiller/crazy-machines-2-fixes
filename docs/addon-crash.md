# Add-on labs crash on Start: root cause

## Symptom

Labs from the Back to the Shop add-on (Shop 1-1, for example) crash a few seconds after **Start**, even with no parts placed. The crash address changes from run to run, and the callers look unrelated: a hint/neighbour search one time, a mouse click handler another. With Proton logging the fault sometimes even lands inside the graphics driver. All of these turn out to be the same bug.

## What a crash dump shows

All crashes share the same register state at the fault:

```
eax=00000003 ebx=008f49e1 ecx=043d0c00 edx=00000000 esi=00000000 edi=00000000 ebp=0075f248 esp=0075f0cc
```

- `ebx` holds a **return address**: `cm2.dll+0xa49e1`, inside `CM2Element::FindTagNeighbors`, just after its virtual call to `GetTagCount()` (vtable `+0x138`).
- EIP is whatever the next stack slot held. The stack around `esp` (from a full-memory dump taken at the first-chance exception):

```
0075f0b4: 0305d0f6 addon01.dll+0x2d0f6   <- stale return address inside the add-on
0075f0c4: 008f49e1 cm2.dll+0xa49e1       <- return address of the GetTagCount() call
0075f0c8: 10f0f08b                       <- popped as the return address -> crash
0075f0cc:                                <- esp at the fault
```

So a function entered at `0075f0c4` popped three registers and returned **four bytes too high**. `ebx` got the return address, and the next slot was used as the return target. That is the signature of a callee that pops one more argument than its caller pushed.

## The mismatched call

The element is a `CM2ForceFieldBridge` (`addon01.dll`, built 2011-02-28). Its `GetTagCount()` override (`addon01.dll` RVA `0x2d0a0`):

```asm
push ebx / push esi / push edi
mov  edi, ecx
call FEntity::GetLevel
mov  esi, [eax+64h]                 ; level owner = CM2Game
...  IsKindOf(CM2Game)
mov  esi, [esi+0CCh]                ; game->mode
...  IsKindOf(CM2PlayMode) ? esi : 0
mov  eax, [ecx]
mov  edx, [eax+0C0h]                ; mode vtable slot 48
call edx                            ; expects IsExperimentEditor(), no arguments
...
pop  edi / pop esi / pop ebx
ret
```

In the shipped `cm2.dll` (1.06, built 2014-09-29), the `CM2PlayMode` family's vtable is:

| Slot | Offset | Function | Stack cleanup |
|---|---|---|---|
| 47 | `+0xBC` | `Goals()` | `ret` |
| **48** | **`+0xC0`** | **`CreatePendingElement(CM2ElementDesc*)`** | **`ret 4`** |
| 49 | `+0xC4` | `IsExperimentEditor() const` | `ret` |
| 50 | `+0xC8` | `ResetExperiment()` | `ret` |

`CreatePendingElement` was added after the add-ons were built, which pushed `IsExperimentEditor` from slot 48 to 49. The add-on therefore calls `CreatePendingElement` with no argument. It runs with whatever is on the stack as its `CM2ElementDesc*` and returns with `ret 4`. The add-on's pops then come off the stack 4 bytes out of place, and `ret` jumps into garbage.

`FindTagNeighbors` calls `GetTagCount()` on every tagged element each frame while the simulation runs, so one Force Field Bridge in a lab is enough to crash it.

The same `CM2Element` interface is otherwise unchanged: every element class in `cm2.dll`, `base.dll` and all nine add-ons has the same 102+ slot vtable, and the tag functions (`GetTagCount`/`GetTagName`/`GetTagTransform`, slots 78 to 80) have matching signatures everywhere. The break is only in the game-mode class.

## Every affected call

The add-ons only reach the mode through `IsKindOf(CM2PlayMode)` (or `CM2EditorMode`) checks. A scan of all plugins for virtual calls made right after such a check found eight calls through `+0xC0`. All are zero-argument calls whose result is tested immediately, which fits `IsExperimentEditor()`:

| DLL (build date) | VA | File offset | Instruction |
|---|---|---|---|
| addon01.dll (2011-02-28) | `0x1001a45c` | `0x1985c` | `mov eax,[edx+0C0h]` |
| addon01.dll | `0x1001ce1c` | `0x1c21c` | `mov eax,[edx+0C0h]` |
| addon01.dll | `0x1002d0ee` | `0x2c4ee` | `mov edx,[eax+0C0h]` (`CM2ForceFieldBridge::GetTagCount`) |
| addon01.dll | `0x10031c1e` | `0x3101e` | `mov edx,[eax+0C0h]` |
| addon01.dll | `0x10031d74` | `0x31174` | `mov edx,[eax+0C0h]` |
| addon01.dll | `0x10032c29` | `0x32029` | `mov edx,[eax+0C0h]` |
| addon01.dll | `0x10038b42` | `0x37f42` | `mov eax,[edx+0C0h]` |
| addon02.dll (2011-03-08) | `0x10027692` | `0x26a92` | `mov eax,[edx+0C0h]` |

`addon03`–`addon05` (late 2011–2012) and `AddOn06`–`AddOn09` (2013–2015) make no such calls.

## The patch

Change the displacement byte of each instruction from `C0` to `C4`, so the call goes to `IsExperimentEditor()` as the add-on intended. [`tools/cm2_addon_vtable_fix.py`](../tools/cm2_addon_vtable_fix.py) checks every site's original bytes first, writes nothing if any differ, and keeps `.orig` copies.

Side effect: because of this bug, the old add-ons were also calling `CreatePendingElement` (with a garbage argument) every frame. The patch may fix other odd behaviour in those labs too.

## Verified

With the patch applied, Back to the Shop 1-1 (the lab that crashed within seconds of Start every time, with or without parts placed) runs normally after Start. The loader's exception log stays empty for the whole session. Tested under Proton with the PhysX 2.7.5.22 core pinned.

## Ruled out along the way

- **PhysX version:** the crash is identical with the 2.7.5.22 and 2.7.5.43 cores.
- **Anniversary DLC** (the publisher's 2016 workaround): still crashes with `AddOn09.dll` removed.
- **Proton/DXVK/driver:** a fault inside `libnvidia-gpucomp.so` was just the garbage return address landing in driver memory; turning DXVK features off changed nothing.
- **UnhobbleX:** the jump target is never in its code, and the stack shows no frame from it.
