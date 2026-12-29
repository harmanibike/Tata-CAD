#!/usr/bin/env python3
"""Configure stable Pro CAD Android release signing from GitHub Actions secrets.

The keystore is never committed. Without all required secrets this script leaves
the debug workflow intact and reports that a signed release cannot be produced.
"""
from pathlib import Path
import base64
import os
import sys

app = Path("third_party/cad_viewer_flt/android/app")
android = Path("third_party/cad_viewer_flt/android")
gradle = app / "build.gradle.kts"

required = {
    "PROCAD_KEYSTORE_BASE64": os.environ.get("PROCAD_KEYSTORE_BASE64", ""),
    "PROCAD_KEY_ALIAS": os.environ.get("PROCAD_KEY_ALIAS", ""),
    "PROCAD_KEYSTORE_PASSWORD": os.environ.get("PROCAD_KEYSTORE_PASSWORD", ""),
    "PROCAD_KEY_PASSWORD": os.environ.get("PROCAD_KEY_PASSWORD", ""),
}
enabled = all(required.values())

if enabled:
    try:
        data = base64.b64decode(required["PROCAD_KEYSTORE_BASE64"], validate=True)
    except Exception as exc:
        raise SystemExit(f"Invalid PROCAD_KEYSTORE_BASE64: {exc}")
    if len(data) < 1024:
        raise SystemExit("Decoded keystore is unexpectedly small; refusing release signing.")
    app.mkdir(parents=True, exist_ok=True)
    (app / "procad-release.jks").write_bytes(data)
    props = (
        "storeFile=app/procad-release.jks\\n"
        f"storePassword={required['PROCAD_KEYSTORE_PASSWORD']}\\n"
        f"keyAlias={required['PROCAD_KEY_ALIAS']}\\n"
        f"keyPassword={required['PROCAD_KEY_PASSWORD']}\\n"
    )
    (android / "key.properties").write_text(props)
    source = gradle.read_text()
    if "create(\"procadRelease\")" not in source:
        old = """    buildTypes {
        release {
            // TODO: Add your own signing config for the release build.
            // Signing with the debug keys for now, so `flutter run --release` works.
            signingConfig = signingConfigs.getByName("debug")
        }
    }"""
        new = """    val signingProperties = java.util.Properties().apply {
        val signingFile = rootProject.file("key.properties")
        if (signingFile.exists()) {
            signingFile.inputStream().use { load(it) }
        }
    }

    signingConfigs {
        create("procadRelease") {
            val storePath = signingProperties.getProperty("storeFile")
                ?: error("Missing storeFile in key.properties")
            storeFile = rootProject.file(storePath)
            storePassword = signingProperties.getProperty("storePassword")
            keyAlias = signingProperties.getProperty("keyAlias")
            keyPassword = signingProperties.getProperty("keyPassword")
        }
    }

    buildTypes {
        release {
            signingConfig = signingConfigs.getByName("procadRelease")
        }
    }"""
        if old not in source:
            raise SystemExit("Release signing block did not match pinned Gradle source; refusing unsafe patch.")
        gradle.write_text(source.replace(old, new, 1))
    print("Stable Pro CAD release signing configured from GitHub Secrets.")
else:
    print("Release signing secrets are incomplete; signed release build will be skipped.")

output = os.environ.get("GITHUB_OUTPUT")
if output:
    with open(output, "a", encoding="utf-8") as handle:
        handle.write(f"enabled={'true' if enabled else 'false'}\\n")
