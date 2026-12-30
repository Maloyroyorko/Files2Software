"""Runtime smoke checks for CI-owned virtual devices only; never physical-device evidence."""
import hashlib
import json
import os
from pathlib import Path
import plistlib
import re
import subprocess
import tempfile
import time
import uuid
import xml.etree.ElementTree as ET

def run(args, timeout=60, *, env=None, input_data=None):
    result = subprocess.run([str(x) for x in args], check=True, capture_output=True, timeout=timeout, env=env, input=input_data)
    return result.stdout.decode(errors="replace")

def retry(operation, *, attempts, delay, description):
    last = None
    for index in range(attempts):
        try:
            return operation()
        except (subprocess.SubprocessError, OSError, RuntimeError, ET.ParseError) as error:
            last = error
            if index + 1 < attempts:
                time.sleep(delay)
    raise RuntimeError(description) from last

def android_smoke(apk: Path, sdk: Path, package: str):
    if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("W2N_CI_EMULATOR") != "1":
        raise RuntimeError("Runtime smoke requires the explicitly enabled CI emulator")
    if package != "com.example.fixture":
        raise RuntimeError("Only the synthetic fixture is permitted")
    adb = sdk / "platform-tools" / "adb"
    serial = "emulator-5554"
    def command(*args, timeout=30):
        return run([adb, "-s", serial, *args], timeout)
    def ready():
        if not (command("shell", "getprop", "ro.boot.qemu", timeout=10).strip() == "1" or
                command("shell", "getprop", "ro.kernel.qemu", timeout=10).strip() == "1"):
            raise RuntimeError("Expected CI virtual device")
        if command("shell", "getprop", "sys.boot_completed", timeout=10).strip() != "1":
            raise RuntimeError("Android boot pending")
        command("shell", "pm", "path", "android", timeout=10)
    run([adb, "start-server"])
    if serial in run([adb, "devices"]).split():
        raise RuntimeError("Refusing to reuse an existing device")
    with tempfile.TemporaryDirectory(prefix="w2n-ci-avd-") as root, tempfile.TemporaryFile() as log:
        env = dict(os.environ)
        avd_home = Path(root) / "avd"
        avd_home.mkdir()
        env.update(ANDROID_USER_HOME=root, ANDROID_AVD_HOME=str(avd_home),
                   ANDROID_HOME=str(sdk), ANDROID_SDK_ROOT=str(sdk))
        manager = sdk / "cmdline-tools" / "latest" / "bin" / "avdmanager"
        emulator_bin = sdk / "emulator" / "emulator"
        run([manager, "create", "avd", "-n", "w2n-ci", "-k",
             "system-images;android-35;google_apis;x86_64", "-p",
             avd_home / "w2n-ci.avd", "--force"], timeout=120, env=env, input_data=b"no\n")
        available = run([emulator_bin, "-list-avds"], env=env).splitlines()
        if "w2n-ci" not in available or not (avd_home / "w2n-ci.ini").is_file():
            raise RuntimeError("CI AVD creation did not produce a discoverable virtual device")
        emulator = subprocess.Popen([str(emulator_bin), "-avd", "w2n-ci",
            "-port", "5554", "-no-window", "-no-audio", "-no-boot-anim", "-no-snapshot",
            "-gpu", "swiftshader_indirect", "-accel", "on", "-memory", "2048"],
            stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, env=env)
        try:
            deadline = time.monotonic() + 420
            while time.monotonic() < deadline:
                if emulator.poll() is not None:
                    raise RuntimeError(f"CI emulator exited with code {emulator.returncode}")
                try:
                    ready()
                    break
                except (subprocess.SubprocessError, OSError, RuntimeError):
                    time.sleep(5)
            else:
                raise RuntimeError("CI emulator did not finish booting")
            command("shell", "input", "keyevent", "82")
            if "Success" not in command("install", "-r", apk, timeout=120):
                raise RuntimeError("Android fixture installation did not succeed")
            activity = package + "/studio.web2native.shell.MainActivity"
            try:
                def launch():
                    result = command("shell", "am", "start", "-W", "-n", activity)
                    if "Status: ok" not in result or not command("shell", "pidof", package).strip():
                        raise RuntimeError("Android fixture did not launch")
                launch()
                def toolbar():
                    command("shell", "uiautomator", "dump", "/sdcard/w2n-ci-ui.xml")
                    document = ET.fromstring(command("shell", "cat", "/sdcard/w2n-ci-ui.xml"))
                    found = {value.casefold() for node in document.iter("node")
                             for value in (node.get("text"), node.get("content-desc")) if value}
                    if not {"back", "home", "refresh", "more"}.issubset(found):
                        raise RuntimeError("Native toolbar controls not found on Android emulator")
                retry(toolbar, attempts=6, delay=3, description="Native toolbar check failed")
                def tap(label):
                    def find():
                        command("shell", "uiautomator", "dump", "/sdcard/w2n-ci-ui.xml")
                        document=ET.fromstring(command("shell", "cat", "/sdcard/w2n-ci-ui.xml"))
                        for node in document.iter("node"):
                            if any((node.get(key) or "").casefold()==label.casefold() for key in ("text","content-desc")):
                                points=re.findall(r"\d+",node.get("bounds",""))
                                if len(points)==4:
                                    x,y,r,b=map(int,points)
                                    return (x+r)//2,(y+b)//2
                        raise RuntimeError("Expected fixture control not visible")
                    x,y=retry(find,attempts=5,delay=2,description="Fixture screen control missing: "+label)
                    command("shell","input","tap",x,y)
                tap("More")
                tap("Close app")
                tap("Stay")
                retry(toolbar, attempts=6, delay=3, description="Toolbar not restored after farewell")
                command("shell", "input", "keyevent", "KEYCODE_HOME")
                launch()
                with apk.open("rb") as stream:
                    digest = hashlib.file_digest(stream, "sha256").hexdigest()
                print(json.dumps({"platform":"android","environment":"CI emulator","physical_device":False,
                                  "apk_sha256":digest,"install":"pass","launch":"pass",
                                  "native_toolbar":"pass","farewell_stay":"pass","resume":"pass"}), flush=True)
            finally:
                command("uninstall", package)
        except Exception:
            log.seek(0, os.SEEK_END)
            log.seek(max(0, log.tell() - 16000))
            print("CI emulator diagnostics:", log.read().decode(errors="replace"), flush=True)
            raise
        finally:
            if emulator.poll() is None:
                emulator.terminate()
                try:
                    emulator.wait(timeout=20)
                except subprocess.TimeoutExpired:
                    emulator.kill()
                    emulator.wait(timeout=20)

def ios_smoke(app: Path):
    if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("W2N_CI_SIMULATOR") != "1":
        raise RuntimeError("Runtime smoke requires the explicitly enabled CI simulator")
    bundle = plistlib.loads((app / "Info.plist").read_bytes())["CFBundleIdentifier"]
    if bundle != "com.example.fixture":
        raise RuntimeError("Only the synthetic fixture is permitted")
    simctl = ["/usr/bin/xcrun", "simctl"]
    def command(*args, timeout=60):
        return run(simctl + list(args), timeout)
    runtimes = json.loads(command("list", "runtimes", "-j"))["runtimes"]
    options = [item for item in runtimes if item.get("isAvailable") and
               item["identifier"].startswith("com.apple.CoreSimulator.SimRuntime.iOS-")]
    if not options:
        raise RuntimeError("No available iOS runtime on CI runner")
    runtime = max(options, key=lambda item: tuple(map(int, item["version"].split("."))))
    types = runtime.get("supportedDeviceTypes") or json.loads(command("list", "devicetypes", "-j"))["devicetypes"]
    phones = [item for item in types if item["name"].startswith("iPhone")]
    if not phones:
        raise RuntimeError("No compatible iPhone simulator type")
    device = next((item for item in phones if item["name"] == "iPhone 17 Pro"), phones[-1])
    udid = str(uuid.UUID(command("create", "Web2Native-CI-" + uuid.uuid4().hex,
                                 device["identifier"], runtime["identifier"], timeout=120).strip()))
    def diagnostic(*args, timeout=20):
        try:
            print(command(*args, timeout=timeout), flush=True)
        except (subprocess.SubprocessError, OSError):
            print("CI simulator diagnostic/cleanup unavailable", flush=True)
    try:
        command("boot", udid, timeout=120)
        # Boot status is diagnostic; install and actual launch remain mandatory.
        diagnostic("bootstatus", udid, "-b", timeout=180)
        run(["/usr/bin/codesign", "--force", "--sign", "-", app])
        retry(lambda: command("install", udid, app, timeout=60),
              attempts=4, delay=10, description="CI simulator never became ready for installation")
        def launch():
            result = command("launch", "--terminate-running-process", udid, bundle, timeout=90)
            if not re.fullmatch(re.escape(bundle) + r":\s*[1-9]\d*", result.strip()):
                raise RuntimeError("iOS fixture did not launch")
        for _ in range(2):
            retry(launch, attempts=2, delay=5, description="iOS fixture launch failed")
            time.sleep(8)
            command("terminate", udid, bundle)
        print(json.dumps({"platform":"ios","environment":"CI simulator","physical_device":False,
                          "device":device["name"],"install":"pass","launch":"pass","relaunch":"pass"}), flush=True)
    except Exception:
        diagnostic("list", "devices")
        raise
    finally:
        diagnostic("shutdown", udid)
        diagnostic("delete", udid)
