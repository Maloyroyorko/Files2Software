"""Hosted macOS test only: build an unsigned synthetic simulator app and device archive."""
from pathlib import Path
from dataclasses import replace
from desktop.core.projects import Branding, MobileFeatures
from desktop.core.screens import ScreenDesign
import tempfile
import os
from tests.test_ios import verified
from engines.ios.builder import build_ios,_invoke,_validate_app
from engines.ios.exporter import export_ios

def main():
    project,proof=verified()
    project=replace(project,branding=Branding(screens=ScreenDesign(farewell=True,show_identifier=True,social="@fixture",startup_style="shimmer",loading_style="grid",farewell_style="diamond")))
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        report=build_ios(project,proof,root/"simulator")
        assert report["mode"]=="unsigned-simulator"
        assert "Web2Native.app" in report["files"]
        assert (root/"simulator/Web2Native.app/PrivacyInfo.xcprivacy").is_file()
        print("iOS simulator fixture compiled and identity verified",flush=True)

        project,proof=verified()
        project=replace(project,branding=Branding(features=MobileFeatures(deep_links=True, files=True, ios_push=True)))
        source=export_ios(project,proof,root/"source")
        archive=root/"fixture.xcarchive"
        _invoke(["/usr/bin/xcodebuild","-project",source/"Web2Native.xcodeproj","-scheme","Web2Native",
            "-configuration","Release","-destination","generic/platform=iOS","-derivedDataPath",root/"device-derived",
            "-archivePath",archive,"CODE_SIGNING_ALLOWED=NO","CODE_SIGNING_REQUIRED=NO","archive"],
            "Unsigned device archive fixture",diagnostics=True)
        _validate_app(archive/"Products/Applications/Web2Native.app",project,"iPhoneOS")
        assert (archive/"Products/Applications/Web2Native.app/PrivacyInfo.xcprivacy").is_file()
        print("Unsigned iOS device archive compiled and identity verified; not an IPA or signed release",flush=True)
        if os.environ.get("W2N_CI_SIMULATOR") == "1":
            from tests.mobile_runtime import ios_smoke
            ios_smoke(root/"simulator/Web2Native.app")

if __name__=="__main__":main()
