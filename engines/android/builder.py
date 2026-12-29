"""Build only fresh native templates for the verified project; never execute imported Gradle files."""
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
from engines.android.exporter import export_android
from engines.android.signing import fingerprint, sign_apk, sign_bundle, verify_apk, verify_apk_identity
from engines.android.toolchain import run_tool, ToolchainError, build_environment

def checksum(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()

def build_android(project, ownership, tools, destination: Path, *, signing=None, continuity=None):
    if not ownership.permits(project.config):
        raise ValueError("Verify every configured domain before building")
    if destination.exists() or destination.is_symlink():
        raise FileExistsError("Choose a new output directory")
    if signing is not None and continuity is None:
        raise ValueError("Release signing requires a local signing identity registry")
    tools.validate()
    build_env=build_environment(tools)
    destination.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as work:
        work=Path(work)
        root=export_android(project,ownership,work/"source")
        outputs=work/"outputs"; outputs.mkdir()
        fp=None
        if signing is None:
            run_tool([tools.gradle,"--no-daemon","assembleDebug"],build_env,stage="Android debug build",cwd=root)
            source=root/"app/build/outputs/apk/debug/app-debug.apk"
            result=outputs/"app-debug.apk"; shutil.copyfile(source,result)
            fp=verify_apk(tools,result)
            verify_apk_identity(tools,result,project.config)
            mode="debug"
        else:
            fp=fingerprint(tools,signing)
            continuity.check(project.config.android_package,fp,project.config.build_number)
            run_tool([tools.gradle,"--no-daemon","assembleRelease","bundleRelease"],build_env,stage="Android release compilation",cwd=root)
            apk=root/"app/build/outputs/apk/release/app-release-unsigned.apk"
            bundle=root/"app/build/outputs/bundle/release/app-release.aab"
            sign_apk(tools,signing,apk,outputs/"app-release.apk",fp)
            verify_apk_identity(tools,outputs/"app-release.apk",project.config)
            sign_bundle(tools,signing,bundle,outputs/"app-release.aab",fp)
            continuity.claim(project.config.android_package,fp,project.config.build_number)
            mode="release"
        files=sorted(p for p in outputs.iterdir() if p.is_file())
        from desktop.core.compliance import project_digest
        report={"project_sha256":project_digest(project),"mode":mode,"package":project.config.android_package,"version":project.config.version_name,
                "build":project.config.build_number,"certificate_sha256":fp,
                "files":{p.name:checksum(p) for p in files},"store_approval":False}
        (outputs/"build-report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
        destination.mkdir()
        try:
            for p in outputs.iterdir(): shutil.move(str(p),destination/p.name)
        except Exception:
            shutil.rmtree(destination)
            raise
    return report
