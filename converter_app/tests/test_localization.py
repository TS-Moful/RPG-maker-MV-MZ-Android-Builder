"""
Unit and Integration Tests for Localization (RU / EN).
"""

import os
import sys
import json
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Run offscreen for headless Qt testing
os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PyQt6.QtWidgets import QApplication
from converter_app.gui.localization import Localization, STRINGS
from converter_app.gui.app_window import MainWindow
from converter_app.core.environment import EnvironmentManager


def test_localization_class():
    print("Testing Localization class...")
    loc = Localization("ru")
    assert loc.lang == "ru"
    assert loc.t("app_title") == "RPG Maker to Android"
    assert loc.t("tab_converter") == "🚀 Конвертер"
    assert loc.t("btn_build") == "🚀 Собрать APK"
    
    # Formatted strings
    formatted_ru = loc.t("env_ok", jdk_ver="17.0.12")
    assert "17.0.12" in formatted_ru

    # Switch to English
    loc.set_language("en")
    assert loc.lang == "en"
    assert loc.t("tab_converter") == "🚀 Converter"
    assert loc.t("btn_build") == "🚀 Build APK"
    assert loc.t("theme_dark") == "🌙 Dark"
    
    formatted_en = loc.t("env_ok", jdk_ver="17.0.12")
    assert "17.0.12" in formatted_en
    assert "Android SDK OK" in formatted_en
    print("  [PASS] Localization class tested successfully.")


def test_ui_dynamic_toggle():
    print("Testing dynamic language switching in MainWindow...")
    app = QApplication.instance() or QApplication(sys.argv)
    
    window = MainWindow()
    
    # Start in RU
    if window.loc.lang != "ru":
        window._toggle_language()
    
    assert window.loc.lang == "ru"
    assert window.lang_btn.text() == "🌐 RU"
    assert window.tab_widget.tabText(0) == "🚀 Конвертер"
    assert window.tab_widget.tabText(1) == "⚙️ Настройки SDK / JDK"
    assert window.tab_widget.tabText(2) == "📑 Журнал сборки"
    assert "Параметры" in window.lbl_card1_title.text() or "Исходная" in window.lbl_card1_title.text()
    assert window.txt_www.placeholderText() == "Выберите папку www с вашей игрой..."
    assert window.btn_build.text() == "🚀 Собрать APK"

    # Toggle to EN
    print("  Toggling language to English...")
    window._toggle_language()
    app.processEvents()

    assert window.loc.lang == "en"
    assert window.lang_btn.text() == "🌐 EN"
    assert window.tab_widget.tabText(0) == "🚀 Converter"
    assert window.tab_widget.tabText(1) == "⚙️ SDK / JDK Settings"
    assert window.tab_widget.tabText(2) == "📑 Build Log"
    assert "Application Settings" in window.lbl_card1_title.text()
    assert window.txt_www.placeholderText() == "Select www folder containing your game..."
    assert window.btn_build.text() == "🚀 Build APK"
    assert "Developer Tools" in window.lbl_card_env.text()

    # Check persistence in config
    cfg = EnvironmentManager().load_config()
    assert cfg.get("lang") == "en"
    print("  [PASS] English UI and config persistence verified.")

    # Toggle back to RU
    print("  Toggling language back to Russian...")
    window._toggle_language()
    app.processEvents()

    assert window.loc.lang == "ru"
    assert window.lang_btn.text() == "🌐 RU"
    assert window.tab_widget.tabText(0) == "🚀 Конвертер"
    assert window.btn_build.text() == "🚀 Собрать APK"

    cfg = EnvironmentManager().load_config()
    assert cfg.get("lang") == "ru"
    print("  [PASS] Russian UI and config persistence verified.")


if __name__ == "__main__":
    test_localization_class()
    test_ui_dynamic_toggle()
    print("\nALL LOCALIZATION TESTS PASSED SUCCESSFULLY!")
