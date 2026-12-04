"""Run: python -m unittest -v. Tests use no visible window."""

import os
os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'

import math
import unittest
from unittest.mock import patch
import pygame

from game import Ball, Game, Item, ball_collision, wall_collision
import settings as S


class RulesTests(unittest.TestCase):
    def pair(self):
        return (Ball(0, pygame.Vector2(347, 430), pygame.Vector2(1, 0)),
                Ball(1, pygame.Vector2(383, 430), pygame.Vector2(-1, 0)))

    def test_wall_reflects_outward_and_preserves_inward_motion(self):
        b = Ball(0, pygame.Vector2(700, 430), pygame.Vector2(1, 0))
        wall_collision(b)
        self.assertEqual(b.direction, pygame.Vector2(-1, 0))
        self.assertAlmostEqual(b.pos.distance_to(S.ARENA_CENTER), S.ARENA_RADIUS-S.BALL_RADIUS)
        wall_collision(b)
        self.assertEqual(b.direction, pygame.Vector2(-1, 0))

    def test_ordinary_collision_is_harmless(self):
        a, b = self.pair()
        self.assertTrue(ball_collision(a, b))
        self.assertEqual((a.health, b.health), (100, 100))
        self.assertLess(a.direction.x, 0)
        self.assertGreater(b.direction.x, 0)

    def test_one_dash_only_damages_opponent_once(self):
        a, b = self.pair()
        a.dash()
        ball_collision(a, b)
        self.assertEqual((a.health, b.health), (100, 80))
        self.assertFalse(a.attack)
        b.immunity = 0
        a.pos, b.pos = pygame.Vector2(347, 430), pygame.Vector2(383, 430)
        a.direction, b.direction = pygame.Vector2(1, 0), pygame.Vector2(-1, 0)
        ball_collision(a, b)
        self.assertEqual(b.health, 80)

    def test_simultaneous_attacks_and_immunity(self):
        a, b = self.pair()
        a.dash()
        b.dash()
        ball_collision(a, b)
        self.assertEqual((a.health, b.health), (80, 80))
        self.assertFalse(a.damage(10))
        self.assertFalse(a.dash())
        a.tick(3)
        self.assertTrue(a.damage(10))
        self.assertTrue(a.dash())

    def test_coincident_and_separating_balls_are_finite(self):
        a, b = self.pair()
        b.pos = a.pos.copy()
        ball_collision(a, b)
        self.assertGreaterEqual(a.pos.distance_to(b.pos), 2*S.BALL_RADIUS)
        self.assertTrue(all(math.isfinite(v) for v in (*a.pos, *b.pos)))
        self.assertFalse(ball_collision(a, b))

    def test_fast_crossing_collision_is_detected(self):
        g = Game()
        g.state = 'combat'
        g.balls = [Ball(0, pygame.Vector2(315, 430), pygame.Vector2(1, 0)),
                   Ball(1, pygame.Vector2(415, 430), pygame.Vector2(-1, 0))]
        g.dash(0)
        g.dash(1)
        g.update(0.15)
        self.assertEqual([b.health for b in g.balls], [80, 80])
        self.assertLess(g.balls[0].pos.x, g.balls[1].pos.x)

    def test_spikes_hurt_their_owner_and_do_not_repeat_while_touching(self):
        g = Game()
        b = g.balls[0]
        b.pos, b.direction = pygame.Vector2(325, 430), pygame.Vector2(1, 0)
        g.items = [Item('spike', pygame.Vector2(365, 430), 0)]
        g.physics(0)
        self.assertEqual(b.health, 90)
        b.immunity = 0
        b.pos = pygame.Vector2(325, 430)
        g.physics(0)
        self.assertEqual(b.health, 90)

    def test_ice_redirects_outward_once_per_visit_at_the_same_speed(self):
        g = Game()
        b = g.balls[0]
        g.items = [Item('ice', pygame.Vector2(365, 430), 0)]
        b.pos, b.direction = pygame.Vector2(325, 430), pygame.Vector2(1, 0)
        b.dash()
        speed_before = b.velocity.length()
        with patch('game.random.uniform', side_effect=[45, -30]) as angle:
            g.physics(0)
            self.assertEqual(b.direction, pygame.Vector2(-1, 0).rotate(45))
            self.assertAlmostEqual(b.velocity.length(), speed_before)
            self.assertTrue(b.attack)
            self.assertEqual(b.health, S.MAX_HEALTH)
            self.assertEqual(b.ice_flash, S.ICE_FLASH_DURATION)
            g.physics(0)
            self.assertEqual(angle.call_count, 1)
            b.pos.x = 323.9
            g.physics(0)
            b.pos.x = 325
            g.physics(0)
            self.assertEqual(b.direction, pygame.Vector2(-1, 0).rotate(-30))
            self.assertEqual(angle.call_count, 2)

    def test_ice_at_exact_centre_has_a_valid_exit_direction(self):
        g = Game()
        b = g.balls[0]
        g.items = [Item('ice', b.pos.copy(), 0)]
        with patch('game.random.uniform', return_value=90):
            g.physics(0)
        self.assertEqual(b.direction, pygame.Vector2(0, 1))

    def test_pause_and_placement_freeze_all_timers(self):
        g = Game()
        g.state = 'combat'
        g.dash(0)
        g.balls[0].ice_flash = S.ICE_FLASH_DURATION
        g.balls[0].immunity = 0.4
        before = (g.balls[0].pos.copy(), g.balls[0].cooldown, g.balls[0].dash_time,
                  g.balls[0].ice_flash, g.balls[0].immunity, g.elapsed)
        g.pause()
        g.update(10)
        g.pause()
        g.begin_placement()
        g.update(10)
        after = (g.balls[0].pos, g.balls[0].cooldown, g.balls[0].dash_time,
                 g.balls[0].ice_flash, g.balls[0].immunity, g.elapsed)
        self.assertEqual(before, after)

    def test_placement_validation_turns_and_caps(self):
        g = Game()
        g.begin_placement()
        self.assertEqual(g.placer, 0)
        self.assertFalse(g.place((365, 170)))
        self.assertFalse(g.place(g.balls[0].pos))
        self.assertTrue(g.place((365, 335)))
        self.assertEqual(g.placer, 1)
        self.assertFalse(g.place((370, 335)))
        g.skip()
        self.assertEqual(g.state, 'countdown')
        g.begin_placement()
        self.assertEqual(g.placer, 1)
        g.items = [Item('spike', pygame.Vector2(365, 335), p) for p in (0, 0, 0, 1, 1, 1)]
        g.state = 'combat'
        g.begin_placement()
        self.assertEqual(g.state, 'combat')

    def test_round_result_takes_priority_over_build_break(self):
        g = Game()
        g.state = 'combat'
        g.elapsed = S.ROUND_DURATION
        g.next_placement = S.ROUND_DURATION
        g.balls[0].health = 70
        g.balls[1].health = 50
        g.update(0.001)
        self.assertEqual(g.state, 'round_end')
        self.assertEqual(g.scores, [1, 0])
        g.new_round()
        g.balls[1].health = 0
        g.state = 'combat'
        g.update(0.001)
        self.assertEqual(g.state, 'match_end')
        self.assertEqual(g.scores, [2, 0])

    def test_draw_and_reset(self):
        g = Game()
        g.balls[0].health = g.balls[1].health = 0
        g.finish_round()
        self.assertEqual(g.result, 'ROUND DRAW')
        self.assertEqual(g.scores, [0, 0])
        old_side = g.balls[0].pos.x
        g.scores = [1, 0]
        g.new_round()
        self.assertNotEqual(g.balls[0].pos.x, old_side)
        self.assertEqual(g.scores, [1, 0])
        self.assertEqual([b.health for b in g.balls], [100, 100])
        g.restart()
        self.assertEqual(g.scores, [0, 0])
        self.assertEqual(g.items, [])
        self.assertEqual(g.ready, [False, False])

    def test_full_round_stays_finite_and_inside_boundary(self):
        g = Game()
        g.state = 'combat'
        for frame in range(90*60+10):
            if g.state == 'placement':
                while g.state == 'placement':
                    g.skip()
                g.update(3)
            if g.state != 'combat':
                break
            if frame % 181 == 0:
                g.dash(0)
            if frame % 199 == 0:
                g.dash(1)
            g.update(1/60)
            for b in g.balls:
                self.assertLessEqual(b.pos.distance_to(S.ARENA_CENTER), S.ARENA_RADIUS-S.BALL_RADIUS+0.001)
                self.assertAlmostEqual(b.direction.length(), 1)
        self.assertEqual(g.state, 'round_end')


class InputTests(unittest.TestCase):
    def test_keyboard_and_mouse_flow(self):
        from main import App
        app = App()
        try:
            app.draw()
            app.event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(800, 710)))
            self.assertEqual(app.game.state, 'aim')
            for key in (pygame.K_w, pygame.K_UP):
                app.event(pygame.event.Event(pygame.KEYDOWN, key=key))
            self.assertEqual(app.game.state, 'countdown')
            app.game.update(3)
            app.event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
            self.assertTrue(app.game.balls[0].attack)
            app.event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SLASH))
            self.assertTrue(app.game.balls[1].attack)
            app.event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
            self.assertEqual(app.game.state, 'paused')
            app.game.begin_placement()
            app.draw()
            app.event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_2))
            app.event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(365, 335)))
            self.assertEqual(app.game.items[0].kind, 'ice')
            app.event(pygame.event.Event(pygame.QUIT))
            self.assertFalse(app.running)
        finally:
            pygame.quit()


if __name__ == '__main__':
    unittest.main()
