"""
Unit tests for gamepad overlay enhancements, runtime fallback paths, and license/disclaimers.
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from converter_app.core.environment import (
    EnvironmentManager,
    is_directory_writable,
    get_fallback_runtime_dir,
    get_app_base_dir
)
from converter_app.core.builder import GameConverter


class TestGamepadOverlay(unittest.TestCase):
    """Verifies gamepad.js and gamepad.css implementation details."""

    def setUp(self):
        self.overlay_dir = PROJECT_ROOT / "converter_app" / "templates" / "overlay"
        self.gamepad_js = self.overlay_dir / "gamepad.js"
        self.gamepad_css = self.overlay_dir / "gamepad.css"

    def test_files_exist(self):
        self.assertTrue(self.gamepad_js.is_file(), "gamepad.js must exist in overlay template")
        self.assertTrue(self.gamepad_css.is_file(), "gamepad.css must exist in overlay template")

    def test_pointer_events_implementation(self):
        content = self.gamepad_js.read_text(encoding="utf-8")

        # Must use pointerdown and pointerup
        self.assertIn("pointerdown", content)
        self.assertIn("pointerup", content)
        self.assertIn("pointercancel", content)
        self.assertIn("lostpointercapture", content)

        # Must use pointer capture to prevent stuck buttons
        self.assertIn("setPointerCapture", content)
        self.assertIn("releasePointerCapture", content)

        # Must listen on window for pointerup and pointercancel
        self.assertIn("window.addEventListener('pointerup'", content)
        self.assertIn("window.addEventListener('pointercancel'", content)

        # Multi-touch tracking map
        self.assertIn("activePointers", content)

    def test_click_and_movement_suppression(self):
        content = self.gamepad_js.read_text(encoding="utf-8")
        # Buttons prevent click event propagation
        self.assertIn("btn.addEventListener('click'", content)
        self.assertIn("btn.addEventListener('pointermove'", content)
        self.assertIn("btn.addEventListener('touchmove'", content)
        self.assertIn("e.preventDefault()", content)
        self.assertIn("e.stopPropagation()", content)

    def test_rpg_maker_input_injection_and_repeat(self):
        content = self.gamepad_js.read_text(encoding="utf-8")

        # Direct state injection
        self.assertIn("window.Input._currentState[keyObj.name] = isPressed", content)
        self.assertIn("window.Input._latestButton = keyObj.name", content)

        # Repeat support via _onKeyDown and _onKeyUp
        self.assertIn("window.Input._onKeyDown", content)
        self.assertIn("window.Input._onKeyUp", content)
        self.assertIn("keyCode: keyObj.code", content)

        # Fallback button recovery when a key is released
        self.assertIn("fallbackButton", content)

    def test_subframe_tap_protection(self):
        content = self.gamepad_js.read_text(encoding="utf-8")
        # Deferred release check for ultra-fast taps (<16ms)
        self.assertIn("releaseKey", content)
        self.assertIn("pendingReleases", content)
        self.assertIn("requestAnimationFrame", content)

    def test_instant_toggle_button_and_localstorage(self):
        content = self.gamepad_js.read_text(encoding="utf-8")

        # Instant 1-click toggle
        self.assertIn("touch_gamepad_enabled", content)
        self.assertIn("localStorage.getItem", content)
        self.assertIn("localStorage.setItem", content)
        self.assertIn("setGamepadVisible", content)

        # Screen pass-through when disabled: display none on dpad and buttons
        self.assertIn("dpadContainer.style.display = 'none'", content)
        self.assertIn("actionsContainer.style.display = 'none'", content)
        self.assertIn("dpadContainer.style.display = 'block'", content)
        self.assertIn("actionsContainer.style.display = 'block'", content)

    def test_safe_area_insets_in_css(self):
        content = self.gamepad_css.read_text(encoding="utf-8")

        # Safe area insets with env and constant fallbacks
        self.assertIn("env(safe-area-inset-bottom", content)
        self.assertIn("constant(safe-area-inset-bottom)", content)
        self.assertIn("env(safe-area-inset-top", content)
        self.assertIn("env(safe-area-inset-left", content)
        self.assertIn("env(safe-area-inset-right", content)

        # Touch action none and touch callout none
        self.assertIn("touch-action: none", content)
        self.assertIn("-webkit-touch-callout: none", content)


class TestRuntimeFallback(unittest.TestCase):
    """Verifies runtime directory writable checks and %LOCALAPPDATA% fallback."""

    def test_writable_check_on_temp_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "sub_test"
            self.assertTrue(is_directory_writable(p))

    def test_writable_check_on_protected_dir(self):
        # An unwritable path (e.g. nested under a regular file) must fail even under elevated CI runners,
        # and PermissionError when creating the probe file must also return False.
        with tempfile.TemporaryDirectory() as tmp:
            blocker = Path(tmp) / "blocker_file"
            blocker.write_text("not a directory", encoding="utf-8")
            self.assertFalse(is_directory_writable(blocker / "MockProtectedDir"))

            existing_dir = Path(tmp) / "readonly_sim"
            existing_dir.mkdir()
            with patch("builtins.open", side_effect=PermissionError("Access denied")):
                self.assertFalse(is_directory_writable(existing_dir))

    def test_environment_manager_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            blocker = Path(tmp) / "blocker_file"
            blocker.write_text("not a directory", encoding="utf-8")
            protected_dir = str(blocker / "Runtime")
            mgr = EnvironmentManager(runtime_dir=protected_dir)

            # get_writable_runtime_dir should redirect to LocalAppData
            writable = mgr.get_writable_runtime_dir()
            fallback = get_fallback_runtime_dir()
            self.assertEqual(str(writable.resolve()), str(fallback.resolve()))

    def test_config_path_fallback(self):
        mgr = EnvironmentManager()
        cfg_path = mgr.get_config_path()
        self.assertTrue(isinstance(cfg_path, Path))
        self.assertTrue(cfg_path.name == "config.json")

    def test_builder_fallback_paths(self):
        # GameConverter must instantiate with valid work and output dirs
        converter = GameConverter()
        self.assertTrue(converter.work_base_dir is not None)
        self.assertTrue(converter.output_base_dir is not None)


class TestLicenseAndDisclaimers(unittest.TestCase):
    """Verifies MIT license preservation and trademark disclaimers."""

    def test_mit_license_preservation(self):
        license_file = PROJECT_ROOT / "converter_app" / "templates" / "rpgmaker_template" / "LICENSE"
        self.assertTrue(license_file.is_file())
        content = license_file.read_text(encoding="utf-8")
        self.assertIn("Angelo Marano", content)
        self.assertIn("MIT License", content)

    def test_readme_disclaimer_and_limitations(self):
        build_script = PROJECT_ROOT / "converter_app" / "build_distribution.py"
        content = build_script.read_text(encoding="utf-8")

        # Trademark disclaimer
        self.assertIn("Gotcha Gotcha Games", content)
        self.assertIn("KADOKAWA CORPORATION", content)
        self.assertIn("Angelo Marano", content)

        # Known limitations
        self.assertIn("XP, VX, VX Ace, 2000, 2003", content)
        self.assertIn("WASD", content)
        self.assertIn("hover", content)


if __name__ == "__main__":
    unittest.main()
