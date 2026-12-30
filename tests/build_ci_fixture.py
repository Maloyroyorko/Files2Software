"""End-to-end build of an ephemeral synthetic fixture; never publish its key or artifacts."""
import json
import os
from dataclasses import replace
from desktop.core.projects import Branding, MobileFeatures
from desktop.core.screens import ScreenDesign
import secrets
import subprocess
from unittest.mock import patch
import tempfile
from pathlib import Path
from tests.test_android_build import verified
from engines.android.builder import build_android
from engines.android.signing import SigningCredentials, create_keystore
from engines.android.toolchain import AndroidToolchain, run_tool, ToolchainError
from engines.android.continuity import SigningRegistry

def main():
    jdk,gradle,sdk=AndroidToolchain.discover()
    tools=AndroidToolchain(Path(jdk),Path(gradle),Path(sdk))
    tools.validate()
    project,proof=verified()
    project=replace(project,branding=Branding(screens=ScreenDesign(farewell=True,show_identifier=True,social="@fixture",startup_style="shimmer",loading_style="grid",farewell_style="diamond")))
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        password=secrets.token_hex(24)
        creds=SigningCredentials(root/"fixture.p12","ci-fixture",password,password)
        expected=create_keystore(tools,creds)
        registry=SigningRegistry(root/"registry.sqlite")
        report=build_android(project,proof,tools,root/"release",signing=creds,continuity=registry)
        assert report["certificate_sha256"]==expected
        assert set(report["files"])=={"app-release.apk","app-release.aab"}
        assert registry.get(project.config.android_package)==expected
        print(json.dumps({"release_fixture": "APK and AAB signed and verified", "files":list(report["files"])}))

        project,proof=verified()
        project=replace(project,branding=Branding(features=MobileFeatures(deep_links=True, files=True,
            firebase_app_id="1:123456789:android:abcdef123456",firebase_sender="123456789",
            firebase_project="synthetic-fixture",firebase_api_key="synthetic-public-key")))
        # Only the synthetic, unsigned debug compilation can reveal diagnostic output.
        # Production builds and all signing commands keep their output private.
        def debug_compile(command, env, *, stage, cwd=None, timeout=900):
            if stage != "Android debug build":
                return run_tool(command, env, stage=stage, cwd=cwd, timeout=timeout)
            result = subprocess.run([str(x) for x in command], cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
            if result.returncode:
                print(result.stdout.decode(errors="replace")[-16000:], flush=True)
                raise ToolchainError("Synthetic Android debug compilation failed")
            return result.stdout
        with patch("engines.android.builder.run_tool", side_effect=debug_compile):
            debug=build_android(project,proof,tools,root/"debug")
        assert set(debug["files"])=={"app-debug.apk"}
        print("Debug APK verified")
        if os.environ.get("W2N_CI_EMULATOR") == "1":
            from tests.mobile_runtime import android_smoke
            android_smoke(root/"release/app-release.apk",tools.sdk,project.config.android_package)

if __name__=="__main__":main()
