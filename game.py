"""Game rules and physics, independent of the window and drawing code."""

from dataclasses import dataclass, field
import math
import random

from pygame import Vector2

import settings as S


@dataclass
class Ball:
    """A player's ball. Player IDs are 0 and 1, and pos is the centre in pixels."""

    player: int
    pos: Vector2
    direction: Vector2
    health: int = S.MAX_HEALTH
    cooldown: float = 0.0
    dash_time: float = 0.0
    attack: bool = False
    immunity: float = 0.0
    ice_flash: float = 0.0
    # Each ball remembers the items it touched on the previous physics step.
    contacts: set = field(default_factory=set)

    @property
    def speed(self):
        # Dashing changes speed. Bounces and ice set the travel direction separately.
        return S.BASE_SPEED * (S.DASH_MULTIPLIER if self.dash_time > 0 else 1)

    @property
    def velocity(self):
        return self.direction * self.speed

    def dash(self):
        """Try a dash. Return True if it started, or False during cooldown."""
        if self.cooldown > 0:
            return False
        # The speed boost ends by itself. The attack can end sooner if it lands.
        self.cooldown = S.DASH_COOLDOWN
        self.dash_time = S.DASH_DURATION
        self.attack = True
        return True

    def damage(self, amount):
        """Try to subtract amount HP. Return True if the hit took effect."""
        # Give the ball a moment to get clear before it can take another hit.
        if self.immunity > 0:
            return False
        self.health = max(0, self.health - amount)
        self.immunity = S.IMMUNITY_DURATION
        return True

    def tick(self, dt):
        """Advance this ball's timers by dt seconds of active combat."""
        # All four timers count down the same way. Stop them at zero so checking expiry is easy.
        for name in ('cooldown', 'dash_time', 'immunity', 'ice_flash'):
            setattr(self, name, max(0.0, getattr(self, name) - dt))
        if self.dash_time == 0:
            self.attack = False


@dataclass
class Item:
    kind: str
    pos: Vector2
    owner: int


def wall_collision(ball):
    """Move a Ball back inside the arena and bounce it if it was heading out."""
    offset = ball.pos - S.ARENA_CENTER
    # Use the ball's edge to decide when it hits the wall.
    limit = S.ARENA_RADIUS - S.BALL_RADIUS
    if offset.length_squared() >= limit * limit:
        normal = offset.normalize()
        ball.pos = Vector2(S.ARENA_CENTER) + normal * limit
        # Only bounce if it's heading out. A ball moving back in is already fine.
        if ball.direction.dot(normal) > 0:
            ball.direction = ball.direction.reflect(normal)


def ball_collision(a, b):
    """Separate two Ball objects in place. Return True if they bounced."""
    offset = b.pos - a.pos
    distance = offset.length()
    if distance > 2 * S.BALL_RADIUS:
        return False
    # Pick a direction if the centres happen to be on the exact same spot.
    normal = offset / distance if distance > 0.00001 else Vector2(1, 0)
    overlap = 2 * S.BALL_RADIUS - distance
    # Move both balls apart so they don't stay stuck inside each other.
    a.pos -= normal * (overlap / 2 + 0.01)
    b.pos += normal * (overlap / 2 + 0.01)
    va, vb = a.velocity, b.velocity
    approach = (va - vb).dot(normal)
    # An overlap still needs fixing, but balls moving apart don't hit again.
    if approach <= 0:
        return False

    # The bounce swaps the part of each velocity along the line between the balls.
    # Use the new directions but keep each ball's own dash speed.
    new_a, new_b = va - approach * normal, vb + approach * normal
    a.direction = new_a.normalize() if new_a.length_squared() > 0.00001 else -normal
    b.direction = new_b.normalize() if new_b.length_squared() > 0.00001 else normal
    # Read both attacks before using either one up so a head-on double dash can hit both players.
    attack_a, attack_b = a.attack, b.attack
    if attack_a:
        b.damage(S.DASH_DAMAGE)
        a.attack = False
    if attack_b:
        a.damage(S.DASH_DAMAGE)
        b.attack = False
    return True


class Game:
    def __init__(self):
        self.scores = [0, 0]
        self.round_number = 0
        # Set up the balls for the menu preview as well as the first round.
        self.new_round()
        self.state = 'menu'

    def new_round(self):
        self.round_number += 1
        self.balls = []
        self.angles = [-12.0, -12.0]
        # Swap starting sides each round. The match score carries over.
        for player in range(2):
            side = -1 if (player + self.round_number) % 2 else 1
            pos = Vector2(S.ARENA_CENTER) + Vector2(side * 180, 0)
            direction = Vector2(-side, 0).rotate(self.angles[player])
            self.balls.append(Ball(player, pos, direction))
        self.ready = [False, False]
        self.items = []
        self.elapsed = 0.0
        self.next_placement = S.PLACEMENT_INTERVAL
        self.break_number = 0
        self.placement_queue = []
        self.selected_item = 'spike'
        self.message = ''
        self.result = ''
        self.countdown = 0.0
        self.state = 'aim'

    def restart(self):
        self.scores = [0, 0]
        self.round_number = 0
        self.new_round()

    def aim(self, player, change):
        """Turn player 0 or 1's launch arrow by change degrees."""
        if self.state != 'aim' or self.ready[player]:
            return
        # Measure aim from the direction to the centre so every launch points inward.
        self.angles[player] = max(-65, min(65, self.angles[player] + change))
        inward = Vector2(S.ARENA_CENTER) - self.balls[player].pos
        self.balls[player].direction = inward.normalize().rotate(self.angles[player])

    def lock(self, player):
        """Lock the aim of player 0 or 1. Start the countdown when both are ready."""
        if self.state == 'aim':
            self.ready[player] = True
            if all(self.ready):
                self.start_countdown()

    def start_countdown(self):
        self.countdown = 3.0
        self.state = 'countdown'

    def dash(self, player):
        if self.state == 'combat':
            self.balls[player].dash()

    def pause(self):
        # Resume the screen we came from, including a half-finished placement turn.
        if self.state == 'paused':
            self.state = self.previous_state
        elif self.state in ('combat', 'countdown', 'placement', 'aim'):
            self.previous_state = self.state
            self.state = 'paused'

    def item_count(self, player):
        return sum(item.owner == player for item in self.items)

    @property
    def placer(self):
        return self.placement_queue[0] if self.placement_queue else None

    def valid_placement(self, pos):
        """Check the item's proposed centre, pos in screen pixels. Return (valid, hint)."""
        pos = Vector2(pos)
        # Leave room for a ball to get past the item, and keep it away from both players.
        if pos.distance_to(S.ARENA_CENTER) > S.ARENA_RADIUS - S.ITEM_RADIUS - 2*S.BALL_RADIUS:
            return False, 'Leave space beside the arena wall.'
        if any(pos.distance_to(b.pos) < S.ITEM_RADIUS + 3*S.BALL_RADIUS for b in self.balls):
            return False, 'Too close to a player.'
        if any(pos.distance_to(i.pos) < 2*S.ITEM_RADIUS + 2*S.BALL_RADIUS for i in self.items):
            return False, 'Leave space between items.'
        return True, 'Click to place here.'

    def place(self, pos):
        """Try to place the selected item at screen coordinates pos. Return True on success."""
        if self.state != 'placement':
            return False
        valid, reason = self.valid_placement(pos)
        self.message = reason
        if not valid or self.item_count(self.placer) >= S.MAX_ITEMS_PER_PLAYER:
            return False
        self.items.append(Item(self.selected_item, Vector2(pos), self.placer))
        # Placing an item and skipping both finish the player's turn.
        self.skip()
        return True

    def skip(self):
        if self.state != 'placement':
            return
        self.placement_queue.pop(0)
        self.message = ''
        if not self.placement_queue:
            self.start_countdown()

    def begin_placement(self):
        # Take turns getting first pick. Skip players who have used all three items.
        first = (self.round_number - 1 + self.break_number) % 2
        self.break_number += 1
        self.placement_queue = [p for p in (first, 1-first)
                                if self.item_count(p) < S.MAX_ITEMS_PER_PLAYER]
        if self.placement_queue:
            self.selected_item = 'spike'
            self.state = 'placement'

    def finish_round(self):
        # Comparing health handles knockouts and timeouts with the same rule.
        h1, h2 = [b.health for b in self.balls]
        if h1 == h2:
            self.result = 'ROUND DRAW'
        else:
            winner = 0 if h1 > h2 else 1
            self.scores[winner] += 1
            self.result = f'PLAYER {winner + 1} WINS'
        self.state = 'match_end' if max(self.scores) >= 2 else 'round_end'

    def update(self, dt):
        """Advance the current game state by dt seconds from the main loop."""
        if self.state == 'countdown':
            self.countdown = max(0, self.countdown - dt)
            if self.countdown == 0:
                self.state = 'combat'
            return
        # Placement and pause leave the combat clock and all ball timers where they were.
        if self.state != 'combat':
            return
        # Move in small steps so a fast dash is less likely to jump through a ball.
        steps = max(1, math.ceil(dt / S.PHYSICS_STEP))
        step = dt / steps
        for _ in range(steps):
            # Check for a knockout or a placement break after every small move.
            self.physics(step)
            self.elapsed += step
            # If a round ends at the break time, show the result first.
            if any(b.health <= 0 for b in self.balls) or self.elapsed >= S.ROUND_DURATION:
                self.finish_round()
                break
            if self.elapsed >= self.next_placement:
                self.next_placement += S.PLACEMENT_INTERVAL
                self.begin_placement()
                if self.state != 'combat':
                    break

    def physics(self, dt):
        """Move the balls and check collisions for one step of dt seconds."""
        # Move both balls first so we check their collision at the same point in time.
        for ball in self.balls:
            ball.tick(dt)
            ball.pos += ball.velocity * dt
            wall_collision(ball)
        ball_collision(*self.balls)
        for ball in self.balls:
            # Build a fresh set for this step. The item index lets us tell a new hit from a lingering one.
            touching = set()
            for index, item in enumerate(self.items):
                offset = ball.pos - item.pos
                distance = offset.length()
                contact_distance = S.BALL_RADIUS + S.ITEM_RADIUS
                # Spikes need a small margin because a bounce nudges the ball outside.
                margin = 0.5 if item.kind == 'spike' else 0
                if distance <= contact_distance + margin:
                    touching.add(index)
                if distance > contact_distance:
                    continue
                if item.kind == 'ice':
                    # Pick a random angle pointing away from the ice. Redirect only once per visit.
                    if index not in ball.contacts:
                        if distance > 0.00001:
                            # Divide by distance to get a unit vector, then turn it within 80 degrees of outward.
                            ball.direction = (offset / distance).rotate(random.uniform(-80, 80))
                        else:
                            # At the exact centre, every direction leads out of the patch.
                            ball.direction = Vector2(1, 0).rotate(random.uniform(0, 360))
                        ball.ice_flash = S.ICE_FLASH_DURATION
                else:
                    normal = offset.normalize() if distance > 0.00001 else -ball.direction
                    ball.pos = item.pos + normal * (contact_distance + 0.01)
                    if ball.direction.dot(normal) < 0:
                        ball.direction = ball.direction.reflect(normal)
                    if index not in ball.contacts:
                        ball.damage(S.SPIKE_DAMAGE)
            ball.contacts = touching
            # Check the wall again since separating a collision can push a ball outward.
            wall_collision(ball)
