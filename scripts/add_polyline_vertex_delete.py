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
    "  insertVertex,\n}",
    "  insertVertex,\n  deleteVertex,\n}",
    "delete vertex tool mode",
)
patch(
    "lib/controllers/cad_view_model.dart",
    "      toolMode == ToolMode.insertVertex;",
    "      toolMode == ToolMode.insertVertex ||\n      toolMode == ToolMode.deleteVertex;",
    "delete vertex pointer gesture routing",
)
patch(
    "lib/controllers/cad_view_model.dart",
    """    if (toolMode == ToolMode.insertVertex) {
      insertVertexAt(wx, wy);
      return;
    }
    if (toolMode == ToolMode.select) {""",
    """    if (toolMode == ToolMode.insertVertex) {
      insertVertexAt(wx, wy);
      return;
    }
    if (toolMode == ToolMode.deleteVertex) {
      deleteVertexAt(wx, wy);
      return;
    }
    if (toolMode == ToolMode.select) {""",
    "delete vertex canvas tap dispatch",
)

vm = vm_path.read_text()\n\nmethod_anchor = "  /// Tap secundario / confirmar (doble tap o enter)."
method = r'''  /// Deletes the nearest vertex from one selected LWPOLYLINE.
  /// Adjacent arc segments are protected until exact arc-merge support exists.
  void deleteVertexAt(double wx, double wy) {
    final selected = selectedEntities;
    if (selected.length != 1 || selected.first is! CadLwPolyline) {
      message = 'Select one lightweight polyline first';
      setTool(ToolMode.select);
      return;
    }
    final polyline = selected.first as CadLwPolyline;
    final points = polyline.points;
    final layer = layerByName(polyline.layer);
    if (layer?.locked == true) {
      message = 'Unlock the polyline layer before editing';
      setTool(ToolMode.select);
      return;
    }
    final minimum = polyline.closed ? 3 : 2;
    if (points.length <= minimum) {
      message = polyline.closed
          ? 'A closed polyline needs at least 3 vertices'
          : 'An open polyline needs at least 2 vertices';
      setTool(ToolMode.select);
      return;
    }

    var nearestIndex = -1;
    var nearestDistanceSq = double.infinity;
    for (var i = 0; i < points.length; i++) {
      final dx = points[i].x - wx;
      final dy = points[i].y - wy;
      final distanceSq = dx * dx + dy * dy;
      if (distanceSq < nearestDistanceSq) {
        nearestDistanceSq = distanceSq;
        nearestIndex = i;
      }
    }
    final hitTolerance = 24.0 / math.max(scale.abs(), 1e-9);
    if (nearestIndex < 0 ||
        nearestDistanceSq > hitTolerance * hitTolerance) {
      message = 'Tap within 24 screen pixels of a polyline vertex';
      setTool(ToolMode.select);
      return;
    }

    final previousIndex = nearestIndex > 0
        ? nearestIndex - 1
        : (polyline.closed ? points.length - 1 : -1);
    final hasIncomingArc = previousIndex >= 0 &&
        points[previousIndex].bulge.abs() >= epsilon;
    final hasOutgoingArc = points[nearestIndex].bulge.abs() >= epsilon &&
        (nearestIndex < points.length - 1 || polyline.closed);
    if (hasIncomingArc || hasOutgoingArc) {
      message = 'Cannot delete this vertex: adjacent arc would change';
      setTool(ToolMode.select);
      return;
    }

    final updatedPoints = points.toList()..removeAt(nearestIndex);
    final updated = polyline.copyWith(points: updatedPoints);
    _commitCommand(CommandModifyProps(polyline.handle, polyline, updated));
    selection.selectOne(polyline.handle);
    _updateGrips();
    selectionVersion++;
    toolMode = ToolMode.select;
    message = 'Vertex deleted';
    notifyListeners();
  }

'''
if method not in vm:
    if method_anchor not in vm:
        raise SystemExit("Could not locate canvas edit method insertion point")
    vm = vm.replace(method_anchor, method + method_anchor, 1)
vm_path.write_text(vm)

toolbar_path = Path("lib/widgets/toolbar_edit.dart")
toolbar = toolbar_path.read_text()
anchor = """      if (isSingleLwPolyline)
        _ToolButton(
          icon: Icons.add_location_alt_outlined,
          tooltip: 'Insert vertex: choose a point on a segment',
          active: vm.toolMode == ToolMode.insertVertex,
          onTap: () => onTool?.call(ToolMode.insertVertex),
        ),
      const SizedBox(width: AppSpacing.sm),"""
replacement = """      if (isSingleLwPolyline) ...[
        _ToolButton(
          icon: Icons.add_location_alt_outlined,
          tooltip: 'Insert vertex: choose a point on a segment',
          active: vm.toolMode == ToolMode.insertVertex,
          onTap: () => onTool?.call(ToolMode.insertVertex),
        ),
        _ToolButton(
          icon: Icons.remove_circle_outline,
          tooltip: 'Delete vertex: tap a vertex',
          active: vm.toolMode == ToolMode.deleteVertex,
          onTap: () => onTool?.call(ToolMode.deleteVertex),
        ),
      ],
      const SizedBox(width: AppSpacing.sm),"""
if replacement not in toolbar:
    if anchor not in toolbar:
        raise SystemExit("Could not locate Insert Vertex toolbar item")
    toolbar = toolbar.replace(anchor, replacement, 1)
toolbar_path.write_text(toolbar)

mobile_path = Path("lib/widgets/mobile_cad_toolbar.dart")
mobile = mobile_path.read_text()
needle = """            _tool('Insert vertex', Icons.add_location_alt_outlined,
                ToolMode.insertVertex, vm),"""
repl = """            _tool('Insert vertex', Icons.add_location_alt_outlined,
                ToolMode.insertVertex, vm),
            _tool('Delete vertex', Icons.remove_circle_outline,
                ToolMode.deleteVertex, vm),"""
if repl not in mobile:
    if needle not in mobile:
        raise SystemExit("Could not locate mobile Insert Vertex item")
    mobile = mobile.replace(needle, repl, 1)
mobile_path.write_text(mobile)

print("Integrated safe Delete Vertex for LWPOLYLINEs; arc-adjacent vertices are protected.")
