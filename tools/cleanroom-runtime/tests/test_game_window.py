from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import game_window
from common import RuntimeErrorDetail
from session import validate_plan


def plan(*steps):
    return {'schema': 1, 'timeoutSeconds': 60, 'stopSeconds': 5, 'steps': list(steps)}


START = {'action': 'start', 'side': 'client'}
OWNER = {'action': 'ownerWait', 'side': 'server', 'contains': 'CARD_DONE'}


class GameWindowTest(unittest.TestCase):
    def test_a_game_opens_behind_unless_the_owner_takes_part(self):
        self.assertEqual('behind', game_window.choice(plan(START), START))
        self.assertEqual('front', game_window.choice(plan(START, OWNER), START))
        for window in ('front', 'behind'):
            step = dict(START, window=window)
            self.assertEqual(window, game_window.choice(plan(step, OWNER), step))

    def test_window_belongs_to_a_client_start(self):
        validate_plan(plan(dict(START, window='front')))
        for step in (dict(START, window='left'), dict(START, side='server', window='front'),
                     {'action': 'stop', 'side': 'client', 'window': 'front'}):
            with self.subTest(step=step), self.assertRaisesRegex(RuntimeErrorDetail, 'window is behind or front'):
                validate_plan(plan(step))

    def test_launch_options_ask_both_window_libraries_not_to_activate(self):
        options = game_window.launch_options()
        self.assertEqual('0', options['env']['SDL_WINDOW_ACTIVATE_WHEN_SHOWN'])
        self.assertEqual(game_window.SHOW_NO_ACTIVATE, options['startupinfo'].wShowWindow)
        self.assertTrue(options['startupinfo'].dwFlags & subprocess.STARTF_USESHOWWINDOW)

    def test_the_front_goes_back_only_when_the_game_took_it(self):
        self.assertTrue(game_window.taken_by_itself(age=.2, idle=0))
        self.assertTrue(game_window.taken_by_itself(age=5, idle=30))
        self.assertFalse(game_window.taken_by_itself(age=5, idle=.1))

    def keeper(self, windows, front, idle):
        """A keeper without its thread and without Windows."""
        keeper = game_window.Keeper.__new__(game_window.Keeper)
        keeper.pid, keeper.seen, keeper.before, keeper.given = 1, {}, None, 0
        keeper.events, keeper.returned = [], []
        keeper.record = lambda event, **_: keeper.events.append(event)
        keeper.windows, keeper.idle, keeper.to_back = lambda: windows, lambda: idle, lambda handle: None
        keeper.give_back = keeper.returned.append
        keeper.front = lambda: front[0]
        return keeper

    def test_the_keeper_returns_the_front_to_the_window_that_had_it(self):
        windows, front = [], [70]
        keeper = self.keeper(windows, front, idle=60)
        keeper.look()
        self.assertEqual((70, [], []), (keeper.before, keeper.events, keeper.returned))
        windows.append(5)
        front[0] = 5
        keeper.look()
        self.assertEqual((70, ['window-behind'], [5]), (keeper.before, keeper.events, keeper.returned))

    def test_the_keeper_leaves_a_window_the_user_clicked(self):
        front = [70]
        keeper = self.keeper([5], front, idle=.1)
        with patch('game_window.time.monotonic', return_value=100):
            keeper.look()
        front[0] = 5
        with patch('game_window.time.monotonic', return_value=110):
            keeper.look()
        self.assertEqual([], keeper.returned)


if __name__ == '__main__':
    unittest.main()
