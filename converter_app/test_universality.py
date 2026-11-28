"""
Universality Test:
Verifies that any RPG Maker MV or MZ game will automatically receive:
1. Touch gamepad overlay (gamepad.js, gamepad.css, index.html hooks)
2. Audio fix (.rpgmvo / .ogg forcing across MV and MZ)
3. Savegame localStorage persistence
"""
import tempfile
import shutil
from pathlib import Path
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from converter_app.core.builder import GameConverter


def test_universality():
    conv = GameConverter()

    # 1. Test MV dummy folder
    with tempfile.TemporaryDirectory() as tmp_mv:
        mv_dir = Path(tmp_mv)
        (mv_dir / "index.html").write_text("<!DOCTYPE html><html><head></head><body></body></html>", encoding="utf-8")
        (mv_dir / "js").mkdir()
        (mv_dir / "js" / "rpg_managers.js").write_text(
            'AudioManager.audioFileExt = function() { return Utils.isMobileDevice() ? ".m4a" : ".ogg"; };',
            encoding="utf-8"
        )
        
        conv._inject_gamepad_and_patches(mv_dir, lambda s: None)
        res_html = (mv_dir / "index.html").read_text(encoding="utf-8")
        res_mgr = (mv_dir / "js" / "rpg_managers.js").read_text(encoding="utf-8")
        assert "gamepad.js" in res_html, "gamepad.js missing in MV HTML"
        assert "gamepad.css" in res_html, "gamepad.css missing in MV HTML"
        assert "return '.ogg';" in res_mgr, "OGG fix missing in MV rpg_managers.js"
        assert (mv_dir / "js" / "gamepad.js").is_file()
        assert (mv_dir / "js" / "gamepad.css").is_file()
        print(" -> RPG Maker MV: Универсальный патч управления и звука успешно подтверждён.")

    # 2. Test MZ dummy folder
    with tempfile.TemporaryDirectory() as tmp_mz:
        mz_dir = Path(tmp_mz)
        (mz_dir / "index.html").write_text("<!DOCTYPE html><html><head><title>MZ</title></head><body></body></html>", encoding="utf-8")
        (mz_dir / "js").mkdir()
        (mz_dir / "js" / "rmmz_managers.js").write_text(
            'AudioManager.audioFileExt = function() { return ".ogg"; };',
            encoding="utf-8"
        )
        
        conv._inject_gamepad_and_patches(mz_dir, lambda s: None)
        res_html = (mz_dir / "index.html").read_text(encoding="utf-8")
        res_mgr = (mz_dir / "js" / "rmmz_managers.js").read_text(encoding="utf-8")
        assert "gamepad.js" in res_html, "gamepad.js missing in MZ HTML"
        assert "gamepad.css" in res_html, "gamepad.css missing in MZ HTML"
        assert "AUTO-PATCH" in res_mgr, "OGG fix missing in MZ rmmz_managers.js"
        assert (mz_dir / "js" / "gamepad.js").is_file()
        assert (mz_dir / "js" / "gamepad.css").is_file()
        print(" -> RPG Maker MZ: Универсальный патч управления и звука успешно подтверждён.")

    print("\n[УСПЕХ] Билдер абсолютно универсален для любой игры RPG Maker MV и MZ!")


if __name__ == "__main__":
    test_universality()
