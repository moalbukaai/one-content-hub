# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""The maker's name stays in every code file and in the app."""
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LINE = "One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE."


class Maker(unittest.TestCase):
    def read(self, *p):
        with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
            return f.read()

    def test_every_code_file_names_the_maker(self):
        missing = []
        for top in ("app", "tests"):
            for d, dirs, names in os.walk(os.path.join(ROOT, top)):
                # what is in the template becomes the user's own brand, so it carries no name
                dirs[:] = [x for x in dirs if x not in ("template", "node_modules", "__pycache__")]
                missing += [os.path.relpath(os.path.join(d, n), ROOT) for n in names if n.endswith((".py", ".js", ".css", ".html")) and LINE not in self.read(d, n)[:400]]
        self.assertEqual(missing, [])

    def test_the_app_names_the_maker(self):
        self.assertIn("© 2026 Mohamad Albukaai", self.read("app", "web", "js", "parts.js"))
        self.assertIn("One Content Hub is made by Mohamad Albukaai", self.read("app", "web", "js", "settings.js"))
        self.assertIn("Mohamad Albukaai", self.read("LICENSE"))


if __name__ == "__main__":
    unittest.main()
