# Tower of Salvation (救赎之塔) Full Mechanics: LV 1 – LV 10

This reference summarizes the game framework verified against `BrownDust II` game definitions (`Proto.Net.Define_EvilCastleRogueLike*`, `RL*Table`) and live runs across difficulties.

## 1. Difficulty Ladder (LV 1 – LV 10)

All difficulties share the same core Roguelike structure, scaling floor count, enemy multipliers, economy penalties, and SP constraints:

| Tier | Typical Floors | Key Modifiers & Breakpoints | Primary Strategy |
|---|---|---|---|
| **LV 1 – LV 3** | 10 – 20F | Mild HP/ATK scaling, generous starting silver & SP regen | Standard 1-turn AoE clear; learn map & shop loop |
| **LV 4** | 20F | Starting silver 18,000, Enemy HP 500% / ATK 200%, Initial SP 15, **SP regen 1/turn**, Discount 15% | Single damage-type team (Magic/Phys) + 1–2 solid damage/SP relics easily clears 20F |
| **LV 5** | 30F | Starting silver 14,000, Enemy HP 700% / ATK 300%, Initial SP 14, **SP regen 1/turn**, Discount 15% | 30F stamina test: requires 100% Crit + multi-bucket relics + bench backup + formation checks on 17F–30F |
| **LV 6 – LV 7** | 30F | **Major breakpoint: Base per-turn SP regen drops to 0**; higher HP/ATK multipliers & less starting silver | **1-turn burst (一回杀)** or explicit SP engine (SP-regen relics, SP-cost `-1` UR, SP-battery costumes). LV 7 is the common seasonal reward breakpoint |
| **LV 8 – LV 10** | 30F | Extreme enemy HP/ATK/resistance, low starting SP/silver, zero base SP regen | Requires high Obsidian Growth, early interest snowballing, **Relic Mix** upgrades, UR damage/defense relics by 20F+, and tactical turn-by-turn positioning + swap-reset tricks |

### Account Inheritance Rule
- **Costume `+` enhancement level and Potential (潜能)** inside Tower of Salvation inherit directly from the player's account. Always prefer high-`+` buffers/carries (e.g., `+5` B-Rank Idol Helena, `+5` Bunny Morpeah) when drafting.
- **Fixed Crit Seed**: Combat RNG seeds in Tower of Salvation cannot be save-scummed by retrying to fish for crits. Reaching **~100% Crit Rate** via buffers (`+5` Helena = +50% Crit) + relics (`幸运结晶` +30%, `旧骰子` +10%) is mandatory on LV 5–10.

---

## 2. Out-of-Run Permanent Growth (暗夜世界黑曜石 / `RLGrowthTable`)

Obsidian resets each season. Before launching LV 5+, spend Obsidian in the pre-run growth popup (`强化`):
1. **Tier 1 (Highest)**: `刷新次数增加` (Rerolls) = `战斗初始SP增加` (Starting SP)
2. **Tier 2**: `魔法力提升` / `攻击力提升` (matches your preferred archetype)
3. **Tier 3**: `折扣概率增加` (Shop 50% discount rate — huge value over 30 floors)
4. **Tier 4**: `生命力提升`, `防御力提升`, `魔法抵抗提升` (grab cheap Lv 1 upgrades for 100 Obsidian each for high ROI)

---

## 3. Room Types & State Machine (From Game Definitions)

### Room Types (`Define_EvilCastleRogueLikeRoomType`)
1. **Normal Battle (`EcrlrtNormal=1`)**: Silver + Costume selection reward.
2. **Elite Battle (`EcrlrtElite=2`)**: Higher difficulty + more silver + **Relic selection reward** + Elite clear score bonus.
3. **Boss Battle (`EcrlrtBoss=3`)**: Appears every 10 floors (10F / 20F / 30F). Gives high-tier Relic reward + Boss clear score bonus.
4. **Relic Room (`EcrlrtRelic=4`)**: Free R/SR relic choice (high value, zero HP risk).
5. **Event Room (`EcrlrtEvent=5`)**: Narrative choices. Prefer guaranteed value (silver, safe N relic, discounted SR relic for 10,000 silver) over destructive 50% gambles that can delete a core relic.
   - Special event states to handle manually: `SelectChangeRelic` (replace an owned relic), `SelectRemoveRelic` (remove an owned relic), `ChoiceCostumeWild` (Wild Card full-pool pick).
6. **Shop (`EcrlrtShop=6`)**:
   - Buy Relics (up to UR) and Costumes (watch for 50% off badges and Relic Mix jar+star icons).
   - Also supports Shop Reroll (`ShopReRoll`), Character Revival (`CharRevival`), and Costume Upgrade (`CostumeUpgrade` / `CostumeBurstUpgrade`) when available.
7. **Crystal Room (`EcrlrtCrystalRoom=7` / `CrystalBattle`)**:
   - Limited-turn DPS room (`BattleUI_RogueLike_CrystalTurn`) where total damage dealt to the crystal converts into bonus score (`EcrlsCrystalScore`). Focus purely on offensive buffs, vulnerability, and burst damage.

### Multi-Floor Route Planning (Reading the Map Graph)
- Tower maps form a connected multi-floor graph via stone staircases/bridges. Never choose a fork from the immediate glowing node alone — trace the reachable path **2–3 floors ahead** in the default view, and on major diverging forks (e.g., right after 10F/20F Bosses) use `map_peek up` to inspect 4–6 floors ahead (then always run `map_peek reset` to snap back via `前往当前楼层` before `map_go`).
- Evaluate competing paths dynamically from four live signals:
  1. **Current Silver vs. Shop Access**: Low silver makes back-to-back Shops low-value (prefer earning silver via Battles/Elites/Events first on a line that reaches a later Shop); high silver or approaching 10F/20F/30F Bosses makes Shop-connected paths high priority.
  2. **Team HP, Live Bench & Combat Strength**: If bruised, short on live units, or barely clearing normal floors, avoid forced Elite/multi-battle gauntlets and take safer Shop (revival/upgrades), Relic Room (zero-risk power), or Event paths to recover.
  3. **Snowball & Score Ceiling**: When 1-turn burst is comfortable, chain Battles/Elites (silver + relics + Elite score) into Shops/Relic rooms and grab Crystal rooms for bonus score.
  4. **Path Lock-In**: Check which branches actually connect to future Relic rooms, Elites, or pre-Boss Shops — taking one ordinary room now is often worth it to unlock a much stronger 3-floor sequence ahead.

---

## 4. Relic System & Relic Mix (遗物与遗物合成 / `RLRelicMixTable`)

### Relic Mix (Critical for LV 5–10!)
- Relics that serve as synthesis materials show a **white jar + star badge** in the top-left corner of the relic card (in both reward screens and shops).
- Whenever you own a complete recipe, the **Map screen's bottom-right `整备` button displays a yellow notification badge** (`prep_badge: true` in `bd2_tower.py`).
- Open `整备` → **3rd left tab (two-jars icon, `prep tab mix`)** to craft powerful `RelicRogueLikeMix` relics!

### Relic Priority Buckets (Multiplicative Stacking)
Stack across *different* multiplier buckets rather than over-stacking just one:

1. **Economy / Interest (Early 1F–15F)**:
   - `黄金恩惠` (SR, +3% interest), `黄金之手` (R, +2% interest), `小硬币` (N, +1% interest).
   - Holding silver across floors compounds rapidly so 19F / 29F shops can buy UR relics (18,000–36,000 silver).
2. **SP Engine (Mandatory on LV 6–10)**:
   - `高性能笔记本电脑` (UR, all allies SP cost -1)
   - `闪光魔石` (SR, +3 SP/turn), `黑暗魔石` (R, +2 SP/turn), `战场妖魂` (N, +3 SP on Turn 1)
   - `发光钥匙` (SR, slot 1 immune to buff removal + SP cost -1)
3. **Core Damage Multipliers**:
   - **ATK/MAG %**: `自然手杖` (R, +75% MAG), `先锋队长枪` (R, slot 5 +275% ATK/MAG — **requires 5 alive units!**), `必中标枪` (UR, slot 5 +1000%), `葡光琼浆` (SR, 3+ elements +135%), `疾速秘药` (N, Turn 1 +50%).
   - **DMG %**: `大魔法师戒指` (SR, +125% Magic DMG), `专业魔法师戒指` (R, +50%), `见习魔法师戒指` (N, +15%), `诅咒之箭` (SR, +100% all DMG), `毒箭` (R, +50% all DMG), `花铲` (N, +35% vs <5 chain), `碾压之斧` (SR, +400% vs <5 chain — huge for 1-hit nukers like Loen!), `镜子残像` (R, +75% for 2–3 hit skills).
   - **Synergy Scaling**: `禁忌记录` (SR, +40% all DMG per R relic — turns every cheap R relic into +40% team DMG!), `被遗忘的记录` (R, +20% all DMG per N relic).
   - **Crit**: `幸运结晶` (R, +30% Magic Crit), `旧骰子` (N, +10% Crit), `苍蓝魔石` (N, +100% Magic Crit DMG), `幸运骰子` (N, +50% Crit DMG).
   - **Chain**: `魔法师护身符` (R, Magic attacks +1 extra chain — insane with multi-hitters like Celia).
4. **Survival (Mid/Late High-Difficulty)**:
   - `大战士甲胄` (UR, slot 1 -90% DMG taken + barrier — put tank in slot 1!), `熊娃娃` (SR, Turn 1 200% HP shield for 10 turns), `夜幕` (SR, 50% dodge), `精灵丝绸` (UR, +80% DEF/MRES), `精灵织物` (R, +20% DEF/MRES), `神秘玉珠` (N, 20% HP shield on hit), `生命水滴` (N, +10% HP/turn), `生命精髓` (R, +25% HP/turn).
5. **TRAP RELICS (Avoid unless building specifically for them)**:
   - `被染黑的羽毛` (SR, max party size -4 → solo unit only!), `有毒精华` (R, max party size -3), `不明料理` (R, +100% ATK/MAG but **+50% damage taken** — risky on LV 5+ unless guaranteed 1-turn kill).

---

## 5. Archetype & Roster Strategy

- **Magic Team (Recommended Default)**:
  - **Core Buffer**: `海伦娜 - B级偶像` (ideally `+5` via Wild Card; adds huge MAG + Crit Rate; `顶尖偶像` adds SP regen + DR).
  - **Sub-Buffers / Debuffers**: `奥利维耶 - 传奇退役` (+60% MAG field domain for 10 turns + Light burst), `莱维亚 - 猜忌之夜` (+100% Magic Vulnerability), `芮彼泰雅` (`纯白祝福` cross aura: +element DMG, +1 chain, shield; `贪婪之星` 3×3 aura: +50% Crit DMG, shield, **+3 SP recovery**), `西利亚` (7-hit chain stacker, especially with `化妆舞会兔女郎`).
  - **AoE Carries**: `罗安` (`名人兔女郎` 3×3 EMP Flash gains +75% DMG per target hit; `最后的希望` cross; `田径社社员` 3 SP follow-up), `米卡艾拉` (`签名女王` 3-hit X-AoE; `神圣者`), `墨菲亚` (`白日梦兔女郎` / `海滨度假` summons double as damage & meat shields).
  - **Tank / SP Battery**: `赛尔` (`B级偶像` + `新进员工`).
- **Physical Team (If early draft gives high-`+` Physical core)**:
  - Pick Physical buffers (e.g., `阿里内斯`, `霍尔蒙克斯`, `黎维塔`, `戴安娜`) and scale Physical relics (`锐剑`, `大战士手套`, `血色魔石`, `名将之剑`) exclusively — never dilute with Magic relics.

---

## 6. Scoring System (`Define_EvilCastleRogueLikeScoreType`)

Final score = `(Base Score Items) × (Difficulty Bonus %) × (Clear: 100% / Defeat: 30%)`:
- `EcrlsFloor`: Floors climbed (100/floor)
- `EcrlsWinElite`: Elite battles won (300/each)
- `EcrlsWinBoss`: Boss battles won (1000/each)
- `EcrlsRelic`: Relic Collector / Relic Hunter milestones
- `EcrlsGold`: Remaining Silver bonus
- `EcrlsLessChar` / `EcrlsMoreChar`: Roster count achievements (e.g. `最精锐`)
- `EcrlsEvent` / `EcrlsCrystalScore`: Events & Crystal room damage score

Because **Defeat applies a 70% penalty (30% score)** while **Clearing gives 100%**, finishing 30F alive is far more important than preserving an expendable bench unit on 28F–29F — but NEVER sacrifice a core carry/buffer or drop below 5 active slots if you depend on a slot-5 relic (`先锋队长枪` / `必中标枪`).
