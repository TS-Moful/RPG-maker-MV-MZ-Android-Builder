"""
Distribution Build Script for RPG Maker to Android Converter.
Builds standalone Windows executable (Portable) with PyInstaller and packages full directory structure.
"""
import os
import sys
import shutil
import zipfile
import subprocess
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent  # d:\android_port_rpgmaker
APP_DIR = BASE_DIR / "converter_app"
DIST_DIR = BASE_DIR / "dist"
BUILD_DIR = BASE_DIR / "build"
RELEASE_DIR = DIST_DIR / "RPG_Maker_Android_Converter"
ICON_PATH = APP_DIR / "app_icon.ico"


def build_exe():
    print("=" * 70)
    print("  ЭТАП 5: СБОРКА АВТОНОМНОГО WINDOWS ДИСТРИБУТИВА (PORTABLE)")
    print("=" * 70)

    # 1. Clean previous build artifacts
    print("\n[ШАГ 1] Очистка предыдущих артефактов сборки...")
    if RELEASE_DIR.exists():
        shutil.rmtree(RELEASE_DIR, ignore_errors=True)
    if BUILD_DIR.exists():
        shutil.rmtree(BUILD_DIR, ignore_errors=True)

    DIST_DIR.mkdir(parents=True, exist_ok=True)

    # 2. PyInstaller Command
    print("\n[ШАГ 2] Компиляция приложения через PyInstaller...")
    main_py = APP_DIR / "main.py"

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconsole",
        "--onedir",
        "--name=Converter",
        f"--icon={ICON_PATH}",
        f"--distpath={DIST_DIR}",
        f"--workpath={BUILD_DIR}",
        "--clean",
        "--hidden-import=PyQt6",
        "--hidden-import=PyQt6.QtCore",
        "--hidden-import=PyQt6.QtGui",
        "--hidden-import=PyQt6.QtWidgets",
        "--hidden-import=PIL",
        "--hidden-import=PIL.Image",
        "--hidden-import=converter_app.gui.localization",
        "--hidden-import=converter_app.gui.styles",
        str(main_py)
    ]

    print(f"Команда: {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=str(BASE_DIR), text=True)
    if result.returncode != 0:
        raise RuntimeError(f"PyInstaller завершился с ошибкой (код {result.returncode})")

    # PyInstaller creates dist/Converter
    pyinstaller_out = DIST_DIR / "Converter"
    if RELEASE_DIR.exists():
        shutil.rmtree(RELEASE_DIR, ignore_errors=True)
    shutil.move(str(pyinstaller_out), str(RELEASE_DIR))
    print(f" -> Исполняемые файлы перемещены в: {RELEASE_DIR}")

    # 3. Assemble Portable Directory Structure
    print("\n[ШАГ 3] Развёртывание структуры автономного дистрибутива...")
    
    # 3.1 Copy Templates
    target_templates = RELEASE_DIR / "Templates"
    if target_templates.exists():
        shutil.rmtree(target_templates, ignore_errors=True)
    shutil.copytree(str(APP_DIR / "templates"), str(target_templates))
    print(f" -> Мастер-шаблоны скопированы в: {target_templates}")

    # 3.2 Create standard directories
    (RELEASE_DIR / "Runtime" / "JDK").mkdir(parents=True, exist_ok=True)
    (RELEASE_DIR / "Runtime" / "AndroidSDK").mkdir(parents=True, exist_ok=True)
    (RELEASE_DIR / "Work").mkdir(parents=True, exist_ok=True)
    (RELEASE_DIR / "Output").mkdir(parents=True, exist_ok=True)
    print(" -> Созданы каталоги Runtime/, Work/, Output/")

    # 3.3 Create Russian User Guide / README with Disclaimer & Limitations
    readme_text = """========================================================================
    RPG Maker to Android Converter (Автономная версия Windows)
========================================================================

ПРИЛОЖЕНИЕ ГОТОВО К РАБОТЕ И НЕ ТРЕБУЕТ УСТАНОВКИ PYTHON.

------------------------------------------------------------------------
🚀 БЫСТРЫЙ СТАРТ:
------------------------------------------------------------------------
1. Запустите файл `Converter.exe`.
2. На вкладке «Конвертер»:
   - Выберите папку с вашей игрой (любая игра на RPG Maker MV или MZ);
   - Укажите название, ID пакета и выберите иконку (по умолчанию программа
     сама заполнит параметры из System.json и icon.png);
   - Выберите папку для сохранения готового APK.
3. Нажмите большую кнопку «🚀 Собрать APK».
4. Через ~40-50 секунд готовый APK появится в папке сохранения!

------------------------------------------------------------------------
⚙️ ОКРУЖЕНИЕ JDK И ANDROID SDK:
------------------------------------------------------------------------
- Программа автоматически ищет установленные в системе JDK 17+ и Android SDK
  (в Android Studio, реестре Windows, JAVA_HOME, ANDROID_HOME).
- Если на вашем компьютере не установлены инструменты разработчика,
  перейдите во вкладку «Настройки SDK / JDK» и нажмите кнопки
  «Установить портативный OpenJDK 17 LTS» и «Установить Android SDK».
  Они скачаются из официальных источников Google и Eclipse прямо в папку
  `Runtime/` рядом с программой (или в %LOCALAPPDATA%\\RPG_Maker_Android_Converter\\Runtime
  при запуске из защищённых каталогов, например Program Files) без изменения
  системных настроек Windows!

------------------------------------------------------------------------
🎮 СЕНСОРНОЕ УПРАВЛЕНИЕ (GAMEPAD OVERLAY):
------------------------------------------------------------------------
- Встроенный наэкранный геймпад поддерживает мультитач, векторный D-Pad,
  кнопки Z (OK), X (Cancel), Shift (Run), Control (Skip).
- Кнопка 🎮 в правом верхнем углу позволяет мгновенно (в 1 клик) включать
  и выключать наэкранный геймпад (состояние сохраняется в localStorage).
  При выключенном оверлее экран на 100% доступен для нативного сенсорного
  управления RPG Maker (тач-клики по меню, диалогам, перемещение персонажа).
- Поддерживаются безопасные зоны (Safe-area insets: env(safe-area-inset-*))
  для корректного позиционирования на экранах с вырезами, челками и навигацией Android.

------------------------------------------------------------------------
⚠️ ДИСКЛЕЙМЕР И ПРАВОВАЯ ИНФОРМАЦИЯ / LEGAL DISCLAIMER:
------------------------------------------------------------------------
- RPG Maker is a registered trademark of Gotcha Gotcha Games Inc. / KADOKAWA CORPORATION.
- Данная программа является независимым сторонним инструментом разработки
  и НЕ аффилирована, не спонсируется и не одобрена Gotcha Gotcha Games Inc.
  или KADOKAWA CORPORATION.
- Базовый шаблон Android-проекта лицензирован под MIT License:
  Copyright (c) 2026 Angelo Marano. Все авторские права сохранены.

------------------------------------------------------------------------
📋 ИЗВЕСТНЫЕ ОГРАНИЧЕНИЯ (KNOWN LIMITATIONS):
------------------------------------------------------------------------
1. Поддерживаемые движки:
   Конвертер предназначен исключительно для движков на базе веб-технологий
   (HTML5 / JavaScript) — RPG Maker MV и RPG Maker MZ.
   Старые версии движка (RPG Maker XP, VX, VX Ace, 2000, 2003) НЕ поддерживаются.
2. Мышиные плагины:
   Плагины, жестко завязанные на события мыши (hover-эффекты, drag-and-drop мыши,
   кастомные курсоры), могут вести себя иначе на сенсорных экранах и требовать
   адаптации авторами плагинов.
3. Кастомные раскладки WASD:
   Наэкранный оверлей эмулирует стандартную клавиатурную раскладку RPG Maker
   (стрелки направления, Z, X, Shift, Control). Игры с плагинами,
   принудительно переназначающими управление исключительно на WASD без
   поддержки стрелок курсора, потребуют настройки плагина управления.

------------------------------------------------------------------------
📁 СТРУКТУРА ПАПОК:
------------------------------------------------------------------------
RPG_Maker_Android_Converter/
├── Converter.exe         - Главная программа для запуска
├── Templates/            - Мастер-шаблон Android Studio и оверлей сенсорного управления
├── Runtime/              - Автономные портативные JDK и SDK (при отсутствии системных)
├── Work/                 - Временные изолированные рабочие копии проектов
└── Output/               - Папка с готовыми скомпилированными APK

Приятной работы и успешных релизов ваших игр на Android!
========================================================================
"""
    (RELEASE_DIR / "README.txt").write_text(readme_text, encoding="utf-8")
    (APP_DIR / "README.txt").write_text(readme_text, encoding="utf-8")
    print(" -> Добавлен файл руководства README.txt")

    # 4. Create ZIP Archive for Easy Sharing
    print("\n[ШАГ 4] Создание портативного ZIP-архива...")
    zip_dest = DIST_DIR / "RPG_Maker_Android_Converter_Portable.zip"
    with zipfile.ZipFile(zip_dest, "w", zipfile.ZIP_DEFLATED) as zf:
        for file in RELEASE_DIR.rglob("*"):
            arcname = file.relative_to(DIST_DIR)
            zf.write(file, arcname)

    zip_size_mb = round(zip_dest.stat().st_size / (1024 * 1024), 2)
    print(f" -> Портативный архив создан: {zip_dest} ({zip_size_mb} МБ)")

    exe_file = RELEASE_DIR / "Converter.exe"
    assert exe_file.is_file(), f"Converter.exe was not created! Expected at {exe_file}"

    print("\n" + "=" * 70)
    print(f" СБОРКА УСПЕШНО ЗАВЕРШЕНА!")
    print(f" Исполняемый файл: {exe_file}")
    print(f" Папка дистрибутива: {RELEASE_DIR}")
    print(f" ZIP-архив: {zip_dest} ({zip_size_mb} MB)")
    print("=" * 70)


if __name__ == "__main__":
    build_exe()
