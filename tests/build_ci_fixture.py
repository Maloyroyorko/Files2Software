"""End-to-end build of an ephemeral synthetic fixture; never publish its key or artifacts."""
import json
from dataclasses import replace
from desktop.core.projects import Branding, MobileFeatures
import secrets
import tempfile
from pathlib import Path
from tests.test_android_build import verified
from engines.android.builder import build_android
from engines.android.signing import SigningCredentials, create_keystore
from engines.android.toolchain import AndroidToolchain
from engines.android.continuity import SigningRegistry

def main():
    jdk,gradle,sdk=AndroidToolchain.discover()
    tools=AndroidToolchain(Path(jdk),Path(gradle),Path(sdk))
    tools.validate()
    project,proof=verified()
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
        # Obtain a new synthetic proof before the second build.
        project,proof=verified()
        project=replace(project,branding=Branding(features=MobileFeatures(deep_links=True, files=True,
            firebase_app_id="1:123456789:android:abcdef123456",firebase_sender="123456789",
            firebase_project="synthetic-fixture",firebase_api_key="synthetic-public-key")))
        debug=build_android(project,proof,tools,root/"debug")
        assert set(debug["files"])=={"app-debug.apk"}
        print("Debug APK verified")

if __name__=="__main__":main()
