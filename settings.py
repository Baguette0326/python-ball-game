"""Shared tuning values. Distances are pixels; durations are seconds."""

WIDTH, HEIGHT = 1120, 800
ARENA_CENTER = (365, 430)
ARENA_RADIUS = 265
BALL_RADIUS = 18
BASE_SPEED = 220
MAX_HEALTH = 100
DASH_MULTIPLIER = 1.8
DASH_DURATION = 0.25
DASH_COOLDOWN = 3.0
DASH_DAMAGE = 20
SPIKE_DAMAGE = 10
IMMUNITY_DURATION = 0.4
ICE_DURATION = 1.5
ICE_MULTIPLIER = 0.6
ITEM_RADIUS = 23
ROUND_DURATION = 90
PLACEMENT_INTERVAL = 15
MAX_ITEMS_PER_PLAYER = 3
# Physics runs in smaller steps than drawing so fast balls still hit things.
PHYSICS_STEP = 1 / 240

BG = (247, 244, 233)
HOVER = (233, 228, 212)
MUTED = (105, 99, 89)
INK = (41, 37, 32)
CYAN = (29, 101, 118)
ORANGE = (156, 70, 32)
RED = (161, 47, 56)
ICE = (45, 101, 158)
GREEN = (50, 106, 56)
# Use the same player colours on the balls, health bars, and control hints.
PLAYER_COLORS = (CYAN, ORANGE)
