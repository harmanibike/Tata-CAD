from pathlib import Path

def patch(path, old, new, label):
    p = Path(path)
    source = p.read_text()
    if new in source:
        return
    if old not in source:
        raise SystemExit(f"Could not safely locate {label} in {path}")
    p.write_text(source.replace(old, new, 1))

# Trim v1 deliberately supports a single LINE cutting boundary and a single
# LINE target. First tap chooses the cutting line; second tap chooses the side
# of the target line to remove. The original entity's metadata is retained.
patch(
    "lib/controllers/cad_view_model.dart",
    "  mirror,\n  offset,\n  measureDistance,",
    "  mirror,\n  offset,\n  trim,\n  measureDistance,",
    "Trim tool mode",
)

patch(
    "lib/controllers/cad_view_model.dart",
    "  ToolMode toolMode = ToolMode.select;\n  MeasureMode measureMode = MeasureMode.none;",
    "  ToolMode toolMode = ToolMode.select;\n  String? _trimCuttingHandle;\n  MeasureMode measureMode = MeasureMode.none;",
    "Trim cutting-edge state",
)

patch(
    "lib/controllers/cad_view_model.dart",
    "      case ToolMode.point:\n        _commitPoint(snapped);\n      case ToolMode.text:",
    "      case ToolMode.point:\n        _commitPoint(snapped);\n      case ToolMode.trim:\n        _trimTap(snapped);\n      case ToolMode.text:",
    "Trim tap routing",
)

patch(
    "lib/controllers/cad_view_model.dart",
    "  void _draftLine(CadPoint3 p) {",
    """  /// Two-tap Trim: choose a LINE cutting edge, then tap the portion of a
  /// second LINE to remove. Only finite segment intersections are accepted.
  void _trimTap(CadPoint3 point) {
    final doc = _document;
    if (doc == null) return;

    final hit = hitTest(point.x, point.y);
    if (_trimCuttingHandle == null) {
      if (hit is! CadLine) {
        error = 'Trim: tap a LINE to use as the cutting edge.';
        notifyListeners();
        return;
      }
      final layer = doc.layerByName(hit.layer);
      if (layer != null && (layer.locked || layer.frozen)) {
        error = 'Trim: the cutting line is on a locked layer.';
        notifyListeners();
        return;
      }
      _trimCuttingHandle = hit.handle;
      error = 'Trim: now tap the part of another LINE to remove.';
      notifyListeners();
      return;
    }

    final cutting = doc.getEntity(_trimCuttingHandle!);
    if (hit is! CadLine || cutting is! CadLine || hit.handle == cutting.handle) {
      error = 'Trim: tap a different LINE segment.';
      notifyListeners();
      return;
    }
    final targetLayer = doc.layerByName(hit.layer);
    if (targetLayer != null && (targetLayer.locked || targetLayer.frozen)) {
      error = 'Trim: the target line is on a locked layer.';
      notifyListeners();
      return;
    }

    final rx = hit.x2 - hit.x1;
    final ry = hit.y2 - hit.y1;
    final sx = cutting.x2 - cutting.x1;
    final sy = cutting.y2 - cutting.y1;
    final denominator = rx * sy - ry * sx;
    if (denominator.abs() < 1e-10) {
      error = 'Trim: lines are parallel or overlapping.';
      notifyListeners();
      return;
    }

    final qpx = cutting.x1 - hit.x1;
    final qpy = cutting.y1 - hit.y1;
    final t = (qpx * sy - qpy * sx) / denominator;
    final u = (qpx * ry - qpy * rx) / denominator;
    const epsilon = 1e-8;
    if (t <= epsilon || t >= 1 - epsilon || u < -epsilon || u > 1 + epsilon) {
      error = 'Trim: the cutting line must intersect inside the target LINE.';
      notifyListeners();
      return;
    }

    final lengthSq = rx * rx + ry * ry;
    if (lengthSq < 1e-18) {
      error = 'Trim: zero-length target line.';
      notifyListeners();
      return;
    }
    final clickT = ((point.x - hit.x1) * rx + (point.y - hit.y1) * ry) / lengthSq;
    if ((clickT - t).abs() < 1e-6) {
      error = 'Trim: tap clearly on the side you want to remove.';
      notifyListeners();
      return;
    }

    final ix = hit.x1 + t * rx;
    final iy = hit.y1 + t * ry;
    final trimmed = clickT < t
        ? hit.copyWith(x1: ix, y1: iy)
        : hit.copyWith(x2: ix, y2: iy);

    _commitCommand(CommandModifyProps(hit.handle, hit, trimmed));
    _trimCuttingHandle = null;
    error = null;
    setTool(ToolMode.select);
  }

  void _draftLine(CadPoint3 p) {""",
    "Trim geometry operation",
)

# Clear a pending cutting edge whenever the user exits or changes tools.
patch(
    "lib/controllers/cad_view_model.dart",
    "  void setTool(ToolMode mode) {\n    toolMode = mode;",
    "  void setTool(ToolMode mode) {\n    if (mode != ToolMode.trim) _trimCuttingHandle = null;\n    toolMode = mode;",
    "Trim state reset",
)

toolbar = Path("lib/widgets/toolbar_edit.dart")
source = toolbar.read_text()
if "(ToolMode.trim," not in source:
    lines = source.splitlines(keepends=True)
    for index, line in enumerate(lines):
        if "(ToolMode.offset," in line:
            lines.insert(
                index + 1,
                "      (ToolMode.trim, Icons.content_cut, 'Trim (Line)'),\\n",
            )
            break
    else:
        raise SystemExit("Could not safely locate Offset toolbar action")
    toolbar.write_text("".join(lines))

patch(
    "lib/screens/viewer_screen.dart",
    "    if (details.pointerCount >= 2) {\n      _lastScale = 1;\n      return;\n    }\n    if (vm.isDrawingTool || vm.measureMode != MeasureMode.none) {",
    "    if (details.pointerCount >= 2) {\n      _lastScale = 1;\n      return;\n    }\n    if (vm.toolMode == ToolMode.trim) return;\n    if (vm.isDrawingTool || vm.measureMode != MeasureMode.none) {",
    "Trim tap-only gesture routing",
)

print("Added conservative two-tap Trim for finite LINE-to-LINE intersections.")
