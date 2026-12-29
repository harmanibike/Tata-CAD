# Native DWG Engine for Pro CAD (Android / Offline)

## Goal

Add offline DWG open, edit, and save support to Pro CAD on Android. The engine must run on-device; no upload or cloud conversion is part of this design.

## Candidate engine

LibreDWG is the selected first open-source candidate:
- It is a C library that reads and writes DWG and DXF.
- Its upstream license is GNU GPL version 3 or later.
- Upstream documents that some advanced/unknown R2010+ objects can be skipped and that some entities are not fully supported.
- Upstream repository: https://github.com/LibreDWG/libredwg
- Pinned source revision for the Android build probe: `75f2f1f12e96e0ddcfc2d8a5853db73c6fc59a23`.

ODA Drawings SDK is a technically stronger alternative with Android support and native DWG view/edit/save, but it is a commercial SDK and is not the default choice for a free/open-source offline build.

## Important licensing decision

Bundling LibreDWG into a distributed Android application introduces GPL-3.0-or-later obligations for the combined distribution. Before publishing APKs that contain it, review the app's licensing, provide corresponding source and notices as required, and make sure the distribution model is GPL-compatible. Do not describe this dependency as MIT.

## Integration stages

1. **Android NDK build probe** — cross-compile LibreDWG as a static arm64-v8a library in CI, with both DWG read and write enabled. This proves only that the native library compiles; it does not yet integrate DWG into the app.
2. **Native bridge scaffold** — `native/libredwg/android_dwg_bridge.c` now contains a JNI conversion entry point for DWG-to-DXF and DXF-to-DWG, uses the pinned public LibreDWG API, releases JNI strings, frees the drawing, and returns explicit status messages. It is source scaffolding only: it is not yet compiled into the APK or callable from Flutter. The next integration step is to add the Kotlin MethodChannel, CMake target, link dependencies, and Dart service, then validate on-device.
3. **Flutter integration** — call the bridge locally using a MethodChannel or FFI. On open, decode DWG to an app-cache DXF and pass it to the existing editor. On Save As DWG, write the edited DXF back through LibreDWG. All operations remain offline.
3. **Flutter integration** — call the bridge locally using a MethodChannel or FFI. On open, decode DWG to an app-cache DXF and pass it to the existing editor. On Save As DWG, write the edited DXF back through LibreDWG. All operations remain offline.
4. **Fidelity and safety tests** — test representative DWG versions and entities (LINE, ARC, CIRCLE, LWPOLYLINE, TEXT/MTEXT, DIMENSION, BLOCK/INSERT, HATCH, SPLINE, XREF, proxy/AEC objects). Verify round-trip geometry, layers, units, linetypes, colors, lineweights and dimensions. Warn when unsupported objects may be lost.
5. **Release gate** — do not advertise native DWG support until an Android device test confirms open/edit/save/reopen and the round-trip fixtures pass.

## Current status

- Existing Pro CAD build supports DXF through the Flutter CAD engine.
- This CI probe is the first native DWG-engine milestone.\n- A first JNI conversion bridge source file has been committed, but it is not yet linked into the Android app.
- DWG is **not yet integrated** into the Android app by this document alone.
- A successful NDK probe is not proof of DWG functionality on a phone.

## Android ABI

Start with `arm64-v8a`, the primary modern Android ABI. Add `armeabi-v7a` and `x86_64` only after the first build and runtime test are stable.
