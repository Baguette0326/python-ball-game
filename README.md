# Python Ball Game

A two-player, 2D arena fighting game in **Python and Pygame** for CHE120. Launch your ball into a circular arena, time dash attacks, and place hazards that can help you win or backfire on you.

**Status: playable demo, titled Ricochet Lab.** Implemented: launch aiming, circular-wall and ball collisions, dash combat, health, spike/ice placement breaks, pause, round results, and first-to-two matches. The values below are initial tuning choices, not playtested balance results. Sound, networking, full freezing, and continuous steering are not implemented.

## Run the demo

Use Python 3.10 or later (tested with Python 3.12 and Pygame 2.6.1). From this repository's folder:

```bash
python -m pip install -r requirements.txt
python main.py
```

On Windows, you can then double-click `play.bat`. It uses `.venv` if present, otherwise `python` from your PATH. A virtual environment is recommended:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

**Quick controls:** Enter starts the match. P1 aims with A/D and locks with W; P2 aims with Left/Right and locks with Up. Dash with Space (P1) and Right Shift or `/` (P2). During placement, choose 1 for spike or 2 for ice and click the arena; Enter skips. Escape pauses. Buttons and hints are also shown on screen. Two local players are required; there is no computer opponent.

Run the automated checks:

```bash
python -m unittest -v
python main.py --smoke-test
```

The smoke test renders 600 frames without a visible window and saves state previews to the ignored `artifacts/` folder. Rule/input tests cover collisions, damage, effects, placement, timing, resets, and a complete simulated round. Human two-player balance testing is still needed. The demo was generated with AI assistance; it does not establish individual group contributions or instructor approval.

## The idea

Two players drop or launch a ball into the same circular arena. The balls keep moving, bouncing off the walls, each other, and solid obstacles. Players time short dash attacks to damage their opponent. At intervals, the fight pauses and each player places an item before play resumes.

The inspiration from *Ultimate Chicken Horse* is the shared arena-building mechanic: a hazard belongs to the arena and can affect either player, including its creator. The combat, circular arena, and bouncing balls form our own proposed gameplay. Use original or properly credited assets and code.

The intended experience is easy to understand but rewards timing and planning: predict a bounce, dash into your opponent, then place a spike where you expect them to travel next.

## Core design decisions

| Question | Proposed answer |
| --- | --- |
| How many players? | Two people on one computer, sharing a keyboard and taking turns with the mouse during placement. |
| What does "drop a ball" mean? | Choose a launch direction from a fixed starting position, then release both balls together. This is a top-down arena with no gravity in the first version. |
| Can players steer? | Choose an angle before launch; during combat, use a dash in the current travel direction. Continuous steering is a possible later experiment. |
| Do all collisions damage both balls? | Ordinary collisions only bounce. An active dash deals damage to the opponent, creating an advantage through timing. |
| How are items added? | Pause combat for alternating placement turns, then resume from the same positions and velocities. |
| How do you win? | Reduce the opponent's health to zero. First player to win two rounds wins the match. |

## A round from start to finish

1. **Launch setup:** both players start with full health at opposite positions inside an empty arena. Each adjusts an inward-facing aim arrow and locks in their direction.
2. **Countdown:** once both are ready, show 3, 2, 1, then launch simultaneously. Neither player can change aim after locking in.
3. **Fight:** balls move automatically; players time dash attacks while watching health and cooldown indicators.
4. **Placement break:** after every 15 seconds of active combat, pause and give each player one item-placement turn. Alternate who places first at successive breaks and across rounds.
5. **Resume:** show a short countdown and continue. Keep health, positions, directions, and remaining effect times from before the break.
6. **Round result:** stop when a ball reaches zero health or after 90 seconds of active combat. At the time limit, the player with more health wins; equal health or simultaneous elimination is a draw.
7. **Next round:** clear hazards and reset health, movement, effects, and cooldowns. Keep match scores and swap starting sides. Draws award no point; play until someone has two wins. Allow a full match restart from the result screen.

Placement and countdown time do not count toward combat time. If a round ends when a placement break is due, resolve the result first.

## Combat and collisions

### Ordinary movement

- Use equal-sized, equal-mass balls initially.
- Walls and ordinary ball-to-ball contacts cause a bounce without damage.
- Keep motion going without gravity or friction for the first version.
- Launch directions should point into the arena and allow angled paths, rather than forcing both balls along the same straight line.

### Dash attacks

Pressing dash briefly increases the ball's speed in its current travel direction and activates an attack. A bright ring indicates the attack window; a visible meter shows when dash is available again.

| Contact | Result |
| --- | --- |
| Neither ball attacking | Both bounce; no damage. |
| One ball attacking | The other ball takes damage; both bounce. |
| Both balls attacking | Both take damage; both bounce. |
| Ball hits wall | Bounce; no damage, even during dash. |
| Ball hits spike | Bounce and take spike damage, including during dash. |

An attack can damage the opponent at most once per dash. It is consumed on opponent contact even if that opponent is temporarily immune. The speed boost can continue until its timer expires, while the attack ring disappears once consumed.

Give a damaged ball a short period of immunity to all further damage. Flash its outline so this is visible. Physical bouncing still happens during immunity. Evaluate simultaneous damage using both players' states before applying health changes, so update order does not decide a winner.

### Initial tuning values

These are proposals, not tested balance results. Keep them together in a settings file.

| Setting | Starting value |
| --- | --- |
| Health | 100 per player |
| Normal movement speed | 220 pixels/second |
| Ball radius | 18 pixels |
| Dash speed multiplier | 1.8 times |
| Dash duration | 0.25 seconds |
| Dash cooldown | 3 seconds from activation |
| Dash damage | 20 health |
| Spike damage | 10 health |
| Damage immunity | 0.4 seconds after damage |
| Ice slowdown | 60% of normal speed for 1.5 seconds |
| Maximum placed items | 6 total, at most 3 per player |

## Items and arena building

### Spike ball: first item to implement

A stationary circular obstacle with a red spiked outline. It bounces either player away and deals damage on a new contact, subject to damage immunity. Staying overlapped must not count as repeated new hits; separate the ball from the obstacle and wait for another contact.

Placement changes the useful routes through the arena. Players can put spikes near likely bounce paths, but their own ball remains vulnerable too.

### Ice block: second item to implement

For the first version, make this a **passable ice zone** with a pale-blue circular footprint and an ice-block symbol inside. This keeps its collision area understandable while avoiding a second solid obstacle shape.

Entering it applies a temporary slowdown and blue outline. Leaving it does not immediately cancel the effect. Staying inside does not refresh the timer every frame; a new entry can refresh it, but slowdown never stacks. Dash remains available while slowed, so the two speed multipliers combine. The effect never sets velocity to zero.

A full freeze can be explored later, after deciding how a stationary ball responds to impacts and how its direction is restored. Slowing first is simpler and keeps both players involved.

### Placement rules

- The current player selects spike or ice, moves a translucent preview with the mouse, and clicks to place.
- A valid preview shows a check mark; an invalid preview shows a cross and a short reason.
- The entire item's collision footprint must be inside the arena, with at least one ball diameter of clearance from the wall and other items.
- Reject placement overlapping either ball or within one additional ball diameter of it. This prevents unavoidable damage immediately after resuming.
- A player can place one item or skip. If no valid location is available, skipping always works.
- Each player can own at most three items. Ownership limits placement only; every item affects both players.
- Items remain for the rest of the round. Once both players reach the limit, skip further placement breaks.
- Freeze movement and all combat timers during placement, including dash, immunity, ice, and the round clock.

Shield pickups, healing, moving obstacles, and live placement during combat are stretch ideas. Add them only after the main rules work reliably.

## Proposed controls

| Action | Player 1 | Player 2 |
| --- | --- | --- |
| Adjust launch angle | A / D | Left / Right arrows |
| Lock launch angle | W | Up arrow |
| Dash during combat | Space | Right Shift or `/` |
| Select item during own placement turn | 1 = spike, 2 = ice | Same shared controls |
| Place item | Left mouse click | Left mouse click |
| Skip placement turn | Enter | Enter |

Use Escape to pause/resume combat, R to restart from a result screen, and the window close button to quit at any time. Test both players' keys together on the actual presentation laptop; adjust bindings if its keyboard misses simultaneous presses.

## Visual direction

Aim for a clean arcade look with readable movement and feedback. Pygame shapes are enough for the first version; custom artwork can wait.

| Element | Appearance and purpose |
| --- | --- |
| Background | Dark navy, with minimal decoration. |
| Arena | A large circle with a clear light boundary and a slightly lighter interior. |
| Player 1 | Cyan ball labelled "1". |
| Player 2 | Orange ball labelled "2". |
| Health | Matching bars plus numeric health at the top corners. |
| Match information | Round wins and remaining combat time at the top centre. |
| Dash ready | Clearly labelled ready indicator beside each health bar. |
| Dash active | Bright attack ring and a short optional trail. |
| Damage | Brief outline flash and optional small damage number. |
| Spike | Red circular obstacle with visible triangular spikes. |
| Ice | Pale-blue zone with an ice symbol and a clear boundary. |
| Placement | Current player's name, item choices, validity preview, and skip hint. |
| Round result | Winner or draw, match score, and next-round/restart prompts. |

Use labels, shapes, and animation as well as colour. Keep flashes brief and avoid effects that hide collisions.

Suggested layout, not a screenshot:

```text
+--------------------------------------------------------------+
| P1 / CYAN       ROUND WINS: 0 - 0          P2 / ORANGE         |
| HP 100  DASH READY     TIME 01:30           HP 100  DASH READY |
|                     .----------------.                       |
|                  .-'                  '-.                    |
|                 /       [ICE]            \                   |
|                |    (1)            (2)    |                  |
|                |             <*>          |                  |
|                 \                        /                   |
|                  '-.                  .-'                    |
|                     '----------------'                       |
| SPACE: P1 DASH                         RIGHT SHIFT: P2 DASH   |
+--------------------------------------------------------------+
```

## Pygame implementation approach

Keep the implementation understandable for the whole group. Pygame handles the window, input, drawing, and timing; our code defines collision response and game rules.

- Use [`pygame.Vector2`](https://www.pygame.org/docs/ref/math.html) for positions, velocities, distances, and reflection calculations.
- Use [`pygame.time.Clock`](https://www.pygame.org/docs/ref/time.html) to measure elapsed time and target 60 rendered frames per second. Store speeds in pixels per second, not pixels per frame.
- Use [`pygame.draw`](https://www.pygame.org/docs/ref/draw.html) for the arena, balls, hazards, aim arrows, and health bars.
- Process input and window events every frame, including on menus and placement screens. Use countdown state and timers rather than blocking the loop with a long delay.
- Update combat timers only during active combat. Display time and effect durations from those same timers.

### Collision tasks

**Circular boundary:** compare the distance from a ball's centre to the arena centre against `arena_radius - ball_radius`. If it crosses the boundary, move it back inside and reflect velocity about the outward normal only if it is travelling outward. A curved wall needs this direction-dependent reflection; simply reversing horizontal or vertical speed is insufficient.

**Ball against ball:** detect contact when centre distance is no greater than the sum of radii. Separate overlapping balls, then exchange the normal components of their velocities for equal-mass elastic response when they are approaching. Preserve tangential components. Handle identical centre positions without dividing by zero.

**Ball against spike:** treat the spike as a fixed circular obstacle, using the visible outer tips as its collision radius. Separate overlap and reflect an approaching ball about the contact normal. Track new contact separately from damage immunity.

**Speed and effects:** separate motion direction from timed dash/ice modifiers. Reconcile speed when an effect ends using the current travel direction; do not restore an old velocity that could undo a bounce. Bound speeds so repeated collisions cannot create runaway motion. This is arcade physics, so exact energy conservation is secondary to predictable behaviour.

**Fast movement:** use small physics steps, with maximum travel per step smaller than the smallest relevant collision radius. Test dash-speed contacts and slow frames specifically. A render-rate target alone does not prevent a ball from jumping through another ball or obstacle.

### Current organisation

The demo keeps the rules separate from rendering so the group can inspect and test them without opening a window:

```text
main.py          Window, input, drawing, menus, HUD, and smoke-test runner
game.py          Ball/item state, physics, combat, placement, and round flow
settings.py      Colours, dimensions, and tuning values
test_game.py     Automated rule and input checks
requirements.txt Pygame dependency pinned to the tested version
play.bat         Windows launcher
```

The demo uses small dataclasses for balls and items and a Game class for shared state. If game.py grows substantially, collision and item functions can move into separate modules later.

Implemented states: `menu`, `aim`, `countdown`, `combat`, `placement`, `paused`, `round_end`, and `match_end`. New-round setup resets round data before the countdown; resuming after placement preserves it.

## Build plan

The demo implements these stages as a starting point. The group should now play through them, understand the code, and adjust the rules and presentation.

| Stage | Deliverable | Ready when... |
| --- | --- | --- |
| 1. Movement | Pygame window, arena, two balls, launch setup, wall bounces | Balls remain inside the arena and movement is stable. |
| 2. First playable fight | Ball collisions, dash, health, timer, result, restart | Two players can finish and restart a round without editing code. |
| 3. Arena building | Placement breaks and spike obstacles | Placement is valid, both players can be hurt, and the fight resumes correctly. |
| 4. Ice and match flow | Temporary slowdown, round wins, first-to-two match | Effects expire correctly and round resets clear all temporary state. |
| 5. Presentation quality | Clear HUD, feedback, instructions, packaging | A new player can understand the controls and play on the demonstration computer. |

The first playable fight is the priority. If time is tight, stabilise combat and spikes before adding ice, sound, trails, or extra items. Playtest whether dash timing gives enough control; consider steering only if repeated games show that players cannot meaningfully influence outcomes.

## Suggested work split for four people

| Area | Main work |
| --- | --- |
| Movement and physics | Launch, circular boundary, ball collisions, overlap fixes. |
| Combat and round flow | Dash, health, timers, damage rules, round/match results. |
| Items and placement | Spike, ice, placement turns, limits, valid previews. |
| Interface and integration | HUD, menus, feedback, controls display, integration and packaging. |

These are starting responsibilities, not claims about completed contributions. Share testing and documentation, rebalance workload, and have everyone explain a section they did not write. Integrate small changes frequently. Record actual contributions through commits and a short work log; everyone should contribute to the final presentation.

## Playtest checklist

- [ ] Balls remain inside the arena, including during dash and near obstacles.
- [ ] Head-on and glancing collisions separate cleanly without sticking or extra bounces.
- [ ] Ordinary contacts do no damage; one dash can damage at most once.
- [ ] Simultaneous dashes and simultaneous eliminations are handled fairly.
- [ ] Spike contacts damage either player and respect immunity.
- [ ] Ice expires, does not stack, and interacts predictably with dash.
- [ ] Placement rejects overlap and always permits skipping.
- [ ] Placement and pause preserve all combat timers and movement state.
- [ ] Restart clears hazards, effects, input locks, contact history, and scores as appropriate.
- [ ] A new round resets round state while preserving match scores.
- [ ] Time-limit results, draws, and first-to-two wins work correctly.
- [ ] The complete game works on the computer used for the presentation.

## CHE120 assignment fit

The project handout allows adapting an existing game, or creating one from scratch after discussing that route with the instructor. **The source game or instructor discussion has not yet been confirmed for this plan.** Choosing Pygame does not settle that requirement.

If adapting a game, record its title, author, link, licence, and original rules. Preserve and submit a commented original alongside the modified version, and explain the actual fundamental rule changes. A physics demonstration alone should not be assumed to qualify as an existing game.

The handout calls for equal contributions from four people, initialled explanatory comments, and group identification in submission files. Required deliverables are the Python files, any game images, a one-page rules PDF, the presentation file, and its recording of at most 10 minutes, submitted together as a ZIP to LEARN. The presentation covers roles, the game/rule changes, challenges, and lifelong learning. The stated final deadline is December 8 at 11:59 p.m. Waterloo time.

This README is the development overview; the final rules sheet should describe the game that was actually built and tested. The handout does not specify an AI-use policy, so check the course policy before relying on AI-generated submission material.

## Decisions to confirm with the group

- Which existing game are we adapting, or has the instructor agreed to the from-scratch route?
- Are launch aiming and timed dashes enough control after playtesting?
- Should ice remain a slowdown, or is a full freeze worth the extra complexity?
- Do the proposed damage, cooldown, and placement timings feel fair?
- Who owns each initial work area, and when will the group combine and play the first build?

## References

- CHE120 Project 2026 handout supplied to the group: assignment requirements.
- [Pygame documentation](https://www.pygame.org/docs/): implementation reference.
- *Ultimate Chicken Horse*: inspiration for player-placed shared hazards; no assets or code are included here.
- Original game/code source: **to be selected and credited if using the adaptation route**.
