from pathlib import Path

def patch(path, old, new, label):
    p = Path(path)
    source = p.read_text()
    if new in source:
        return
    if old not in source:
        raise SystemExit(f"Could not safely locate {label} in {path}")
    p.write_text(source.replace(old, new, 1))


vm_path = Path("lib/controllers/cad_view_model.dart")
vm = vm_path.read_text()

patch(
    "lib/controllers/cad_view_model.dart",
    "  grip,\n}",
    "  grip,\n  insertVertex,\n}",
    "insert vertex tool mode",
)

patch(
    "lib/controllers/cad_view_model.dart",
    """      toolMode == ToolMode.point;""",
    """      toolMode == ToolMode.point ||
      toolMode == ToolMode.insertVertex;""",
    "insert vertex pointer gesture routing",
)

patch(
    "lib/controllers/cad_view_model.dart",
    """  void canvasTap(double wx, double wy, {bool shift = false}) {
    if (toolMode == ToolMode.select) {""",
    """  void canvasTap(double wx, double wy, {bool shift = false}) {
    if (toolMode == ToolMode.insertVertex) {
      insertVertexAt(wx, wy);
      return;
    }
    if (toolMode == ToolMode.select) {""",
    "insert vertex canvas tap dispatch",
)

vm = vm_path.read_text()\n\nmethod_anchor = "  /// Tap secundario / confirmar (doble tap o enter)."
method = r'''  /// Inserts a vertex at the nearest point on the selected LWPOLYLINE.
  /// Existing bulge geometry is split into two arcs, not flattened.
  void insertVertexAt(double wx, double wy) {
    final selected = selectedEntities;
    if (selected.length != 1 || selected.first is! CadLwPolyline) {
      message = 'Select one lightweight polyline first';
      setTool(ToolMode.select);
      return;
    }
    final polyline = selected.first as CadLwPolyline;
    final layer = layerByName(polyline.layer);
    if (layer?.locked == true || polyline.points.length < 2) {
      message = layer?.locked == true
          ? 'Unlock the polyline layer before editing'
          : 'Polyline has too few vertices';
      setTool(ToolMode.select);
      return;
    }

    final points = polyline.points;
    final segmentCount = polyline.closed ? points.length : points.length - 1;
    var bestIndex = -1;
    var bestT = 0.0;
    var bestDistanceSq = double.infinity;

    for (var i = 0; i < segmentCount; i++) {
      final start = points[i];
      final end = points[(i + 1) % points.length];
      double parameter;
      if (start.bulge.abs() < epsilon) {
        final dx = end.x - start.x;
        final dy = end.y - start.y;
        final lengthSq = dx * dx + dy * dy;
        if (lengthSq < epsilon) continue;
        parameter = (((wx - start.x) * dx + (wy - start.y) * dy) /
                lengthSq)
            .clamp(0.0, 1.0).toDouble();
      } else {
        // Sample the arc first, then refine around the best sample.
        const samples = 64;
        var sampleIndex = 0;
        var localBest = double.infinity;
        for (var j = 0; j <= samples; j++) {
          final t = j / samples;
          final p = pointOnBulge(
            start.x, start.y, end.x, end.y, start.bulge, t,
          );
          final dx = wx - p.x;
          final dy = wy - p.y;
          final d2 = dx * dx + dy * dy;
          if (d2 < localBest) {
            localBest = d2;
            sampleIndex = j;
          }
        }
        var low = math.max(0.0, (sampleIndex - 1) / samples).toDouble();
        var high = math.min(1.0, (sampleIndex + 1) / samples).toDouble();
        for (var j = 0; j < 28; j++) {
          final t1 = low + (high - low) / 3;
          final t2 = high - (high - low) / 3;
          final p1 = pointOnBulge(
            start.x, start.y, end.x, end.y, start.bulge, t1,
          );
          final p2 = pointOnBulge(
            start.x, start.y, end.x, end.y, start.bulge, t2,
          );
          final d1 = (wx - p1.x) * (wx - p1.x) +
              (wy - p1.y) * (wy - p1.y);
          final d2 = (wx - p2.x) * (wx - p2.x) +
              (wy - p2.y) * (wy - p2.y);
          if (d1 <= d2) {
            high = t2;
          } else {
            low = t1;
          }
        }
        parameter = (low + high) / 2;
      }

      final projected = pointOnBulge(
        start.x, start.y, end.x, end.y, start.bulge, parameter,
      );
      final dx = wx - projected.x;
      final dy = wy - projected.y;
      final d2 = dx * dx + dy * dy;
      if (d2 < bestDistanceSq) {
        bestDistanceSq = d2;
        bestIndex = i;
        bestT = parameter;
      }
    }

    final hitTolerance = 24.0 / math.max(scale.abs(), 1e-9);
    if (bestIndex < 0 ||
        bestDistanceSq > hitTolerance * hitTolerance ||
        bestT <= 1e-4 ||
        bestT >= 1 - 1e-4) {
      message = 'Tap within 24 screen pixels of a segment midpoint';
      setTool(ToolMode.select);
      return;
    }

    final start = points[bestIndex];
    final end = points[(bestIndex + 1) % points.length];
    final split = splitLwPolylineSegment(start, end, bestT);
    if (split == null) {
      message = 'Could not split this polyline segment';
      setTool(ToolMode.select);
      return;
    }

    final updatedPoints = points.toList();
    updatedPoints[bestIndex] = split[0];
    updatedPoints.insert(bestIndex + 1, split[1]);
    final updated = polyline.copyWith(points: updatedPoints);

    _commitCommand(CommandModifyProps(polyline.handle, polyline, updated));
    // _afterCommand clears selection; retain the edited entity and refresh grips.
    selection.selectOne(polyline.handle);
    _updateGrips();
    selectionVersion++;
    toolMode = ToolMode.select;
    message = 'Vertex inserted';
    notifyListeners();
  }

'''
if method not in vm:
    if method_anchor not in vm:
        raise SystemExit("Could not locate canvas edit method insertion point")
    vm = vm.replace(method_anchor, method + method_anchor, 1)
vm_path.write_text(vm)

# Expose the command in the compact contextual toolbar for one selected LWPOLYLINE.
toolbar_path = Path("lib/widgets/toolbar_edit.dart")
toolbar = toolbar_path.read_text()
anchor = """    return [
      for (final (mode, icon, label) in items)
        _ToolButton(
          icon: icon,
          tooltip: label,
          active: vm.toolMode == mode,
          onTap: () => onTool?.call(mode),
        ),
      const SizedBox(width: AppSpacing.sm),"""
replacement = """    final isSingleLwPolyline = vm.selectedEntities.length == 1 &&
        vm.selectedEntities.first is CadLwPolyline;
    return [
      for (final (mode, icon, label) in items)
        _ToolButton(
          icon: icon,
          tooltip: label,
          active: vm.toolMode == mode,
          onTap: () => onTool?.call(mode),
        ),
      if (isSingleLwPolyline)
        _ToolButton(
          icon: Icons.add_location_alt_outlined,
          tooltip: 'Insert vertex: choose a point on a segment',
          active: vm.toolMode == ToolMode.insertVertex,
          onTap: () => onTool?.call(ToolMode.insertVertex),
        ),
      const SizedBox(width: AppSpacing.sm),"""
if replacement not in toolbar:
    if anchor not in toolbar:
        raise SystemExit("Could not locate contextual toolbar insertion point")
    toolbar = toolbar.replace(anchor, replacement, 1)
if "import '../models/cad_entity.dart';" not in toolbar:
    toolbar = toolbar.replace(
        "import '../controllers/cad_view_model.dart';",
        "import '../controllers/cad_view_model.dart';\nimport '../models/cad_entity.dart';",
        1,
    )
toolbar_path.write_text(toolbar)

# The mobile toolbar is generated by modernize_mobile_ui.py earlier in CI.
mobile_path = Path("lib/widgets/mobile_cad_toolbar.dart")
mobile = mobile_path.read_text()
if "import '../models/cad_entity.dart';" not in mobile:
    mobile = mobile.replace(
        "import '../controllers/cad_view_model.dart';",
        "import '../controllers/cad_view_model.dart';\nimport '../models/cad_entity.dart';",
        1,
    )
needle = """      case _Tab.edit:
        return [
          _tool('Select', Icons.near_me_outlined, ToolMode.select, vm),"""
repl = """      case _Tab.edit:
        return [
          _tool('Select', Icons.near_me_outlined, ToolMode.select, vm),
          if (vm.selectedEntities.length == 1 &&
              vm.selectedEntities.first is CadLwPolyline)
            _tool('Insert vertex', Icons.add_location_alt_outlined,
                ToolMode.insertVertex, vm),"""
if repl not in mobile:
    if needle not in mobile:
        raise SystemExit("Could not locate mobile edit toolbar insertion point")
    mobile = mobile.replace(needle, repl, 1)
mobile_path.write_text(mobile)

print("Integrated tap-to-insert vertex for selected LWPOLYLINEs, preserving bulges and command undo.")
