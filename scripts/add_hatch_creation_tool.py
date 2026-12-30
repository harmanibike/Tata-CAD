#!/usr/bin/env python3
"""Add a basic two-corner rectangular Hatch creation workflow to Pro CAD."""
from pathlib import Path

def replace_once(path, old, new, label):
    p = Path(path)
    source = p.read_text()
    if new in source:
        return
    if old not in source:
        raise SystemExit(f"Could not find {label} in {path}")
    p.write_text(source.replace(old, new, 1))

vm = "lib/controllers/cad_view_model.dart"
replace_once(vm,
"""  polyline,
  text,""",
"""  polyline,
  hatch,
  text,""", "ToolMode hatch enum")
# Keep the predicate patch tolerant of nearby upstream formatting changes.
vm_path = Path(vm)
vm_source = vm_path.read_text()
if "toolMode == ToolMode.hatch ||" not in vm_source:
    marker = "bool get isDrawingTool =>"
    start = vm_source.find(marker)
    if start < 0:
        raise SystemExit("Could not locate isDrawingTool getter")
    end = vm_source.find(";", start)
    if end < 0:
        raise SystemExit("Could not locate end of isDrawingTool getter")
    block = vm_source[start:end + 1]
    needle = "toolMode == ToolMode.polyline ||"
    if needle not in block:
        raise SystemExit("Could not locate polyline entry in isDrawingTool getter")
    block = block.replace(needle, needle + "\\n      toolMode == ToolMode.hatch ||", 1)
    vm_source = vm_source[:start] + block + vm_source[end + 1:]
    vm_path.write_text(vm_source)
replace_once(vm,
"""      case ToolMode.polyline:
        _draftPolyline(snapped);
      case ToolMode.point:""",
"""      case ToolMode.polyline:
        _draftPolyline(snapped);
      case ToolMode.hatch:
        _draftHatch(snapped);
      case ToolMode.point:""", "canvas hatch dispatch")
replace_once(vm,
"""  void _draftCircle(CadPoint3 p) {""",
"""  /// Creates an ANSI31 rectangular hatch from two opposite corner taps.
  /// This first creation workflow intentionally uses a simple closed loop;
  /// arbitrary boundary selection and pattern editing are separate follow-ups.
  void _draftHatch(CadPoint3 p) {
    if (draftPoints.isEmpty) {
      draftPoints.add(p);
      anchor = p;
      notifyListeners();
      return;
    }
    final a = draftPoints.first;
    final minX = a.x < p.x ? a.x : p.x;
    final maxX = a.x > p.x ? a.x : p.x;
    final minY = a.y < p.y ? a.y : p.y;
    final maxY = a.y > p.y ? a.y : p.y;
    if ((maxX - minX).abs() < 1e-9 || (maxY - minY).abs() < 1e-9) {
      message = 'Hatch boundary must have non-zero width and height';
      notifyListeners();
      return;
    }
    final boundary = HatchBoundary(
      points: [
        CadPoint3(minX, minY),
        CadPoint3(maxX, minY),
        CadPoint3(maxX, maxY),
        CadPoint3(minX, maxY),
      ],
    );
    _commitCommand(
      CommandCreate([
        CadHatch(
          handle: nextHandle(),
          layer: currentLayerName,
          patternName: 'ANSI31',
          boundaries: [boundary],
          scale: 1.0,
          rotation: 0.0,
        ),
      ]),
    );
    draftPoints.clear();
    anchor = null;
    setTool(ToolMode.select);
  }

  void _draftCircle(CadPoint3 p) {""", "hatch creation method")

toolbar = "lib/widgets/toolbar_edit.dart"
toolbar_path = Path(toolbar)
toolbar_source = toolbar_path.read_text()
if "(ToolMode.hatch," not in toolbar_source:
    marker = "(ToolMode.polyline,"
    pos = toolbar_source.find(marker)
    if pos < 0:
        raise SystemExit("Could not locate polyline toolbar entry")
    line_end = toolbar_source.find("\\n", pos)
    if line_end < 0:
        raise SystemExit("Could not locate end of polyline toolbar entry")
    toolbar_source = toolbar_source[:line_end + 1] + "      (ToolMode.hatch, Icons.texture, 'Hatch'),\\n" + toolbar_source[line_end + 1:]
    toolbar_path.write_text(toolbar_source)