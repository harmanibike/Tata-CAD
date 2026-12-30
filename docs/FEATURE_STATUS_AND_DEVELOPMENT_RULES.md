# Pro CAD — Feature Status, Development Rules, and Build Notes

**Last updated:** 2026-12-30  
**Repository:** https://github.com/harmanibike/Tata-CAD  
**Active development branch:** `flutter-evaluation`  
**Protected branch:** `main` — keep untouched unless the user explicitly authorizes a merge.

This document is the working checklist and product contract for Pro CAD. Update it whenever a feature is implemented, verified, deferred, or found to have limitations.

## 1. Product identity and non-negotiable rules

Pro CAD is an Android-first, lightweight 2D CAD application.

- No AI functionality of any kind. AI CAD Editor is a visual/interface reference only.
- Modern, clean, minimal interface; drawing canvas remains the main focus.
- Lightweight rendering, restrained animations/effects, efficient memory use.
- Offline-first for core drawing, editing, file operations, and measurement.
- No advertisements.
- English user interface.
- Touch-first UX: pinch zoom, pan, accurate selection, usable touch targets.
- Prefer free/open-source dependencies when practical; comply with all licenses.
- Prioritize drawing correctness, stability, and file fidelity over feature count.
- Never claim a feature is device-tested just because it compiles or passes CI.

## 2. Feature inventory and current status

Status vocabulary:
- **Implemented in source:** code or patch exists in the development branch.
- **CI verified:** relevant automated checks/build passed in a named run.
- **Device verified:** manually tested on a physical Android device.
- **Pending:** not yet implemented or not yet sufficiently verified.

### App shell and usability

| Feature | Status | Notes |
|---|---|---|
| Pro CAD app identity/package | Implemented in build workflow | Package: `com.harmanibike.tatacad`; launcher name Pro CAD. |
| English UI | Implemented in workflow patches | Continue checking newly added dialogs and panels. |
| Lightweight responsive toolbar | CI verified in earlier build | Horizontal scrolling on narrow screens; reduced visual overhead. |
| Responsive layer panel | Implemented in workflow patch | Narrow phones use a width based on screen size. |
| Large drawing workspace | Existing editor foundation | Continue usability checks on different phone sizes. |
| Startup preference restore hardening | Implemented in workflow patch | Defaults should remain usable if preferences fail. |
| No ads / no AI | Product rule | Do not add advertising SDKs or AI services/features. |
| Save state / recovery UX | Pending review | Test interruption, app restart, and unsaved edits. |

### Drawing and editing

| Feature | Status | Notes |
|---|---|---|
| Existing DXF editor foundation | Existing upstream Flutter engine | Verify entity support and behavior on real drawings. |
| Line, circle, arc, ellipse, polyline, text, point | Existing editor tools | Verify each tool on device and test saving/reopening. |
| Rectangle | Implemented by patch | Rectangle is represented as a closed polyline. |
| Move, copy, rotate, scale | Existing editor foundation | Regression-test after every transform-tool change. |
| Mirror | Implemented; CI verified | Build #71 passed. Physical-device behavior still needs confirmation. |
| Offset | CI verified in Build #92; device verification pending | Supports one selected LINE, CIRCLE, straight-segment open/closed POLYLINE/LWPOLYLINE, and a single open two-vertex LWPOLYLINE bulge arc. Curved-arc offset preserves bulge and adjusts radius by signed offset. Mixed line/arc joins, closed curved polylines, self-intersection cleanup, and multiple-entity selection remain unsupported. Straight polyline miters are limited to 10× offset distance. |
| Trim | CI verified for two-tap LINE-to-LINE | Build #80 passed: Trim patch application, Dart analysis, automated tests, Android debug APK build, and artifact upload. Gesture routing now avoids scale-drag handling while Trim is active. Supports only finite LINE-to-LINE intersections; device behavior and geometry edge cases remain unverified. |
| Extend | CI verified in Build #92; device verification pending | V1 supports one LINE target extended to a finite LINE boundary; parallel/coincident lines and targets already reaching the boundary are rejected. Device behavior and geometry edge cases remain unverified. |
| Fillet / Chamfer | Pending | Must handle corner geometry and radius/distance validation. |
| Array / duplicate patterns | Pending | Optional after core modify tools. |
| Undo / Redo | Existing command-stack foundation | Every destructive/editing feature must be undoable and redoable. |

### Layers, annotation, measurement, and output

| Feature | Status | Notes |
|---|---|---|
| Layer manager | Existing editor foundation + responsive/English patches | Visibility, lock, color, current layer, create/rename, delete empty layer, show/hide all. |
| Layer linetype controls | Needs verification | Check persistence and correct DXF round-trip. |
| Layer lineweight controls | Implemented | Dropdown includes ByLayer and common mm widths; verify rendering/export. |
| Aligned dimension | Implemented by patch | Three-tap workflow; verify text, arrows, units, and save fidelity. |
| Distance / angle / area measurement | Existing editor foundation | Verify accuracy and display units. |
| PDF export | Implemented | Current approach captures the canvas into an A4 landscape PDF; it is rasterized, not vector PDF. |
| DXF export | Existing editor foundation | Test versions, layers, units, text, dimensions, and reopening. |
| DWG open/save bridge | Integrated in source and CI workflow | DWG is converted to intermediate DXF for editing; Save as DWG converts back. This is not direct DWG editing. |
| Vector PDF export | Deferred | Intentionally postponed; resume after entity properties, polyline/Offset, dimensions/annotation, and DWG/DXF regression work. |
| Print scale / paper setup | Deferred | Keep current raster PDF available; revisit print setup together with vector PDF later. |

### DWG compatibility and release validation

| Area | Status | Notes |
|---|---|---|
| LibreDWG Android arm64 native library | Native compile/link verified in successful runs | Does not prove Android runtime or drawing fidelity. |
| JNI + Kotlin MethodChannel + Dart service | Integrated in workflow/source | Device runtime still pending. |
| DWG-to-DXF open path | Integrated | Uses app cache and local/offline conversion. |
| DXF-to-DWG Save As path | Integrated | Unsupported entities may be lost or altered. |
| Full DWG fidelity | Not verified; do not claim | LibreDWG has unsupported/partially supported entities, especially advanced/unknown objects. |
| Physical Android open/edit/save/reopen | Pending | Required before release claims. |
| Representative DWG regression fixtures | Pending | Include versions and entities listed in section 5. |
| GPL compliance review | Required before distribution | LibreDWG is GPL-3.0-or-later; review source/notices and distribution obligations. |

## 3. Build and verification record

- **Build #75:** successful; Offset integration, Flutter checks, Android debug APK build, and artifact upload passed. This is CI evidence, not physical-device verification.
- **Build #77:** successful; Trim initial implementation passed Dart analysis, automated tests, Android debug APK build, and artifact upload. This does not verify Trim behavior on a physical device.
- **Build #78:** failed while applying the follow-up touch-routing patch; do not treat it as a successful build.
- **Build #79:** latest observed status was in progress in the native LibreDWG Android build stage.
- **Build #80:** successful. LibreDWG arm64 compile/link, DWG integration, Mirror/Offset/Trim patch application, Dart analysis, automated tests, Android debug APK build, and artifact upload all passed. APK artifact: `Pro-CAD-debug` (Actions run `52624021050`; artifact ID `18188881971`; expires 2027-01-28). CI success is not physical-device verification.
- **Build #82:** successful. LibreDWG arm64 compile/link, native DWG integration, Mirror/Offset/Trim/Extend patch application, Dart analysis, automated tests, Android debug APK build, and artifact upload all passed. APK artifact: `Pro-CAD-debug` (Actions run `52630126236`; artifact ID `18192335202`; 95,876,779 bytes; expires 2027-01-28). CI success is not physical-device verification.
- **Build #92:** successful (Actions run `52644917161`; commit `1c155f179f9f2486bfa900c6238f4f0467fd3f1e`). LibreDWG arm64 compile/link, JNI bridge compile, Offset and Trim patch application, Dart analysis, automated tests, Android debug APK build, and artifact upload all passed. APK artifact: `Pro-CAD-debug` (artifact ID `18195649645`; 95,881,604 bytes; expires 2027-01-29). Signed release APK build/verification/upload were skipped because stable signing secrets were not configured. CI success is not physical-device verification.
- **Build #85:** triggered by stable release-signing workflow changes (Actions run `52638365377`; commit `4a91e155a965ae5b06d4c87862b7abffee4916e9`). Latest observed status: in progress in the LibreDWG Android arm64 compile stage. This run includes the debug APK path and conditionally builds/verifies a signed release APK only when all four GitHub Actions secrets are configured. No permanent release key is present in the repository; signed release output remains pending user-provided secrets.
- **Build #74:** successful; confirms the earlier Offset workflow integration.
- **Build #73:** failed during an earlier Offset integration attempt and was superseded by later successful runs.

Latest workflow status can be checked at:
https://github.com/harmanibike/Tata-CAD/actions?query=branch%3Aflutter-evaluation

A feature is not considered complete merely because its script applied. Require formatting/static analysis, automated tests, Android build, artifact availability, and device validation as appropriate.

### Stable Android release signing\n\n- The workflow can create a signed release APK only when all four repository Actions secrets exist: `PROCAD_KEYSTORE_BASE64`, `PROCAD_KEY_ALIAS`, `PROCAD_KEYSTORE_PASSWORD`, and `PROCAD_KEY_PASSWORD`.\n- The keystore and passwords must never be committed or pasted into chat. Keep an encrypted offline backup of the keystore; losing it prevents normal updates signed with the same identity.\n- The debug APK remains a separate CI artifact and does not provide a stable update identity across GitHub runners.\n- Do not mark release signing complete until the user configures the secrets and CI verifies the release APK certificate.\n\n## 4. Rules for implementing every new feature

1. Work only on `flutter-evaluation`; do not push feature work to `main`.
2. Inspect the actual pinned upstream source, model classes, command stack, gesture routing, and rendering path before coding. Do not guess API names or patch anchors.
3. Implement the smallest reliable scope first. State supported entity types and limitations clearly.
4. Keep CAD geometry in world coordinates and use the existing coordinate/snap conventions.
5. Respect entity Z values and other geometry metadata when transforming 3D-capable entities.
6. Use the existing command/undo architecture. New edits must support Undo and Redo.
7. Preserve handles, layers, colors, linetypes, lineweights, text styles, and other entity properties unless the operation intentionally changes them.
8. Validate edge cases: zero-length geometry, parallel lines, coincident points, invalid radii, empty selection, locked layers, and unsupported entities.
9. Never silently corrupt or discard unsupported drawing data. Warn the user when conversion or editing may lose fidelity.
10. Keep touch gestures predictable: distinguish selection, drag preview, confirmation, cancellation, and snapping.
11. Keep UI responsive on narrow Android screens; no overflow, hidden controls, or oversized permanent panels.
12. Keep the app offline for core workflows. No account, cloud, telemetry, ad, or AI dependency without explicit approval.
13. Add or update automated tests for geometry and commands; run formatter, analyzer, tests, and Android build.
14. Inspect the actual CI run and logs. Report failures honestly and fix the cause before proceeding.
15. Test on a physical Android device when possible. CI success does not prove runtime stability or DWG fidelity.
16. Update this checklist and relevant technical documentation in the same development branch when status changes.
17. Do not publish or distribute builds containing dependencies until license obligations are reviewed.

## 5. Required regression test drawings

Use small, controlled sample drawings first, then real-world DWG/DXF files. Include:

- LINE, CIRCLE, ARC, ELLIPSE, LWPOLYLINE, POLYLINE (open and closed).
- TEXT, MTEXT, aligned/rotated dimensions.
- BLOCK / INSERT and nested blocks.
- HATCH, SPLINE, 3DFACE, SOLID.
- Multiple layers, hidden/locked layers, colors, linetypes, lineweights.
- Different units and drawing scales.
- XREF, proxy/AEC, and unknown/advanced entities where available.
- Large drawings with many entities and drawings with very small/very large coordinate ranges.

For each file, check: open, visual geometry, selection, edit, undo, redo, save, close, reopen, and compare against the original. For DWG, test both DWG-to-DXF and edited-DXF-to-DWG round trips.

## 6. Recommended development order

1. Validate the current Mirror, Offset, and Trim tools on a physical Android device; add focused geometry and Undo/Redo tests.
2. Add Extend for LINE segments with explicit boundary/target selection and finite-intersection validation.
3. Improve polyline editing and Offset support for line-segment polylines, only after robust geometry tests.
4. Add Fillet and Chamfer.
5. Improve dimensions, text, snapping, and entity properties.
6. Run DWG/DXF compatibility and performance regression tests.
7. Complete device validation, accessibility/usability checks, and license review before release.
8. Resume vector PDF export and print setup only after the higher-priority editing, annotation, and DWG compatibility work is stable.

## 6A. Next recommended feature batch (2026-12-30)

The following work is recommended after the current toolbar/native-DWG build is green. Preserve the existing offline-first and no-AI/no-ads product rules.

1. **Entity properties panel (highest next UI priority):** inspect and edit selected entity layer, color (ByLayer/explicit), linetype, and lineweight; respect locked layers and preserve properties through save/reopen. Keep it contextual and collapsible so the canvas remains dominant.
2. **Polyline editing and Offset hardening:** expand supported geometry incrementally, starting with tested straight-segment LWPOLYLINE cases; add regression tests for closed shapes, bulges, self-intersections, and undo/redo before enabling wider scope.
3. **Dimension and annotation reliability:** validate aligned dimensions, text placement, arrows, units/precision, and DXF round-trip; add text height/style controls.
4. **DWG fidelity / performance suite:** test representative real drawings including blocks, hatches, splines, dimensions, layers, large coordinates, and unsupported entities; warn on lossy conversion rather than silently dropping data.
5. **Vector PDF and print setup — DEFERRED:** do not spend development time on vector PDF or expanded print setup until priorities 1–4 are implemented and regression-tested. Keep the existing raster PDF workflow working; do not remove or destabilize it.

Do not start a broad geometry feature (such as Fillet/Chamfer) ahead of correctness work and regression tests. Each batch must follow the Definition of Done below.

## 7. Definition of done

A feature may be labelled **complete** only when:
- its supported scope and limitations are documented;
- UI and geometry behavior are implemented;
- Undo/Redo works;
- tests and static analysis pass;
- Android build succeeds;
- relevant file round-trip tests pass;
- physical-device testing is completed where the feature affects runtime/touch/file I/O;
- existing tools and sample drawings show no regression.


## 6B. User priority update (2026-12-30)

The user explicitly requested that vector PDF be postponed while the other recommended features are developed first. This is a scheduling decision, not a cancellation. Continue with entity properties, polyline editing/Offset hardening, dimension and annotation reliability, and DWG/DXF fidelity/performance regression work. Keep the current raster PDF export intact and stable. Revisit vector PDF and print setup only after those higher-priority areas are completed and tested.


## 6C. Entity Properties implementation batch (2026-12-30)

The mobile integration script now injects editable style controls into the existing contextual entity property sheet:
- Move a single selected entity to an unlocked drawing layer.
- Set entity color to ByLayer or ACI 1–9; preserve and display an existing ACI override outside that quick-pick range.
- Set linetype to ByLayer or a linetype defined in the drawing.
- Set lineweight to ByLayer or one of the common explicit millimetre values; preserve an existing non-standard value.
- Route each change through the existing `modifyEntity` / `CommandModifyProps` command path so Undo/Redo and DXF save use the normal document model; retain the edited entity selection so the panel supports successive changes.
- Disable editing when the entity is on a locked layer or when multiple entities are selected. Unlock the layer first; multi-entity property editing remains out of scope for this first pass.

This is an implementation step, **not a completion claim**. The next CI run must verify the generated Dart source with formatter, analyzer, tests, and Android build. Follow up with round-trip checks for ByLayer/explicit color, linetype, lineweight, layer reassignment, and Undo/Redo. The current ACI quick-pick exposes 1–9 only; expand the palette after validating the UI and color mapping.
