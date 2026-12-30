# Pro CAD — Product Direction and Design Reference

**Status:** Product baseline  
**Repository:** https://github.com/harmanibike/Tata-CAD  
**Development branch:** `flutter-evaluation`  
**Protected branch:** `main` — do not modify as part of this work.

> **Project record:** The authoritative feature checklist, implementation status, development rules, build notes, regression tests, and definition of done are maintained in [FEATURE_STATUS_AND_DEVELOPMENT_RULES.md](FEATURE_STATUS_AND_DEVELOPMENT_RULES.md). Update that document whenever project status changes.

## Product vision

Pro CAD is a lightweight, modern 2D CAD application for Android. Its visual direction should take inspiration from the clean, minimal, contemporary interface of AI CAD Editor, but **Pro CAD must not include AI features**. The reference is visual and interaction design only; it is not a request to add AI functionality.

The product should feel approachable on a phone while retaining practical CAD drafting and editing capabilities comparable in workflow ambition to DWG FastView.

## Non-negotiable principles

- **No AI:** no AI assistant, AI drawing generation, AI analysis, AI command features, or AI service dependency.
- **Lightweight:** prioritize responsive rendering, efficient memory use, small practical app footprint, and low-overhead UI effects.
- **Modern and minimal:** clean visual hierarchy, restrained controls, clear icons, uncluttered panels, and a large drawing workspace.
- **Offline-first:** core drafting, editing, file handling, and measurement workflows should work offline.
- **No advertisements.**
- **English UI:** use English for user-facing application text to keep the interface universal.
- **Android-first touch UX:** support pinch zoom, pan, accurate selection, and appropriately sized touch targets.
- **Open-source preference:** prefer free/open-source dependencies where practical and comply with their licenses.

## Interface and interaction direction

- Keep the drawing canvas as the primary focus and maximize its usable area.
- Use compact, responsive toolbars; on narrow phones, tools may scroll horizontally instead of overflowing the screen.
- Group tools into clear categories such as Draw, Modify, Annotate, Layers, and Measure.
- Show contextual properties when an entity is selected rather than keeping large panels permanently open.
- Prefer lightweight surfaces and avoid expensive visual effects when they do not materially improve usability.
- Provide clear save state, file information, warnings, and non-intrusive feedback.

## Accepted Android toolbar reference (2026-12-30)

The user approved the supplied white-background CAD mobile screenshot as the primary interaction reference. Apply this direction to the Pro CAD viewer:

- Header: back navigation, drawing filename, model/units/entity-count summary, and a compact overflow menu.
- Compact status/control row: active layer selector plus Snap, Ortho, and Grid toggles.
- Bottom navigation: six labelled categories — **Draw**, **Edit**, **Measure**, **Markup**, **Layer**, and **View**.
- Each category opens a compact contextual tool panel; do not permanently show every CAD command.
- Keep the drawing canvas dominant, with floating zoom/fit controls that do not overlap the bottom navigation.
- Default to a clean light drawing workspace; retain the existing dark/blueprint themes as optional themes.
- Use simple consistent icons, readable labels, touch-friendly targets, and responsive layout for portrait and landscape.
- Preserve existing CAD command behavior and undo/redo; UI reorganization must not silently change geometry operations.
- Keep the UI lightweight: avoid heavy blur, large permanent panels, and unnecessary animation.

This is an accepted design target. Implementation is now injected by scripts/modernize_mobile_ui.py during the Flutter Android workflow. Treat it as pending verification until Flutter analysis, tests, and APK packaging succeed; the source submodule itself remains pinned and unmodified.

## Functional direction

Develop toward a practical 2D CAD editor with:

1. DWG and DXF file opening, editing, and saving.
2. Core drawing tools: line, polyline, rectangle, circle, arc, and text.
3. Modify tools: move, copy, rotate, mirror, scale, offset, trim, and delete.
4. Layer management: visibility, color, linetype, and lineweight.
5. Dimensions and annotations.
6. Measurement: distance, angle, area, perimeter, and coordinates where supported.
7. Selection, snapping, undo/redo, zoom, and pan.
8. Export to PDF and supported CAD formats.

Prioritize stability and correctness over simply increasing the number of tools. Clearly communicate unsupported entities or conversion limitations.

## DWG compatibility and quality expectations

Do not describe the current DWG workflow as fully direct or fully compatible unless verified. Where a DWG-to-DXF conversion bridge is used, preserve and disclose its limitations. Complex or unsupported entities may not round-trip perfectly.

Validate real drawings on Android devices, including geometry, layers, units, linetypes, colors, dimensions, blocks, hatches, splines, and other supported entities. A successful CI build is not a substitute for device-level and drawing-fidelity testing.

## Development and release safeguards

- Continue feature work on `flutter-evaluation`.
- Keep `main` safe and untouched unless the user explicitly authorizes a merge or change.
- Run formatting, static analysis, automated tests, and Android builds for changes.
- Distinguish clearly between code committed, CI build success, APK artifact availability, and real-device validation.
- Do not claim a feature works on-device until it has been tested on a device.
- Review dependency licenses before distribution; retain required notices and source obligations.

## Acceptance checklist for new features

Before considering a feature complete, check that it:
- follows the no-AI product rule;
- keeps the interface modern, minimal, and phone-friendly;
- does not introduce unnecessary runtime or memory overhead;
- works offline when it belongs to the core CAD workflow;
- does not cause toolbar overflow or hide essential drawing controls;
- preserves existing drawings as safely as possible;
- has automated checks and, where relevant, real-device validation.
