# BrownDust II Combat Logic, UI Quirks & Script Maintenance Guide

This guide captures verified game interaction mechanics and field-tested pitfalls so even low-cost LLMs execute accurately on the first try.

## 1. Exact UI Interaction Rules (Do Not Guess!)

| Screen / Action | Exact Mechanism | Common Mistake to Avoid |
|---|---|---|
| **Turn Order (`更换顺序`)** | **Press & drag** the `↑↓` arrow handle on the right side of a unit's portrait to another slot and release (`swap_order a b`). | Clicking the portrait only opens skills; clicking `↑↓` without dragging does nothing. |
| **Battle Formation (4×3 Grid)** | Click `切换视角` (`topdown`) first, then **drag** a unit from cell `(r1,c1)` to `(r2,c2)` (`drag_grid`). | Trying to drag accurately in isometric view often misses tiles. |
| **Deploy / Replace Unit (`更换`)** | Open `更换`, **click the bench unit card FIRST, then click the target 3×4 grid cell** (`replace`). | **Do NOT drag** bench cards onto grid cells — the game expects click-then-click! |
| **Dead Unit & HP% Detection** | In `更换`, dead units are stamped `OUT`. In `整备`, dead units still show their icon with an empty/gray HP bar. In battle, **dead units sink to the bottom slots as `OUT` while surviving units shift up** — slot index after a death does NOT match original turn order, and portraits can swap when costumes enter CD. `bd2_tower.py` estimates each slot's `hp_pct` from the rightmost filled pixel column of its white-to-green HP bar, directly matches the pure-white **`OUT` glyph template** (`resources/templates/slot_out.png`, multi-scale `0.95x/1.0x/1.05x`, `thresh=0.65`), and saves a native-resolution left-panel crop (`party_shot`) on `hero_died` / `party_shortage`. | Never identify who died from the JSON slot index alone — ALWAYS inspect `party_shot` first; if still uncertain about a face/costume, use `inspect_unit <slot>` (top-left Chinese name) or `prep open_battle` (`整备`) to confirm rather than guessing. |
| **Inspect Enemy Attack Range** | In top-down view, **click any enemy unit** (`inspect_enemy r,c`) to highlight its red attack tiles, targeting mode (`最前方` / `越过`), and `[K.O]` lethality preview. | Starting a hard Turn 1 or Turn 3 without checking where surviving mobs will hit. |
| **Shop Scroll & Purchase (`商店`)** | To view lower rows, run `shop_scroll <down\|up> [ticks]` (mouse-wheel scroll without clicking; verifies `SHOP` state first) and **ALWAYS read `shot` to confirm where items landed** before clicking. To buy, **click the blank/art center of a card**, wait ~0.5s for the detail popup (verify item name), click `购买` (`1748, 1059`), wait ~0.7s. | Never blind-scroll and blind-click fixed row coordinates after scrolling. Never click blue underlined `?` tooltips (they swallow the next click). Always verify `购买成功` in `shot` before `shop_leave`. |
| **Map Node Entry** | Click glowing purple diamond → wait ~0.5s → click `前往第X层` (`2258, 1416`) → wait until map exits. | `前往第X层` overlaps `BATTLE` (`2291, 1395`); double-clicking immediately launches Turn 1 before you adjust formation! |

---

## 2. Top-Right Battle HUD Buttons (Verified From `Assembly-CSharp.dll`)

From left to right along the top-right bar (`fy ≈ 0.092`):
1. `fx=0.725`: **Auto Burst (`_objAutoBurstBtn`)** — flame + loop icon. Cyan glow = ON.
2. `fx=0.780`: **Auto Skill (`_objAutoSkillBtn`)** — diamond card + loop icon. Cyan glow = ON (automatically queues available skills each turn; does NOT auto-start turns).
3. `fx=0.829`: **Auto Battle (`_buttonAutoBattle`)** — play triangle `▶` inside circular arrow.
   - **Rule**: Must ALWAYS stay OFF. **NEVER click this toggle icon** to "turn it off" based on background glow/color — bright stage backgrounds or skill VFX behind the icon can trigger false positives and accidentally turn Auto Battle ON!
   - **Exact Detection & Cancel Method**: When Auto Battle is actually active, the game displays the dedicated **`× 结束自动战斗 [ESC]`** button (`_objAutoCancelButton`). `bd2_tower.py` matches `resources/templates/end_auto_battle.png` (multi-scale `0.95x / 1.0x / 1.05x`, `thresh=0.82`) and sends a standard **`ESC`** keypress (`VK_ESCAPE`) to cancel Auto Battle cleanly, then verifies the button disappears.
4. `fx=0.882`: **Speed (`x1` / `x3`)**.
5. `fx=0.934`: **Pause (`||`)** — opens Pause menu with `放弃战斗`, `重新挑战` (`从上一回合开始` / `从最初开始`), and `点击继续`.

### Battle Screen Visual Legend (What Each Element Means)

| Screen Area | Visual Element | Meaning |
|---|---|---|
| **Top-Left Row** | Circular icons with `∞` / red skull + number | `∞` = active permanent Tower relic/field effects; red skull + number = **Death Time** stack count (amplifies all damage). |
| **Left Panel (Allies 1–5, 6+)** | Badge `1..5` (`6` = summon); top green/red icons + numbers; bottom-left number & bar; top-right circular icon | Action order this turn; active **Buffs (green) / Debuffs (red)** & remaining turns; current HP (or simulated post-hit HP during enemy preview) + HP bar (white-to-green = ally, blue = summon); queued costume skill icon. |
| **Left Panel Overlays** | White `OUT` + dark veil vs. white corner brackets `┌ ┐ └ ┘` + green/olive tint | `OUT` = truly **dead** (sinks to bottom slots). White corner brackets + green/olive tint = **selected ally OR targeted ally under enemy preview** (still alive even if HP previews `0` / `[K.O]`). |
| **Ally Skill Drawer (`inspect_unit`)** | Top-left icon + Chinese name; skill list (`最前方`/`越过`, `击退` arrow, costumes with `◆` SP / clock CD / `预约`) | Exact hero name & element; basic attack, knockback direction (`↑1` / `←1`), costume SP cost/CD (`预约` = currently queued). On grid: **green border/tiles** = ally buff/domain coverage; **red tiles + numbers** = attack AoE & **pre-crit base damage preview**. |
| **Right Panel (Enemies)** | Cards ordered top-to-bottom + HP + skill icon / `OUT` | Enemy action order, HP, upcoming skill icon, and dead `OUT` enemies. Clicking an enemy (`inspect_enemy`) shows top-center skill text (debuffs like Silence / SP drain / ATK down), top-right targeting mode + mini AoE icon, and red danger tiles + damage/`[K.O]` on our grid. |
| **Bottom SP Bar** | `SP X/20 ? ◆◆◆◇◇` | `X/20` = **remaining unspent SP** after pre-deducting queued skills; solid yellow `◆` = SP reserved by queued skills this turn; hollow `◇` = unused SP capacity up to 20. |
| **3×4 Grid & Bottom-Left** | Colored foot ring; stone gravestones; center `>` arrow; `更换` white number badge | Ring color = element (Yellow=Light, Purple=Dark, Blue=Water, Red=Fire, Green=Wind); gravestones = dead unit tiles (do not block targeting); `>` = frontline direction (`col 4` ally front, `col 1` enemy front); `更换` badge number = **remaining live bench units**. |

---

## 3. Core Tactical Combat Mechanics

### Targeting & Positioning
- **Targeting modes**:
  - `最前方` (Front-most): Hits the first enemy in the same row (or nearest occupied row if that row is empty).
  - `越过` (Skip): Skips the first enemy in the lane and targets the tile behind it (if only 1 enemy is in that lane, hits that enemy).
- **Player Turn Acts First (Ignore Confirmed-Kill Enemies — Unless They Survived a Previous Attempt)**: Our full turn resolves before enemies act (barring counterattack passives). On a fresh turn, ignore red danger tiles/`[K.O]` warnings of enemies at `(r,c)` that will clearly die this turn (ally preview shows `[K.O]` or overwhelming stacked AoE/crit), and focus `inspect_enemy <r,c>` on enemies outside your carries' red AoE or high-HP survivors. **Reality overrides preview on retry**: if an enemy actually **survived** your previous attempt (due to Dodge/Miss, non-crit, shield, revive, or damage shortfall), **NEVER trust its `[K.O]`/damage preview again on `retry prev`** — treat every enemy that actually survived as a **confirmed threat** and inspect/counter it!
- **Target Priority, Separating Tank vs. DPS & Breaking Healer Stalemates**: Don't get tunnel-visioned solely by `[K.O]` warnings or lowest max HP! Compare **actual damage previews** across enemies and read enemy skill text for **AoE heals, revives, or heavy shields**:
  - When facing **low-resistance AoE healers + a high-DEF/MRES attacker** (where hitting the attacker alone gets healed back to full), **separate tanking from DPS**: let a tank or summon absorb the attacker's lane while concentrating your main carries, shred (e.g., MRES down), and SP on killing one healer first to halve/break enemy sustain, then finish the attacker. (If your burst can cleanly 1-turn-kill the attacker directly, kill the attacker first.)
  - If 1–2 turns pass with enemies healing back to full and no meaningful HP progress, stop `fight` early and change target priority/skills rather than coasting into Death Time.
- **Anti-AoE Spreading & Taunt Isolation**: Keep fragile buffers/carries out of the tank's lane so enemy line/cross AoEs only hit the front tank or summon. When using a **Taunt (`挑衅`) tank** (e.g., Cressia `永恒茶派对`), all enemy attacks center on the taunter — **isolate the taunter in a corner (e.g., `(1,1)`) with NO teammates adjacent or diagonal**, otherwise enemy X-shape/cross AoEs will splash and one-shot nearby buffers.
- **Element Advantage & Unfamiliar Units**: Water > Fire > Wind > Water, and Light ↔ Dark deal mutual bonus damage. For any hero/costume not listed in the playbook, run `inspect_unit <slot>` to read its exact Chinese skill text, SP/CD, and live red/green tile previews rather than guessing.
- **Knockback Crash (`BAET_KNOCKBACK_CRASH_DAMAGE`)**: Basic knockback skills push enemies 1 tile; crashing into another enemy deals bonus collision damage and can clump enemies into your 3×3 AoE!

### SP Rules & Skill Traps
- **Pre-deduction Rule**: When queueing skills in preparation phase, the UI deducts SP upfront and does **not** credit mid-turn SP recovery skills (e.g., Refithea `贪婪之星` costs 3 SP and recovers 3 SP during combat, so you still need the 3 SP upfront before pressing `BATTLE`).
- **Active SP Reallocation (Clear to Basic First)**: The game auto-queues skills on Turn 1 (often leaving `SP 0/20`). Directly clicking a higher-cost skill while other units hold pre-deducted SP fails with "SP 不足" (`set_skill` returns `verified: false`). When reallocating SP on hard fights, first switch low-priority (or all `1..5`) units to Basic Attack (`set_skill <slot> 0`) to release the full available SP pool, then assign skills in priority order (buffers → shred/debuffs → core burst → summons/knockback), and check `swap_order` to maximize combo scaling.
- **SP-Draining Skills**: Skills that reduce ally SP (e.g., Michaela `签名女王 - 火力赞美` drains 6 SP) MUST act **last (slot 5)**, otherwise teammates queued after them lose SP and fail to cast.
- **Tile Buff Alignment**: Always check green buff preview tiles (e.g., Wedding Refithea's cross aura, Greed Star's 3×3 aura) — buffers standing alone in the front corner buff empty air!

### Summons as Meat Shields (e.g., Morpeah)
- Summons appear in slots **`6+` (`6, 7, 8, 9` when multiple summons are active)** and can absorb lethal single-target or front-most enemy attacks so real heroes take 0 damage. `set_skill`, `inspect_unit`, and `swap_order` all support slots `1..9` while hero death counting stays strictly locked to real hero slots `1..5`.
- **Self-Destruct Trap**: Bunny Morpeah's summon (`兔女郎之魂`) **self-destructs and vanishes** when it casts its skill! If you need it to stay alive on the tile to tank the enemy's turn, run `set_skill <6|7|...> 0` to switch the summon to its Basic Attack so it stays on the field. (`set_skill` automatically detects if the unit's drawer is already open so it will never accidentally toggle the drawer closed, and verifies the skill switch.)
- Beach Vacation Morpeah's summons (`海滨度假`) summon two water clones (occupying slots `6` and `7`) that stay without self-destructing.

### In-Battle Swap to Reset CD (`EvilCastleRogueLikeBattleCharChange`)
- On high difficulties (LV 6–10), you can spend SP in battle to swap a unit with the bench, or withdraw and re-deploy the same unit (4 SP total) to **cleanse Buffs/Debuffs and reset skill cooldowns (CD)** — useful for infinite-dodge or boss burst cycles.

### Death Time (`BattleUIComponent_DeathTime`)
- In prolonged fights, Death Time activates after a fixed turn count and progressively amplifies all damage dealt by both sides. Finish fights before enemies one-shot your team under Death Time.

### Per-Turn HP Tracking & Root-Cause Retry Backtracking
- **HP Carryover Awareness (Inform Decisions, Don't Over-Buy Heals)**: HP persists across floors in Tower of Salvation. `state`, `step`, and `fight` report `hp_pcts` and `min_hp_pct` (recording `hp=[...]` every turn inside `fight`'s `history` and returning `last_hp_pcts` / `min_hp_pct` after battle) so you can see whether surviving units actually took heavy damage before/after clearing a fight.
  - Evaluate low HP through the overall Tower meta rather than automatically buying heals: **offense (1-turn kill, 100% Crit, SP engine)** and **formation/tank/summon mitigation** usually beat sacrificing core multipliers for healing relics. Factor `hp_pcts` into whether to protect/bench a low-HP carry on the next floor, whether an upcoming Elite is safe for your current burst, or whether to pick high-value sustain/shield relics only when genuine multi-turn attrition warrants it.
  - Default `fight` never interrupts fast clears over HP drops alone (`--stop-low-hp` defaults to `0`); pass `--stop-low-hp <pct>` only when you explicitly want to inspect or adjust before the fight ends.
- **Root-Cause Backtracking (`retry prev` vs `retry start`)**:
  1. When `hero_died` triggers, first inspect the native-res `party_shot` (and if still uncertain about any portrait/costume, verify exact Chinese names via `inspect_unit <slot>` or `prep open_battle`) to confirm **which specific unit** is `OUT` (remember dead units sink to the bottom slots). Do **NOT** casually accept a non-core death on early/mid floors if you haven't tried repositioning at least once — try 1 quick formation/range check first when the unit could be cheaply saved.
  2. Read `history`'s per-turn `hp=[...]` trajectory:
     - **Healthy into fatal turn** (all units entered the fatal turn `>= 60%` HP) → start with `retry prev --topdown`, inspect enemy attack ranges, and adjust positioning/skills.
     - **Damage happened on an earlier turn** (an earlier turn already chunked your team `< 40%` HP), **OR** one `retry prev` attempt shows no formation can save the fatal turn from the crippled HP/CD state → immediately switch to `retry start --topdown` and fix the root-cause turn from Turn 1.
  3. **Every retry must make a real change (fixed RNG seed)**: Because Tower of Salvation RNG seeds are fixed, repeating the same formation/skills will reproduce the exact same dodge/non-crit/death. On every `retry`, you MUST actually change positioning/tanking against the surviving threats, or change skills, turn order, or target focus. Cap retries at **2–3 attempts** per battle so you never loop endlessly; if lossless clear is truly impossible after meaningful adjustments, accept the lowest-loss clear that preserves score and clearability — prefer `fight --allow-short` (still guards against unexpected extra deaths during cleanup), and reserve `fight --allow-short --ignore-death` strictly for endgame trade-kills where further losses in this battle are expected and acceptable.

---

## 4. Script Architecture, Adaptation & Troubleshooting

- **Location**: [`../scripts/bd2_tower.py`](../scripts/bd2_tower.py) + templates in `../resources/templates/`.
- **Resolution Scaling**: All coordinates are stored as normalized ratios against a `2560×1600` baseline and mapped onto the live `BrownDust II` client area via `GetClientRect` + `ClientToScreen`. Templates are resized dynamically to match the live client dimensions.
- **If recognition fails after a game patch or unusual aspect ratio (e.g. 16:9 letterbox)**:
  1. Run `python bd2_tower.py state` and inspect the returned `scores` and `shot`.
  2. If a template score is low (`< 0.72`) despite being on that screen, crop a fresh PNG of that UI element from `shot` (scaled to 2560×1600) into `resources/templates/<name>.png`.
  3. If a coordinate misses slightly on 16:9 vs 16:10, adjust the ratio in `NORM` inside `scripts/bd2_tower.py` and verify with one test click + screenshot.
  4. If a new mechanic/UI appears and is unclear, inspect static symbols/enums in `<GameDir>\BrownDust II_Data\Managed\Assembly-CSharp.dll` (read-only; never read process memory or break encryption) to understand the UI flow.
  5. If still blocked after trying to fix it, run `python bd2_tower.py alert` to bring the agent window to the foreground with an audible chime and ask the user for help.
