"""
Core compilation and project preparation pipeline for converting RPG Maker MV/MZ games to Android APKs.
"""
import os
import re
import sys
import shutil
import subprocess
import time
from typing import Optional, Callable, Dict, Any
from pathlib import Path

from .icon_generator import generate_android_icons
from .environment import is_directory_writable, get_fallback_runtime_dir


class ConversionError(Exception):
    """Custom exception raised when a conversion step fails."""
    def __init__(self, stage: str, message: str, details: str = ""):
        super().__init__(f"[{stage}] {message}")
        self.stage = stage
        self.message = message
        self.details = details


def get_app_base_dir() -> Path:
    """Returns the application base directory whether running from source or frozen binary."""
    if getattr(sys, 'frozen', False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


class GameConverter:
    """
    Manages the complete conversion pipeline from an RPG Maker www folder
    to an Android APK.
    """

    def __init__(self, template_dir: Optional[str] = None, overlay_dir: Optional[str] = None):
        base_dir = get_app_base_dir()
        
        # Look for templates in adjacent folder or inside MEIPASS
        t_dir = None
        if template_dir:
            t_dir = Path(template_dir)
        else:
            candidates = [
                base_dir / "templates" / "rpgmaker_template",
                base_dir / "Templates" / "rpgmaker_template",
            ]
            if hasattr(sys, '_MEIPASS'):
                candidates.append(Path(sys._MEIPASS) / "templates" / "rpgmaker_template")
            for c in candidates:
                if c.is_dir():
                    t_dir = c
                    break
            if not t_dir:
                t_dir = base_dir / "templates" / "rpgmaker_template"

        o_dir = None
        if overlay_dir:
            o_dir = Path(overlay_dir)
        else:
            candidates = [
                base_dir / "templates" / "overlay",
                base_dir / "Templates" / "overlay",
            ]
            if hasattr(sys, '_MEIPASS'):
                candidates.append(Path(sys._MEIPASS) / "templates" / "overlay")
            for c in candidates:
                if c.is_dir():
                    o_dir = c
                    break
            if not o_dir:
                o_dir = base_dir / "templates" / "overlay"

        self.template_dir = t_dir
        self.overlay_dir = o_dir

        # Ensure work and output directories fall back to %LOCALAPPDATA% if base_dir is read-only
        default_work = base_dir / "work"
        if is_directory_writable(default_work):
            self.work_base_dir = default_work
        else:
            self.work_base_dir = get_fallback_runtime_dir().parent / "work"

        default_output = base_dir / "output"
        if is_directory_writable(default_output):
            self.output_base_dir = default_output
        else:
            self.output_base_dir = get_fallback_runtime_dir().parent / "output"

    def validate_inputs(
        self,
        www_dir: str,
        app_name: str,
        package_name: str,
        version_name: str,
        sdk_dir: str,
        java_home: str,
        icon_path: Optional[str] = None,
        output_dir: Optional[str] = None
    ) -> Dict[str, Any]:
        """Validates all required parameters before starting conversion."""
        www_path = Path(www_dir).resolve()
        if not www_path.is_dir():
            raise ConversionError("Валидация", f"Папка игры не найдена: {www_dir}")
        if not (www_path / "index.html").is_file():
            raise ConversionError("Валидация", f"В папке игры отсутствует обязательный файл index.html: {www_dir}")

        if not app_name.strip():
            raise ConversionError("Валидация", "Название игры не может быть пустым.")

        # Android package name format validation: letters, numbers, underscores, at least one dot
        pkg_pattern = r'^[a-zA-Z][a-zA-Z0-9_]*(\.[a-zA-Z][a-zA-Z0-9_]*)+$'
        if not re.match(pkg_pattern, package_name):
            raise ConversionError(
                "Валидация",
                f"Некорректное имя пакета: '{package_name}'. Пример корректного имени: com.mycompany.mygame"
            )

        if not version_name.strip():
            raise ConversionError("Валидация", "Версия игры не может быть пустой.")

        sdk_path = Path(sdk_dir).resolve()
        if not sdk_path.is_dir():
            raise ConversionError("Валидация", f"Каталог Android SDK не найден: {sdk_dir}")
        if not ((sdk_path / "platforms").is_dir() or (sdk_path / "platform-tools").is_dir()):
            raise ConversionError("Валидация", f"Каталог не похож на валидный Android SDK: {sdk_dir}")

        jh_path = Path(java_home).resolve()
        java_exe = jh_path / "bin" / ("java.exe" if os.name == "nt" else "java")
        if not java_exe.is_file():
            raise ConversionError("Валидация", f"Java не найдена в указанном JDK: {java_exe}")

        if icon_path:
            icon_p = Path(icon_path).resolve()
            if not icon_p.is_file():
                raise ConversionError("Валидация", f"Указанный файл иконки не найден: {icon_path}")

        out_path = Path(output_dir or self.output_base_dir).resolve()
        out_path.mkdir(parents=True, exist_ok=True)

        return {
            "www_dir": str(www_path),
            "app_name": app_name.strip(),
            "package_name": package_name.strip(),
            "version_name": version_name.strip(),
            "sdk_dir": str(sdk_path),
            "java_home": str(jh_path),
            "icon_path": str(Path(icon_path).resolve()) if icon_path else None,
            "output_dir": str(out_path)
        }

    def convert(
        self,
        www_dir: str,
        app_name: str,
        package_name: str,
        version_code: int = 1,
        version_name: str = "1.0.0",
        icon_path: Optional[str] = None,
        output_dir: Optional[str] = None,
        sdk_dir: Optional[str] = None,
        java_home: Optional[str] = None,
        clean_after: bool = False,
        progress_callback: Optional[Callable[[str, str, Optional[int]], None]] = None,
        log_callback: Optional[Callable[[str], None]] = None,
        cancel_check: Optional[Callable[[], bool]] = None
    ) -> Dict[str, Any]:
        """
        Executes the full conversion process:
        1. Validates inputs
        2. Clones template into an isolated work workspace
        3. Copies www and applies gamepad and audio patches
        4. Applies app identity, package name, version, and icons
        5. Runs Gradle build
        6. Extracts and verifies final APK
        """
        def notify(stage: str, msg: str, pct: Optional[int] = None):
            if progress_callback:
                progress_callback(stage, msg, pct)

        def log(msg: str):
            if log_callback:
                log_callback(msg)

        def check_abort():
            if cancel_check and cancel_check():
                raise ConversionError("Отмена", "Сборка отменена пользователем.")

        # 1. Validation
        notify("Проверка данных", "Проверка входных параметров и доступности файлов...", 5)
        check_abort()
        params = self.validate_inputs(
            www_dir=www_dir,
            app_name=app_name,
            package_name=package_name,
            version_name=version_name,
            sdk_dir=sdk_dir or "",
            java_home=java_home or "",
            icon_path=icon_path,
            output_dir=output_dir
        )

        # 2. Workspace Preparation
        check_abort()
        notify("Подготовка проекта", "Создание изолированной рабочей копии проекта...", 15)
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        safe_name = re.sub(r'[^a-zA-Z0-9_-]', '_', params["package_name"])
        work_dir = self.work_base_dir / f"build_{safe_name}_{timestamp}"
        work_dir.mkdir(parents=True, exist_ok=True)
        log(f"Создан рабочий каталог: {work_dir}")

        try:
            # Copy template to work_dir
            check_abort()
            shutil.copytree(str(self.template_dir), str(work_dir), dirs_exist_ok=True)
            log("Шаблон успешно скопирован.")

            # 3. Game Assets Copy & Patches
            check_abort()
            notify("Копирование ассетов", "Перенос файлов игры и внедрение сенсорного управления...", 30)
            target_www = work_dir / "game_assets" / "src" / "main" / "assets" / "www"
            target_www.mkdir(parents=True, exist_ok=True)
            
            # Copy all game files
            self._copy_tree_robust(params["www_dir"], str(target_www), log)
            log("Файлы игры www успешно перенесены.")

            # Inject Gamepad Overlay & Audio Patch
            self._inject_gamepad_and_patches(target_www, log)

            # 4. Identity & Configuration
            notify("Настройка приложения", "Применение названия, ID пакета, версии и иконки...", 45)
            self._apply_identity_and_config(
                work_dir=work_dir,
                app_name=params["app_name"],
                package_name=params["package_name"],
                version_code=version_code,
                version_name=params["version_name"],
                sdk_dir=params["sdk_dir"],
                icon_path=params["icon_path"],
                log=log
            )

            check_abort()
            # 5. Gradle Compilation
            notify("Компиляция", "Запуск сборки Gradle (компиляция ресурсов, dexing, packaging)...", 60)
            log_file_path = work_dir / "build.log"
            self._run_gradle_build(
                work_dir=work_dir,
                java_home=params["java_home"],
                log_file_path=log_file_path,
                notify=notify,
                log=log,
                cancel_check=cancel_check
            )

            # 6. Extract Final APK
            notify("Финализация", "Поиск и сохранение готового APK...", 95)
            apk_source_dir = work_dir / "app" / "build" / "outputs" / "apk" / "debug"
            apks = list(apk_source_dir.glob("*.apk"))
            if not apks:
                raise ConversionError("Финализация", "Сборка завершилась, но итоговый APK-файл не найден.")
            
            source_apk = apks[0]
            clean_app_title = re.sub(r'[\\/*?:"<>| ]', '_', params["app_name"])
            final_apk_name = f"{clean_app_title}_v{params['version_name']}.apk"
            final_apk_path = Path(params["output_dir"]) / final_apk_name
            shutil.copy2(str(source_apk), str(final_apk_path))
            
            apk_size_bytes = final_apk_path.stat().st_size
            apk_size_mb = round(apk_size_bytes / (1024 * 1024), 2)
            log(f"Готовый APK сохранён: {final_apk_path} ({apk_size_mb} MB)")

            notify("Успех", f"Сборка успешно завершена! APK: {final_apk_name}", 100)

            # Clean workspace if requested
            if clean_after:
                shutil.rmtree(str(work_dir), ignore_errors=True)

            return {
                "success": True,
                "apk_name": final_apk_name,
                "apk_path": str(final_apk_path),
                "apk_size_mb": apk_size_mb,
                "apk_size_bytes": apk_size_bytes,
                "log_file": str(log_file_path) if log_file_path.exists() else None
            }

        except Exception as e:
            if not isinstance(e, ConversionError):
                e = ConversionError("Ошибка сборки", str(e))
            log(f"Критическая ошибка: {e}")
            raise e

    def _copy_tree_robust(self, src: str, dst: str, log: Callable[[str], None]):
        """Copies directory tree with proper handling for Windows permissions and paths."""
        src_path = Path(src)
        dst_path = Path(dst)
        for item in src_path.rglob("*"):
            rel_path = item.relative_to(src_path)
            target = dst_path / rel_path
            if item.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(str(item), str(target))

    def _inject_gamepad_and_patches(self, target_www: Path, log: Callable[[str], None]):
        """Injects gamepad vector overlay and forces .ogg audio resolution."""
        js_dir = target_www / "js"
        js_dir.mkdir(parents=True, exist_ok=True)

        # 1. Copy gamepad.js and gamepad.css from overlay directory
        gamepad_js = self.overlay_dir / "gamepad.js"
        gamepad_css = self.overlay_dir / "gamepad.css"
        if gamepad_js.is_file():
            shutil.copy2(str(gamepad_js), str(js_dir / "gamepad.js"))
        if gamepad_css.is_file():
            shutil.copy2(str(gamepad_css), str(js_dir / "gamepad.css"))
        log("Сенсорный оверлей скопирован.")

        # 2. Inject gamepad references and viewport-fit into index.html if not already present
        index_html_path = target_www / "index.html"
        if index_html_path.is_file():
            try:
                html_text = index_html_path.read_text(encoding="utf-8", errors="ignore")
                modified = False

                if "viewport-fit=cover" not in html_text:
                    if re.search(r'<meta\s+name=["\']viewport["\']', html_text, re.IGNORECASE):
                        html_text = re.sub(
                            r'(<meta\s+name=["\']viewport["\']\s+content=["\'][^"\']*?)(["\'])',
                            r'\1, viewport-fit=cover\2',
                            html_text,
                            flags=re.IGNORECASE
                        )
                        modified = True

                if "gamepad.css" not in html_text:
                    if "</head>" in html_text:
                        html_text = html_text.replace(
                            "</head>",
                            '    <link rel="stylesheet" type="text/css" href="js/gamepad.css">\n</head>'
                        )
                        modified = True

                if "gamepad.js" not in html_text:
                    if "</body>" in html_text:
                        html_text = html_text.replace(
                            "</body>",
                            '    <script type="text/javascript" src="js/gamepad.js"></script>\n</body>'
                        )
                        modified = True

                if modified:
                    index_html_path.write_text(html_text, encoding="utf-8")
                    log("Ссылки на сенсорное управление внедрены в index.html.")
            except Exception as e:
                log(f"Предупреждение: не удалось изменить index.html: {e}")

        # 3. Patch AudioManager.audioFileExt for both RPG Maker MV (rpg_managers.js) and MZ (rmmz_managers.js)
        override_code = (
            "\n\n// [AUTO-PATCH] Universal Android Audio Fix for RPG Maker MV & MZ\n"
            "if (typeof AudioManager !== 'undefined') {\n"
            "    AudioManager.audioFileExt = function() {\n"
            "        return '.ogg';\n"
            "    };\n"
            "}\n"
        )

        for mgr_filename in ["rpg_managers.js", "rmmz_managers.js"]:
            mgr_path = js_dir / mgr_filename
            if mgr_path.is_file():
                try:
                    managers_text = mgr_path.read_text(encoding="utf-8", errors="ignore")
                    pattern = r'AudioManager\.audioFileExt\s*=\s*function\s*\(\)\s*\{[^}]*return\s*[\'"][^\'"]*[\'"];?\s*\}'
                    if re.search(pattern, managers_text):
                        managers_text = re.sub(pattern, "AudioManager.audioFileExt = function() { return '.ogg'; }", managers_text, count=1)
                    
                    if "AUTO-PATCH" not in managers_text:
                        managers_text += override_code

                    mgr_path.write_text(managers_text, encoding="utf-8")
                    log(f"Патч аудио AudioManager (.ogg/.rpgmvo) успешно применён к {mgr_filename}.")
                except Exception as e:
                    log(f"Предупреждение: не удалось пропатчить {mgr_filename}: {e}")

    def _apply_identity_and_config(
        self,
        work_dir: Path,
        app_name: str,
        package_name: str,
        version_code: int,
        version_name: str,
        sdk_dir: str,
        icon_path: Optional[str],
        log: Callable[[str], None]
    ):
        """Applies package name, app title, version, icons, and generates local.properties."""
        # 1. Generate local.properties with escaped backslashes for SDK
        sdk_escaped = sdk_dir.replace("\\", "\\\\").replace(":", "\\:")
        local_prop_path = work_dir / "local.properties"
        local_prop_path.write_text(f"sdk.dir={sdk_escaped}\n", encoding="utf-8")
        log(f"Создан local.properties с sdk.dir: {sdk_dir}")

        # 2. Update app/build.gradle.kts
        build_gradle_path = work_dir / "app" / "build.gradle.kts"
        if not build_gradle_path.is_file():
            raise ConversionError("Конфигурация", "Файл app/build.gradle.kts не найден в шаблоне.")

        gradle_text = build_gradle_path.read_text(encoding="utf-8")

        # Escape string values for Kotlin DSL
        clean_app_name = app_name.replace('\\', '\\\\').replace('"', '\\"')
        clean_version_name = version_name.replace('\\', '\\\\').replace('"', '\\"')

        # Replace applicationId
        gradle_text = re.sub(
            r'applicationId\s*=\s*"[^"]*"',
            f'applicationId = "{package_name}"',
            gradle_text
        )
        # Replace app_name resValue
        gradle_text = re.sub(
            r'resValue\("string",\s*"app_name",\s*"[^"]*"\)',
            f'resValue("string", "app_name", "{clean_app_name}")',
            gradle_text
        )
        # Replace versionCode
        gradle_text = re.sub(
            r'versionCode\s*=\s*\d+',
            f'versionCode = {version_code}',
            gradle_text
        )
        # Replace versionName
        gradle_text = re.sub(
            r'versionName\s*=\s*"[^"]*"',
            f'versionName = "{clean_version_name}"',
            gradle_text
        )

        build_gradle_path.write_text(gradle_text, encoding="utf-8")
        log(f"Конфигурация Gradle обновлена: id={package_name}, name={app_name}, v={version_name}")

        # 3. Generate Android Icons
        res_dir = str(work_dir / "app" / "src" / "main" / "res")
        if icon_path and os.path.exists(icon_path):
            try:
                generate_android_icons(icon_path, res_dir)
                log(f"Иконки сгенерированы из файла: {icon_path}")
            except Exception as e:
                log(f"Предупреждение: ошибка генерации иконки ({e}), используется дефолтная.")

    def _run_gradle_build(
        self,
        work_dir: Path,
        java_home: str,
        log_file_path: Path,
        notify: Callable[[str, str, Optional[int]], None],
        log: Callable[[str], None],
        cancel_check: Optional[Callable[[], bool]] = None
    ):
        """Executes gradlew.bat with real-time log capturing, cancel checking, and stage reporting."""
        cmd = ["cmd.exe", "/c", "gradlew.bat", "assembleDebug", "--no-daemon"]
        env = os.environ.copy()
        env["JAVA_HOME"] = java_home
        env["PATH"] = str(Path(java_home) / "bin") + os.pathsep + env.get("PATH", "")

        log("Запуск процесса сборки Gradle...")
        start_time = time.time()

        with open(log_file_path, "w", encoding="utf-8", errors="replace") as log_file:
            process = subprocess.Popen(
                cmd,
                cwd=str(work_dir),
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1
            )

            # Track key Gradle tasks for user progress updates
            for line in process.stdout:
                if cancel_check and cancel_check():
                    process.terminate()
                    try:
                        process.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        process.kill()
                    log("Сборка отменена пользователем.")
                    raise ConversionError("Отмена", "Сборка была прервана пользователем.")

                line_str = line.strip()
                if not line_str:
                    continue
                log_file.write(line)
                log_file.flush()

                # Report progress on major task milestones
                if "> Task :app:preBuild" in line_str:
                    notify("Компиляция", "Инициализация сборки...", 65)
                elif "> Task :app:mergeDebugAssets" in line_str:
                    notify("Компиляция", "Упаковка игровых ресурсов...", 70)
                elif "> Task :app:compileDebugKotlin" in line_str:
                    notify("Компиляция", "Компиляция Kotlin-кода...", 80)
                elif "> Task :app:dexBuilderDebug" in line_str:
                    notify("Компиляция", "Конвертация байткода (Dexing)...", 85)
                elif "> Task :app:packageDebug" in line_str:
                    notify("Компиляция", "Финальная упаковка APK...", 90)

                log(line_str)

            process.wait()
            elapsed = round(time.time() - start_time, 1)

            if process.returncode != 0:
                raise ConversionError(
                    "Компиляция",
                    f"Gradle завершился с ошибкой (код возврата {process.returncode}). Время сборки: {elapsed}с.",
                    details=f"Полный лог сохранён в {log_file_path}"
                )

            log(f"Сборка Gradle успешно завершена за {elapsed}с.")
