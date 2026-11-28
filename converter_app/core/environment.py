"""
Environment Manager for JDK and Android SDK.
Detects, validates, and manages local and system installations without modifying Windows global settings.
"""
import os
import re
import sys
import json
import shutil
import urllib.request
import hashlib
import zipfile
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Dict, Any, Callable

if sys.platform == "win32":
    import winreg
else:
    winreg = None


@dataclass
class ToolInfo:
    """Represents a detected JDK or Android SDK installation."""
    tool_type: str            # 'JDK' or 'SDK'
    name: str                 # Display name (e.g. "Eclipse Adoptium JDK 17", "Android Studio JBR 17")
    path: str                 # Absolute path
    version: str              # Version string (e.g. "17.0.10", "API 34, 35")
    is_valid: bool            # True if all required binaries and components are verified
    status_text: str          # Descriptive status (e.g. "Полностью совместим", "Не найден javac")
    is_recommended: bool = False
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DownloadablePackage:
    """Metadata for official portable developer packages."""
    component_name: str
    version: str
    source_vendor: str
    url: str
    sha256: str
    archive_size_mb: float
    installed_size_mb: float
    description: str


OFFICIAL_PACKAGES = {
    "JDK17": DownloadablePackage(
        component_name="Eclipse Adoptium Temurin OpenJDK 17 (LTS)",
        version="17.0.13+11",
        source_vendor="Eclipse Foundation (Adoptium)",
        url="https://github.com/adoptium/temurin17-binaries/releases/download/jdk-17.0.13%2B11/OpenJDK17U-jdk_x64_windows_hotspot_17.0.13_11.zip",
        sha256="74972cb7c29e24696144574978fa4209581c70e06ae3415efd54c0db72186847",
        archive_size_mb=174.5,
        installed_size_mb=320.0,
        description="Официальный стабильный JDK 17 LTS для сборки Android проектов на базе Gradle."
    ),
    "SDK_CMDTOOLS": DownloadablePackage(
        component_name="Android SDK Command-Line Tools",
        version="11076708",
        source_vendor="Google (Official Android Developer Repository)",
        url="https://dl.google.com/android/repository/commandlinetools-win-11076708_latest.zip",
        sha256="2d2d50b32f5f16b3d61a90e07d14281d30089605d37d286f05a30a584f44c707",
        archive_size_mb=148.0,
        installed_size_mb=280.0,
        description="Официальные консольные инструменты Google для управления Android SDK и платформами."
    )
}


def get_app_base_dir() -> Path:
    """Returns the application base directory whether running from source or frozen binary."""
    if getattr(sys, 'frozen', False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def get_fallback_runtime_dir() -> Path:
    """Returns the fallback runtime directory in %LOCALAPPDATA% for protected environments."""
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        return Path(local_app_data) / "RPG_Maker_Android_Converter" / "Runtime"
    return Path.home() / "AppData" / "Local" / "RPG_Maker_Android_Converter" / "Runtime"


def is_directory_writable(dir_path: Path) -> bool:
    """Checks whether the given directory is writable, attempting to create it if necessary."""
    try:
        dir_path.mkdir(parents=True, exist_ok=True)
        test_file = dir_path / f".write_test_{os.getpid()}.tmp"
        try:
            with open(test_file, "w") as f:
                f.write("test")
            test_file.unlink(missing_ok=True)
            return True
        except (OSError, PermissionError):
            return False
    except (OSError, PermissionError):
        return False


class EnvironmentManager:
    """Detects, inspects, and manages developer environments for the converter."""

    def __init__(self, runtime_dir: Optional[str] = None):
        base_dir = get_app_base_dir()
        if runtime_dir:
            self.runtime_dir = Path(runtime_dir)
        else:
            default_runtime = base_dir / "Runtime"
            if is_directory_writable(default_runtime):
                self.runtime_dir = default_runtime
            else:
                self.runtime_dir = get_fallback_runtime_dir()

        self.local_jdk_dir = self.runtime_dir / "JDK"
        self.local_sdk_dir = self.runtime_dir / "AndroidSDK"

    def get_writable_runtime_dir(self) -> Path:
        """Returns runtime_dir if writable, otherwise falls back to %LOCALAPPDATA%."""
        if is_directory_writable(self.runtime_dir):
            return self.runtime_dir
        fallback = get_fallback_runtime_dir()
        fallback.mkdir(parents=True, exist_ok=True)
        return fallback

    # =========================================================================
    # Configuration Persistence
    # =========================================================================

    def get_config_path(self) -> Path:
        """Returns path to config.json, falling back to %LOCALAPPDATA% if base_dir is read-only."""
        base_dir = get_app_base_dir()
        base_cfg = base_dir / "config.json"
        if base_cfg.is_file():
            if os.access(base_cfg, os.W_OK):
                return base_cfg
        elif is_directory_writable(base_dir):
            return base_cfg

        fallback_dir = get_fallback_runtime_dir().parent
        fallback_dir.mkdir(parents=True, exist_ok=True)
        return fallback_dir / "config.json"

    def load_config(self) -> Dict[str, Any]:
        """Loads persistent user configuration from config.json."""
        base_dir = get_app_base_dir()
        base_cfg = base_dir / "config.json"
        fallback_cfg = get_fallback_runtime_dir().parent / "config.json"

        for cfg_path in [base_cfg, fallback_cfg]:
            if cfg_path.is_file():
                try:
                    return json.loads(cfg_path.read_text(encoding="utf-8"))
                except Exception:
                    pass
        return {}

    def save_config(self, updates: Dict[str, Any]) -> None:
        """Saves persistent configuration to config.json without overwriting unspecified keys."""
        cfg_path = self.get_config_path()
        try:
            current = self.load_config()
            current.update(updates)
            cfg_path.write_text(json.dumps(current, indent=2, ensure_ascii=False), encoding="utf-8")
        except Exception as e:
            print(f"Warning: Failed to save config.json: {e}")

    # =========================================================================
    # JDK Detection & Validation
    # =========================================================================

    def detect_all_jdks(self) -> List[ToolInfo]:
        """
        Scans system locations, environment variables, registry, and Runtime/
        for working JDK installations.
        """
        found_paths = set()
        results: List[ToolInfo] = []

        candidate_dirs: List[Path] = []

        # 1. Local Runtime folders (active runtime, base app runtime, and %LOCALAPPDATA% fallback)
        runtime_jdk_dirs = [self.local_jdk_dir]
        base_jdk = get_app_base_dir() / "Runtime" / "JDK"
        if base_jdk not in runtime_jdk_dirs:
            runtime_jdk_dirs.append(base_jdk)
        fallback_jdk = get_fallback_runtime_dir() / "JDK"
        if fallback_jdk not in runtime_jdk_dirs:
            runtime_jdk_dirs.append(fallback_jdk)

        for jdk_root in runtime_jdk_dirs:
            if jdk_root.is_dir():
                candidate_dirs.append(jdk_root)
                for sub in jdk_root.iterdir():
                    if sub.is_dir() and (sub / "bin" / ("java.exe" if os.name == "nt" else "java")).is_file():
                        candidate_dirs.append(sub)

        # 2. Environment variables
        for var in ["JAVA_HOME", "JDK_HOME"]:
            val = os.environ.get(var)
            if val and os.path.isdir(val):
                candidate_dirs.append(Path(val))

        # 3. Standard Windows directories
        search_roots = [
            Path(r"C:\Program Files\Android"),
            Path(r"C:\Program Files\Java"),
            Path(r"C:\Program Files\Eclipse Adoptium"),
            Path(r"C:\Program Files\Microsoft"),
            Path(r"C:\Program Files\BellSoft"),
            Path(r"C:\Program Files\Amazon Corretto"),
            Path(r"C:\Program Files\Zulu"),
            Path(os.path.expanduser(r"~\AppData\Local\Programs\Eclipse Adoptium")),
        ]

        for root in search_roots:
            if not root.is_dir():
                continue
            # Look at immediate subdirectories and Studio jbr subdirectories
            for entry in root.glob("*"):
                if entry.is_dir():
                    candidate_dirs.append(entry)
                    # Check Android Studio jbr
                    jbr = entry / "jbr"
                    if jbr.is_dir():
                        candidate_dirs.append(jbr)

        # 4. Windows Registry Scan (if on Windows)
        if winreg:
            self._scan_registry_jdks(candidate_dirs)

        # Validate each unique candidate
        for p in candidate_dirs:
            norm_path = str(p.resolve())
            if norm_path in found_paths:
                continue
            found_paths.add(norm_path)

            info = self.validate_jdk(norm_path)
            if info:
                results.append(info)

        # Sort: Recommended first, then valid, then newer versions
        results.sort(key=lambda x: (x.is_recommended, x.is_valid, x.version), reverse=True)
        return results

    def validate_jdk(self, path_str: str) -> Optional[ToolInfo]:
        """
        Thoroughly validates a JDK path: checks binaries, compiler,
        reads release file and verifies version compatibility.
        """
        p = Path(path_str)
        if not p.is_dir():
            return None

        java_bin = p / "bin" / ("java.exe" if os.name == "nt" else "java")
        javac_bin = p / "bin" / ("javac.exe" if os.name == "nt" else "javac")
        release_file = p / "release"

        if not java_bin.is_file():
            return None

        # Inspect release file for vendor and exact version
        version = "Unknown"
        vendor = "Unknown Vendor"
        major_version = 0

        if release_file.is_file():
            try:
                content = release_file.read_text(encoding="utf-8", errors="ignore")
                m_ver = re.search(r'JAVA_VERSION="([^"]+)"', content)
                if m_ver:
                    version = m_ver.group(1)
                m_vendor = re.search(r'IMPLEMENTOR="([^"]+)"', content)
                if m_vendor:
                    vendor = m_vendor.group(1)
            except Exception:
                pass

        # If release file wasn't present, try running java -version
        if version == "Unknown":
            try:
                output = subprocess.check_output(
                    [str(java_bin), "-version"],
                    stderr=subprocess.STDOUT,
                    text=True,
                    timeout=3
                )
                m = re.search(r'version "([^"]+)"', output)
                if m:
                    version = m.group(1)
            except Exception:
                pass

        # Parse major version number
        m_major = re.search(r'^(\d+)', version)
        if m_major:
            try:
                major_version = int(m_major.group(1))
            except ValueError:
                major_version = 0

        # Determine display name
        display_name = f"{vendor} Java {version}"
        if "Android Studio" in str(p) or "jbr" in str(p).lower():
            display_name = f"Android Studio JBR (Java {version})"
        elif "Adoptium" in str(p) or "Temurin" in str(p):
            display_name = f"Eclipse Temurin JDK {version}"
        elif "Runtime" in str(p):
            display_name = f"Автономный Runtime JDK ({version})"

        # Check compatibility with Android Gradle Plugin 8.4 and Gradle 8.7
        # AGP 8.4 requires Java 17+. Java 17 to 22 works. Java 25 throws UnsupportedVersion in Gradle 8.7.
        is_valid = True
        is_recommended = False
        status_text = "Готов к использованию"

        if not javac_bin.is_file():
            # In JBR / modular runtimes, javac might be in jmods or bundled
            if not (p / "jmods").is_dir():
                is_valid = False
                status_text = "Отсутствует компилятор javac"

        if major_version == 17:
            is_recommended = True
            status_text = "Идеально совместим (LTS 17)"
        elif 18 <= major_version <= 22:
            status_text = f"Совместим (Java {major_version})"
        elif major_version > 22:
            is_valid = False
            status_text = f"Слишком новая версия (Java {major_version}) — Gradle 8.7 требует JDK 17-22"
        elif 0 < major_version < 17:
            is_valid = False
            status_text = f"Устаревшая версия (Java {major_version}) — требуется JDK 17+"

        return ToolInfo(
            tool_type="JDK",
            name=display_name,
            path=str(p.resolve()),
            version=version,
            is_valid=is_valid,
            status_text=status_text,
            is_recommended=is_recommended,
            details={
                "has_javac": javac_bin.is_file(),
                "major_version": major_version,
                "vendor": vendor
            }
        )

    def _scan_registry_jdks(self, candidates: List[Path]):
        """Helper to scan Windows Registry for installed Java SDKs."""
        reg_keys = [
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\JavaSoft\Java Development Kit"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\JavaSoft\JDK"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Eclipse Adoptium\JDK"),
        ]
        for hkey, subkey in reg_keys:
            try:
                with winreg.OpenKey(hkey, subkey) as key:
                    num_subkeys = winreg.QueryInfoKey(key)[0]
                    for i in range(num_subkeys):
                        ver_name = winreg.EnumKey(key, i)
                        with winreg.OpenKey(key, ver_name) as ver_key:
                            try:
                                path_val, _ = winreg.QueryValueEx(ver_key, "JavaHome")
                                if path_val and os.path.isdir(path_val):
                                    candidates.append(Path(path_val))
                            except FileNotFoundError:
                                pass
            except FileNotFoundError:
                pass
            except Exception:
                pass

    # =========================================================================
    # Android SDK Detection & Validation
    # =========================================================================

    def detect_all_sdks(self) -> List[ToolInfo]:
        """
        Scans standard directories, environment variables, and Runtime/
        for working Android SDK installations.
        """
        found_paths = set()
        results: List[ToolInfo] = []
        candidate_dirs: List[Path] = []

        # 1. Local Runtime directories (active runtime, base app runtime, and %LOCALAPPDATA% fallback)
        runtime_sdk_dirs = [self.local_sdk_dir]
        base_sdk = get_app_base_dir() / "Runtime" / "AndroidSDK"
        if base_sdk not in runtime_sdk_dirs:
            runtime_sdk_dirs.append(base_sdk)
        fallback_sdk = get_fallback_runtime_dir() / "AndroidSDK"
        if fallback_sdk not in runtime_sdk_dirs:
            runtime_sdk_dirs.append(fallback_sdk)

        for sdk_root in runtime_sdk_dirs:
            if sdk_root.is_dir():
                candidate_dirs.append(sdk_root)

        # 2. Environment variables
        for var in ["ANDROID_HOME", "ANDROID_SDK_ROOT"]:
            val = os.environ.get(var)
            if val and os.path.isdir(val):
                candidate_dirs.append(Path(val))

        # 3. Standard Windows SDK directories
        username = os.environ.get("USERNAME", "")
        local_app_data = os.environ.get("LOCALAPPDATA", "")
        std_dirs = [
            Path(os.path.expanduser(r"~\AppData\Local\Android\Sdk")),
            Path(r"C:\Android\Sdk"),
        ]
        if local_app_data:
            std_dirs.append(Path(local_app_data) / "Android" / "Sdk")
        if username:
            std_dirs.append(Path(f"C:\\Users\\{username}\\AppData\\Local\\Android\\Sdk"))

        for d in std_dirs:
            if d.is_dir():
                candidate_dirs.append(d)

        # Validate candidates
        for p in candidate_dirs:
            norm_path = str(p.resolve())
            if norm_path in found_paths:
                continue
            found_paths.add(norm_path)

            info = self.validate_sdk(norm_path)
            if info:
                results.append(info)

        results.sort(key=lambda x: (x.is_recommended, x.is_valid, len(x.details.get("platforms", []))), reverse=True)
        return results

    def validate_sdk(self, path_str: str) -> Optional[ToolInfo]:
        """
        Thoroughly validates an Android SDK path: checks for platforms,
        build-tools, and platform-tools components.
        """
        p = Path(path_str)
        if not p.is_dir():
            return None

        platforms_dir = p / "platforms"
        build_tools_dir = p / "build-tools"
        platform_tools_dir = p / "platform-tools"
        cmdline_dir = p / "cmdline-tools"

        # Not an Android SDK if neither platforms, platform-tools, nor cmdline-tools exists
        if not (platforms_dir.is_dir() or platform_tools_dir.is_dir() or cmdline_dir.is_dir()):
            return None

        # Inspect installed platforms (e.g. android-34, android-35)
        platforms: List[str] = []
        if platforms_dir.is_dir():
            for item in platforms_dir.iterdir():
                if item.is_dir() and item.name.startswith("android-"):
                    platforms.append(item.name)
            platforms.sort(key=lambda x: [int(c) if c.isdigit() else c for c in re.split(r'(\d+)', x)])

        # Inspect installed build-tools (e.g. 34.0.0, 35.0.1)
        build_tools: List[str] = []
        if build_tools_dir.is_dir():
            for item in build_tools_dir.iterdir():
                if item.is_dir():
                    build_tools.append(item.name)
            build_tools.sort(reverse=True)

        # Check validity and compatibility
        has_required_platform = any("android-34" in p for p in platforms) or any("android-35" in p for p in platforms) or any("android-37" in p for p in platforms)
        is_valid = len(platforms) > 0 and len(build_tools) > 0
        is_recommended = has_required_platform and is_valid

        display_name = "Android SDK"
        if "Runtime" in str(p):
            display_name = "Автономный Android SDK (Runtime/)"
        elif str(p) == str(Path(os.path.expanduser(r"~\AppData\Local\Android\Sdk")).resolve()):
            display_name = "Стандартный Android SDK (Пользовательский)"

        status_text = "Готов к использованию"
        if not platforms:
            if cmdline_dir.is_dir():
                status_text = "Установлены консольные инструменты (cmdline-tools), требуется загрузка платформ"
            else:
                status_text = "Нет установленных платформ (platforms/)"
            is_valid = False
        elif not build_tools:
            status_text = "Нет инструментов сборки (build-tools/)"
            is_valid = False
        elif is_recommended:
            status_text = f"Совместим (найдено платформ: {len(platforms)}, build-tools: {len(build_tools)})"

        summary_ver = f"{platforms[-1]}" if platforms else "Нет платформ"
        if len(platforms) > 1:
            summary_ver += f" (всего {len(platforms)})"

        return ToolInfo(
            tool_type="SDK",
            name=display_name,
            path=str(p.resolve()),
            version=summary_ver,
            is_valid=is_valid,
            status_text=status_text,
            is_recommended=is_recommended,
            details={
                "platforms": platforms,
                "build_tools": build_tools,
                "has_adb": (platform_tools_dir / "adb.exe").is_file() if os.name == "nt" else False
            }
        )

    # =========================================================================
    # Standalone Runtime Downloader (Voluntary, Local, Zero Global Side Effects)
    # =========================================================================

    def get_download_package_info(self, package_key: str) -> Optional[DownloadablePackage]:
        """Returns metadata for an official downloadable package."""
        return OFFICIAL_PACKAGES.get(package_key)

    def download_and_install_package(
        self,
        package_key: str,
        progress_callback: Optional[Callable[[str, int], None]] = None,
        cancel_check: Optional[Callable[[], bool]] = None
    ) -> str:
        """
        Safely downloads an official portable package, verifies SHA256,
        and unpacks it into the local Runtime/ folder.
        Never touches system PATH, registry, or Windows global variables.
        """
        pkg = OFFICIAL_PACKAGES.get(package_key)
        if not pkg:
            raise ValueError(f"Неизвестный пакет для загрузки: {package_key}")

        # Redirect to fallback Runtime if base directory is protected (e.g. Program Files)
        target_runtime = self.get_writable_runtime_dir()
        self.runtime_dir = target_runtime
        self.local_jdk_dir = self.runtime_dir / "JDK"
        self.local_sdk_dir = self.runtime_dir / "AndroidSDK"

        self.runtime_dir.mkdir(parents=True, exist_ok=True)
        temp_zip = self.runtime_dir / f"download_{package_key}.tmp"

        def notify(msg: str, pct: int):
            if progress_callback:
                progress_callback(msg, pct)

        # 1. Download with real-time progress
        notify(f"Загрузка {pkg.component_name} ({pkg.archive_size_mb} MB)...", 5)

        req = urllib.request.Request(
            pkg.url,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) RPGMaker-Android-Converter/1.0"}
        )

        hasher = hashlib.sha256()
        with urllib.request.urlopen(req) as response, open(temp_zip, "wb") as out_file:
            total_size = int(response.headers.get("content-length", 0))
            downloaded = 0
            block_size = 64 * 1024

            while True:
                if cancel_check and cancel_check():
                    out_file.close()
                    temp_zip.unlink(missing_ok=True)
                    raise InterruptedError("Загрузка отменена пользователем.")

                buffer = response.read(block_size)
                if not buffer:
                    break

                downloaded += len(buffer)
                out_file.write(buffer)
                hasher.update(buffer)

                if total_size > 0:
                    pct = 5 + int((downloaded / total_size) * 70)
                    notify(f"Загрузка: {round(downloaded / (1024*1024), 1)} / {pkg.archive_size_mb} MB", pct)

        # 2. SHA256 Integrity Verification
        notify("Проверка контрольной суммы SHA256...", 80)
        computed_sha = hasher.hexdigest().lower()
        if computed_sha != pkg.sha256.lower():
            temp_zip.unlink(missing_ok=True)
            raise ValueError(
                f"Ошибка целостности файла! SHA256 не совпадает.\nОжидался: {pkg.sha256}\nПолучен: {computed_sha}"
            )

        # 3. Safe Extraction
        notify(f"Распаковка в Runtime/...", 85)
        target_dir = self.local_jdk_dir if package_key.startswith("JDK") else self.local_sdk_dir
        target_dir.mkdir(parents=True, exist_ok=True)

        if package_key == "SDK_CMDTOOLS":
            # For Android cmdline-tools, Google requires placing them inside cmdline-tools/latest/
            latest_dir = target_dir / "cmdline-tools" / "latest"
            latest_dir.mkdir(parents=True, exist_ok=True)

            temp_extract = target_dir / "_temp_extract"
            if temp_extract.exists():
                shutil.rmtree(str(temp_extract), ignore_errors=True)
            
            with zipfile.ZipFile(temp_zip, "r") as zip_ref:
                zip_ref.extractall(temp_extract)

            # Move contents of unzipped cmdline-tools into cmdline-tools/latest
            src_cmdline = temp_extract / "cmdline-tools"
            if src_cmdline.is_dir():
                for item in src_cmdline.iterdir():
                    dest = latest_dir / item.name
                    if dest.exists():
                        if dest.is_dir():
                            shutil.rmtree(str(dest), ignore_errors=True)
                        else:
                            dest.unlink(missing_ok=True)
                    shutil.move(str(item), str(latest_dir))
            
            shutil.rmtree(str(temp_extract), ignore_errors=True)
        else:
            with zipfile.ZipFile(temp_zip, "r") as zip_ref:
                # Check for top-level root folder in zip (like jdk-17.0.13+11)
                members = zip_ref.namelist()
                top_level_dirs = set(m.split("/")[0] for m in members if "/" in m)
                
                zip_ref.extractall(target_dir)

                # If there was a single wrapper folder, flatten it to target_dir if convenient
                if len(top_level_dirs) == 1:
                    single_root = target_dir / list(top_level_dirs)[0]
                    if single_root.is_dir() and (single_root / "bin").is_dir():
                        # Move items up
                        for item in single_root.iterdir():
                            dest = target_dir / item.name
                            if not dest.exists():
                                shutil.move(str(item), str(target_dir))
                        shutil.rmtree(str(single_root), ignore_errors=True)

        # Cleanup temporary archive
        temp_zip.unlink(missing_ok=True)

        notify(f"Готово! {pkg.component_name} успешно установлен в {target_dir}", 100)
        return str(target_dir.resolve())

    def install_sdk_platform(
        self,
        sdk_root: str,
        jdk_home: str,
        platform_id: str = "platforms;android-34",
        build_tools_id: str = "build-tools;34.0.0",
        progress_callback: Optional[Callable[[str, int], None]] = None
    ) -> bool:
        """
        Invokes sdkmanager to install required Android platform and build-tools
        and auto-accepts Android SDK licenses.
        """
        sdk_p = Path(sdk_root)
        sdkmanager_bat = sdk_p / "cmdline-tools" / "latest" / "bin" / ("sdkmanager.bat" if os.name == "nt" else "sdkmanager")
        if not sdkmanager_bat.is_file():
            candidates = list(sdk_p.glob("**/sdkmanager.bat"))
            if candidates:
                sdkmanager_bat = candidates[0]
            else:
                raise FileNotFoundError(f"Не найден sdkmanager в {sdk_root}")

        env = os.environ.copy()
        env["JAVA_HOME"] = jdk_home
        env["ANDROID_HOME"] = str(sdk_p.resolve())

        if progress_callback:
            progress_callback("Принятие лицензий Android SDK...", 20)

        # 1. Accept licenses
        lic_proc = subprocess.Popen(
            [str(sdkmanager_bat), f"--sdk_root={sdk_p}", "--licenses"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=env
        )
        try:
            lic_proc.communicate(input="y\ny\ny\ny\ny\ny\ny\ny\n", timeout=60)
        except Exception:
            pass

        if progress_callback:
            progress_callback(f"Загрузка компонентов: {platform_id}, {build_tools_id}...", 50)

        # 2. Install components
        cmd = [str(sdkmanager_bat), f"--sdk_root={sdk_p}", platform_id, build_tools_id, "platform-tools"]
        proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=env
        )
        stdout, stderr = proc.communicate(input="y\n", timeout=300)

        if proc.returncode != 0:
            raise RuntimeError(f"Ошибка sdkmanager (код {proc.returncode}): {stderr or stdout}")

        if progress_callback:
            progress_callback(f"Платформа {platform_id} успешно установлена!", 100)
        return True
