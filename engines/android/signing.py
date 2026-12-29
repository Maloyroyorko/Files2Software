"""Owner-controlled key creation, certificate inspection and artifact signing."""
from dataclasses import dataclass, field
import hashlib
import os
from pathlib import Path
import re
import shutil
import tempfile
from engines.android.toolchain import AndroidToolchain, run_tool, ToolchainError, trusted_path

@dataclass(frozen=True)
class SigningCredentials:
    keystore: Path
    alias: str
    store_password: str = field(repr=False)
    key_password: str = field(repr=False)
    store_type: str = "PKCS12"

    def __post_init__(self):
        if self.keystore.expanduser().is_symlink():
            raise ValueError("Select a regular keystore file, not a symbolic link")
        object.__setattr__(self,"keystore",trusted_path(self.keystore))
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}",self.alias):
            raise ValueError("Use a key alias of 1–64 letters, digits, periods, hyphens or underscores")
        if self.store_type not in ("PKCS12","JKS"):
            raise ValueError("Choose PKCS12 or JKS")
        if any(not p or len(p)>1024 or "\0" in p or "\r" in p or "\n" in p for p in (self.store_password,self.key_password)):
            raise ValueError("Enter valid signing passwords")
        if self.store_type=="PKCS12" and self.store_password!=self.key_password:
            raise ValueError("PKCS12 uses the same store and key password")

    def env(self, tools):
        return {**tools.env, "W2N_STORE_PASSWORD":self.store_password,"W2N_KEY_PASSWORD":self.key_password}

def _keytool(tools, credentials, args, *, stage):
    return run_tool([tools.java_tool("keytool"), *args, "-keystore", credentials.keystore,
        "-storetype",credentials.store_type,"-storepass:env","W2N_STORE_PASSWORD"],
        credentials.env(tools),stage=stage,timeout=60)

def fingerprint(tools, credentials):
    if not credentials.keystore.is_file():
        raise ValueError("Keystore not found")
    return _fingerprint_file(tools, credentials)

def _fingerprint_file(tools, credentials):
    with tempfile.TemporaryDirectory() as temp:
        output=Path(temp)/"certificate.der"
        _keytool(tools,credentials,["-exportcert","-alias",credentials.alias,"-file",output],stage="Certificate export")
        return hashlib.sha256(output.read_bytes()).hexdigest()

def create_keystore(tools: AndroidToolchain, credentials: SigningCredentials):
    if credentials.store_type!="PKCS12":
        raise ValueError("New keys use PKCS12; existing JKS keys can be imported")
    if len(credentials.store_password)<12:
        raise ValueError("Use at least 12 characters for a new keystore password")
    if credentials.keystore.exists() or credentials.keystore.is_symlink():
        raise FileExistsError("Choose a new keystore path")
    if not credentials.keystore.parent.is_dir():
        raise ValueError("Choose an existing destination folder")
    from dataclasses import replace
    with tempfile.TemporaryDirectory(dir=credentials.keystore.parent) as temp:
        temporary=replace(credentials,keystore=Path(temp)/"owner.p12")
        _keytool(tools,temporary,["-genkeypair","-alias",credentials.alias,
            "-keyalg","RSA","-keysize","3072","-validity","10000",
            "-dname","CN="+credentials.alias,"-keypass:env","W2N_KEY_PASSWORD","-noprompt"],stage="Keystore creation")
        fp=_fingerprint_file(tools,temporary)
        fd=os.open(credentials.keystore,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        try:
            with os.fdopen(fd,"wb") as out, temporary.keystore.open("rb") as source:
                shutil.copyfileobj(source,out)
        except Exception:
            credentials.keystore.unlink(missing_ok=True)
            raise
    return fp

def sign_apk(tools, credentials, source, destination, expected):
    aligned=destination.with_suffix(".aligned.apk")
    try:
        run_tool([tools.build_tool("zipalign"),"-f","-P","16","4",source,aligned],tools.env,stage="APK alignment")
        run_tool([tools.build_tool("apksigner"),"sign","--ks",credentials.keystore,
            "--ks-type",credentials.store_type,"--ks-key-alias",credentials.alias,
            "--ks-pass","env:W2N_STORE_PASSWORD","--key-pass","env:W2N_KEY_PASSWORD",
            "--out",destination,aligned],credentials.env(tools),stage="APK signing")
        verify_apk(tools,destination,expected)
    finally:
        aligned.unlink(missing_ok=True)
        destination.with_suffix(destination.suffix+".idsig").unlink(missing_ok=True)

def verify_apk(tools, path, expected=None):
    result=run_tool([tools.build_tool("apksigner"),"verify","--verbose","--print-certs",path],
        tools.env,stage="APK signature verification").decode(errors="replace")
    fingerprints=re.findall(r"(?im)^Signer #\d+ certificate SHA-256 digest:\s*([0-9a-f]{64})\s*$",result)
    if len(fingerprints)!=1 or (expected and fingerprints[0].lower()!=expected.lower()):
        raise ToolchainError("APK certificate does not match the expected signing identity")
    run_tool([tools.build_tool("zipalign"),"-c","-P","16","4",path],tools.env,stage="APK alignment verification")
    return fingerprints[0].lower()

def verify_apk_identity(tools, path, config):
    output=run_tool([tools.build_tool("aapt2"),"dump","badging",path],tools.env,
                    stage="APK identity inspection",timeout=60).decode(errors="replace")
    match=re.search(r"(?m)^package: name='([^']+)' versionCode='([^']+)' versionName='([^']+)'",output)
    if not match or match.groups()!=(config.android_package,str(config.build_number),config.version_name):
        raise ToolchainError("APK package or version does not match the project")
    if not re.search(r"(?m)^targetSdkVersion:'36'\s*$",output):
        raise ToolchainError("APK target SDK does not match the configured API 36")

def sign_bundle(tools, credentials, source, destination, expected):
    run_tool([tools.java_tool("jarsigner"),"-keystore",credentials.keystore,
        "-storetype",credentials.store_type,"-storepass:env","W2N_STORE_PASSWORD",
        "-keypass:env","W2N_KEY_PASSWORD","-signedjar",destination,source,credentials.alias],
        credentials.env(tools),stage="AAB signing")
    verifier=Path(__file__).with_name("VerifyBundle.java")
    run_tool([tools.java_tool("java"),verifier,destination,expected],tools.env,stage="AAB signature and certificate verification")
