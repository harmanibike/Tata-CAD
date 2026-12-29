from pathlib import Path

def patch(path, old, new, label):
    p = Path(path)
    source = p.read_text()
    if new in source:
        return
    if old not in source:
        raise SystemExit(f"Could not safely locate {label} in {path}")
    p.write_text(source.replace(old, new, 1))

# Extend v1: first tap selects a finite LINE boundary; second tap selects a
# different LINE whose infinite axis intersects that finite boundary segment.
patch(
    "lib/controllers/cad_view_model.dart",
    "  trim,\n  measureDistance,",
    "  trim,\n  extend,\n  measureDistance,",
    "Extend tool mode",
)

patch(
    "lib/controllers/cad_view_model.dart",
    "  String? _trimCuttingHandle;\n  MeasureMode measureMode",
    "  String? _trimCuttingHandle;\n  String? _extendBoundaryHandle;\n  MeasureMode measureMode",
    "Extend boundary state",
)

patch(
    "lib/controllers/cad_view_model.dart",
    "      case ToolMode.trim:\n        _trimTap(snapped);\n      case ToolMode.text:",
    "      case ToolMode.trim:\n        _trimTap(snapped);\n      case ToolMode.extend:\n        _extendTap(snapped);\n      case ToolMode.text:",
    "Extend tap routing",
)

patch(
    "lib/controllers/cad_view_model.dart",
    "  void _draftLine(CadPoint3 p) {",
    """  /// Extend one LINE endpoint to a finite LINE boundary.
  /// The boundary is finite; the target line is treated as an infinite axis.
  void _extendTap(CadPoint3 point) {
    final doc = _document;
    if (doc == null) return;

    final hit = hitTest(point.x, point.y);
    if (_extendBoundaryHandle == null) {
      if (hit is! CadLine) {
        error = 'Extend: tap a LINE to use as the boundary.';
        notifyListeners();
        return;
      }
      final layer = doc.layerByName(hit.layer);
      if (layer != null && (layer.locked || layer.frozen)) {
        error = 'Extend: the boundary is on a locked layer.';
        notifyListeners();
        return;
      }
      _extendBoundaryHandle = hit.handle;
      error = 'Extend: now tap the LINE endpoint you want to extend.';
      notifyListeners();
      return;
    }

    final boundary = doc.getEntity(_extendBoundaryHandle!);
    if (hit is! CadLine || boundary is! CadLine || hit.handle == boundary.handle) {
      error = 'Extend: tap a different LINE segment.';
      notifyListeners();
      return;
    }
    final targetLayer = doc.layerByName(hit.layer);
    if (targetLayer != null && (targetLayer.locked || targetLayer.frozen)) {
      error = 'Extend: the target line is on a locked layer.';
      notifyListeners();
      return;
    }

    final rx = hit.x2 - hit.x1;
    final ry = hit.y2 - hit.y1;
    final sx = boundary.x2 - boundary.x1;
    final sy = boundary.y2 - boundary.y1;
    final denominator = rx * sy - ry * sx;
    if (denominator.abs() < 1e-10) {
      error = 'Extend: target and boundary are parallel or coincident.';
      notifyListeners();
      return;
    }

    final qpx = boundary.x1 - hit.x1;
    final qpy = boundary.y1 - hit.y1;
    final t = (qpx * sy - qpy * sx) / denominator;
    final u = (qpx * ry - qpy * rx) / denominator;
    const epsilon = 1e-8;
    if (u < -epsilon || u > 1 + epsilon) {
      error = 'Extend: the target axis does not meet the finite boundary.';
      notifyListeners();
      return;
    }
    if (t >= -epsilon && t <= 1 + epsilon) {
      error = 'Extend: the target LINE already reaches or crosses the boundary.';
      notifyListeners();
      return;
    }

    final ix = hit.x1 + t * rx;
    final iy = hit.y1 + t * ry;
    final extended = t < 0
        ? hit.copyWith(x1: ix, y1: iy)
        : hit.copyWith(x2: ix, y2: iy);

    _commitCommand(CommandModifyProps(hit.handle, hit, extended));
    _extendBoundaryHandle = null;
    error = null;
    setTool(ToolMode.select);
  }

  void _draftLine(CadPoint3 p) {""",
    "Extend geometry operation",
)

patch(
    "lib/controllers/cad_view_model.dart",
    "    if (mode != ToolMode.trim) _trimCuttingHandle = null;\n    toolMode = mode;",
    "    if (mode != ToolMode.trim) _trimCuttingHandle = null;\n    if (mode != ToolMode.extend) _extendBoundaryHandle = null;\n    toolMode = mode;",
    "Extend state reset",
)

toolbar = Path("lib/widgets/toolbar_edit.dart")
source = toolbar.read_text()
if "(ToolMode.extend," not in source:
    anchor = "      (ToolMode.trim, Icons.content_cut, 'Trim (Line)'),"
    if anchor not in source:
        raise SystemExit("Could not safely locate Trim toolbar action")
    toolbar.write_text(source.replace(
        anchor,
        anchor + "\n      (ToolMode.extend, Icons.open_in_full, 'Extend (Line)'),",
        1,
    ))

patch(
    "lib/screens/viewer_screen.dart",
    "    if (vm.toolMode == ToolMode.trim) return;",
    "    if (vm.toolMode == ToolMode.trim || vm.toolMode == ToolMode.extend) return;",
    "Extend tap-only gesture routing",
)

print("Added conservative Extend for finite LINE boundaries and LINE targets.")
