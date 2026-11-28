"""
Localization Module for RPG Maker to Android Converter.
Supports dynamic switching between Russian (RU) and English (EN).
"""

STRINGS = {
    "ru": {
        # Header & Status
        "app_title": "RPG Maker to Android",
        "app_subtitle": "Автономный конвертер игр RPG Maker MV/MZ в Android APK",
        "env_scanning": "🔍 Сканирование окружения...",
        "env_ok": "✅ JDK {jdk_ver} | Android SDK OK",
        "env_warning": "⚠️ Требуется настройка окружения",
        "theme_dark": "🌙 Тёмная",
        "theme_light": "☀️ Светлая",
        "lang_btn": "🌐 RU",
        
        # Tabs
        "tab_converter": "🚀 Конвертер",
        "tab_settings": "⚙️ Настройки SDK / JDK",
        "tab_logs": "📑 Журнал сборки",

        # Tab 1: Converter Form
        "card1_title": "1. Параметры приложения и исходные файлы",
        "lbl_game_folder": "Папка игры (содержащая index.html):",
        "placeholder_game_folder": "Выберите папку www с вашей игрой...",
        "btn_browse_folder": "Обзор",
        "icon_label": "Иконка",
        "btn_change_icon": "Изменить",
        "lbl_app_name": "Название приложения (отображается на экране смартфона):",
        "placeholder_app_name": "Например: My Awesome Game",
        "lbl_pkg_id": "Имя пакета (Application ID):",
        "placeholder_pkg_id": "com.developer.mygame",
        "lbl_version": "Версия:",
        "card2_title": "2. Каталог сохранения готового APK",
        "placeholder_output": "Каталог для сохранения APK...",
        "status_ready": "Готов к работе. Укажите параметры и нажмите «Собрать APK».",
        "btn_build": "🚀 Собрать APK",
        "btn_building": "⏳ Идёт компиляция...",
        "btn_cancel": "✕ Отмена",
        "status_cancelling": "Отмена сборки...",
        "status_cancelled": "Сборка отменена пользователем.",
        "success_title": "APK успешно скомпилирован!",
        "btn_open_folder": "📂 Открыть папку",
        "btn_copy_path": "📋 Скопировать путь",

        # Tab 2: Settings
        "card_env_title": "Инструменты разработки (Автоматическое обнаружение)",
        "btn_rescan": "🔍 Найти установленные JDK и Android SDK",
        "env_desc": (
            "Программа ищет JDK 17 и Android SDK в реестре Windows, системных переменных (JAVA_HOME, ANDROID_HOME) "
            "и стандартных каталогах, проверяя реальную работоспособность компиляторов и платформ."
        ),
        "lbl_jdk_select": "Используемый Java Development Kit (JDK):",
        "lbl_sdk_select": "Используемый Android SDK:",
        "btn_browse": "Обзор",
        "jdk_none": "❌ JDK не найден в системе (укажите вручную или скачайте ниже)",
        "sdk_none": "❌ Android SDK не найден в системе (укажите вручную или скачайте ниже)",
        "card_runtime_title": "Автономное локальное окружение (Runtime/)",
        "runtime_desc": (
            "Если на вашем компьютере не установлены JDK или Android SDK, вы можете загрузить официальные портативные "
            "версии в изолированную папку Runtime/ рядом с программой.\n\n"
            "• Установка полностью добровольна;\n"
            "• Загрузка производится строго из официальных репозиториев (Google & Eclipse Foundation);\n"
            "• Автоматическая проверка целостности файлов по SHA256;\n"
            "• Системные переменные Windows и реестр НЕ изменяются."
        ),
        "btn_dl_jdk": "📥 Установить портативный OpenJDK 17 LTS",
        "btn_dl_sdk": "📥 Установить портативный Android SDK CLI",

        # Tab 3: Logs
        "lbl_logs_title": "Детальный вывод компилятора Gradle:",
        "btn_clear_log": "Очистить",
        "btn_copy_log": "Копировать всё",

        # Dialogs & Notifications
        "dialog_select_www": "Выберите папку игры (www)",
        "dialog_select_icon": "Выберите иконку приложения",
        "filter_images": "Изображения (*.png *.jpg *.jpeg *.ico *.bmp)",
        "dialog_select_output": "Выберите папку для сохранения APK",
        "dialog_select_jdk": "Укажите каталог установленного JDK",
        "dialog_select_sdk": "Укажите каталог установленного Android SDK",
        "msg_scan_complete_title": "Поиск завершён",
        "msg_scan_complete_body": "Сканирование системы завершено!\n\nОбнаружено JDK: {jdk_count}\nОбнаружено Android SDK: {sdk_count}",
        "msg_invalid_jdk_title": "Недействительный JDK",
        "msg_invalid_jdk_body": "В папке {path} не найден рабочий JDK (отсутствует bin/java.exe или компилятор).",
        "msg_invalid_sdk_title": "Недействительный SDK",
        "msg_invalid_sdk_body": "В папке {path} не найден Android SDK (отсутствуют platforms/ или build-tools/).",
        "msg_req_jdk_title": "Требуется JDK",
        "msg_req_jdk_body": "Не выбран совместимый JDK (версии 17-22). Перейдите во вкладку «Настройки SDK / JDK».",
        "msg_req_sdk_title": "Требуется Android SDK",
        "msg_req_sdk_body": "Не выбран валидный Android SDK. Перейдите во вкладку «Настройки SDK / JDK».",
        "msg_input_error_title": "Ошибка ввода",
        "msg_build_success_title": "Успех!",
        "msg_build_success_body": "APK успешно собран и сохранён!\n\nФайл: {apk_name}\nРазмер: {apk_size} МБ\n\nПуть: {apk_path}",
        "msg_build_failed_title": "Сбой сборки: {stage}",
        "msg_build_failed_body": "{error_message}\n\nПодробности можно посмотреть во вкладке «Журнал сборки».",
        "msg_copied_title": "Скопировано",
        "msg_copied_path": "Полный путь к APK скопирован в буфер обмена!",
        "msg_copied_log": "Лог сборки скопирован в буфер обмена!",

        # Download Runtime Confirmation
        "dl_confirm_title": "Подтверждение загрузки Runtime",
        "dl_confirm_component": "Компонент",
        "dl_confirm_version": "Версия",
        "dl_confirm_source": "Официальный источник",
        "dl_confirm_dl_size": "Размер загрузки",
        "dl_confirm_inst_size": "Место на диске после распаковки",
        "dl_confirm_target": "Куда будет установлен",
        "dl_confirm_notes": "Файл будет проверен по контрольной сумме SHA256.<br>Системные настройки Windows и переменные окружения затронуты не будут.",
        "dl_confirm_question": "Начать загрузку?",
        "dl_progress_title": "Загрузка и установка Runtime",
        "dl_connecting": "Подключение к {vendor}...",
        "dl_complete_title": "Установка завершена",
        "dl_complete_body": "{component} успешно установлен в:\n{target_dir}\n\nКомпонент готов к использованию!",
        "dl_error_title": "Ошибка загрузки",
        "dl_error_body": "Не удалось установить {component}:\n{error_msg}"
    },

    "en": {
        # Header & Status
        "app_title": "RPG Maker to Android",
        "app_subtitle": "Standalone RPG Maker MV/MZ to Android APK Converter",
        "env_scanning": "🔍 Scanning environment...",
        "env_ok": "✅ JDK {jdk_ver} | Android SDK OK",
        "env_warning": "⚠️ Environment configuration required",
        "theme_dark": "🌙 Dark",
        "theme_light": "☀️ Light",
        "lang_btn": "🌐 EN",
        
        # Tabs
        "tab_converter": "🚀 Converter",
        "tab_settings": "⚙️ SDK / JDK Settings",
        "tab_logs": "📑 Build Log",

        # Tab 1: Converter Form
        "card1_title": "1. Application Settings & Source Files",
        "lbl_game_folder": "Game Folder (containing index.html):",
        "placeholder_game_folder": "Select www folder containing your game...",
        "btn_browse_folder": "Browse",
        "icon_label": "Icon",
        "btn_change_icon": "Change",
        "lbl_app_name": "App Name (displayed on smartphone screen):",
        "placeholder_app_name": "e.g. My Awesome Game",
        "lbl_pkg_id": "Package Name (Application ID):",
        "placeholder_pkg_id": "com.developer.mygame",
        "lbl_version": "Version:",
        "card2_title": "2. Output Directory for Compiled APK",
        "placeholder_output": "Directory to save compiled APK...",
        "status_ready": "Ready to build. Configure parameters and click 'Build APK'.",
        "btn_build": "🚀 Build APK",
        "btn_building": "⏳ Compiling APK...",
        "btn_cancel": "✕ Cancel",
        "status_cancelling": "Cancelling build...",
        "status_cancelled": "Build cancelled by user.",
        "success_title": "APK Successfully Compiled!",
        "btn_open_folder": "📂 Open Folder",
        "btn_copy_path": "📋 Copy Path",

        # Tab 2: Settings
        "card_env_title": "Developer Tools (Auto-Detection)",
        "btn_rescan": "🔍 Scan for Installed JDK & Android SDK",
        "env_desc": (
            "The program automatically scans Windows Registry, environment variables (JAVA_HOME, ANDROID_HOME), "
            "and standard directories, thoroughly verifying compiler readiness and platform compatibility."
        ),
        "lbl_jdk_select": "Selected Java Development Kit (JDK):",
        "lbl_sdk_select": "Selected Android SDK:",
        "btn_browse": "Browse",
        "jdk_none": "❌ JDK not found (select manually or download below)",
        "sdk_none": "❌ Android SDK not found (select manually or download below)",
        "card_runtime_title": "Standalone Local Environment (Runtime/)",
        "runtime_desc": (
            "If JDK or Android SDK are not installed on your system, you can download official portable "
            "developer tools into an isolated Runtime/ folder next to this application.\n\n"
            "• Installation is completely voluntary;\n"
            "• Downloaded directly from official sources (Google & Eclipse Foundation);\n"
            "• Automated SHA-256 integrity verification;\n"
            "• Windows environment variables and registry are NOT modified."
        ),
        "btn_dl_jdk": "📥 Install Portable OpenJDK 17 LTS",
        "btn_dl_sdk": "📥 Install Portable Android SDK CLI",

        # Tab 3: Logs
        "lbl_logs_title": "Detailed Gradle Compiler Output:",
        "btn_clear_log": "Clear",
        "btn_copy_log": "Copy All",

        # Dialogs & Notifications
        "dialog_select_www": "Select Game Folder (www)",
        "dialog_select_icon": "Select Application Icon",
        "filter_images": "Images (*.png *.jpg *.jpeg *.ico *.bmp)",
        "dialog_select_output": "Select Output Folder for APK",
        "dialog_select_jdk": "Select Installed JDK Directory",
        "dialog_select_sdk": "Select Installed Android SDK Directory",
        "msg_scan_complete_title": "Scan Complete",
        "msg_scan_complete_body": "Environment scan completed!\n\nFound JDK(s): {jdk_count}\nFound Android SDK(s): {sdk_count}",
        "msg_invalid_jdk_title": "Invalid JDK",
        "msg_invalid_jdk_body": "No working JDK found in {path} (missing bin/java.exe or compiler).",
        "msg_invalid_sdk_title": "Invalid SDK",
        "msg_invalid_sdk_body": "No valid Android SDK found in {path} (missing platforms/ or build-tools/).",
        "msg_req_jdk_title": "JDK Required",
        "msg_req_jdk_body": "Compatible JDK (version 17-22) is not selected. Please check 'SDK / JDK Settings' tab.",
        "msg_req_sdk_title": "Android SDK Required",
        "msg_req_sdk_body": "Valid Android SDK is not selected. Please check 'SDK / JDK Settings' tab.",
        "msg_input_error_title": "Input Validation Error",
        "msg_build_success_title": "Success!",
        "msg_build_success_body": "APK successfully built and saved!\n\nFile: {apk_name}\nSize: {apk_size} MB\n\nPath: {apk_path}",
        "msg_build_failed_title": "Build Failed: {stage}",
        "msg_build_failed_body": "{error_message}\n\nCheck 'Build Log' tab for full compiler output.",
        "msg_copied_title": "Copied",
        "msg_copied_path": "Full APK path copied to clipboard!",
        "msg_copied_log": "Build log copied to clipboard!",

        # Download Runtime Confirmation
        "dl_confirm_title": "Runtime Download Confirmation",
        "dl_confirm_component": "Component",
        "dl_confirm_version": "Version",
        "dl_confirm_source": "Official Vendor",
        "dl_confirm_dl_size": "Download Size",
        "dl_confirm_inst_size": "Installed Disk Space",
        "dl_confirm_target": "Install Location",
        "dl_confirm_notes": "The archive will be verified with SHA-256.<br>Windows system settings and environment variables will not be changed.",
        "dl_confirm_question": "Proceed with download?",
        "dl_progress_title": "Downloading & Installing Runtime",
        "dl_connecting": "Connecting to {vendor}...",
        "dl_complete_title": "Installation Finished",
        "dl_complete_body": "{component} successfully installed to:\n{target_dir}\n\nComponent is ready for use!",
        "dl_error_title": "Download Error",
        "dl_error_body": "Failed to install {component}:\n{error_msg}"
    }
}


class Localization:
    """Helper to access translated strings and manage active language."""
    
    def __init__(self, current_lang: str = "ru"):
        self.lang = current_lang if current_lang in STRINGS else "ru"

    def set_language(self, lang: str):
        if lang in STRINGS:
            self.lang = lang

    def t(self, key: str, **kwargs) -> str:
        text = STRINGS.get(self.lang, {}).get(key, STRINGS["en"].get(key, key))
        if kwargs:
            try:
                return text.format(**kwargs)
            except Exception:
                return text
        return text
