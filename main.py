"""Run with python main.py. Use --smoke-test for a headless render check."""

import argparse
import math
import os
from pathlib import Path

os.environ.setdefault('PYGAME_HIDE_SUPPORT_PROMPT', '1')
import pygame

from game import Game, Item
import settings as S


class App:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((S.WIDTH, S.HEIGHT))
        pygame.display.set_caption('Ricochet Lab | Pygame demo')
        self.clock = pygame.time.Clock()
        self.fonts = {size: pygame.font.Font(None, size)
                      for size in (18, 20, 22, 24, 28, 34, 42, 56, 96)}
        self.game = Game()
        self.running = True
        self.buttons = []
        self.trails = [[], []]
        self.mouse = (0, 0)

    def text(self, value, xy, size=24, color=S.WHITE, center=False):
        rendered = self.fonts[size].render(str(value), True, color)
        rect = rendered.get_rect(center=xy) if center else rendered.get_rect(topleft=xy)
        self.screen.blit(rendered, rect)
        return rect

    def paragraph(self, value, xy, width=305, color=S.MUTED, size=22):
        x, y = xy
        line = ''
        for word in value.split():
            candidate = (line + ' ' + word).strip()
            if self.fonts[size].size(candidate)[0] > width and line:
                self.text(line, (x, y), size, color)
                y += size + 4
                line = word
            else:
                line = candidate
        if line:
            self.text(line, (x, y), size, color)
        return y + size + 4

    def panel(self, rect, color=S.PANEL):
        pygame.draw.rect(self.screen, (5, 10, 19), pygame.Rect(rect).move(0, 5), border_radius=18)
        pygame.draw.rect(self.screen, color, rect, border_radius=18)

    def button(self, label, rect, action, color=S.CYAN):
        rect = pygame.Rect(rect)
        hovered = rect.collidepoint(self.mouse)
        fill = tuple(min(255, c + 18) for c in color) if hovered else color
        pygame.draw.rect(self.screen, fill, rect, border_radius=11)
        self.text(label, rect.center, 24, S.BG, center=True)
        self.buttons.append((rect, action))

    def action(self, name):
        g = self.game
        if name == 'start':
            g.restart()
            self.trails = [[], []]
        elif name == 'next':
            g.new_round()
            self.trails = [[], []]
        elif name == 'pause':
            g.pause()
        elif name in ('spike', 'ice'):
            g.selected_item = name
        elif name == 'skip':
            g.skip()

    def event(self, event):
        g = self.game
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.KEYDOWN:
            # The same key can do different things depending on the screen.
            key = event.key
            if key == pygame.K_ESCAPE:
                g.pause()
            elif g.state == 'menu' and key == pygame.K_RETURN:
                self.action('start')
            elif g.state == 'aim':
                if key == pygame.K_w:
                    g.lock(0)
                elif key == pygame.K_UP:
                    g.lock(1)
            elif g.state == 'combat':
                if key == pygame.K_SPACE:
                    g.dash(0)
                elif key in (pygame.K_RSHIFT, pygame.K_SLASH):
                    g.dash(1)
            elif g.state == 'placement':
                if key in (pygame.K_1, pygame.K_2):
                    g.selected_item = 'spike' if key == pygame.K_1 else 'ice'
                elif key == pygame.K_RETURN:
                    g.skip()
            elif g.state in ('round_end', 'match_end'):
                if key == pygame.K_r:
                    self.action('start')
                elif key == pygame.K_RETURN:
                    self.action('start' if g.state == 'match_end' else 'next')
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for rect, action in self.buttons:
                if rect.collidepoint(event.pos):
                    self.action(action)
                    return
            if g.state == 'placement' and event.pos[0] < 690:
                g.place(event.pos)

    def draw_item(self, item, ghost=False):
        pos = item.pos
        color = S.RED if item.kind == 'spike' else S.ICE
        x, y = round(pos.x), round(pos.y)
        if item.kind == 'spike':
            points = []
            for i in range(24):
                angle = i * math.pi / 12
                radius = S.ITEM_RADIUS if i % 2 == 0 else 16
                points.append((x + math.cos(angle)*radius, y + math.sin(angle)*radius))
            pygame.draw.polygon(self.screen, color, points, 2 if ghost else 0)
            pygame.draw.circle(self.screen, S.BG, (x, y), 9)
        else:
            pygame.draw.circle(self.screen, (35, 68, 88), (x, y), S.ITEM_RADIUS)
            pygame.draw.circle(self.screen, color, (x, y), S.ITEM_RADIUS, 2)
            for angle in (0, 60, 120):
                v = pygame.Vector2(12, 0).rotate(angle)
                pygame.draw.line(self.screen, color, pos-v, pos+v, 2)
        if not ghost:
            self.text(str(item.owner + 1), (x, y+32), 18, S.MUTED, center=True)

    def draw_arena(self):
        center = pygame.Vector2(S.ARENA_CENTER)
        pygame.draw.circle(self.screen, (5, 10, 19), center + (0, 7), S.ARENA_RADIUS+9)
        pygame.draw.circle(self.screen, (20, 31, 45), center, S.ARENA_RADIUS)
        for x in range(110, 635, 26):
            for y in range(170, 695, 26):
                if center.distance_to((x, y)) < S.ARENA_RADIUS-12:
                    pygame.draw.circle(self.screen, (35, 48, 63), (x, y), 1)
        pygame.draw.circle(self.screen, (69, 91, 110), center, S.ARENA_RADIUS, 3)
        pygame.draw.circle(self.screen, (34, 49, 65), center, S.ARENA_RADIUS-8, 1)
        for angle in range(0, 360, 30):
            unit = pygame.Vector2(1, 0).rotate(angle)
            pygame.draw.line(self.screen, (102, 127, 144), center + unit*(S.ARENA_RADIUS+5),
                             center + unit*(S.ARENA_RADIUS+11), 2)
        self.text('R / L', (365, 430), 56, (35, 49, 63), center=True)
        for item in self.game.items:
            self.draw_item(item)
        for ball in self.game.balls:
            color = S.PLAYER_COLORS[ball.player]
            for i, pos in enumerate(self.trails[ball.player]):
                pygame.draw.circle(self.screen, tuple(int(c*0.35) for c in color), pos, max(2, i//2))
            pygame.draw.circle(self.screen, (5, 10, 19), ball.pos + (0, 4), S.BALL_RADIUS+2)
            pygame.draw.circle(self.screen, color, ball.pos, S.BALL_RADIUS)
            if ball.attack:
                pygame.draw.circle(self.screen, S.WHITE, ball.pos, S.BALL_RADIUS+7, 3)
            if ball.ice_time > 0:
                pygame.draw.circle(self.screen, S.ICE, ball.pos, S.BALL_RADIUS+4, 2)
            if ball.immunity > 0 and int(ball.immunity * 25) % 2:
                pygame.draw.circle(self.screen, S.WHITE, ball.pos, S.BALL_RADIUS, 4)
            self.text(ball.player+1, ball.pos + (0, 1), 24, S.BG, center=True)
            if self.game.state == 'aim':
                start, end = ball.pos + ball.direction*28, ball.pos + ball.direction*85
                pygame.draw.line(self.screen, color, start, end, 3)
                pygame.draw.polygon(self.screen, color, [end, end-ball.direction.rotate(25)*14,
                                                         end-ball.direction.rotate(-25)*14])
                if self.game.ready[ball.player]:
                    self.text('LOCKED', ball.pos+(0, 43), 20, color, center=True)
        if self.game.state == 'placement' and self.mouse[0] < 690:
            valid, _ = self.game.valid_placement(self.mouse)
            self.draw_item(Item(self.game.selected_item, pygame.Vector2(self.mouse), self.game.placer), True)
            color = S.GREEN if valid else S.RED
            self.text('OK' if valid else 'X', (self.mouse[0], self.mouse[1]-38), 22, color, center=True)
        if self.game.state in ('countdown', 'paused'):
            pygame.draw.circle(self.screen, S.BG, center, 76)
            self.text(math.ceil(self.game.countdown) if self.game.state == 'countdown' else 'II',
                      center, 96, S.WHITE, center=True)

    def draw_hud(self):
        g = self.game
        self.text('RICOCHET', (36, 24), 42)
        self.text('LAB', (218, 24), 42, S.CYAN)
        self.text('TWO PLAYERS. ONE UNFORGIVING CIRCLE.', (38, 65), 18, S.MUTED)
        self.text('PYGAME / PLAYABLE PROTOTYPE', (745, 40), 20, S.MUTED)
        for p, ball in enumerate(g.balls):
            x = 36 + p*330
            color = S.PLAYER_COLORS[p]
            self.panel((x, 98, 312, 65))
            self.text(f'PLAYER {p+1}', (x+16, 109), 20, color)
            self.text(f'{ball.health:03d} HP', (x+234, 109), 20)
            pygame.draw.rect(self.screen, (46, 57, 72), (x+16, 137, 280, 8), border_radius=4)
            if ball.health:
                pygame.draw.rect(self.screen, color, (x+16, 137, 280*ball.health/S.MAX_HEALTH, 8), border_radius=4)
        self.text(f'ROUND {g.round_number:02d}', (42, 185), 20, S.MUTED)
        remaining = max(0, math.ceil(S.ROUND_DURATION - g.elapsed))
        self.text(f'{remaining//60:02d}:{remaining%60:02d}', (589, 181), 28)
        for p, ball in enumerate(g.balls):
            x = 65 + p*335
            ready = ball.cooldown <= 0
            self.text('SPACE' if p == 0 else 'R SHIFT or /', (x, 716), 20, S.PLAYER_COLORS[p])
            self.text('DASH READY' if ready else f'RECHARGE {ball.cooldown:.1f}s', (x, 740), 20,
                      S.WHITE if ready else S.MUTED)
            pygame.draw.rect(self.screen, (42, 56, 71), (x, 766, 205, 4), border_radius=2)
            pygame.draw.rect(self.screen, S.PLAYER_COLORS[p],
                             (x, 766, 205*(1-ball.cooldown/S.DASH_COOLDOWN), 4), border_radius=2)

    def draw_sidebar(self):
        g = self.game
        self.panel((710, 98, 374, 680))
        x = 736
        self.text('MATCH SCORE', (x, 124), 18, S.MUTED)
        self.text(f'{g.scores[0]}  :  {g.scores[1]}', (x, 151), 42)
        self.text('FIRST TO TWO WINS', (890, 162), 18, S.MUTED)
        pygame.draw.line(self.screen, (47, 60, 77), (x, 211), (1058, 211))
        titles = {'menu': 'BOUNCE. STRIKE. BUILD.', 'aim': 'CHOOSE YOUR ANGLE',
                  'countdown': 'GET READY', 'combat': 'MAKE CONTACT',
                  'placement': f'PLAYER {(g.placer or 0)+1}: BUILD', 'paused': 'TAKE A BREATHER',
                  'round_end': g.result, 'match_end': g.result}
        self.text(titles[g.state], (x, 239), 28)
        if g.state == 'menu':
            y = self.paragraph('A tiny arena with a mean streak. Time your dash, strike your rival, then reshape the fight with hazards.', (x, 288))
            for label, detail in [('01 / AIM', 'Pick a launch angle. Both balls enter together.'),
                                  ('02 / STRIKE', 'Dash into your opponent. Ordinary bumps are harmless.'),
                                  ('03 / BUILD', 'Every 15 seconds, place spikes or ice. They affect both players.')]:
                self.text(label, (x, y+18), 20, S.CYAN)
                y = self.paragraph(detail, (x, y+44))
            self.button('START MATCH  /  ENTER', (x, 690, 322, 50), 'start')
        elif g.state == 'aim':
            self.paragraph('Aim into the arena, then lock in. Your ball moves automatically once the fight begins.', (x, 290))
            for p in range(2):
                y = 410+p*105
                self.text(f'PLAYER {p+1}', (x, y), 22, S.PLAYER_COLORS[p])
                self.text('A / D to aim   |   W to lock' if p == 0 else 'Left / Right   |   Up to lock', (x, y+33), 22)
                self.text('LOCKED IN' if g.ready[p] else 'Waiting for launch angle', (x, y+62), 20, S.GREEN if g.ready[p] else S.MUTED)
            self.paragraph('No steering during combat. Your dash follows your current direction.', (x, 657))
        elif g.state == 'placement':
            self.paragraph('Choose an item, then click a valid spot inside the arena. Your hazards can hurt you too.', (x, 289))
            self.button(('SELECTED: ' if g.selected_item == 'spike' else '')+'1 / SPIKE', (x, 398, 322, 48), 'spike', S.RED)
            self.text('Solid obstacle. 10 damage on contact.', (x, 457), 20, S.MUTED)
            self.button(('SELECTED: ' if g.selected_item == 'ice' else '')+'2 / ICE', (x, 500, 322, 48), 'ice', S.ICE)
            self.text('Pass through. Slow for 1.5 seconds.', (x, 559), 20, S.MUTED)
            reason = g.message or g.valid_placement(self.mouse)[1]
            self.paragraph(reason, (x, 607), color=S.WHITE)
            self.button('SKIP TURN  /  ENTER', (x, 690, 322, 50), 'skip', S.MUTED)
        elif g.state in ('round_end', 'match_end'):
            self.paragraph('Match complete.' if g.state == 'match_end' else 'Round complete. The next round starts with a fresh arena and full health.', (x, 290))
            for p, b in enumerate(g.balls):
                self.text(f'PLAYER {p+1}    {b.health} HP', (x, 410+p*52), 28, S.PLAYER_COLORS[p])
            self.button('NEW MATCH  /  ENTER' if g.state == 'match_end' else 'NEXT ROUND  /  ENTER',
                        (x, 620, 322, 50), 'start' if g.state == 'match_end' else 'next')
            self.button('RESTART MATCH  /  R', (x, 690, 322, 50), 'start', S.MUTED)
        elif g.state == 'paused':
            self.paragraph('Everything is paused, including cooldowns, effects and the round clock.', (x, 290))
            self.button('RESUME  /  ESC', (x, 620, 322, 50), 'pause')
            self.button('RESTART MATCH', (x, 690, 322, 50), 'start', S.MUTED)
        else:
            self.paragraph('Dash when your paths meet. A bright ring means your attack is active.', (x, 290))
            self.text('20', (x, 390), 56, S.CYAN)
            self.text('DAMAGE PER DASH HIT', (x+75, 411), 18, S.MUTED)
            self.text('3s', (x, 463), 56, S.ORANGE)
            self.text('DASH COOLDOWN', (x+75, 484), 18, S.MUTED)
            full = all(g.item_count(p) >= S.MAX_ITEMS_PER_PLAYER for p in range(2))
            notice = 'Arena full. Fight to the finish.' if full else f'Next build break in {max(0, math.ceil(g.next_placement-g.elapsed))}s'
            self.paragraph(notice, (x, 565), color=S.WHITE)
            self.paragraph('Spikes hurt both players. Ice slows movement. Most health wins at 90 seconds.', (x, 613))
            self.button('PAUSE  /  ESC', (x, 710, 322, 44), 'pause', S.MUTED)

    def draw(self):
        # Rebuild the clickable areas from whichever buttons are visible this frame.
        self.buttons = []
        self.screen.fill(S.BG)
        self.draw_arena()
        self.draw_hud()
        self.draw_sidebar()
        pygame.display.flip()

    def run(self):
        self.draw()
        while self.running:
            # Pygame gives us milliseconds. Cap the gap so one slow frame can't jump the match ahead.
            dt = min(self.clock.tick(60)/1000, 0.1)
            self.mouse = pygame.mouse.get_pos()
            for event in pygame.event.get():
                self.event(event)
            # Poll the aim keys so holding one down turns the arrow smoothly.
            keys = pygame.key.get_pressed()
            self.game.aim(0, (keys[pygame.K_d]-keys[pygame.K_a])*85*dt)
            self.game.aim(1, (keys[pygame.K_RIGHT]-keys[pygame.K_LEFT])*85*dt)
            self.game.update(dt)
            if self.game.state == 'combat':
                for ball in self.game.balls:
                    trail = self.trails[ball.player]
                    trail.append(tuple(ball.pos))
                    del trail[:-9]
            self.draw()
        pygame.quit()

    def smoke_test(self):
        output = Path('artifacts')
        output.mkdir(exist_ok=True)
        for state in ('menu', 'aim', 'combat', 'placement', 'paused', 'round_end', 'match_end'):
            self.game.restart()
            self.game.state = state
            self.game.result = 'PLAYER 1 WINS'
            self.game.placement_queue = [0, 1]
            self.game.items = [Item('spike', pygame.Vector2(365, 335), 0),
                               Item('ice', pygame.Vector2(420, 525), 1)]
            self.mouse = (300, 550)
            self.draw()
            pygame.image.save(self.screen, str(output / f'{state}.png'))
        self.game.restart()
        self.game.lock(0)
        self.game.lock(1)
        self.game.update(3)
        for frame in range(600):
            if frame % 180 == 0:
                self.game.dash(0)
                self.game.dash(1)
            self.game.update(1/60)
            self.draw()
        print(f'Smoke test passed: 600 rendered frames; previews in {output.resolve()}')
        pygame.quit()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Ricochet Lab: local two-player ball battle')
    parser.add_argument('--smoke-test', action='store_true', help='Render previews without opening a window')
    args = parser.parse_args()
    if args.smoke_test:
        os.environ['SDL_VIDEODRIVER'] = 'dummy'
        os.environ['SDL_AUDIODRIVER'] = 'dummy'
    app = App()
    app.smoke_test() if args.smoke_test else app.run()
