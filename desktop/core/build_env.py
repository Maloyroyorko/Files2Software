"""Return a minimal host-tool environment; do not forward unrelated account credentials."""
import os

# Keep the operating-system variables needed by trusted JDK, Gradle, SDK and Xcode.
# Arbitrary API tokens, package-manager auth, Java/Gradle overrides and dynamic loader
# injection variables are intentionally not inherited.
HOST_KEYS = frozenset({
    "PATH", "PATHEXT", "SYSTEMROOT", "WINDIR", "COMSPEC",
    "SYSTEMDRIVE", "PROGRAMFILES", "PROGRAMFILES(X86)", "PROGRAMW6432",
    "COMMONPROGRAMFILES", "COMMONPROGRAMFILES(X86)", "PROGRAMDATA",
    "HOME", "HOMEDRIVE", "HOMEPATH", "USERPROFILE", "APPDATA", "LOCALAPPDATA",
    "USER", "USERNAME", "LOGNAME", "TEMP", "TMP", "TMPDIR", "LANG", "LANGUAGE",
    "LC_ALL", "LC_CTYPE", "LC_MESSAGES", "LC_TIME", "LC_NUMERIC", "LC_COLLATE",
    "LC_MONETARY", "TZ", "TERM", "DEVELOPER_DIR", "__CF_USER_TEXT_ENCODING",
})

def host_environment():
    return {key: value for key,value in os.environ.items() if key.upper() in HOST_KEYS}
