# RPG Maker to Android APK Converter

[![CI Tests](https://github.com/TS-Moful/RPG-maker-MV-MZ-Android-Builder/actions/workflows/ci.yml/badge.svg)](https://github.com/TS-Moful/RPG-maker-MV-MZ-Android-Builder/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/Platform-Windows%2010%2F11-0078D6?logo=windows)](https://github.com/TS-Moful/RPG-maker-MV-MZ-Android-Builder)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](requirements.txt)
[![RPG Maker](https://img.shields.io/badge/RPG%20Maker-MV%20%7C%20MZ-orange)](#-известные-ограничения--known-limitations)

Автономное Windows-приложение с графическим интерфейсом в стиле **Modern DevTool (Linear / Shadcn)** для быстрой упаковки HTML5-игр на **RPG Maker MV и MZ** в готовые Android APK.

> **Compatible with most standard RPG Maker MV / MZ games.**  
> *Read the [Known Limitations](#-известные-ограничения--known-limitations) and [Legal Disclaimer](#️-правовая-информация--legal-disclaimer) sections before publishing or distributing builds.*

---

## 📸 Интерфейс / Screenshots

| Русский (RU) | English (EN) |
| :---: | :---: |
| ![RU Interface](docs/screenshots/preview_linear_devtool_ru.png) | ![EN Interface](docs/screenshots/preview_linear_devtool_en.png) |

---

## ✨ Основные возможности / Features

- **🎮 Сенсорное управление (Pointer Events Gamepad Overlay):**
  - Векторный 8-направленный **D-Pad** и увеличенные кнопки действий **A (Z/OK)**, **B (X/Esc)**, **RUN (Shift)**, **SKIP (Ctrl)**.
  - Построено на **Pointer Events API** (`pointerdown` / `pointerup` / `pointercancel` + `setPointerCapture`), с мультитачем, защитой от пропуска быстрых тапов (<16 мс) и поддержкой автоповтора клавиш в меню (`Input.isRepeated`).
  - **Мгновенный переключатель (1 клик):** кнопка `🎮` в правом верхнем углу полностью скрывает оверлей, освобождая 100% экрана для нативного тач-управления RPG Maker (состояние сохраняется в `localStorage`).
  - **Safe-Area Insets:** автоматическая поддержка `env(safe-area-inset-*)` и `viewport-fit=cover` — кнопки не перекрываются вырезами экрана и системными жестами Android.
- **🔊 Универсальные фиксы для RPG Maker MV & MZ:**
  - Трёхуровневый патч `AudioManager.audioFileExt` (`.ogg` / `.rpgmvo`) для стабильного воспроизведения звука в Android WebView.
  - Автоматический перевод сохранений на безопасное хранилище `localStorage`.
- **🛠️ Интеллектуальный поиск JDK и Android SDK:**
  - Автопоиск установленных JDK 17–22 и Android SDK в реестре Windows, `JAVA_HOME`, `ANDROID_HOME` / `ANDROID_SDK_ROOT`, Android Studio `jbr` и стандартных каталогах с реальной проверкой компиляторов и платформ.
  - **Изолированный `Runtime/`:** если JDK или SDK не найдены, приложение предлагает добровольно скачать официальные портативные **Eclipse Adoptium Temurin OpenJDK 17 LTS** и **Google Android SDK Command-Line Tools** с проверкой **SHA-256**, не изменяя системные переменные и реестр Windows (при отсутствии прав на запись в `Program Files` автоматически используется `%LOCALAPPDATA%\RPG_Maker_Android_Converter\`).
- **🎨 Удобный GUI (Linear / Shadcn):**
  - Поддержка тёмной и светлой тем, динамическое переключение языка **RU / EN** на лету с сохранением настроек.
  - Неблокирующая сборка через Gradle Wrapper с живыми логами, безопасной отменой и автоматической генерацией Android-иконок всех плотностей из одного изображения.

---

## 🚀 Быстрый старт / Quick Start

### Требования (для запуска из исходников)
- **Windows 10 / 11**
- **Python 3.10+**
- Установленные **JDK 17–22** и **Android SDK** *(либо установите их прямо из вкладки настроек программы в локальный `Runtime/`)*.

### 1. Запуск из исходного кода
```bash
git clone https://github.com/TS-Moful/RPG-maker-MV-MZ-Android-Builder.git
cd RPG-maker-MV-MZ-Android-Builder

python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

python converter_app/main.py
```
Также в Windows доступен готовый лаунчер [`Запустить_Конвертер.bat`](Запустить_Конвертер.bat).

### 2. Сборка автономного `Converter.exe` (Portable)
Чтобы собрать переносимую версию, не требующую установленного Python:
```bash
python converter_app/build_distribution.py
```
Готовая сборка и архив появятся в `dist/RPG_Maker_Android_Converter/` и `dist/RPG_Maker_Android_Converter_Portable.zip`.

### 3. Запуск тестов
```bash
python -m unittest discover -s converter_app/tests
python converter_app/tests/test_localization.py
python converter_app/test_universality.py
```

---

## 📁 Структура проекта / Project Structure

```text
.
├── converter_app/
│   ├── core/
│   │   ├── builder.py            # Изолированная сборка, патчи MV/MZ и запуск Gradle
│   │   ├── environment.py        # Поиск JDK/SDK, проверка совместимости, загрузка Runtime
│   │   └── icon_generator.py     # Генерация Android mipmap/drawable иконок
│   ├── gui/
│   │   ├── app_window.py         # Главное окно PyQt6 и фоновые потоки сборки/загрузки
│   │   ├── localization.py       # Динамическая локализация RU / EN
│   │   └── styles.py             # Темы Linear / Shadcn (Dark & Light)
│   ├── templates/
│   │   ├── overlay/              # Сенсорный геймпад (gamepad.js / gamepad.css)
│   │   └── rpgmaker_template/    # Базовый Android Gradle шаблон (MIT)
│   ├── tests/                    # Юнит-тесты окружения, геймпада и локализации
│   ├── build_distribution.py     # Скрипт упаковки Portable-версии через PyInstaller
│   └── main.py                   # Точка входа приложения
├── docs/screenshots/             # Скриншоты интерфейса для документации
├── LICENSE                       # Лицензия MIT + Third-Party Notices
├── requirements.txt              # Зависимости Python
└── Запустить_Конвертер.bat       # Быстрый запуск на Windows
```

---

## 📋 Известные ограничения / Known Limitations

1. **Поддерживаемые движки:** конвертер работает только с HTML5/JavaScript играми на **RPG Maker MV** и **RPG Maker MZ**. Игры на **RPG Maker 2000, 2003, XP, VX, VX Ace** не поддерживаются (для них требуются отдельные нативные движки уровня EasyRPG / MKXP-Z).
2. **Мышиные плагины:** проекты с плагинами, жёстко завязанными на наведение курсора (hover), drag-and-drop мышью или кастомное ARPG-прицеливание, могут потребовать ручной адаптации от автора игры.
3. **Нестандартные раскладки:** оверлей эмулирует стандартные клавиши RPG Maker (стрелки, `Z`, `X`, `Shift`, `Control`). Игры с жёстко зашитым управлением только на `WASD` или хоткеями `1–9` без поддержки стрелок потребуют настройки плагина управления.

---

## ⚠️ Правовая информация / Legal Disclaimer

- **Trademarks:** *RPG Maker* is a registered trademark of **Gotcha Gotcha Games Inc. / KADOKAWA CORPORATION**. This project is an independent third-party builder tool and is **not affiliated with, endorsed by, or sponsored by Gotcha Gotcha Games Inc. or KADOKAWA CORPORATION**.
- **No Proprietary Assets Included:** Конвертер не содержит и не распространяет ядро движка RPG Maker, RTP-ресурсы или игровые ассеты. Пользователь самостоятельно указывает папку своего задеплоенного проекта (`www`) и обязан обладать необходимой лицензией на используемый движок и правами на игру.
- **License:** Исходный код конвертера распространяется под лицензией [MIT](LICENSE). Базовый Android-шаблон (`converter_app/templates/rpgmaker_template/`) основан на проекте под лицензией MIT (*Copyright © 2026 Angelo Marano*).
