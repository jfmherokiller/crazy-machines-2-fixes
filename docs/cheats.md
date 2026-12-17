# Built-in cheats

`CM2Game::CheckCheats` (`cm2.dll`) keeps the last 16 characters you have typed anywhere in the game and checks them for the words below. There is no console: just type the word. A pop-up message confirms the cheat when it works.

| Type | Effect | Lasts |
|---|---|---|
| `frogs` | The **Solve** hint button stays enabled even when no solve hints are left (game cheat flag `0x2000`; the counter can show `[0]`) | This session |
| `nokarma1` / `nokarma2` / `nokarma3` | Solves the current chapter with bronze / silver / gold (`CM2MenuMode::SolveCurrentChapter`). Use it on the experiment selection screen | Saved |
| `gimmeall` | Removes every locked part from the current profile. Type it from the experiment selection screen: with no profile selected yet it crashes the game (`CM2Game::CheckCheats` reads the profile pointer without a null check; found by darknetcs) | Saved |
| `moreelements` | Turns on the "more elements" flag (`0x200000`) | This session |
| `ilovedisco` | Disco mode (`0x400000`) | This session |

"This session" means the flag is kept in memory, not in the save, so type it again after restarting the game.

## How solve hints are counted

`CM2Lab::GetAvailableSolveHintCount` = `ceil(3% × experiments in the lab)` minus the solve hints already used. The pool covers the whole lab, which is why it runs out quickly.
