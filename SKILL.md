---
name: bd2-tower-of-salvation
description: >-
  Play and clear BrownDust II (棕色尘埃2) Tower of Salvation (救赎之塔) from LV 1 to LV 10
  using pure-vision screen recognition and standard mouse input (no memory reading).
  Use whenever the user asks to play, continue, automate, optimize formations, or clear
  BrownDust II Tower of Salvation / 救赎之塔 on Windows.
---

# BrownDust II: Tower of Salvation (救赎之塔) Playbook

Use this skill to play and clear **BrownDust II (棕色尘埃2) — Tower of Salvation (救赎之塔)** across **LV 1 to LV 10** reliably with low token cost.

> **Tooling note**: Once inside BrownDust II, execute ALL in-game actions directly via the bundled [`scripts/bd2_tower.py`](./scripts/bd2_tower.py) (including `click <x,y>` for custom popups) — **do NOT load or call `windows-mcp`** unless launching/managing windows outside the game.

## Hard Rules (Always Follow)

1. **No memory reading / no game-file tampering**: Use only screen capture, OpenCV template/color matching, and standard mouse input. Read local game files only statically if troubleshooting UI/logic.
2. **Keep in-game Auto Battle OFF**: Never enable in-game Auto Battle. Never click the top-right Auto Battle toggle icon (which risks accidentally turning it ON). Instead, detect the dedicated `× 结束自动战斗 [ESC]` cancel button (`end_auto_battle.png`) and press **`ESC`** to cancel Auto Battle cleanly. (The provided script enforces this automatically.)
3. **Check Prep (`整备`) before picking rewards or buying in shops**: Whenever unsure of current roster, archetype (Magic vs. Physical), owned costumes, or owned relics, run `prep open` first before choosing a reward or buying in a shop. Note that the `整备` button has **different appearance and position on all 4 screens** (light pill in Reward/Shop vs. plain white backpack icon in Map/Battle; see `combat-and-ui-guide.md`) — always prefer `prep open` (auto-detects the current screen) or the exact `open_*` subcommand.
4. **Never blind-scroll or blind-leave a shop**:
   - Use `shop_scroll <down|up> [ticks]` to view lower rows; it ONLY scrolls and captures `shot`. **ALWAYS read `shot` to confirm where items landed** before clicking a card (use exact click coordinates + inspect popup name before clicking buy).
   - After `shop_buy`, ALWAYS inspect `shot` to confirm every intended item shows `购买成功` before running `shop_leave`. Click card art/blank areas, never blue `?` keyword tooltips.
5. **Prevent `前往第X层` -> `BATTLE` mis-clicks**: The map confirm button and the battle start button overlap at the bottom-right. Always use `map_go` (which waits until leaving the map) and never double-click that area.
6. **Smart death, HP tracking & root-cause retry rules**:
   - **Dead units sink to the bottom as `OUT` (verify exact hero identity)**: After a death, left-panel slot indices shift (alive units move up, dead units move to the bottom `OUT` slots), and portraits can also change when costumes enter CD. **NEVER guess who died from the JSON slot index**:
     - First read the native-resolution zoomed **`party_shot`** returned on `hero_died` (4× sharper than the downscaled full `shot`).
     - If you are still unsure which hero is behind an `OUT` card (e.g., unfamiliar costume or dark overlay), do **NOT** guess — click cards via `inspect_unit <slot>` (clicking alive slots `1..k` shows exact Chinese names in the top-left corner, letting you confirm by elimination; also works to verify an `OUT` card if clickable) or open `prep open_battle` (`整备`) to confirm the exact dead hero before deciding.
   - **Track `hp_pcts` across turns & after combat (context, not a rigid heal rule)**: `state`, `step`, and `fight` report `hp_pcts` and `min_hp_pct` per turn and at battle end so you are never blind to low HP even when all 5 survive. Treat low HP as **one tactical input evaluated against the Tower meta**:
     - Remember that **1-turn burst (DMG / 100% Crit / SP engine)** and **clean positioning/tanking/summons** remain the primary defense — do **NOT** blindly buy healing relics over core DPS/SP multipliers just because HP dipped.
     - Use `hp_pcts` to judge whether a turn's positioning bled avoidable HP, whether to swap in healthy bench units, whether to stall/protect a low-HP carry on the next floor, whether your build can safely take an Elite, or (only when multi-turn attrition truly threatens the run) whether a high-value shield/sustain relic is worth picking. (Default `fight` logs `hp_pcts` without interrupting fast clears; pass `--stop-low-hp <pct>` only when you explicitly want to inspect/adjust before finishing a fight.)
   - **Deciding whether to retry vs. continue (don't throw away easily-saveable units)**:
     - **Core buffer/carry died or 5-slot relic (`先锋队长枪`) broken** → ALWAYS retry (up to 2–3 attempts) to save them.
     - **Non-core / bench unit died** → Do **NOT** blindly accept the death without thinking! Judge whether it is cheaply avoidable:
       - If you haven't inspected enemy ranges / adjusted formation yet AND you still have many floors left (or limited live bench), **try at least 1 `retry prev --topdown` (or `retry start --topdown`)** to see if moving a tile or tweaking skills saves everyone cleanly.
       - Accept the loss and continue with **`fight --allow-short`** (WITHOUT `--ignore-death`) ONLY after judging it is genuinely acceptable — e.g., 1–2 positioning attempts show the loss is unavoidable, OR you are near the end of the run with ample bench and losing that unit truly does not hurt clearing or final score. (`--allow-short` still stops on any NEW death if cleanup unexpectedly goes wrong.)
     - Reserve **`fight --allow-short --ignore-death`** strictly for endgame trade-kills (e.g., 29F/30F boss or unavoidable multi-turn sacrifice) where further deaths in this battle are expected yet winning still clears/scores (applies only to that single `fight` call).
   - **Choosing `retry prev` vs `retry start` (Root-Cause Backtracking)**:
     1. Check `history` HP trajectory: if everyone entered the fatal turn with healthy HP (`>= 60%`) and died only on the last turn → try `retry prev --topdown` first, inspect enemy ranges, and reposition.
     2. If `history` shows **an earlier turn already chunked your team to low HP** (`< 40%`), OR **one `retry prev` attempt proves the fatal turn is unsaveable from that state** → switch immediately to `retry start --topdown` to fix the earlier formation/skills from Turn 1.
     3. Cap retries at 2–3 attempts per fight; if lossless clear is impossible, take the best low-loss line rather than looping forever on one floor.
7. **Mandatory Turn-Order Check on Battle #1 & After Roster/Position-Relic Changes**: Turn order persists across floors. You may defer fine grid repositioning on easy floors, **but you MUST explicitly evaluate and fix turn order (`swap_order`) BEFORE starting `fight`** at these checkpoints:
   - On **Battle #1 (1F)** right after initial draft/Wild Card;
   - Immediately after **any `replace` (changing deployed heroes)** or **acquiring a slot-dependent relic** (`先锋队长枪`, `必中标枪`, `大战士甲胄`, `守护药水`, `发光钥匙`, `战术教材2`);
   - Before the next floor's `fight` if you made a **temporary mid-battle `swap_order` change** in the previous fight.
   - Standard order: Buffers & domains (`1–2`) → Vulnerability/Chain debuffers (`2–3`) → Main AoE carries (`4–5`) → SP-draining skills LAST (`5`), honoring slot-1/3/5 relic rules.
8. **Escalation**: If an operation repeatedly fails (e.g., placement/drag/click fails), inspect the game UI/files statically to correct the logic and patch the script; if still blocked, run `alert` (switches agent window to foreground + beeps) and report clearly to the user.

## Automation Script Decision & CLI Reference

**Prefer the bundled script** [`scripts/bd2_tower.py`](./scripts/bd2_tower.py) — it is resolution-adaptive (maps normalized ratios to the live `BrownDust II` window client rect), bundles verified templates in `resources/templates/`, auto-focuses the game window, and auto-disables in-game Auto Battle. Only modify or extend `scripts/bd2_tower.py` if a game update changes UI layout/icons or a specific edge case appears, and verify with a screenshot after editing.

Set `SCRIPT` to the absolute path of [`scripts/bd2_tower.py`](./scripts/bd2_tower.py) (requires Python 3 + `opencv-python`, `pillow`, `numpy`):

| Task | Command | Notes |
|---|---|---|
| Inspect state + screenshot | `python $SCRIPT state` | Auto-disables Auto Battle if ON; outputs `state`, `alive`, `hp_pcts`, `min_hp_pct`, `map_nodes`, `prep_badge`, `shot` |
| Force Auto Battle OFF | `python $SCRIPT ensure_no_auto` | Matches `× 结束自动战斗 [ESC]` button & presses `ESC` to cancel |
| Enter map room | `python $SCRIPT map_go [idx]` | `idx` is 0-based left-to-right among glowing nodes; waits until map exits |
| Peek map / reset view | `python $SCRIPT map_peek <up\|down\|reset> [ticks]` | Only in `MAP`; `up` wheel-scrolls higher floors into view (default `4` ticks: keeps current floor visible at bottom while revealing 4 floors above), `reset` clicks `前往当前楼层` & refreshes `map_nodes` (**always `reset` before `map_go` after peeking**) |
| Auto-clear safe fight | `python $SCRIPT fight [--stop-low-hp N]` | Logs per-turn `hp_pcts`; stops on `DEFEAT`, `party_shortage` (`<5`), or `hero_died`; optional `--stop-low-hp` pauses on low HP |
| Continue after accepted death | `python $SCRIPT fight --allow-short` | Lets `<5` alive continue while **still stopping on any new death** (default for expendable loss / cleanup) |
| Endgame sacrifice push | `python $SCRIPT fight --allow-short --ignore-death` | Disables death stops for **this battle only**; use ONLY when further deaths are expected & acceptable (e.g., 29F/30F boss trade) |
| Play exactly 1 turn | `python $SCRIPT step` | Best for LV 6–10, elites, bosses, and Crystal rooms |
| Retry battle | `python $SCRIPT retry [prev\|start] [--topdown]` | Works from battle (`\|\|`) or `DEFEAT`; `prev` = previous turn, `start` = Turn 1 |
| Top-down 3×4 grid view | `python $SCRIPT topdown` | Always switch to top-down before dragging units or inspecting enemies |
| Inspect enemy range | `python $SCRIPT inspect_enemy <row,col>` | 1-indexed (`row 1..3`, `col 1..4`); reveals red danger tiles & `[K.O]` |
| Inspect ally name/skills | `python $SCRIPT inspect_unit <slot 1..9>` | Opens left unit card (`6+` = summons) to display exact Chinese name & skill tiles; safe if already open (won't toggle closed) |
| Swap turn order | `python $SCRIPT swap_order <a 1..9> <b 1..9>` | Drags the `↑↓` arrow handle from slot `a` to slot `b` (`6+` = summons) |
| Move unit on 3×4 grid | `python $SCRIPT drag_grid <r1,c1> <r2,c2>` | 1-indexed ally grid (`col 1`=back, `col 4`=front); verifies move via edge/chroma check (immune to selection glow) & retries once only if unit stayed at source |
| Deploy / replace unit | `python $SCRIPT replace <bench 1..8> <r,c>` | Opens `更换`, **clicks bench card then clicks grid cell**, closes `更换` |
| Change unit skill | `python $SCRIPT set_skill <slot 1..9> <skill 0..4>` | `0`=basic, `1`=knockback, `2..4`=costumes; `6+` controls multiple summons; safe if drawer is already open, verifies target skill selection & saves `shot` |
| Pick reward / reroll | `python $SCRIPT pick <1..4> [3\|4]` / `reroll` | Pass `3` as second arg when only 3 cards are shown |
| Scroll shop (verify!) | `python $SCRIPT shop_scroll <down\|up> [ticks] [--drag]` | Only works in `SHOP`; scrolls without clicking & saves `shot` so you can verify exact card positions first |
| Buy in shop (verify!) | `python $SCRIPT shop_buy <r,c> [...]` | Top-screen grid `r` in `0..1`, `c` in `0..3`; **read `shot` to confirm `购买成功` before leaving** |
| Leave shop | `python $SCRIPT shop_leave` | Clicks `<` then confirms leaving room |
| Prep / Relic Mix | `python $SCRIPT prep <open\|open_map\|open_reward\|open_shop\|open_battle\|tab costume\|tab relic\|tab mix\|close>` | `prep open` auto-clicks the right `整备` button for Map/Reward/Shop/Battle; use `tab mix` whenever `prep_badge` is `true` on the map |
| Custom click(s) | `python $SCRIPT click <x,y> [...]` | Accepts `0..1` normalized ratios OR `2560x1600` baseline integers |
| Focus agent & beep | `python $SCRIPT alert` | Call before stopping on an unresolvable blocker or run completion |

## Standard Loop (LV 1 – LV 10)

### 1. Pre-Run Setup (Lobby & Draft)
- **Obsidian Growth (暗夜世界黑曜石)**: Spend available Obsidian before starting. Priority: `刷新次数` = `战斗初始SP` > `魔法力/攻击力` > `商店折扣率` > `生命力/防御/魔抗`.
- **Initial Draft + Wild Card (万能卡)**: Commit early to ONE damage type (**Magic** or **Physical**; Magic is generally easiest to scale across LV 1–10). On the Wild Card screen, filter by element + attack type and ALWAYS pick your missing core buffer first (e.g., `+5 B级偶像海伦娜` for Magic teams).

### 2. Map Navigation & Relic Mix
- Run `state` and read `shot` whenever `len(map_nodes) > 1`. If `map_nodes` is empty or the current floor is scrolled off-center, run `map_peek reset` first to snap back (`前往当前楼层`) and count branches cleanly.
- **Check `prep_badge`**: If `prep_badge: true` on the map, open `prep open` -> `prep tab mix` to craft available **Relic Mix (遗物合成)** upgrades immediately!
- **Plan multi-floor routes along stone bridges (not just the next single node)**:
  - Default `shot` already shows 2–3 floors ahead; on major forks (e.g., right after 10F/20F Boss), run `map_peek up` to inspect 4–6 floors ahead, then **ALWAYS run `map_peek reset`** before `map_go <idx>` so current-floor nodes are centered and indexed accurately.
  - Weigh branches dynamically from live state rather than a rigid floor formula:
    - **Silver vs. Shop rhythm**: Check top-right silver — avoid chaining Shops on low silver when a Battle/Elite/Event path earns silver first and still reaches a Shop later; with ample silver or before Bosses (10F / 20F / 30F), route toward a **Shop** to convert silver into power (interest relics & core buffers early; UR/SR multipliers late).
    - **HP, casualties & combat readiness**: When low on HP, missing live units, or lacking burst, avoid locked-in **Elite** or heavy battle chains — route through **Shops** (revival/upgrades), **Relic rooms** (zero-risk spike), or **Events** to stabilize first.
    - **Strong build / snowballing & score**: When clearing fights cleanly, route through **Battles & Elites** (more silver + relics + Elite score) that feed into **Shops / Relic rooms** afterward, and take **Crystal Rooms** for timed-turn DPS bonus score.
    - **Bridge connectivity**: A modest next node (Normal Battle / Event) may be the only bridge to a high-value **Elite → Relic / Boss-prep Shop** chain 2–4 floors up.

### 3. Combat Loop
1. Enter battle via `map_go`. Check `shot` on Turn 1 for:
   - **Auto Battle is OFF** (auto-enforced by script).
   - **Full party (`alive == 5`)**: If `< 5`, check `更换` (`OUT` marks dead units) and deploy live bench units via `replace`.
   - **Turn order**: Buffers & domains FIRST (`1–2`) → Vulnerability/Chain debuffers (`2–3`) → Main AoE carries (`4–5`) → SP-draining skills (e.g., Michaela's `火力赞美`) LAST (`5`). Put your top carry in slot 5 if you hold `先锋队长枪` (or slot 1 tank if you hold `大战士甲胄`).
2. **Easy/Mid battles (LV 1–5 normal, or over-geared)**: Run `fight` (stops automatically on death or shortage).
3. **Hard battles (LV 6–10, Elites, Bosses, after any `hero_died`, or healer/sustain stalemates)**:
   - Switch to `topdown`.
   - **Plan offense & target priority, not just defense**: Use `inspect_enemy <r,c>` to read both lethal threats (`[K.O]`) AND support mechanics (**AoE healers, revivers, shielders**), and compare **actual damage previews** across targets (don't judge durability by max HP alone!).
     - Against **healers/revivers + high-resistance attackers**, treat target order as **dynamic, not a fixed script**: if your burst can cleanly kill the attacker directly, take it; otherwise **separate tanking from DPS** — hold the attacker with a tank/summon while clearing **as many low-resistance healers/revivers as needed to break enemy sustain** (sometimes killing 1 healer is enough to switch onto a killable/low-HP attacker; other times you must eliminate all healers before focusing the attacker — decide from live damage previews vs. remaining enemy healing).
     - **Reallocate SP actively (clear to Basic Attack first)**: Don't treat Turn-1 auto-queued skills (`SP 0/20`) as fixed — directly clicking a higher-SP skill will fail with "SP 不足" while other units hold pre-deducted SP. First switch low-priority (or all `1..5`) units to Basic Attack (`set_skill <slot> 0`) to release the full SP pool, then assign desired skills in priority order (buffers → shred/debuffs → core burst → summons/knockback).
     - **Break stalemates early**: If 1–2 turns pass with enemies healing back to full / making no real HP progress, stop `fight` and switch to target-priority dismantling instead of drifting into Death Time.
     - **Handle enemy Counterattack (`反击`) on our own turn**: `inspect_enemy` does NOT show Counter damage — check `inspect_unit` on every attacking ally for a **red ally sprite + red return arc + `<dmg> COUNTER` / `K.O COUNTER`** above its head (Basic Attack, 1-DMG Knockback, and AoE splash all trigger Counter immediately on our turn if the target survives, causing sequential deaths!). Aim to eliminate Counter enemies safely and quickly without unnecessary losses: kill before they cast `反击` on Turn 1, 1-shot kill (`[K.O]` skips Counter), dispel (`解除增益`) before carries attack, soak with a tank/shield/summon, or shift fragile units/AoE off that lane when no safe kill/dispel is available this turn.
   - Reposition fragile carries out of danger lanes (`drag_grid`), align AoE tiles to hit maximum targets, align tile-based buffs (like Refithea's cross/3×3 aura), and place tanks or **non-self-destructing summons** in the enemy's target lane (Morpeah's summons fill open tiles front-to-back, top-to-bottom: `(1,4)→(2,4)→(3,4)→(1,3)...`, so leave or body-block front tiles to steer where summons land; for Bunny Morpeah's summon(s) in slots `6+`, use `set_skill 6 0` / `set_skill 7 0` to cancel self-destruct when they must stay to tank).
   - **Adjust turn order (`swap_order`) dynamically between turns when beneficial**: In multi-turn `step` fights, turn order is not locked to Turn 1 — e.g., move a low-damage finisher/basic attack ahead of a high-damage `最前方` carry to clear a low-HP front enemy so the carry's nuke hits the healthy enemy behind it, move a knockback unit ahead of an AoE carry to clump targets, or reorder again next turn as skill CDs/targets change (weigh slot-1/5 relics like `先锋队长枪`/`大战士甲胄`, and restore default order on the next floor if needed).
   - Advance turn-by-turn with `step`.

### 4. Rewards & Shops
- **Costumes**: Prioritize unlocking additional costumes for active carries/buffers (eliminates skill downtime) and keeping 1–2 live bench backups for high floors.
- **Relics**: Stack multiplicative buckets — Magic/Phys DMG %, ATK/MAG %, Crit Rate (reach 100% — **crit RNG cannot be save-scummed in Tower**), Crit DMG %, SP recovery/reduction (critical from **LV 6+** where base SP regen drops to 0), Chain/Low-chain bonuses, and Synergy scaling (`禁忌记录`/`被遗忘的记录`). **Avoid** trap relics that reduce max party size (e.g., `被染黑的羽毛`, `有毒精华`) unless intentionally running a solo cheese build.
- **Shops**: Note items with the **jar+star icon** (Relic Mix materials). Buy with `shop_buy`, **read `shot` to verify `购买成功`**, then `shop_leave`.

## Detailed References (Read On Demand)

- Full LV 1–10 difficulty framework, room types, Relic Mix, SP economy, and scoring rules:
  [tower-mechanics-lv1-10.md](./references/tower-mechanics-lv1-10.md)
- Detailed UI interaction quirks, combat mechanics (summons, swap-to-reset-CD, Death Time, SP pre-deduction), and script troubleshooting/calibration:
  [combat-and-ui-guide.md](./references/combat-and-ui-guide.md)
