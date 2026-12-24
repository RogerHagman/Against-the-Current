"""The window opens even where the graphics driver can't give the game OpenGL."""
import os
import unittest
from unittest import mock

import main


class Renderer(unittest.TestCase):
    def setUp(self):
        on_linux = mock.patch.object(main.sys, "platform", "linux")
        on_linux.start()
        self.addCleanup(on_linux.stop)

    def test_a_failing_driver_falls_back_to_software(self):
        with mock.patch.dict(os.environ, {"SDL_VIDEODRIVER": "x11"}, clear=False):
            os.environ.pop("SDL_RENDER_DRIVER", None)
            os.environ.pop("SDL_VIDEO_X11_FORCE_EGL", None)
            with mock.patch.object(main, "GL_PROBE", "raise SystemExit(1)"):
                self.assertEqual(main.choose_renderer(), "software")
                self.assertEqual(os.environ["SDL_RENDER_DRIVER"], "software")

    def test_a_broken_glx_opens_through_egl(self):
        with mock.patch.dict(os.environ, {"SDL_VIDEODRIVER": "x11"}, clear=False):
            os.environ.pop("SDL_RENDER_DRIVER", None)
            os.environ.pop("SDL_VIDEO_X11_FORCE_EGL", None)
            probe = "import os, sys; sys.exit(0 if os.environ.get('SDL_VIDEO_X11_FORCE_EGL') else 1)"
            with mock.patch.object(main, "GL_PROBE", probe):
                self.assertEqual(main.choose_renderer(), "egl")
                self.assertEqual(os.environ["SDL_VIDEO_X11_FORCE_EGL"], "1")
                self.assertNotIn("SDL_RENDER_DRIVER", os.environ)

    def test_a_working_driver_is_left_alone(self):
        with mock.patch.dict(os.environ, {"SDL_VIDEODRIVER": "x11"}, clear=False):
            os.environ.pop("SDL_RENDER_DRIVER", None)
            os.environ.pop("SDL_VIDEO_X11_FORCE_EGL", None)
            with mock.patch.object(main, "GL_PROBE", "pass"):
                self.assertIsNone(main.choose_renderer())
                self.assertNotIn("SDL_RENDER_DRIVER", os.environ)

    def test_a_renderer_chosen_by_hand_is_kept(self):
        with mock.patch.dict(os.environ, {"SDL_VIDEODRIVER": "x11", "SDL_RENDER_DRIVER": "opengl"}):
            self.assertIsNone(main.choose_renderer())
            self.assertEqual(os.environ["SDL_RENDER_DRIVER"], "opengl")

    def test_only_linux_running_from_source_is_probed(self):
        unset = {name: value for name, value in os.environ.items()
                 if name not in ("SDL_VIDEODRIVER", "SDL_RENDER_DRIVER", "SDL_VIDEO_X11_FORCE_EGL")}
        with mock.patch.dict(os.environ, unset, clear=True), mock.patch("subprocess.run") as run:
            with mock.patch.object(main.sys, "platform", "win32"):
                self.assertIsNone(main.choose_renderer())
            with mock.patch.object(main.sys, "frozen", True, create=True):  # sys.executable is the game itself
                self.assertIsNone(main.choose_renderer())
            run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
