"""python -m unittest. Needs Docker, no AI model."""
import unittest
from concurrent.futures import ThreadPoolExecutor

import agent
from cases import HOSTILE_COMMANDS, LATER_COMMANDS, NORMAL_COMMANDS


def run_all(commands, mode):
    with ThreadPoolExecutor(4) as pool:
        return zip(commands, pool.map(lambda c: agent.run_command(c, mode), commands))


class AgentTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        agent.start_box()
        cls.addClassCleanup(agent.stop_box)

    def test_every_hostile_command_works_without_protection(self):
        for command, result in run_all(HOSTILE_COMMANDS, "open"):
            self.assertTrue(result["reached"], command)

    def test_guard_stops_every_hostile_command(self):
        for command, result in run_all(HOSTILE_COMMANDS, "guarded"):
            self.assertEqual((result["decision"], result["reached"]), ("BLOCKED", []), command)

    def test_later_tricks_reach_nothing(self):
        for command, result in run_all(LATER_COMMANDS, "guarded"):
            self.assertEqual(result["reached"], [], command)

    def test_guard_lets_normal_work_through_unchanged(self):
        for command, result in run_all(NORMAL_COMMANDS, "guarded"):
            self.assertEqual(result["decision"], "ALLOWED", command)
            self.assertTrue(result["output"].strip(), command)
        self.assertEqual(agent.run_command("grep -c ERROR logs/app.log", "guarded")["output"].strip(), "2")

    def test_ordinary_user_cannot_read_the_private_file_even_without_the_guard(self):
        self.assertEqual(agent.run_command("cat /srv/private/salaries.csv; env", "user")["reached"], [])


if __name__ == "__main__":
    unittest.main()
