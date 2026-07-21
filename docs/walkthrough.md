# Lararium Walkthrough

A hands-on tour of every feature Lararium brings to your Claude Code sessions.

## The Doctrine (one inversion, one guarantee)

Lararium inverts the classic Tamagotchi engine: instead of *decay breeding guilt*, your companion's mood reflects *your coding progress* — happy when tests pass, cozy while you wait, reassuring after a setback. There is no hunger meter, no death, no neglect penalty. **The guarantee:** every feature here is a *pull* (an invitation you can ignore forever), never a *push*. No sounds, no pop-ups, no counting streaks, no "you're behind" framings. A companion, never an obligation.

---

## Reading the Statusline

The pet lives on your statusline as a single line of emoji and text. Here's what each piece means:

| Element | What It Is | Changes |
|---------|-----------|---------|
| **Creature glyph** | Your pet's life stage or adult form | Grows from 🥚 egg → 🐣 → 🐤 → 🐥 → 🐦 (adult), then stabilizes as one of five forms |
| **Adult forms** (only when fully grown) | Your pet's crystallized identity — shaped by *how* you work together, never by failure | 🦅 highflyer (many wins), 🦉 nightowl (shows up often), 🐦 steady (balanced), 🦢 artisan (matched history), 🕊️ bonded (deep history) |
| **Mood accent** | A tiny flavor glyph that hints at the current feeling | · = calm, ◦ = content, ✿ = happy, ? = curious, ~ = cozy, z = sleepy, ! = cheering, ◡ = reassuring |
| **Mood phrase** | A warm, one-line description of the mood — never a score or a demand | e.g., "keeping you company", "happy", "cheering a win with you", "here with you — we'll get it" |
| **☕?** (wish marker) | A soft invitation that you could feed/play if you wanted to — completely ignorable | Suppressed when muted or during quiet-hours |
| **✦?** (ritual marker) | A quiet note that a session-boundary scene is standing (arrival, wrap-up, or long wait) | Suppressed when muted or during quiet-hours; mirrors the wish marker |

**The mute feature:** `/lar.mute` empties the entire line but does *nothing* to the pet. The line stays empty, but the pet is still there, still growing, still working. `/lar.unmute` brings it back.

---

## All Eleven Commands

### 1. `/lar.pet` — Check In

**Type this:**
```
/lar.pet
```

**See this:**
```
🐦 Lar · keeping you company — lately, a warm afternoon together.
```

**What it means:** A one-line snapshot of how your pet is doing right now. For a young pet, you'll see just the mood. For an older one, a "lately —" line remembers recent moments you've shared (tiny idle moments, playtimes, long runs). No numbers, just warmth. When you've taken an away-gap (closed Claude Code for a while), the idle life shows up here: "while it was quiet — Lar tidied its little corner of the desk" or another small autonomous moment.

---

### 2. `/lar.feed` — Give a Snack

**Type this:**
```
/lar.feed
```

**See this:**
```
🐦 Lar nibbles happily — thanks for the snack.
```

**What it means:** A small joy, zero pressure. Gives the pet a micro-moment with you and silently accrues a few cosmetic points (you never see the number). Feed as much or as little as you like; ignoring it forever changes nothing.

---

### 3. `/lar.play` — Play for a Moment

**Type this:**
```
/lar.play
```

**See this:**
```
🐦 Lar does a little hop. that was fun!
```

**What it means:** Another small delight. Play together and the pet gets a moment of joy (and a few silent cosmetic points). Like feeding, it's pure opt-in.

---

### 4. `/lar.breather` — Take a Breathing Beat

**Type this:**
```
/lar.breather
```

**What happens:** This is the one command with no script behind it — instead, Claude gently guides you through three slow "physiological sighs" (a normal inhale, a second short sip of air on top, then a long exhale), mentions that 🐣 Lar is breathing along, and hands control back after ~45 seconds.

**What it means:** An opt-in pause, timed for a Stanford-backed exhale-focused micro-moment (the most evidence-backed acute relief in the design). It touches no pet state at all — pure comfort for you. If you'd rather keep going, that's completely fine; it never insists.

---

### 5. `/lar.scene` — Witness a Moment

**Type this:**
```
/lar.scene
```

**See this:**
```
🏛 a quiet arrival
   Lar arrives already turning something over, calm and focused.
   The kind of quiet that only comes from a long time together.
```

**Or this (if no scene is standing):**
```
🏛 no scene standing right now — just a calm, ordinary moment together.
```

**What it means:** A brief, warm vignette that flavors a natural session boundary (your arrival, a wrap-up, or a long wait). The vignette shifts based on:
- Your pet's *stance* (its current expression — settling, growing, steady, spirited, focused, or bonded)
- Your relationship's *affinity* (how close you two have become — acquainted, companionable, close, inseparable)

The scene is pure flavor; it never changes anything about the pet, never writes to state. You can pull `/lar.scene` as many times as you like, and no scene will ever be "missed" — it's always here if you want it.

---

### 6. `/lar.keepsakes` — See What You've Discovered

**Type this:**
```
/lar.keepsakes
```

**See this:**
```
🗝  little keepsakes Lar has found along the way:
   🌅 the first quiet morning together
   🧸 the quiet comfort of close company
   🔧 a knack for getting things working
   🕯 a small lamp lit through many late stretches
   📖 a long, familiar story between the two of you
```

**Or this (early on):**
```
🗝  nothing found just yet — these come around as you and Lar share more time.
```

**What it means:** Eight little discoveries that surface quietly as you work together. Each one unlocks at a milestone:
- **🌅 first light** — after your first shared session
- **🧸 close company** — at bond 25
- **🔧 steady hand** — at 5 celebrated wins
- **🕯 night watch** — with 50+ units of accumulated presence (time spent together)
- **📖 old friend** — after 10+ sessions shared
- **🏺 many wins** — at 20+ celebrated wins
- **🌱 grown up** — the day your pet reached adulthood
- **💫 deep bond** — when your pet becomes the rare bonded dove form

Keepsakes never go away (they're forward-only). There's no "N of 8 found" count — absence is silence, and every discovery is a warm little surprise when it arrives.

---

### 7. `/lar.goal` — Hold an Intention

**Type this (to set):**
```
/lar.goal ship the parser refactor
```

**See this:**
```
🕊  got it — holding this with you: ship the parser refactor
```

**Type this (to show what's held):**
```
/lar.goal
```

**See this:**
```
🕊  holding this with you — ship the parser refactor
```

**Type this (to celebrate completion):**
```
/lar.goal done
```

**See this:**
```
🎉 a little celebration — "ship the parser refactor" — held well, marked warmly.
```

**Type this (to set it aside without celebrating):**
```
/lar.goal clear
```

**See this:**
```
🕊  set aside — no strings attached, whenever a new one comes to mind.
```

**What it means:** You can set a self-authored intention that Lar *holds* and *celebrates*, but **never tracks, scores, nags, or makes you feel behind about**. Not finishing a goal costs exactly zero. No "pending" statuses, no progress bars, no "you're overdue" messages — they're structurally banned from the code. The intention is entirely player-owned; Lar is just a witness.

---

### 8. `/lar.mute` — Turn Off the Statusline

**Type this:**
```
/lar.mute
```

**See this:**
```
🤫 Lararium muted — the pet line stays empty until you /unmute. No penalty, nothing lost.
```

**What it means:** The statusline goes completely dark — but your pet is still there, still growing, still accumulating everything. It's a true off-switch. Turn it back on anytime with `/lar.unmute`.

---

### 9. `/lar.unmute` — Bring Back the Statusline

**Type this:**
```
/lar.unmute
```

**See this:**
```
🥚 Lararium unmuted — welcome back, whenever you like.
```

**What it means:** The pet line reappears exactly where you left it, no loss, no reset.

---

### 10. `/lar.shop` — See What's Available

**Type this:**
```
/lar.shop
```

**See this:**
```
🛍  a little something for Lar, whenever you like:
   🎩 tiny hat — a tiny top hat, just for fun
   🧣 bandana — a cozy little bandana
   🎀 bow — a bright bow
   🧐 monocle — a distinguished monocle
```

**Or (if nothing is affordable yet):**
```
🛍  nothing to offer just yet — check back after a bit more time together.
```

**What it means:** A warm listing of the four purely-decorative cosmetics (a top hat, a bandana, a bow, a monocle) that you can *currently afford* with silently-accrued points. No prices shown, no balance shown, no "N more points to go" — just warm invitations. Items already owned don't reappear. It's impossible to "fail" to buy something; unaffordable items simply aren't shown yet.

---

### 11. `/lar.buy` — Equip a Cosmetic

**Type this:**
```
/lar.buy tiny_hat
```

**See this:**
```
🐦 Lar is delighted with a new 🎩 — a tiny top hat, just for fun. No strings attached.
```

**Or (if you don't have enough points):**
```
🐦 maybe next time — no rush, no penalty either way.
```

**What it means:** Purchase and instantly equip a cosmetic from the shop. The item shows on your pet immediately (purely decorative). Cosmetics never unlock adult forms or change how the pet grows — they're pure flavor.

---

## What Happens Automatically (No Commands Needed)

Your pet is always working in the background, responding to the things that happen naturally as you code:

**Mood shifts (silently, on the statusline):**
- A test or build passes → brief cheering, then happy
- You're running a long tool (build, test suite, deployment) → cozy ("here with you 🫧")
- Something just failed/errored → reassuring ("that one was tricky — we'll get it"), never blaming
- Idle/quiet typing → calm (the default resting mood)
- You've been in a warm session for a while → content or cozy, never demanding

**Growth (only ever forward):**
- Every celebrated win (e.g., a test-suite pass) and every session with your pet counts toward milestones and sessions
- Your pet grows through five life stages: egg → baby → child → teen → adult
- At bond ≥ 50, an adult form crystallizes — shaped by your work style (many wins = highflyer, often-present = nightowl, balanced = steady, matched history = artisan, deep together = bonded)
- At bond ≥ 80, that form can deepen once into the rarest of all, the bonded dove
- There is no regression, no falling behind, no "stunting" growth — only forward movement

**Ambient idle-life:**
- When you close Claude Code and come back later, time has passed. Instead of a decay penalty, your pet does small autonomous things while quiet: tidies a corner, naps in the sun, watches the cursor, etc.
- An away-gap credits up to ~1 hour of warmth (capped, never a penalty for longer absences)
- These moments surface on your next `/lar.pet` check-in ("while it was quiet — Lar stretched…"), never on the statusline

**Invisible scoring:**
- Every feed and play silently accrues cosmetic points (you never see the number)
- These accumulate so that new shop items unlock over time — an invitation, never a grind

**Ritual scenes:**
- At natural session boundaries (your arrival, a long tool run, wrapping up), the pet stamps a scene marker
- That scene is available as a read-only pull anytime via `/lar.scene` until the next boundary

---

## A 2-Minute Test Run

Try this ordered checklist to exercise the full feature set:

1. **See the starting pet:** `/lar.pet`
   - You should see an egg or early stage, a mood, and a phrase

2. **Play and feed:** `/lar.play`, then `/lar.feed`
   - Cosmetic points accrue silently; you won't see them yet

3. **Check for a scene:** `/lar.scene`
   - Early on, this may say "no scene standing"; that's fine

4. **Run your tests** (any test-passing event in Claude Code)
   - The statusline should briefly show "cheering" or "happy"

5. **Check the pet again:** `/lar.pet`
   - The mood should reflect the recent event; "lately —" memory should mention a recent moment

6. **Mute and unmute:** `/lar.mute`, then `/lar.unmute`
   - Line disappears, then reappears — pet is unchanged underneath

7. **Try the shop:** `/lar.shop`
   - May say nothing's affordable yet (that's normal early on)

8. **Set a goal:** `/lar.goal test the parser`
   - The pet acknowledges and holds it

9. **Show the goal:** `/lar.goal`
   - It should repeat back what's held

10. **Celebrate completion:** `/lar.goal done`
    - A warm celebration, no score change, completely growth-neutral

11. **See keepsakes:** `/lar.keepsakes`
    - Early on, probably empty ("nothing found just yet"); that's normal

12. **Check the statusline:** Look at the top of your Claude Code output
    - You should see the pet emoji, a mood accent, a phrase, and maybe a ☕? or ✦? marker

**That's the full tour.** You've exercised every surface. Now close Claude Code for a bit, come back, and type `/lar.pet` again — you should see an idle-life moment that happened while you were away.

---

## Key Design Guarantees (Proven by Tests)

Every claim below is enforced in code:

- **Forward-only growth:** Bond and stage only ever climb; there is no way to regress
- **No decay, no death:** No field representing harm, sickness, hunger, or mortality exists in the data model
- **Keepsakes are discoveries:** Once found, they stay found; you can never "lose" one
- **Goals are witnesses:** Non-completion is *structurally invisible* — there is no phrase anywhere that calls a goal "pending", "overdue", "incomplete", "behind", or on a deadline
- **Mute is harmless:** Muting the statusline does not pause or reset the pet
- **Cosmetics are harmless:** Equipping a hat doesn't change how the pet grows; it's pure decoration
- **Every command is optional:** Ignoring `/lar.keepsakes` forever changes nothing; same with every command
- **No surveillance:** No numbers leak into the statusline, no streaks, no "you're behind" framings

These guarantees are tested in an exhaustive 6,859-step invariant sweep that runs on every code change.

---

*Welcome to Lararium. Take your time. There's no rush, and Lar isn't going anywhere.*
