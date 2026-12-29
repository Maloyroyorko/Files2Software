"""Runtime smoke checks for CI-owned virtual devices only; never physical-device evidence."""
import hashlib
import json
import os
from pathlib import Path
import plistlib
import subprocess
import time
import xml.etree.ElementTree as ET

def run(args, timeout=60):
    result = subprocess.run([str(x) for x in args], check=True, capture_output=True, timeout=timeout)
    return result.stdout.decode(errors="replace")

def android_smoke(apk: Path, sdk: Path, package: str):
    if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("W2N_CI_EMULATOR") != "1":
        raise RuntimeError("Runtime smoke requires the explicitly enabled CI emulator")
    if package != "com.example.fixture":
        raise RuntimeError("Only the synthetic fixture is permitted")
    adb = sdk / "platform-tools" / "adb"
    serial = "emulator-5554"
    def command(*args, timeout=60):
        return run([adb, "-s", serial, *args], timeout)
    deadline = time.monotonic() + 300
    while time.monotonic() < deadline:
        try:
            if (command("shell", "getprop", "ro.boot.qemu").strip() == "1" or command("shell", "getprop", "ro.kernel.qemu").strip() == "1") and command("shell", "getprop", "sys.boot_completed").strip() == "1":
                break
        except (subprocess.SubprocessError, OSError):
            pass
        time.sleep(5)
    else:
        raise RuntimeError("CI emulator did not finish booting")
    command("shell", "input", "keyevent", "82")
    command("install", "-r", apk, timeout=120)
    activity = package + "/studio.web2native.shell.MainActivity"
    try:
        def launch():
            result = command("shell", "am", "start", "-W", "-n", activity)
            if "Status: ok" not in result or not command("shell", "pidof", package).strip():
                raise RuntimeError("Android fixture did not launch")
        launch()
        found = set()
        for _ in range(5):
            time.sleep(3)
            command("shell", "uiautomator", "dump", "/sdcard/w2n-ci-ui.xml")
            document = ET.fromstring(command("shell", "cat", "/sdcard/w2n-ci-ui.xml"))
            found = {value for node in document.iter("node") for value in (node.get("text"), node.get("content-desc"))}
            if {"Back", "Home", "Refresh", "More"}.issubset(found):
                break
        else:
            raise RuntimeError("Native toolbar controls not found on Android emulator")
        command("shell", "input", "keyevent", "KEYCODE_HOME")
        launch()
        with apk.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        print(json.dumps({"platform":"android","environment":"CI emulator","physical_device":False,
                          "apk_sha256":digest,"install":"pass","launch":"pass",
                          "native_toolbar":"pass","resume":"pass"}), flush=True)
    finally:
        command("uninstall", package)

def ios_smoke(app: Path):
    if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("W2N_CI_SIMULATOR") != "1":
        raise RuntimeError("Runtime smoke requires the explicitly enabled CI simulator")
    bundle = plistlib.loads((app / "Info.plist").read_bytes())["CFBundleIdentifier"]
    if bundle != "com.example.fixture":
        raise RuntimeError("Only the synthetic fixture is permitted")
    simctl = ["/usr/bin/xcrun", "simctl"]
    devices = json.loads(run(simctl + ["list", "devices", "available", "-j"]))["devices"]
    options = [item for runtime, entries in devices.items() if ".iOS-" in runtime
               for item in entries if item.get("isAvailable", False) and item["name"].startswith("iPhone")]
    if not options:
        raise RuntimeError("No available iPhone simulator on CI runner")
    device = next((item for item in options if item["state"] == "Booted"), options[0])
    udid = device["udid"]
    started = device["state"] != "Booted"
    def command(*args, timeout=60):
        return run(simctl + list(args), timeout)
    if started:
        command("boot", udid, timeout=120)
    try:
        command("bootstatus", udid, "-b", timeout=300)
        # Ad-hoc signature is only for the temporary simulator fixture, not distribution.
        run(["/usr/bin/codesign", "--force", "--sign", "-", app])
        command("install", udid, app, timeout=120)
        try:
            for _ in range(2):
                result = command("launch", udid, bundle)
                if not result.strip().startswith(bundle + ":"):
                    raise RuntimeError("iOS fixture did not launch")
                time.sleep(8)
                command("terminate", udid, bundle)
            print(json.dumps({"platform":"ios","environment":"CI simulator","physical_device":False,
                              "device":device["name"],"install":"pass","launch":"pass","relaunch":"pass"}), flush=True)
        finally:
            command("uninstall", udid, bundle)
    finally:
        if started:
            command("shutdown", udid)
