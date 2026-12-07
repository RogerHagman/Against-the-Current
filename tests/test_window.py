"""The window opens even where the graphics driver can't give the game OpenGL."""
import os
import unittest
from unittest import mock

import main


class Renderer(unittest.TestCase):
    def test_a_failing_driver_falls_back_to_software(self):
        with mock.patch.dict(os.environ, {"SDL_VIDEODRIVER": "x11"}, clear=False):
            os.environ.pop("SDL_RENDER_DRIVER", None)
            with mock.patch.object(main, "GL_PROBE", "raise SystemExit(1)"):
                self.assertEqual(main.choose_renderer(), "software")
                self.assertEqual(os.environ["SDL_RENDER_DRIVER"], "software")

    def test_a_working_driver_is_left_alone(self):
        with mock.patch.dict(os.environ, {"SDL_VIDEODRIVER": "x11"}, clear=False):
            os.environ.pop("SDL_RENDER_DRIVER", None)
            with mock.patch.object(main, "GL_PROBE", "pass"):
                self.assertIsNone(main.choose_renderer())
                self.assertNotIn("SDL_RENDER_DRIVER", os.environ)

    def test_a_renderer_chosen_by_hand_is_kept(self):
        with mock.patch.dict(os.environ, {"SDL_VIDEODRIVER": "x11", "SDL_RENDER_DRIVER": "opengl"}):
            self.assertIsNone(main.choose_renderer())
            self.assertEqual(os.environ["SDL_RENDER_DRIVER"], "opengl")


if __name__ == "__main__":
    unittest.main()
