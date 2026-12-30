"""Generate an immutable native Xcode project from an ownership-verified configuration."""
import base64
import json
from desktop.core.screens import native_screens
from desktop.core.compliance import validate_policy_links, write_report
import plistlib
from io import BytesIO
from pathlib import Path
import re
import shutil
import tempfile
from PIL import Image, ImageDraw
from desktop.core.assets import normalize_icon, MAX_IMAGE_BYTES
from desktop.core.config import ProjectConfig
from desktop.core.projects import Project, Branding

TEMPLATE = Path(__file__).resolve().parent / "templates"
MAX_HANDOFF = 6 * 1024 * 1024

def validate_ios(project):
    validate_policy_links(project)
    if "$(" in project.config.app_name or "${" in project.config.app_name:
        raise ValueError("iOS display name must not contain build-setting substitutions")
    if len(project.config.navigation_domains) > 10:
        raise ValueError("iOS App-Bound Domains supports at most ten verified domains")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*(?:\.[A-Za-z0-9][A-Za-z0-9-]*)+", project.config.ios_bundle):
        raise ValueError("Use a valid reverse-DNS iOS bundle identifier")

def write_handoff(project, path):
    validate_ios(project)
    content = {"config":project.config.model_dump(mode="json"),
               "branding":project.branding.model_dump(mode="json"),
               "icon":base64.b64encode(normalize_icon(project.icon)).decode("ascii") if project.icon else None}
    with path.open("x",encoding="utf-8") as stream:
        json.dump(content,stream,ensure_ascii=True,indent=2)

def read_handoff(path):
    with path.open("rb") as stream: raw=stream.read(MAX_HANDOFF+1)
    if len(raw)>MAX_HANDOFF: raise ValueError("Handoff file too large")
    data=json.loads(raw)
    if not isinstance(data,dict) or set(data)!={"config","branding","icon"}:
        raise ValueError("Invalid iOS handoff; only configuration, branding and icon accepted")
    config=ProjectConfig.model_validate_json(json.dumps(data["config"]))
    branding=Branding.model_validate(data["branding"])
    icon=None
    if data["icon"] is not None:
        if not isinstance(data["icon"],str):raise ValueError("Invalid handoff icon")
        icon=base64.b64decode(data["icon"],validate=True)
        if len(icon)>MAX_IMAGE_BYTES:raise ValueError("Handoff icon too large")
        icon=normalize_icon(icon)
    project=Project("handoff",1,config,branding,icon)
    validate_ios(project)
    return project

def icon_png(project, destination):
    background=Image.new("RGB",(1024,1024),project.branding.accent)
    if project.icon:
        with Image.open(BytesIO(normalize_icon(project.icon))) as image:
            rgba=image.convert("RGBA").resize((1024,1024),Image.Resampling.LANCZOS)
            background.paste(rgba,(0,0),rgba)
    else:
        draw=ImageDraw.Draw(background)
        draw.rounded_rectangle((205,205,819,819),radius=105,fill="white")
        draw.rounded_rectangle((295,320,729,704),radius=42,fill=project.branding.accent)
        draw.rectangle((335,385,689,419),fill="white")
        draw.rectangle((335,465,689,636),fill="white")
    background.save(destination,format="PNG")

def export_ios(project, ownership, destination):
    validate_ios(project)
    if not ownership.permits(project.config):
        raise ValueError("Verify every configured domain before exporting iOS source")
    if destination.exists() or destination.is_symlink():
        raise FileExistsError("Choose a new output directory")
    config=project.config
    destination.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
        root=Path(temp)/"source"
        shutil.copytree(TEMPLATE,root)
        app=root/"App"
        (root/"Config.xcconfig").write_text(
            f"PRODUCT_BUNDLE_IDENTIFIER = {config.ios_bundle}\nMARKETING_VERSION = {config.version_name}\nCURRENT_PROJECT_VERSION = {config.build_number}\n",encoding="utf-8")
        features = project.branding.features
        entitlements = {}
        if features.deep_links:
            entitlements["com.apple.developer.associated-domains"] = ["applinks:" + domain for domain in config.navigation_domains]
        if features.ios_push:
            entitlements["aps-environment"] = "production"
        if entitlements:
            with (app/"Capabilities.entitlements").open("wb") as handle: plistlib.dump(entitlements, handle)
            with (root/"Config.xcconfig").open("a", encoding="utf-8") as handle:
                handle.write("CODE_SIGN_ENTITLEMENTS = App/Capabilities.entitlements\n")
        info={
            "CFBundleDevelopmentRegion":"en","CFBundleDisplayName":config.app_name,
            "CFBundleExecutable":"$(EXECUTABLE_NAME)","CFBundleIdentifier":"$(PRODUCT_BUNDLE_IDENTIFIER)",
            "CFBundleInfoDictionaryVersion":"6.0","CFBundleName":"$(PRODUCT_NAME)","CFBundlePackageType":"APPL",
            "CFBundleShortVersionString":"$(MARKETING_VERSION)","CFBundleVersion":"$(CURRENT_PROJECT_VERSION)",
            "LSRequiresIPhoneOS":True,"UIApplicationSceneManifest":{"UIApplicationSupportsMultipleScenes":False,
                "UISceneConfigurations":{"UIWindowSceneSessionRoleApplication":[{"UISceneConfigurationName":"Default Configuration","UISceneDelegateClassName":"$(PRODUCT_MODULE_NAME).SceneDelegate"}]}},
            "UILaunchScreen":{},"UISupportedInterfaceOrientations":["UIInterfaceOrientationPortrait","UIInterfaceOrientationLandscapeLeft","UIInterfaceOrientationLandscapeRight"],
            "UISupportedInterfaceOrientations~ipad":["UIInterfaceOrientationPortrait","UIInterfaceOrientationPortraitUpsideDown","UIInterfaceOrientationLandscapeLeft","UIInterfaceOrientationLandscapeRight"],
            "WKAppBoundDomains":list(config.navigation_domains),"NSAppTransportSecurity":{"NSAllowsArbitraryLoads":False}
        }
        with (app/"Info.plist").open("wb") as handle: plistlib.dump(info,handle)
        (app/"ProjectConfig.json").write_text(json.dumps({"website_url":config.website_url,"domains":config.navigation_domains,**project.branding.model_dump(), "screens": native_screens(project, "ios"), "app_name": config.app_name},ensure_ascii=True,indent=2),encoding="utf-8")
        assets=app/"Assets.xcassets";icons=assets/"AppIcon.appiconset";icons.mkdir(parents=True)
        (assets/"Contents.json").write_text(json.dumps({"info":{"author":"xcode","version":1}}),encoding="utf-8")
        (icons/"Contents.json").write_text(json.dumps({"images":[{"filename":"AppIcon.png","idiom":"universal","platform":"ios","size":"1024x1024"}],"info":{"author":"xcode","version":1}}),encoding="utf-8")
        icon_png(project,icons/"AppIcon.png")
        logo=assets/"BrandLogo.imageset";logo.mkdir()
        (logo/"Contents.json").write_text(json.dumps({"images":[{"filename":"logo.png","idiom":"universal"}],"info":{"author":"xcode","version":1}}),encoding="utf-8")
        shutil.copyfile(icons/"AppIcon.png",logo/"logo.png")
        write_handoff(project,root/"handoff.json")
        (root/"README.md").write_text("# Native iOS source\nGenerated by Web2Native Studio | Maloy Roy Orko – Web Security Insights.\nOpen Web2Native.xcodeproj on macOS. Use the handoff with the Web2Native Mac runner for a freshly verified build. No signing credentials are included.\n",encoding="utf-8")
        write_report(project, ownership, root / "store-readiness.json")
        destination.mkdir()
        try:
            for item in root.iterdir():shutil.move(str(item),destination/item.name)
        except Exception:
            shutil.rmtree(destination)
            raise
    return destination
