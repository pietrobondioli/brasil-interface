import unittest

from ci_plan import plan

UNITS = {"ts": "packages/ts", "rust": "packages/rust", "lean": "verify"}


class PlanTest(unittest.TestCase):
    def test_package_change_runs_only_that_unit(self):
        self.assertEqual(plan(["packages/ts/src/cpf.ts"], UNITS)["units"], [{"unit": "ts", "dir": "packages/ts"}])

    def test_spec_change_runs_everything(self):
        p = plan(["spec/domains/cpf/rules.en.md"], UNITS)
        self.assertEqual([u["unit"] for u in p["units"]], ["lean", "rust", "ts"])
        self.assertTrue(p["spec"])

    def test_prefix_is_a_directory(self):
        self.assertEqual(plan(["packages/tsx/a"], UNITS)["units"], [])

    def test_lean_dir(self):
        self.assertEqual(plan(["verify/Brasil/Cpf.lean"], UNITS)["units"], [{"unit": "lean", "dir": "verify"}])


if __name__ == "__main__":
    unittest.main()
