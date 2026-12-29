"""Discover and validate trusted, locally installed Android build tools."""
import os
from pathlib import Path
import re
import shutil
import subprocess
from dataclasses import dataclass

GRADLE_VERSION = "8.11.1"
SDK_PLATFORM = "android-36"
BUILD_TOOLS = "36.0.0"

class ToolchainError(RuntimeError):
    pass

def exe(name):
    return name + (".exe" if os.name == "nt" else "")

def script(name):
    return name + (".bat" if os.name == "nt" else "")

def trusted_path(path):
    path = Path(path).expanduser().resolve()
    # Windows batch launchers run via cmd; reject shell metacharacters in tool paths.
    if os.name == "nt" and re.search(r'[&|<>^%!()\r\n"]', str(path)):
        raise ToolchainError("Choose a tool location without shell metacharacters")
    return path

def clean_env(jdk, sdk):
    env = dict(os.environ)
    for key in list(env):
        if key.upper() in {"JAVA_TOOL_OPTIONS", "_JAVA_OPTIONS", "JDK_JAVA_OPTIONS", "GRADLE_OPTS", "JAVA_OPTS",
                           "W2N_STORE_PASSWORD", "W2N_KEY_PASSWORD", "CLASSPATH", "GRADLE_USER_HOME",
                           "GRADLE_RO_DEP_CACHE", "ANDROID_USER_HOME", "ANDROID_PREFS_ROOT"} or key.upper().startswith("ORG_GRADLE_PROJECT_"):
            env.pop(key, None)
    env.update(JAVA_HOME=str(jdk), ANDROID_HOME=str(sdk), ANDROID_SDK_ROOT=str(sdk))
    env["PATH"] = str(jdk / "bin") + os.pathsep + env.get("PATH", "")
    return env

def build_environment(tools):
    """A dedicated owner-local Gradle cache, isolated from global Gradle startup scripts."""
    home = Path.home() / ".web2native-gradle"
    if home.is_symlink():
        raise ToolchainError("Dedicated Gradle home must not be a symbolic link")
    home.mkdir(mode=0o700, exist_ok=True)
    for name in ("init.gradle", "init.gradle.kts", "init.d", "gradle.properties"):
        candidate = home / name
        if candidate.exists() or candidate.is_symlink():
            raise ToolchainError("Dedicated Gradle cache contains unexpected startup configuration")
    env = tools.env
    env["GRADLE_USER_HOME"] = str(home.resolve())
    return env

def run_tool(command, env, *, stage, cwd=None, timeout=900):
    """Use fixed argument vectors, no shell and no raw tool logs in errors."""
    if os.name == "nt" and Path(command[0]).suffix.lower() in {".bat", ".cmd"}:
        if any(re.search(r'[&|<>^%!()\r\n"]',str(arg)) for arg in command):
            raise ToolchainError("Use a path without Windows batch metacharacters")
    try:
        result = subprocess.run([str(v) for v in command], cwd=cwd, env=env,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            timeout=timeout, check=False, shell=False)
    except (OSError, subprocess.TimeoutExpired):
        raise ToolchainError(f"{stage} could not start or timed out") from None
    if result.returncode:
        raise ToolchainError(f"{stage} failed (exit {result.returncode}). Check local tool setup or credentials.")
    return result.stdout

@dataclass(frozen=True)
class AndroidToolchain:
    jdk: Path
    gradle: Path
    sdk: Path

    def __post_init__(self):
        for name in ("jdk", "gradle", "sdk"):
            object.__setattr__(self, name, trusted_path(getattr(self,name)))

    @classmethod
    def discover(cls):
        java = shutil.which("java")
        gradle = shutil.which(script("gradle"))
        sdk = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT")
        jdk = os.environ.get("JAVA_HOME") or (str(Path(java).resolve().parent.parent) if java else "")
        return jdk, str(Path(gradle).resolve()) if gradle else "", sdk or ""

    @property
    def env(self):
        return clean_env(self.jdk, self.sdk)

    def java_tool(self, name):
        return self.jdk / "bin" / exe(name)

    @property
    def sdkmanager(self):
        return self.sdk / "cmdline-tools" / "latest" / "bin" / script("sdkmanager")

    def build_tool(self, name):
        return self.sdk / "build-tools" / BUILD_TOOLS / (script(name) if name=="apksigner" else exe(name))

    def missing(self):
        components = {
            "JDK java": self.java_tool("java"),
            "JDK javac": self.java_tool("javac"),
            "JDK keytool": self.java_tool("keytool"),
            "JDK jarsigner": self.java_tool("jarsigner"),
            "Gradle": self.gradle,
            "SDK manager": self.sdkmanager,
            "Android API 36": self.sdk / "platforms" / SDK_PLATFORM / "android.jar",
            "APK signing tool": self.build_tool("apksigner"),
            "APK alignment tool": self.build_tool("zipalign"),
        }
        return tuple(name for name,path in components.items() if not path.is_file())

    def validate(self):
        missing = self.missing()
        if missing:
            raise ToolchainError("Missing components: " + ", ".join(missing))
        java = run_tool([self.java_tool("java"), "-version"],self.env,stage="JDK check",timeout=30).decode(errors="replace")
        if not re.search(r'version "17(?:[."]|$)',java):
            raise ToolchainError("JDK 17 is required for this template")
        gradle = run_tool([self.gradle,"--version"],self.env,stage="Gradle check",timeout=60).decode(errors="replace")
        if not re.search(r"(?m)^Gradle 8\.11\.1\s*$",gradle):
            raise ToolchainError("Gradle 8.11.1 is required for this template")

    def install_sdk(self):
        if not self.sdkmanager.is_file() or not self.java_tool("java").is_file():
            raise ToolchainError("Install JDK 17 and official Android command-line tools first")
        # Only fixed required packages; user must accept applicable SDK licenses separately.
        run_tool([self.sdkmanager, "--sdk_root="+str(self.sdk),
                  "platforms;android-36","build-tools;36.0.0"],self.env,
                 stage="SDK package installation",timeout=900)
        self.validate()
