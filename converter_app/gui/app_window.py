"""
Main Window for RPG Maker to Android APK Converter.
Material 3 Expressive Interface with PyQt6.
Integrated with Environment Manager (JDK & Android SDK Detection and Runtime Downloader).
"""
import os
import sys
import json
import re
from pathlib import Path
from typing import Optional, List

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QFileDialog, QTabWidget,
    QProgressBar, QPlainTextEdit, QFrame, QMessageBox, QComboBox,
    QDialog, QDialogButtonBox
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QPixmap, QPainter, QPainterPath

from .styles import LINEAR_DARK_THEME, LINEAR_LIGHT_THEME, M3_LIGHT_THEME, M3_DARK_THEME
from .localization import Localization
from ..core.builder import GameConverter, ConversionError
from ..core.environment import EnvironmentManager, ToolInfo, OFFICIAL_PACKAGES, get_app_base_dir


class BuildWorker(QThread):
    """Background worker for non-blocking Gradle compilation."""
    progress = pyqtSignal(str, str, int)  # stage, message, percentage
    log_line = pyqtSignal(str)
    finished = pyqtSignal(dict)
    failed = pyqtSignal(str, str)  # stage, error_message

    def __init__(self, converter: GameConverter, params: dict):
        super().__init__()
        self.converter = converter
        self.params = params
        self._is_cancelled = False

    def cancel(self):
        self._is_cancelled = True

    def run(self):
        try:
            result = self.converter.convert(
                www_dir=self.params["www_dir"],
                app_name=self.params["app_name"],
                package_name=self.params["package_name"],
                version_code=self.params["version_code"],
                version_name=self.params["version_name"],
                icon_path=self.params.get("icon_path"),
                output_dir=self.params.get("output_dir"),
                sdk_dir=self.params.get("sdk_dir"),
                java_home=self.params.get("java_home"),
                progress_callback=lambda stage, msg, pct: self.progress.emit(stage, msg, pct or 0),
                log_callback=lambda line: self.log_line.emit(line),
                cancel_check=lambda: self._is_cancelled
            )
            self.finished.emit(result)
        except ConversionError as e:
            self.failed.emit(e.stage, e.message)
        except Exception as e:
            self.failed.emit("Сбой системы", str(e))


class DownloadWorker(QThread):
    """Background worker for downloading official Runtime tools without freezing the UI."""
    progress = pyqtSignal(str, int)  # message, percentage
    finished = pyqtSignal(str)       # installed directory path
    failed = pyqtSignal(str)         # error message

    def __init__(self, env_mgr: EnvironmentManager, package_key: str):
        super().__init__()
        self.env_mgr = env_mgr
        self.package_key = package_key
        self._is_cancelled = False

    def cancel(self):
        self._is_cancelled = True

    def run(self):
        try:
            res_dir = self.env_mgr.download_and_install_package(
                package_key=self.package_key,
                progress_callback=lambda msg, pct: self.progress.emit(msg, pct),
                cancel_check=lambda: self._is_cancelled
            )
            self.finished.emit(res_dir)
        except Exception as e:
            self.failed.emit(str(e))


class MainWindow(QMainWindow):
    """Material 3 Expressive Main Desktop Window."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("RPG Maker to Android APK Converter")
        self.resize(940, 800)
        self.setMinimumSize(840, 700)

        self.env_mgr = EnvironmentManager()
        self.config = self.env_mgr.load_config()
        self.is_dark_theme = self.config.get("theme", "dark") == "dark"
        self.loc = Localization(self.config.get("lang", "ru"))
        self.converter = GameConverter()
        self.build_worker: Optional[BuildWorker] = None
        self.download_worker: Optional[DownloadWorker] = None
        self.selected_icon_path: Optional[str] = None

        base_dir = get_app_base_dir()
        saved_out = self.config.get("output_dir")
        if saved_out and os.path.isdir(saved_out):
            self.default_output_dir = saved_out
        else:
            self.default_output_dir = str(base_dir / "output")

        # Data stores for detected tools
        self.detected_jdks: List[ToolInfo] = []
        self.detected_sdks: List[ToolInfo] = []
        self.selected_jdk: Optional[ToolInfo] = None
        self.selected_sdk: Optional[ToolInfo] = None

        self._init_ui()
        self._apply_theme()
        self._update_ui_texts()

        # Initial scan of environment
        self._scan_tools()

        # Auto-fill defaults if workspace game www exists
        default_www = (base_dir.parent / "www") if not getattr(sys, 'frozen', False) else (base_dir / "www")
        if default_www.is_dir():
            self._set_www_folder(str(default_www))

    def _init_ui(self):
        root_widget = QWidget()
        self.setCentralWidget(root_widget)
        root_layout = QVBoxLayout(root_widget)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # Main content container
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(24, 20, 24, 12)
        content_layout.setSpacing(14)

        # 1. Minimalist Header
        header_layout = QVBoxLayout()
        header_layout.setSpacing(3)
        
        self.title_label = QLabel("RPG Maker to Android")
        self.subtitle_label = QLabel("Автономный конвертер игр RPG Maker MV/MZ в Android APK")
        header_layout.addWidget(self.title_label)
        header_layout.addWidget(self.subtitle_label)
        content_layout.addLayout(header_layout)

        # 2. Horizontal Tabs at top
        self.tab_widget = QTabWidget()
        self.tab_widget.setCursor(Qt.CursorShape.PointingHandCursor)

        self.tab_converter = QWidget()
        self.tab_settings = QWidget()
        self.tab_logs = QWidget()

        self._build_converter_tab()
        self._build_settings_tab()
        self._build_logs_tab()

        self.tab_widget.addTab(self.tab_converter, self.loc.t("tab_converter"))
        self.tab_widget.addTab(self.tab_settings, self.loc.t("tab_settings"))
        self.tab_widget.addTab(self.tab_logs, self.loc.t("tab_logs"))

        content_layout.addWidget(self.tab_widget, stretch=1)
        root_layout.addWidget(content_widget, stretch=1)

        # 3. Bottom Footer Status Bar
        self.footer_bar = QFrame()
        self.footer_bar.setObjectName("footer_bar")
        self.footer_bar.setProperty("class", "FooterBar")
        footer_layout = QHBoxLayout(self.footer_bar)
        footer_layout.setContentsMargins(20, 7, 20, 7)
        footer_layout.setSpacing(10)

        # Left: env_chip
        self.env_chip = QLabel("🔍 Сканирование окружения...")
        self.env_chip.setObjectName("env_chip")
        self.env_chip.setProperty("class", "EnvChip")
        footer_layout.addWidget(self.env_chip)

        footer_layout.addStretch()

        # Right: lang_btn & theme_btn
        self.lang_btn = QPushButton(self.loc.t("lang_btn"))
        self.lang_btn.setProperty("class", "TonalButton")
        self.lang_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.lang_btn.setFixedHeight(28)
        self.lang_btn.clicked.connect(self._toggle_language)
        footer_layout.addWidget(self.lang_btn)

        self.theme_btn = QPushButton()
        self.theme_btn.setProperty("class", "TonalButton")
        self.theme_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.theme_btn.setFixedHeight(28)
        self.theme_btn.clicked.connect(self._toggle_theme)
        footer_layout.addWidget(self.theme_btn)

        root_layout.addWidget(self.footer_bar, stretch=0)
        self._update_ui_texts()

    def _build_converter_tab(self):
        layout = QVBoxLayout(self.tab_converter)
        layout.setContentsMargins(0, 12, 0, 0)
        layout.setSpacing(14)

        # Card 1: Input Game & Identity
        card1 = QFrame()
        card1.setProperty("class", "M3Card")
        c1_layout = QVBoxLayout(card1)
        c1_layout.setContentsMargins(20, 18, 20, 18)
        c1_layout.setSpacing(12)

        self.lbl_card1_title = QLabel("1. Исходная игра и параметры")
        self.lbl_card1_title.setProperty("class", "CardTitle")
        c1_layout.addWidget(self.lbl_card1_title)

        # WWW Directory Selector
        self.lbl_www = QLabel("Папка игры (каталог www)")
        self.lbl_www.setProperty("class", "FieldLabel")
        c1_layout.addWidget(self.lbl_www)

        row_www = QHBoxLayout()
        self.txt_www = QLineEdit()
        self.txt_www.setPlaceholderText(self.loc.t("placeholder_game_folder"))
        self.txt_www.textChanged.connect(self._on_www_path_changed)
        self.btn_browse_www = QPushButton("Обзор")
        self.btn_browse_www.setProperty("class", "TonalButton")
        self.btn_browse_www.setMinimumWidth(80)
        self.btn_browse_www.clicked.connect(self._browse_www)
        row_www.addWidget(self.txt_www)
        row_www.addWidget(self.btn_browse_www)
        c1_layout.addLayout(row_www)

        # App Identity Fields (Name, Package, Version) + Icon Preview
        grid_identity = QHBoxLayout()
        grid_identity.setSpacing(16)

        # Left: Icon Preview
        icon_box = QVBoxLayout()
        icon_box.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_preview = QLabel()
        self.icon_preview.setFixedSize(80, 80)
        self.icon_preview.setStyleSheet(
            "background-color: #181B1E; "
            "border-radius: 10px; "
            "border: 1.5px dashed #374151; "
            "font-size: 13px; font-weight: 500; color: #9CA3AF;"
        )
        self.icon_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_preview.setText("Иконка")

        self.btn_change_icon = QPushButton("Изменить")
        self.btn_change_icon.setProperty("class", "OutlinedButton")
        self.btn_change_icon.setMinimumWidth(80)
        self.btn_change_icon.setStyleSheet("padding: 6px 8px; font-size: 12px;")
        self.btn_change_icon.clicked.connect(self._browse_icon)
        self.btn_change_icon.setStyleSheet("padding: 6px 8px; font-size: 12px;")
        self.btn_change_icon.clicked.connect(self._browse_icon)

        icon_box.addWidget(self.icon_preview)
        icon_box.addWidget(self.btn_change_icon)
        grid_identity.addLayout(icon_box)

        # Right: Form Inputs
        form_box = QVBoxLayout()
        form_box.setSpacing(8)

        self.lbl_app_name = QLabel("Название приложения (отображается на экране смартфона):")
        form_box.addWidget(self.lbl_app_name)
        self.txt_app_name = QLineEdit()
        self.txt_app_name.setPlaceholderText("Например: My Awesome Game")
        form_box.addWidget(self.txt_app_name)

        row_pkg_ver = QHBoxLayout()
        col_pkg = QVBoxLayout()
        self.lbl_pkg_id = QLabel("Имя пакета (Application ID):")
        col_pkg.addWidget(self.lbl_pkg_id)
        self.txt_package_id = QLineEdit()
        self.txt_package_id.setPlaceholderText("com.example.mygame")
        col_pkg.addWidget(self.txt_package_id)
        row_pkg_ver.addLayout(col_pkg, stretch=3)

        col_ver = QVBoxLayout()
        self.lbl_version = QLabel("Версия:")
        col_ver.addWidget(self.lbl_version)
        self.txt_version = QLineEdit()
        self.txt_version.setText("1.0.0")
        col_ver.addWidget(self.txt_version)
        row_pkg_ver.addLayout(col_ver, stretch=1)

        form_box.addLayout(row_pkg_ver)
        grid_identity.addLayout(form_box)

        c1_layout.addLayout(grid_identity)
        layout.addWidget(card1)

        # Card 2: Output Destination
        card2 = QFrame()
        card2.setProperty("class", "M3Card")
        c2_layout = QVBoxLayout(card2)
        c2_layout.setContentsMargins(20, 16, 20, 16)
        c2_layout.setSpacing(10)

        self.lbl_card2_title = QLabel("2. Каталог сохранения готового APK")
        self.lbl_card2_title.setProperty("class", "CardTitle")
        c2_layout.addWidget(self.lbl_card2_title)

        row_out = QHBoxLayout()
        self.txt_output = QLineEdit()
        self.txt_output.setPlaceholderText(self.loc.t("placeholder_output"))
        self.txt_output.setText(self.default_output_dir)
        self.btn_browse_out = QPushButton("Обзор")
        self.btn_browse_out.setProperty("class", "TonalButton")
        self.btn_browse_out.setMinimumWidth(80)
        self.btn_browse_out.clicked.connect(self._browse_output)
        row_out.addWidget(self.txt_output)
        row_out.addWidget(self.btn_browse_out)
        c2_layout.addLayout(row_out)
        layout.addWidget(card2)

        # Action & Progress Area
        action_card = QFrame()
        action_card.setProperty("class", "M3CardElevated")
        ac_layout = QVBoxLayout(action_card)
        ac_layout.setContentsMargins(20, 18, 20, 18)
        ac_layout.setSpacing(12)

        self.status_label = QLabel("Готов к работе. Укажите параметры и нажмите «Собрать APK».")
        self.status_label.setStyleSheet("font-size: 13px; font-weight: 600; color: #A8C7FA;")
        ac_layout.addWidget(self.status_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(False)
        ac_layout.addWidget(self.progress_bar)

        row_build = QHBoxLayout()
        self.btn_build = QPushButton("🚀 Собрать APK")
        self.btn_build.setProperty("class", "PrimaryButton")
        self.btn_build.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_build.clicked.connect(self._start_build)

        self.btn_cancel_build = QPushButton("✕ Отмена")
        self.btn_cancel_build.setProperty("class", "OutlinedButton")
        self.btn_cancel_build.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_cancel_build.setVisible(False)
        self.btn_cancel_build.clicked.connect(self._cancel_build)

        row_build.addWidget(self.btn_build, stretch=4)
        row_build.addWidget(self.btn_cancel_build, stretch=1)
        ac_layout.addLayout(row_build)

        # Success Banner with Action Buttons (Initially hidden)
        self.success_frame = QFrame()
        self.success_frame.setStyleSheet("background-color: rgba(16, 185, 129, 0.12); border: 1px solid rgba(16, 185, 129, 0.35); border-radius: 10px;")
        sf_layout = QHBoxLayout(self.success_frame)
        sf_layout.setContentsMargins(16, 12, 16, 12)
        
        self.success_info = QLabel("APK успешно скомпилирован!")
        self.success_info.setStyleSheet("color: #10B981; font-weight: 600; background: transparent; border: none;")
        sf_layout.addWidget(self.success_info)
        sf_layout.addStretch()

        self.btn_open_folder = QPushButton("📂 Открыть папку")
        self.btn_open_folder.setProperty("class", "TonalButton")
        self.btn_open_folder.clicked.connect(self._open_output_folder)
        sf_layout.addWidget(self.btn_open_folder)

        self.btn_copy_path = QPushButton("📋 Скопировать путь")
        self.btn_copy_path.setProperty("class", "OutlinedButton")
        self.btn_copy_path.clicked.connect(self._copy_apk_path)
        sf_layout.addWidget(self.btn_copy_path)

        self.success_frame.setVisible(False)
        ac_layout.addWidget(self.success_frame)

        layout.addWidget(action_card)
        layout.addStretch()

    def _build_settings_tab(self):
        layout = QVBoxLayout(self.tab_settings)
        layout.setContentsMargins(0, 14, 0, 0)
        layout.setSpacing(14)

        # Card 1: Detected Tools & Selection
        card_env = QFrame()
        card_env.setProperty("class", "M3Card")
        env_layout = QVBoxLayout(card_env)
        env_layout.setContentsMargins(20, 18, 20, 18)
        env_layout.setSpacing(12)

        header_env = QHBoxLayout()
        self.lbl_card_env = QLabel("Инструменты разработки (Автоматическое обнаружение)")
        self.lbl_card_env.setProperty("class", "CardTitle")
        header_env.addWidget(self.lbl_card_env)
        header_env.addStretch()

        self.btn_rescan = QPushButton("🔍 Найти установленные JDK и Android SDK")
        self.btn_rescan.setProperty("class", "TonalButton")
        self.btn_rescan.clicked.connect(self._on_btn_rescan_clicked)
        header_env.addWidget(self.btn_rescan)
        env_layout.addLayout(header_env)

        self.lbl_env_desc = QLabel(
            "Программа ищет JDK 17 и Android SDK в реестре Windows, системных переменных (JAVA_HOME, ANDROID_HOME) "
            "и стандартных каталогах, проверяя реальную работоспособность компиляторов и платформ."
        )
        self.lbl_env_desc.setProperty("class", "HelperText")
        self.lbl_env_desc.setWordWrap(True)
        env_layout.addWidget(self.lbl_env_desc)

        # JDK Selection
        self.lbl_jdk = QLabel("Используемый Java Development Kit (JDK):")
        self.lbl_jdk.setProperty("class", "FieldLabel")
        env_layout.addWidget(self.lbl_jdk)

        row_jdk = QHBoxLayout()
        self.combo_jdk = QComboBox()
        self.combo_jdk.currentIndexChanged.connect(self._on_jdk_selection_changed)
        self.btn_browse_jdk = QPushButton("Обзор")
        self.btn_browse_jdk.setProperty("class", "OutlinedButton")
        self.btn_browse_jdk.setMinimumWidth(80)
        self.btn_browse_jdk.clicked.connect(self._browse_custom_jdk)
        row_jdk.addWidget(self.combo_jdk, stretch=4)
        row_jdk.addWidget(self.btn_browse_jdk, stretch=1)
        env_layout.addLayout(row_jdk)

        self.lbl_jdk_status = QLabel("Статус JDK:")
        self.lbl_jdk_status.setStyleSheet("font-size: 11px; color: #8E9199;")
        env_layout.addWidget(self.lbl_jdk_status)

        # SDK Selection
        self.lbl_sdk = QLabel("Используемый Android SDK:")
        self.lbl_sdk.setProperty("class", "FieldLabel")
        env_layout.addWidget(self.lbl_sdk)

        row_sdk = QHBoxLayout()
        self.combo_sdk = QComboBox()
        self.combo_sdk.currentIndexChanged.connect(self._on_sdk_selection_changed)
        self.btn_browse_sdk = QPushButton("Обзор")
        self.btn_browse_sdk.setProperty("class", "OutlinedButton")
        self.btn_browse_sdk.setMinimumWidth(80)
        self.btn_browse_sdk.clicked.connect(self._browse_custom_sdk)
        row_sdk.addWidget(self.combo_sdk, stretch=4)
        row_sdk.addWidget(self.btn_browse_sdk, stretch=1)
        env_layout.addLayout(row_sdk)

        self.lbl_sdk_status = QLabel("Статус SDK:")
        self.lbl_sdk_status.setStyleSheet("font-size: 11px; color: #8E9199;")
        env_layout.addWidget(self.lbl_sdk_status)

        layout.addWidget(card_env)

        # Card 2: Standalone Runtime / Downloader
        card_runtime = QFrame()
        card_runtime.setProperty("class", "M3Card")
        rt_layout = QVBoxLayout(card_runtime)
        rt_layout.setContentsMargins(20, 18, 20, 18)
        rt_layout.setSpacing(12)

        self.lbl_card_runtime = QLabel("Автономное локальное окружение (Runtime/)")
        self.lbl_card_runtime.setProperty("class", "CardTitle")
        rt_layout.addWidget(self.lbl_card_runtime)

        self.lbl_runtime_desc = QLabel(
            "Если на вашем компьютере не установлены JDK или Android SDK, вы можете загрузить официальные портативные "
            "версии в изолированную папку Runtime/ рядом с программой.\n\n"
            "• Установка полностью добровольна;\n"
            "• Загрузка производится строго из официальных репозиториев (Google & Eclipse Foundation);\n"
            "• Автоматическая проверка целостности файлов по SHA256;\n"
            "• Системные переменные Windows и реестр НЕ изменяются."
        )
        self.lbl_runtime_desc.setProperty("class", "HelperText")
        self.lbl_runtime_desc.setWordWrap(True)
        rt_layout.addWidget(self.lbl_runtime_desc)

        row_downloads = QHBoxLayout()
        self.btn_dl_jdk = QPushButton("📥 Установить портативный OpenJDK 17 LTS")
        self.btn_dl_jdk.setProperty("class", "TonalButton")
        self.btn_dl_jdk.clicked.connect(lambda: self._prompt_download_package("JDK17"))
        row_downloads.addWidget(self.btn_dl_jdk)

        self.btn_dl_sdk = QPushButton("📥 Установить портативный Android SDK CLI")
        self.btn_dl_sdk.setProperty("class", "TonalButton")
        self.btn_dl_sdk.clicked.connect(lambda: self._prompt_download_package("SDK_CMDTOOLS"))
        row_downloads.addWidget(self.btn_dl_sdk)
        rt_layout.addLayout(row_downloads)

        layout.addWidget(card_runtime)
        layout.addStretch()

    def _build_logs_tab(self):
        layout = QVBoxLayout(self.tab_logs)
        layout.setContentsMargins(0, 12, 0, 0)
        layout.setSpacing(12)

        top_row = QHBoxLayout()
        self.lbl_logs_title = QLabel("Детальный вывод компилятора Gradle:")
        top_row.addWidget(self.lbl_logs_title)
        top_row.addStretch()

        self.btn_clear_log = QPushButton("Очистить")
        self.btn_clear_log.setProperty("class", "OutlinedButton")
        self.btn_clear_log.clicked.connect(lambda: self.log_console.clear())
        top_row.addWidget(self.btn_clear_log)

        self.btn_copy_log = QPushButton("Копировать всё")
        self.btn_copy_log.setProperty("class", "TonalButton")
        self.btn_copy_log.clicked.connect(self._copy_full_log)
        top_row.addWidget(self.btn_copy_log)

        layout.addLayout(top_row)

        self.log_console = QPlainTextEdit()
        self.log_console.setProperty("class", "LogConsole")
        self.log_console.setReadOnly(True)
        layout.addWidget(self.log_console)

    # =========================================================================
    # Environment Detection & Management Logic
    # =========================================================================

    def _toggle_language(self):
        """Switches between Russian (RU) and English (EN) and persists choice."""
        new_lang = "en" if self.loc.lang == "ru" else "ru"
        self.loc.set_language(new_lang)
        self.env_mgr.save_config({"lang": new_lang})
        self._update_ui_texts()
        self._scan_tools()

    def _update_ui_texts(self):
        """Dynamically translates all UI elements without restarting."""
        # Header & Footer controls
        self.title_label.setText(self.loc.t("app_title"))
        self.subtitle_label.setText(self.loc.t("app_subtitle"))
        self.lang_btn.setText(self.loc.t("lang_btn"))
        self.theme_btn.setText(self.loc.t("theme_dark" if self.is_dark_theme else "theme_light"))
        self.lang_btn.setToolTip("Язык интерфейса (RU / EN)" if self.loc.lang == "ru" else "Interface language (RU / EN)")
        self.theme_btn.setToolTip("Тема оформления (Тёмная / Светлая)" if self.loc.lang == "ru" else "Theme (Dark / Light)")

        # Tabs
        self.tab_widget.setTabText(0, self.loc.t("tab_converter"))
        self.tab_widget.setTabText(1, self.loc.t("tab_settings"))
        self.tab_widget.setTabText(2, self.loc.t("tab_logs"))

        # Tab 1: Converter Form
        if hasattr(self, "lbl_card1_title"):
            self.lbl_card1_title.setText(self.loc.t("card1_title"))
            self.lbl_www.setText(self.loc.t("lbl_game_folder"))
            self.txt_www.setPlaceholderText(self.loc.t("placeholder_game_folder"))
            self.btn_browse_www.setText(self.loc.t("btn_browse_folder"))
            if not self.selected_icon_path:
                self.icon_preview.setText(self.loc.t("icon_label"))
            self.btn_change_icon.setText(self.loc.t("btn_change_icon"))
            self.lbl_app_name.setText(self.loc.t("lbl_app_name"))
            self.txt_app_name.setPlaceholderText(self.loc.t("placeholder_app_name"))
            self.lbl_pkg_id.setText(self.loc.t("lbl_pkg_id"))
            self.txt_package_id.setPlaceholderText(self.loc.t("placeholder_pkg_id"))
            self.lbl_version.setText(self.loc.t("lbl_version"))
            self.lbl_card2_title.setText(self.loc.t("card2_title"))
            self.txt_output.setPlaceholderText(self.loc.t("placeholder_output"))
            self.btn_browse_out.setText(self.loc.t("btn_browse_folder"))
            
            if self.build_worker and self.build_worker.isRunning():
                self.btn_build.setText(self.loc.t("btn_building"))
            else:
                self.btn_build.setText(self.loc.t("btn_build"))
                if not hasattr(self, "last_apk_path"):
                    self.status_label.setText(self.loc.t("status_ready"))

            self.btn_cancel_build.setText(self.loc.t("btn_cancel"))
            self.btn_open_folder.setText(self.loc.t("btn_open_folder"))
            self.btn_copy_path.setText(self.loc.t("btn_copy_path"))

            # Tab 2: Settings
            self.lbl_card_env.setText(self.loc.t("card_env_title"))
            self.btn_rescan.setText(self.loc.t("btn_rescan"))
            self.lbl_env_desc.setText(self.loc.t("env_desc"))
            self.lbl_jdk.setText(self.loc.t("lbl_jdk_select"))
            self.btn_browse_jdk.setText(self.loc.t("btn_browse"))
            self.lbl_sdk.setText(self.loc.t("lbl_sdk_select"))
            self.btn_browse_sdk.setText(self.loc.t("btn_browse"))
            self.lbl_card_runtime.setText(self.loc.t("card_runtime_title"))
            self.lbl_runtime_desc.setText(self.loc.t("runtime_desc"))
            self.btn_dl_jdk.setText(self.loc.t("btn_dl_jdk"))
            self.btn_dl_sdk.setText(self.loc.t("btn_dl_sdk"))

            # Tab 3: Logs
            self.lbl_logs_title.setText(self.loc.t("lbl_logs_title"))
            self.btn_clear_log.setText(self.loc.t("btn_clear_log"))
            self.btn_copy_log.setText(self.loc.t("btn_copy_log"))

            # Refresh status displays
            self._update_jdk_status_display()
            self._update_sdk_status_display()

    # =========================================================================
    # Environment Detection & Management Logic
    # =========================================================================

    def _on_btn_rescan_clicked(self):
        """Handler for 'Найти установленные JDK и Android SDK' button."""
        self._scan_tools()
        QMessageBox.information(
            self,
            self.loc.t("msg_scan_complete_title"),
            self.loc.t("msg_scan_complete_body", jdk_count=len(self.detected_jdks), sdk_count=len(self.detected_sdks))
        )

    def _scan_tools(self):
        """Scans the system for JDK and Android SDK installations with saved config support."""
        self.config = self.env_mgr.load_config()
        saved_jdk_path = self.config.get("jdk_path")
        saved_sdk_path = self.config.get("sdk_path")

        self.detected_jdks = self.env_mgr.detect_all_jdks()
        self.detected_sdks = self.env_mgr.detect_all_sdks()

        # Update JDK Combo
        self.combo_jdk.blockSignals(True)
        self.combo_jdk.clear()

        # If saved JDK is not in detected list, check if it's still valid on disk
        if saved_jdk_path and not any(j.path == saved_jdk_path for j in self.detected_jdks):
            custom_info = self.env_mgr.validate_jdk(saved_jdk_path)
            if custom_info:
                self.detected_jdks.insert(0, custom_info)

        if self.detected_jdks:
            target_jdk_idx = 0
            for idx, j in enumerate(self.detected_jdks):
                prefix = "⭐ " if j.is_recommended else ("✅ " if j.is_valid else "⚠️ ")
                name = j.name
                status = j.status_text
                if self.loc.lang == "en":
                    name = name.replace("Автономный Runtime JDK", "Standalone Runtime JDK")
                    status = (
                        status.replace("Идеально совместим (LTS 17)", "Perfect compatibility (LTS 17)")
                              .replace("Совместим", "Compatible")
                              .replace("Готов к использованию", "Ready for use")
                              .replace("Отсутствует компилятор javac", "Missing javac compiler")
                              .replace("Слишком новая версия", "Too new version")
                              .replace("Устаревшая версия", "Deprecated version")
                    )
                self.combo_jdk.addItem(f"{prefix}{name} ({status})", j)
                if saved_jdk_path and j.path == saved_jdk_path:
                    target_jdk_idx = idx

            self.selected_jdk = self.detected_jdks[target_jdk_idx]
            self.combo_jdk.setCurrentIndex(target_jdk_idx)
        else:
            self.combo_jdk.addItem(self.loc.t("jdk_none"), None)
            self.selected_jdk = None
        self.combo_jdk.blockSignals(False)
        self._update_jdk_status_display()

        # Update SDK Combo
        self.combo_sdk.blockSignals(True)
        self.combo_sdk.clear()

        # If saved SDK is not in detected list, check if it's still valid on disk
        if saved_sdk_path and not any(s.path == saved_sdk_path for s in self.detected_sdks):
            custom_info = self.env_mgr.validate_sdk(saved_sdk_path)
            if custom_info:
                self.detected_sdks.insert(0, custom_info)

        if self.detected_sdks:
            target_sdk_idx = 0
            for idx, s in enumerate(self.detected_sdks):
                prefix = "⭐ " if s.is_recommended else ("✅ " if s.is_valid else "⚠️ ")
                name = s.name
                status = s.status_text
                if self.loc.lang == "en":
                    name = (
                        name.replace("Стандартный Android SDK (Пользовательский)", "Standard Android SDK (User)")
                            .replace("Автономный Android SDK (Runtime/)", "Standalone Android SDK (Runtime/)")
                            .replace("Android SDK (Переменная", "Android SDK (Variable")
                    )
                    status = (
                        status.replace("Совместим (найдено платформ", "Compatible (platforms found")
                              .replace("build-tools", "build-tools")
                              .replace("Не найдены platforms или build-tools", "No platforms or build-tools found")
                    )
                self.combo_sdk.addItem(f"{prefix}{name} — {status}", s)
                if saved_sdk_path and s.path == saved_sdk_path:
                    target_sdk_idx = idx

            self.selected_sdk = self.detected_sdks[target_sdk_idx]
            self.combo_sdk.setCurrentIndex(target_sdk_idx)
        else:
            self.combo_sdk.addItem(self.loc.t("sdk_none"), None)
            self.selected_sdk = None
        self.combo_sdk.blockSignals(False)
        self._update_sdk_status_display()

        # Update Footer Status Chip
        self._update_env_chip()

    def _update_env_chip(self):
        """Updates the status pill in the bottom footer bar."""
        if not hasattr(self, "env_chip"):
            return
        if self.selected_jdk and self.selected_jdk.is_valid and self.selected_sdk and self.selected_sdk.is_valid:
            self.env_chip.setText(self.loc.t("env_ok", jdk_ver=self.selected_jdk.version))
            if self.is_dark_theme:
                self.env_chip.setStyleSheet(
                    "background-color: rgba(16, 185, 129, 0.12); color: #10B981; "
                    "border: 1px solid rgba(16, 185, 129, 0.3); border-radius: 6px; "
                    "padding: 4px 10px; font-size: 11px; font-weight: 600;"
                )
            else:
                self.env_chip.setStyleSheet(
                    "background-color: rgba(16, 185, 129, 0.12); color: #059669; "
                    "border: 1px solid rgba(16, 185, 129, 0.3); border-radius: 6px; "
                    "padding: 4px 10px; font-size: 11px; font-weight: 600;"
                )
        elif not hasattr(self, "detected_jdks") or not self.detected_jdks:
            self.env_chip.setText(self.loc.t("env_scanning"))
            if self.is_dark_theme:
                self.env_chip.setStyleSheet(
                    "background-color: rgba(255, 255, 255, 0.05); color: #8A919A; "
                    "border: 1px solid #232629; border-radius: 6px; "
                    "padding: 4px 10px; font-size: 11px; font-weight: 600;"
                )
            else:
                self.env_chip.setStyleSheet(
                    "background-color: rgba(0, 0, 0, 0.04); color: #6B7280; "
                    "border: 1px solid #E2E4E8; border-radius: 6px; "
                    "padding: 4px 10px; font-size: 11px; font-weight: 600;"
                )
        else:
            self.env_chip.setText(self.loc.t("env_warning"))
            if self.is_dark_theme:
                self.env_chip.setStyleSheet(
                    "background-color: rgba(245, 158, 11, 0.12); color: #F59E0B; "
                    "border: 1px solid rgba(245, 158, 11, 0.3); border-radius: 6px; "
                    "padding: 4px 10px; font-size: 11px; font-weight: 600;"
                )
            else:
                self.env_chip.setStyleSheet(
                    "background-color: rgba(217, 119, 6, 0.12); color: #D97706; "
                    "border: 1px solid rgba(217, 119, 6, 0.3); border-radius: 6px; "
                    "padding: 4px 10px; font-size: 11px; font-weight: 600;"
                )

    def _on_jdk_selection_changed(self, index: int):
        data = self.combo_jdk.currentData()
        if isinstance(data, ToolInfo):
            self.selected_jdk = data
            self.env_mgr.save_config({"jdk_path": data.path})
        self._update_jdk_status_display()
        self._update_env_chip()

    def _on_sdk_selection_changed(self, index: int):
        data = self.combo_sdk.currentData()
        if isinstance(data, ToolInfo):
            self.selected_sdk = data
            self.env_mgr.save_config({"sdk_path": data.path})
        self._update_sdk_status_display()
        self._update_env_chip()

    def _update_jdk_status_display(self):
        is_ru = self.loc.lang == "ru"
        if self.selected_jdk:
            j = self.selected_jdk
            color = "#4CAF50" if j.is_valid else "#EF5350"
            lbl_ver = "Версия" if is_ru else "Version"
            lbl_path = "Путь" if is_ru else "Path"
            lbl_status = "Статус" if is_ru else "Status"
            name = j.name
            status = j.status_text
            if not is_ru:
                name = name.replace("Автономный Runtime JDK", "Standalone Runtime JDK")
                status = (
                    status.replace("Идеально совместим (LTS 17)", "Perfect compatibility (LTS 17)")
                          .replace("Совместим", "Compatible")
                          .replace("Готов к использованию", "Ready for use")
                          .replace("Отсутствует компилятор javac", "Missing javac compiler")
                          .replace("Слишком новая версия", "Too new version")
                          .replace("Устаревшая версия", "Deprecated version")
                )
            self.lbl_jdk_status.setText(
                f"<font color='{color}'>●</font> <b>{name}</b> ({lbl_ver}: {j.version})<br>"
                f"{lbl_path}: <code>{j.path}</code><br>"
                f"{lbl_status}: {status}"
            )
        else:
            msg = "JDK не выбран. Сборка невозможна." if is_ru else "JDK not selected. Build not possible."
            self.lbl_jdk_status.setText(f"<font color='#EF5350'>●</font> {msg}")

    def _update_sdk_status_display(self):
        is_ru = self.loc.lang == "ru"
        if self.selected_sdk:
            s = self.selected_sdk
            color = "#4CAF50" if s.is_valid else "#EF5350"
            platforms = ", ".join(s.details.get("platforms", [])) or ("Нет" if is_ru else "None")
            build_tools = ", ".join(s.details.get("build_tools", [])) or ("Нет" if is_ru else "None")
            lbl_path = "Путь" if is_ru else "Path"
            lbl_plat = "Обнаруженные платформы" if is_ru else "Detected Platforms"
            lbl_bt = "Инструменты сборки (Build-Tools)" if is_ru else "Build Tools"
            lbl_status = "Статус" if is_ru else "Status"
            name = s.name
            status = s.status_text
            if not is_ru:
                name = (
                    name.replace("Стандартный Android SDK (Пользовательский)", "Standard Android SDK (User)")
                        .replace("Автономный Android SDK (Runtime/)", "Standalone Android SDK (Runtime/)")
                        .replace("Android SDK (Переменная", "Android SDK (Variable")
                )
                status = (
                    status.replace("Совместим (найдено платформ", "Compatible (platforms found")
                          .replace("build-tools", "build-tools")
                          .replace("Не найдены platforms или build-tools", "No platforms or build-tools found")
                )
            self.lbl_sdk_status.setText(
                f"<font color='{color}'>●</font> <b>{name}</b><br>"
                f"{lbl_path}: <code>{s.path}</code><br>"
                f"{lbl_plat}: <code>{platforms}</code><br>"
                f"{lbl_bt}: <code>{build_tools}</code><br>"
                f"{lbl_status}: {status}"
            )
        else:
            msg = "Android SDK не выбран. Сборка невозможна." if is_ru else "Android SDK not selected. Build not possible."
            self.lbl_sdk_status.setText(f"<font color='#EF5350'>●</font> {msg}")

    def _browse_custom_jdk(self):
        folder = QFileDialog.getExistingDirectory(self, self.loc.t("dialog_select_jdk"))
        if folder:
            info = self.env_mgr.validate_jdk(folder)
            if info:
                self.detected_jdks.insert(0, info)
                self.combo_jdk.insertItem(0, f"📁 {info.name}", info)
                self.combo_jdk.setCurrentIndex(0)
                self.selected_jdk = info
                self.env_mgr.save_config({"jdk_path": info.path})
            else:
                QMessageBox.warning(
                    self, self.loc.t("msg_invalid_jdk_title"),
                    self.loc.t("msg_invalid_jdk_body", path=folder)
                )

    def _browse_custom_sdk(self):
        folder = QFileDialog.getExistingDirectory(self, self.loc.t("dialog_select_sdk"))
        if folder:
            info = self.env_mgr.validate_sdk(folder)
            if info:
                self.detected_sdks.insert(0, info)
                self.combo_sdk.insertItem(0, f"📁 {info.name}", info)
                self.combo_sdk.setCurrentIndex(0)
                self.selected_sdk = info
                self.env_mgr.save_config({"sdk_path": info.path})
            else:
                QMessageBox.warning(
                    self, self.loc.t("msg_invalid_sdk_title"),
                    self.loc.t("msg_invalid_sdk_body", path=folder)
                )

    def _prompt_download_package(self, package_key: str):
        pkg = self.env_mgr.get_download_package_info(package_key)
        if not pkg:
            return

        msg = (
            f"<b>{self.loc.t('dl_confirm_component')}:</b> {pkg.component_name}<br>"
            f"<b>{self.loc.t('dl_confirm_version')}:</b> {pkg.version}<br>"
            f"<b>{self.loc.t('dl_confirm_source')}:</b> {pkg.source_vendor}<br>"
            f"<b>{self.loc.t('dl_confirm_dl_size')}:</b> ~{pkg.archive_size_mb} MB<br>"
            f"<b>{self.loc.t('dl_confirm_inst_size')}:</b> ~{pkg.installed_size_mb} MB<br>"
            f"<b>{self.loc.t('dl_confirm_target')}:</b> <code>converter_app/Runtime/</code><br><br>"
            f"<i>{self.loc.t('dl_confirm_notes')}</i><br><br>"
            f"{self.loc.t('dl_confirm_question')}"
        )

        reply = QMessageBox.question(
            self,
            self.loc.t("dl_confirm_title"),
            msg,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if reply != QMessageBox.StandardButton.Yes:
            return

        # Show download progress dialog
        dlg = QDialog(self)
        dlg.setWindowTitle(self.loc.t("dl_progress_title"))
        dlg.resize(450, 160)
        d_layout = QVBoxLayout(dlg)
        d_layout.setContentsMargins(20, 20, 20, 20)
        d_layout.setSpacing(12)

        lbl_info = QLabel(self.loc.t("dl_connecting", vendor=pkg.source_vendor))
        lbl_info.setStyleSheet("font-size: 13px; font-weight: 600;")
        d_layout.addWidget(lbl_info)

        p_bar = QProgressBar()
        p_bar.setValue(0)
        d_layout.addWidget(p_bar)

        btn_cancel = QPushButton(self.loc.t("btn_cancel"))
        btn_cancel.setProperty("class", "OutlinedButton")
        d_layout.addWidget(btn_cancel)

        worker = DownloadWorker(self.env_mgr, package_key)
        self.download_worker = worker

        def on_prog(msg_text: str, pct: int):
            lbl_info.setText(msg_text)
            p_bar.setValue(pct)

        def on_fin(inst_dir: str):
            dlg.accept()
            QMessageBox.information(
                self,
                self.loc.t("dl_complete_title"),
                self.loc.t("dl_complete_body", component=pkg.component_name, target_dir=inst_dir)
            )
            self._scan_tools()

        def on_fail(err_msg: str):
            dlg.reject()
            QMessageBox.critical(
                self,
                self.loc.t("dl_error_title"),
                self.loc.t("dl_error_body", component=pkg.component_name, error_msg=err_msg)
            )

        worker.progress.connect(on_prog)
        worker.finished.connect(on_fin)
        worker.failed.connect(on_fail)
        btn_cancel.clicked.connect(lambda: (worker.cancel(), dlg.reject()))

        worker.start()
        dlg.exec()

    # =========================================================================
    # Theme & Interaction Handlers
    # =========================================================================

    def _apply_theme(self):
        theme_qss = LINEAR_DARK_THEME if self.is_dark_theme else LINEAR_LIGHT_THEME
        self.setStyleSheet(theme_qss)
        self.theme_btn.setText(self.loc.t("theme_dark" if self.is_dark_theme else "theme_light"))
        if self.is_dark_theme:
            self.title_label.setStyleSheet("font-size: 20px; font-weight: 700; color: #ECEFF1; letter-spacing: -0.2px;")
            self.subtitle_label.setStyleSheet("font-size: 12px; color: #8A919A;")
            self.status_label.setStyleSheet("font-size: 13px; font-weight: 600; color: #10B981;")
            if hasattr(self, "icon_preview") and not self.selected_icon_path:
                self.icon_preview.setStyleSheet(
                    "background-color: #181B1E; border-radius: 10px; border: 1.5px dashed #374151; font-size: 13px; font-weight: 500; color: #9CA3AF;"
                )
        else:
            self.title_label.setStyleSheet("font-size: 20px; font-weight: 700; color: #111827; letter-spacing: -0.2px;")
            self.subtitle_label.setStyleSheet("font-size: 12px; color: #6B7280;")
            self.status_label.setStyleSheet("font-size: 13px; font-weight: 600; color: #059669;")
            if hasattr(self, "icon_preview") and not self.selected_icon_path:
                self.icon_preview.setStyleSheet(
                    "background-color: #F3F4F6; border-radius: 10px; border: 1.5px dashed #D1D5DB; font-size: 13px; font-weight: 500; color: #6B7280;"
                )
        self._update_env_chip()

    def _toggle_theme(self):
        self.is_dark_theme = not self.is_dark_theme
        self._apply_theme()
        self.env_mgr.save_config({"theme": "dark" if self.is_dark_theme else "light"})

    def _browse_www(self):
        folder = QFileDialog.getExistingDirectory(self, self.loc.t("dialog_select_www"))
        if folder:
            self._set_www_folder(folder)

    def _set_www_folder(self, folder: str):
        self.txt_www.blockSignals(True)
        self.txt_www.setText(folder)
        self.txt_www.blockSignals(False)
        self._auto_detect_game_metadata(folder)

    def _auto_detect_game_metadata(self, folder: str):
        system_json = Path(folder) / "data" / "System.json"
        if system_json.is_file():
            try:
                data = json.loads(system_json.read_text(encoding="utf-8", errors="ignore"))
                title = data.get("gameTitle", "")
                if title:
                    self.txt_app_name.setText(title)
                    clean_id = re.sub(r'[^a-zA-Z0-9]', '', title).lower()
                    if clean_id:
                        self.txt_package_id.setText(f"com.rpgmaker.{clean_id}")
            except Exception:
                pass

        auto_icon = Path(folder) / "icon" / "icon.png"
        if auto_icon.is_file():
            self._set_icon(str(auto_icon))

    def _browse_icon(self):
        file, _ = QFileDialog.getOpenFileName(
            self, self.loc.t("dialog_select_icon"), "",
            self.loc.t("filter_images")
        )
        if file:
            self._set_icon(file)

    def _set_icon(self, icon_path: str):
        self.selected_icon_path = icon_path
        pixmap = QPixmap(icon_path)
        if not pixmap.isNull():
            scaled = pixmap.scaled(76, 76, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
            rounded = QPixmap(scaled.size())
            rounded.fill(Qt.GlobalColor.transparent)
            painter = QPainter(rounded)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            path = QPainterPath()
            path.addRoundedRect(0, 0, scaled.width(), scaled.height(), 10, 10)
            painter.setClipPath(path)
            painter.drawPixmap(0, 0, scaled)
            painter.end()
            self.icon_preview.setPixmap(rounded)
            self.icon_preview.setText("")

    def _browse_output(self):
        folder = QFileDialog.getExistingDirectory(self, self.loc.t("dialog_select_output"))
        if folder:
            self.txt_output.setText(folder)
            self.env_mgr.save_config({"output_dir": folder})

    def _on_www_path_changed(self, text: str):
        if os.path.isdir(text) and (Path(text) / "index.html").is_file():
            self._auto_detect_game_metadata(text)

    # =========================================================================
    # Build Process
    # =========================================================================

    def _start_build(self):
        www_dir = self.txt_www.text().strip()
        app_name = self.txt_app_name.text().strip()
        package_id = self.txt_package_id.text().strip()
        version = self.txt_version.text().strip()
        output_dir = self.txt_output.text().strip()

        # Check JDK and SDK selections
        if not self.selected_jdk or not self.selected_jdk.is_valid:
            QMessageBox.warning(
                self, self.loc.t("msg_req_jdk_title"),
                self.loc.t("msg_req_jdk_body")
            )
            self.tab_widget.setCurrentIndex(1)
            return

        if not self.selected_sdk or not self.selected_sdk.is_valid:
            QMessageBox.warning(
                self, self.loc.t("msg_req_sdk_title"),
                self.loc.t("msg_req_sdk_body")
            )
            self.tab_widget.setCurrentIndex(1)
            return

        sdk_dir = self.selected_sdk.path
        java_home = self.selected_jdk.path

        # Validate inputs
        try:
            self.converter.validate_inputs(
                www_dir=www_dir,
                app_name=app_name,
                package_name=package_id,
                version_name=version,
                sdk_dir=sdk_dir,
                java_home=java_home,
                icon_path=self.selected_icon_path,
                output_dir=output_dir
            )
        except ConversionError as e:
            QMessageBox.warning(self, self.loc.t("msg_input_error_title"), str(e))
            return

        self.btn_build.setEnabled(False)
        self.btn_build.setText(self.loc.t("btn_building"))
        self.btn_cancel_build.setVisible(True)
        self.btn_cancel_build.setEnabled(True)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.success_frame.setVisible(False)
        self.log_console.clear()

        params = {
            "www_dir": www_dir,
            "app_name": app_name,
            "package_name": package_id,
            "version_code": 1,
            "version_name": version,
            "icon_path": self.selected_icon_path,
            "output_dir": output_dir,
            "sdk_dir": sdk_dir,
            "java_home": java_home
        }

        self.build_worker = BuildWorker(self.converter, params)
        self.build_worker.progress.connect(self._on_build_progress)
        self.build_worker.log_line.connect(self._on_log_line)
        self.build_worker.finished.connect(self._on_build_finished)
        self.build_worker.failed.connect(self._on_build_failed)
        self.build_worker.start()

    def _cancel_build(self):
        if self.build_worker and self.build_worker.isRunning():
            self.btn_cancel_build.setEnabled(False)
            self.status_label.setText(self.loc.t("status_cancelling"))
            self.build_worker.cancel()

    def _on_build_progress(self, stage: str, message: str, pct: int):
        self.status_label.setText(f"[{stage}] {message}")
        self.progress_bar.setValue(pct)

    def _on_log_line(self, line: str):
        self.log_console.appendPlainText(line)

    def _on_build_finished(self, result: dict):
        self.btn_build.setEnabled(True)
        self.btn_build.setText(self.loc.t("btn_build"))
        self.btn_cancel_build.setVisible(False)
        self.progress_bar.setValue(100)
        done_text = "Готово! APK скомпилирован: " if self.loc.lang == "ru" else "Done! APK compiled: "
        unit_text = " МБ" if self.loc.lang == "ru" else " MB"
        self.status_label.setText(f"{done_text}{result['apk_size_mb']}{unit_text}")
        
        self.last_apk_path = result["apk_path"]
        self.last_output_dir = os.path.dirname(result["apk_path"])
        
        file_prefix = "Файл" if self.loc.lang == "ru" else "File"
        self.success_info.setText(f"{file_prefix}: {result['apk_name']}  ({result['apk_size_mb']}{unit_text})")
        self.success_frame.setVisible(True)
        
        QMessageBox.information(
            self,
            self.loc.t("msg_build_success_title"),
            self.loc.t("msg_build_success_body", apk_name=result['apk_name'], apk_size=result['apk_size_mb'], apk_path=result['apk_path'])
        )

    def _on_build_failed(self, stage: str, error_message: str):
        self.btn_build.setEnabled(True)
        self.btn_build.setText(self.loc.t("btn_build"))
        self.btn_cancel_build.setVisible(False)
        self.progress_bar.setVisible(False)
        if stage in ("Отмена", "Cancelled"):
            self.status_label.setText(self.loc.t("status_cancelled"))
            return
        err_prefix = "Ошибка на этапе: " if self.loc.lang == "ru" else "Error during stage: "
        self.status_label.setText(f"{err_prefix}{stage}")
        QMessageBox.critical(
            self,
            self.loc.t("msg_build_failed_title", stage=stage),
            self.loc.t("msg_build_failed_body", error_message=error_message)
        )
        self.tab_widget.setCurrentIndex(2)

    def _open_output_folder(self):
        if hasattr(self, "last_output_dir") and os.path.isdir(self.last_output_dir):
            os.startfile(self.last_output_dir)

    def _copy_apk_path(self):
        if hasattr(self, "last_apk_path"):
            QApplication.clipboard().setText(self.last_apk_path)
            QMessageBox.information(self, self.loc.t("msg_copied_title"), self.loc.t("msg_copied_path"))

    def _copy_full_log(self):
        text = self.log_console.toPlainText()
        if text:
            QApplication.clipboard().setText(text)
            QMessageBox.information(self, self.loc.t("msg_copied_title"), self.loc.t("msg_copied_log"))
