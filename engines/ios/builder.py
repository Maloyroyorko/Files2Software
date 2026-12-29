"""Owner-controlled Mac runner. No Apple private credentials enter the desktop configuration."""
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import plistlib
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from engines.ios.exporter import export_ios

class IOSBuildError(RuntimeError):
    pass

@dataclass(frozen=True)
class IOSSigning:
    team_id: str
    style: str = "automatic"
    profile: str = ""
    certificate: str = "Apple Distribution"

    def __post_init__(self):
        if not re.fullmatch(r"[A-Z0-9]{10}", self.team_id):
            raise ValueError("Apple Team ID must be ten uppercase letters or digits")
        if self.style not in ("automatic","manual"):
            raise ValueError("Choose automatic or manual signing")
        if self.style=="manual":
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ._()\-]{0,127}",self.profile):
                raise ValueError("Enter an installed distribution provisioning profile name or UUID")
        elif self.profile or self.certificate!="Apple Distribution":
            raise ValueError("Automatic signing does not accept a profile or certificate override")
        if self.certificate!="Apple Distribution" and not re.fullmatch(r"[A-Fa-f0-9]{40}",self.certificate):
            raise ValueError("Use Apple Distribution or the certificate SHA-1 fingerprint")

def _mac_required():
    if sys.platform!="darwin":
        raise IOSBuildError("A Mac with Xcode 26+ is required. Export the iOS source and handoff to your trusted Mac.")

def _invoke(args,stage,*,timeout=1200,diagnostics=False):
    env={k:v for k,v in os.environ.items() if not k.startswith(("DYLD_", "LD_")) and k not in {"XCODE_XCCONFIG_FILE", "TOOLCHAINS"}}
    try:
        result=subprocess.run([str(v) for v in args],env=env,stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,shell=False,timeout=timeout,check=False)
    except (OSError,subprocess.TimeoutExpired):
        raise IOSBuildError(f"{stage} could not start or timed out") from None
    if result.returncode:
        detail=""
        if diagnostics:detail="\n"+(result.stdout+result.stderr).decode(errors="replace")[-4500:]
        raise IOSBuildError(f"{stage} failed (exit {result.returncode}). Check Xcode and owner signing configuration."+detail)
    return result.stdout,result.stderr

def check_xcode():
    _mac_required()
    output,_=_invoke(["/usr/bin/xcodebuild","-version"],"Xcode version",timeout=60)
    version=output.decode(errors="replace")
    match=re.search(r"(?m)^Xcode (\d+)(?:\.|\s|$)",version)
    if not match or int(match.group(1))<26:
        raise IOSBuildError("Select Xcode 26 or later")
    sdk,_=_invoke(["/usr/bin/xcodebuild","-showsdks"],"Xcode SDK discovery",timeout=60)
    sdks=sdk.decode(errors="replace")
    if not re.search(r"iphoneos(?:2[6-9]|[3-9][0-9])(?:\.\d+)*\b",sdks) or not re.search(r"iphonesimulator(?:2[6-9]|[3-9][0-9])(?:\.\d+)*\b",sdks):
        raise IOSBuildError("Install the iOS device and simulator SDKs in Xcode")
    return version.strip()

def identities():
    _mac_required()
    data,_=_invoke(["/usr/bin/security","find-identity","-v","-p","codesigning"],"Keychain certificate discovery",timeout=60)
    return data.decode(errors="replace").strip()

def export_options(signing,bundle):
    data={"method":"app-store-connect","destination":"export","teamID":signing.team_id,
          "signingStyle":signing.style,"manageAppVersionAndBuildNumber":False,
          "stripSwiftSymbols":True,"uploadSymbols":False}
    if signing.style=="manual":
        data.update(signingCertificate=signing.certificate,provisioningProfiles={bundle:signing.profile})
    return data

def _validate_app(app,project,platform,team=None,distribution=False):
    with (app/"Info.plist").open("rb") as stream:info=plistlib.load(stream)
    config=project.config
    if (info.get("CFBundleIdentifier")!=config.ios_bundle or
        str(info.get("CFBundleVersion"))!=str(config.build_number) or
        info.get("CFBundleShortVersionString")!=config.version_name or
        platform not in info.get("CFBundleSupportedPlatforms",[])):
        raise IOSBuildError("Built app identity, version or platform does not match the project")
    if team is None:return
    _invoke(["/usr/bin/codesign","--verify","--deep","--strict",app],"App code signature verification")
    out,err=_invoke(["/usr/bin/codesign","-d","--verbose=4",app],"App signature inspection")
    text=(out+err).decode(errors="replace")
    if not re.search(r"(?m)^TeamIdentifier="+re.escape(team)+r"\s*$",text):
        raise IOSBuildError("Signing team does not match the configured Apple Team ID")
    if distribution:
        out,err=_invoke(["/usr/bin/codesign","-d","--entitlements",":-",app],"Distribution entitlement inspection")
        content=out+err
        start=content.find(b"<?xml")
        end=content.find(b"</plist>",start)+len(b"</plist>")
        if start<0 or end<=start:raise IOSBuildError("Unable to read distribution entitlements")
        entitlements=plistlib.loads(content[start:end])
        if (entitlements.get("application-identifier")!=team+"."+config.ios_bundle or
            entitlements.get("get-task-allow",False) is not False):
            raise IOSBuildError("Distribution entitlements do not match the app")
        features=project.branding.features
        if features.ios_push and entitlements.get("aps-environment")!="production":
            raise IOSBuildError("Requested production APNs entitlement is missing")
        if features.deep_links and set(entitlements.get("com.apple.developer.associated-domains",[])) != {
                "applinks:"+domain for domain in config.navigation_domains}:
            raise IOSBuildError("Requested associated domains are missing or mismatched")
        profile=app/"embedded.mobileprovision"
        if not profile.is_file():raise IOSBuildError("Distribution provisioning profile missing")
        decoded,_=_invoke(["/usr/bin/security","cms","-D","-i",profile],"Provisioning profile inspection")
        data=plistlib.loads(decoded)
        expiration=data.get("ExpirationDate")
        if expiration is not None and expiration.tzinfo is None:expiration=expiration.replace(tzinfo=timezone.utc)
        if (team not in data.get("TeamIdentifier",[]) or not expiration or expiration<=datetime.now(timezone.utc)
            or data.get("ProvisionedDevices") or data.get("ProvisionsAllDevices")
            or data.get("Entitlements",{}).get("get-task-allow",False) is not False
            or data.get("Entitlements",{}).get("application-identifier")!=team+"."+config.ios_bundle):
            raise IOSBuildError("Exported IPA is not backed by a matching current App Store distribution profile")

def _safe_ipa_entries(ipa):
    """Check the locally produced IPA before extracting; reject links, traversal and huge bundles."""
    with zipfile.ZipFile(ipa) as archive:
        names=set();total=0;apps=set()
        for member in archive.infolist():
            name=member.filename
            p=PurePosixPath(name)
            if (not name or name.casefold() in names or p.is_absolute() or any(part in {"", ".", ".."} for part in name.rstrip("/").split("/")) or "\\" in name
                or ":" in name or stat.S_ISLNK(member.external_attr >> 16)):
                raise IOSBuildError("Unexpected or unsafe IPA entry")
            names.add(name.casefold());total+=member.file_size
            if len(p.parts)>=2 and p.parts[0]=="Payload" and p.parts[1].endswith(".app"):
                apps.add(p.parts[1])
            if len(names)>10000 or total>2*1024**3:
                raise IOSBuildError("IPA exceeds verification limits")
        if len(apps)!=1:raise IOSBuildError("Expected exactly one IPA application")
        return apps.pop()

def _hash_file(path):
    with path.open("rb") as stream:return hashlib.file_digest(stream,"sha256").hexdigest()

def _hash_tree(path):
    digest=hashlib.sha256()
    for item in sorted(path.rglob("*")):
        if item.is_symlink():
            data=("link:"+os.readlink(item)).encode()
        elif item.is_file():
            data=("file:"+_hash_file(item)).encode()
        elif item.is_dir():
            data=b"dir:"
        else:raise IOSBuildError("Unexpected build output")
        digest.update(item.relative_to(path).as_posix().encode()+b"\0"+data+b"\n")
    return digest.hexdigest()

def build_ios(project,ownership,destination,*,signing=None):
    if not ownership.permits(project.config):
        raise ValueError("Verify every configured domain before building")
    destination=Path(destination)
    if destination.exists() or destination.is_symlink():raise FileExistsError("Choose a new build output directory")
    xcode=check_xcode()
    destination.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as directory:
        work=Path(directory)
        source=export_ios(project,ownership,work/"source")
        derived=work/"derived"
        output=work/"output";output.mkdir()
        base=["/usr/bin/xcodebuild","-project",source/"Web2Native.xcodeproj","-scheme","Web2Native","-derivedDataPath",derived]
        if signing is None:
            _invoke(base+["-configuration","Debug","-sdk","iphonesimulator","-destination","generic/platform=iOS Simulator",
                "CODE_SIGNING_ALLOWED=NO","CODE_SIGNING_REQUIRED=NO","build"],"iOS Simulator compilation",diagnostics=True)
            app=derived/"Build/Products/Debug-iphonesimulator/Web2Native.app"
            _validate_app(app,project,"iPhoneSimulator")
            shutil.copytree(app,output/"Web2Native.app",symlinks=True)
            mode="unsigned-simulator"
        else:
            archive=output/"Web2Native.xcarchive"
            settings=["DEVELOPMENT_TEAM="+signing.team_id,"CODE_SIGN_STYLE="+signing.style.capitalize()]
            if signing.style=="manual":
                settings+=["CODE_SIGN_IDENTITY="+signing.certificate,"PROVISIONING_PROFILE_SPECIFIER="+signing.profile]
            _invoke(base+["-configuration","Release","-destination","generic/platform=iOS",
                "-archivePath",archive,*settings,"archive"],"Signed iOS archive")
            _validate_app(archive/"Products/Applications/Web2Native.app",project,"iPhoneOS",signing.team_id)
            options=work/"ExportOptions.plist"
            with options.open("wb") as stream:plistlib.dump(export_options(signing,project.config.ios_bundle),stream)
            export_dir=work/"export"
            _invoke(["/usr/bin/xcodebuild","-exportArchive","-archivePath",archive,"-exportPath",export_dir,
                "-exportOptionsPlist",options],"App Store IPA export")
            ipas=list(export_dir.glob("*.ipa"))
            if len(ipas)!=1 or not ipas[0].is_file():raise IOSBuildError("Expected exactly one exported IPA")
            ipa=ipas[0];app_name=_safe_ipa_entries(ipa)
            expanded=work/"expanded";expanded.mkdir()
            _invoke(["/usr/bin/ditto","-x","-k",ipa,expanded],"Local IPA extraction")
            _validate_app(expanded/"Payload"/app_name,project,"iPhoneOS",signing.team_id,distribution=True)
            shutil.copyfile(ipa,output/"app-release.ipa")
            mode="app-store-distribution"
        from desktop.core.compliance import project_digest
        report={"project_sha256":project_digest(project),"mode":mode,"xcode":xcode,"bundle":project.config.ios_bundle,
            "version":project.config.version_name,"build":project.config.build_number,
            "team_id":signing.team_id if signing else None,"store_approval":False,
            "files":{p.name:{"kind":"directory-tree" if p.is_dir() else "file",
                     "sha256":_hash_tree(p) if p.is_dir() else _hash_file(p)} for p in sorted(output.iterdir())}}
        (output/"build-report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
        destination.mkdir()
        try:
            for item in output.iterdir():shutil.move(str(item),destination/item.name)
        except Exception:
            shutil.rmtree(destination)
            raise
    return report
