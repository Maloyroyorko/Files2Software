"""Export Kotlin Android source from a verified project."""
import json
from desktop.core.screens import native_screens
from desktop.core.compliance import validate_policy_links, write_report
from pathlib import Path
import shutil
import tempfile
import xml.etree.ElementTree as ET
from desktop.core.projects import Project
from desktop.core.ownership import OwnershipSession
from desktop.core.assets import normalize_icon

TEMPLATE = Path(__file__).resolve().parent / "templates"

def android_string(value):
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"').replace("'", "\\'") + '"'

def export_android(project: Project, ownership: OwnershipSession, destination: Path):
    validate_policy_links(project)
    if not ownership.permits(project.config):
        raise ValueError("Verify every configured domain before exporting Android source")
    if destination.exists() or destination.is_symlink():
        raise FileExistsError("Choose a new destination directory")
    config = project.config
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
        root = Path(temp) / "source"
        shutil.copytree(TEMPLATE, root)
        app = root / "app"
        src = app / "src/main"
        (app / "build.gradle.kts").write_text(f"""plugins {{
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}}
android {{
    namespace = "studio.web2native.shell"
    compileSdk = 36
    defaultConfig {{
        applicationId = "{config.android_package}"
        minSdk = 24
        targetSdk = 36
        versionCode = {config.build_number}
        versionName = "{config.version_name}"
    }}
    compileOptions {{
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }}
    kotlinOptions {{ jvmTarget = "17" }}
}}
""", encoding="utf-8")
        features = project.branding.features
        ns = "http://schemas.android.com/apk/res/android"
        ET.register_namespace("android", ns)
        attr = lambda name: "{" + ns + "}" + name
        manifest = ET.parse(src / "AndroidManifest.xml")
        application = manifest.find("application")
        activity = application.find("activity")
        activity.set(attr("launchMode"), "singleTop")
        if features.deep_links:
            for domain in config.navigation_domains:
                intent = ET.SubElement(activity, "intent-filter", {attr("autoVerify"): "true"})
                ET.SubElement(intent, "action", {attr("name"): "android.intent.action.VIEW"})
                for category in ("DEFAULT", "BROWSABLE"):
                    ET.SubElement(intent, "category", {attr("name"): "android.intent.category." + category})
                ET.SubElement(intent, "data", {attr("scheme"): "https", attr("host"): domain})
        if features.firebase_app_id:
            (root / "gradle.properties").write_text("android.useAndroidX=true\n", encoding="utf-8")
            manifest.getroot().insert(1, ET.Element("uses-permission", {attr("name"): "android.permission.POST_NOTIFICATIONS"}))
            application.set(attr("name"), "studio.web2native.shell.PushApplication")
            for key in ("firebase_messaging_auto_init_enabled", "firebase_analytics_collection_enabled"):
                ET.SubElement(application, "meta-data", {attr("name"): key, attr("value"): "false"})
            service = ET.SubElement(application, "service", {attr("name"): "studio.web2native.shell.PushService", attr("exported"): "false"})
            intent = ET.SubElement(service, "intent-filter")
            ET.SubElement(intent, "action", {attr("name"): "com.google.firebase.MESSAGING_EVENT"})
            with (app / "build.gradle.kts").open("a", encoding="utf-8") as stream:
                stream.write('\ndependencies { implementation("com.google.firebase:firebase-messaging:24.1.2") }\n')
            shutil.copyfile(TEMPLATE.parent / "optional/FcmPush.kt", src / "java/studio/web2native/shell/MobilePush.kt")
        manifest.write(src / "AndroidManifest.xml", encoding="utf-8", xml_declaration=True)
        assets = src / "assets"
        assets.mkdir()
        (assets / "project.json").write_text(json.dumps({
            "website_url": config.website_url, "domains": config.navigation_domains,
            **project.branding.model_dump(), "screens": native_screens(project, "android"), "app_name": config.app_name
        }, ensure_ascii=True, indent=2), encoding="utf-8")
        values = src / "res/values"
        values.mkdir(parents=True, exist_ok=True)
        resources = ET.Element("resources")
        ET.SubElement(resources, "string", name="app_name", formatted="false").text = android_string(config.app_name)
        style = ET.SubElement(resources, "style", name="AppTheme", parent="android:style/Theme.Material.Light.NoActionBar" if not project.branding.dark else "android:style/Theme.Material.NoActionBar")
        ET.SubElement(style, "item", name="android:colorAccent").text = project.branding.accent
        ET.ElementTree(resources).write(values / "generated.xml", encoding="utf-8", xml_declaration=True)
        drawable = src / "res/drawable"
        drawable.mkdir()
        if project.icon:
            (drawable / "app_icon.png").write_bytes(normalize_icon(project.icon))
        else:
            (drawable / "app_icon.xml").write_text('<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="48dp" android:height="48dp" android:viewportWidth="48" android:viewportHeight="48"><path android:fillColor="#222222" android:pathData="M4,4H44V44H4Z"/><path android:fillColor="#FFFFFF" android:pathData="M10,13H38V18H10ZM10,22H38V35H10Z"/></vector>', encoding="utf-8")
        (root / "README.md").write_text("# Android source\nGenerated by Web2Native Studio | Maloy Roy Orko – Web Security Insights.\nSource only. Use JDK 17, Gradle 8.11.1 and Android SDK 36. Use Web2Native Studio to build and sign owner-controlled artifacts. Store compliance review is separate.\n", encoding="utf-8")
        # Exclusive destination creation guards against accidental overwrite.
        write_report(project, ownership, root / "store-readiness.json")
        destination.mkdir()
        try:
            for source in root.iterdir():
                shutil.move(str(source), destination / source.name)
        except Exception:
            shutil.rmtree(destination)
            raise
    return destination
