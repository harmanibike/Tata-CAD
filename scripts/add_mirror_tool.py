from pathlib import Path

def patch(path, old, new, label):
    p = Path(path)
    s = p.read_text()
    if new in s:
        return
    if old not in s:
        raise SystemExit(f"Could not safely locate {label} in {path}")
    p.write_text(s.replace(old, new, 1))

commands = Path("lib/controllers/commands.dart")
s = commands.read_text()
command_anchor = "// ---------------------------------------------------------------------------\n// Transformaciones geométricas puras.\n// ---------------------------------------------------------------------------"
command_class = """/// Reflects selected entities across an axis defined by two points.
class CommandMirror extends CadCommand {
  CommandMirror(this.handles, this.x1, this.y1, this.x2, this.y2);

  final Set<String> handles;
  final double x1, y1, x2, y2;

  @override
  String get description => 'Mirror ${handles.length} entities';

  @override
  CadDocument execute(CadDocument doc) => _apply(doc);

  @override
  CadDocument undo(CadDocument doc) => _apply(doc);

  CadDocument _apply(CadDocument doc) {
    var result = doc;
    for (final handle in handles) {
      final entity = result.getEntity(handle);
      if (entity != null) {
        result = result.setEntityProps(handle, _mirror(entity, x1, y1, x2, y2));
      }
    }
    return result;
  }
}

"""
if command_class not in s:
    if command_anchor not in s:
        raise SystemExit("Could not locate geometric command section")
    s = s.replace(command_anchor, command_class + command_anchor, 1)

mirror_helper = """CadEntity _mirror(CadEntity e, double x1, double y1, double x2, double y2) {
  final dx = x2 - x1;
  final dy = y2 - y1;
  final lengthSq = dx * dx + dy * dy;
  if (lengthSq < 1e-18) return e;
  final axisAngle = math.atan2(dy, dx);

  CadPoint3 reflect(double x, double y, [double z = 0]) {
    final t = ((x - x1) * dx + (y - y1) * dy) / lengthSq;
    final px = x1 + t * dx;
    final py = y1 + t * dy;
    return CadPoint3(2 * px - x, 2 * py - y, z);
  }

  switch (e) {
    case final CadLine l:
      final a = reflect(l.x1, l.y1);
      final b = reflect(l.x2, l.y2);
      return l.copyWith(x1: a.x, y1: a.y, x2: b.x, y2: b.y);
    case final CadCircle c:
      final p = reflect(c.cx, c.cy);
      return c.copyWith(cx: p.x, cy: p.y);
    case final CadArc a:
      final p = reflect(a.cx, a.cy);
      return a.copyWith(
        cx: p.x, cy: p.y,
        startAngle: 2 * axisAngle - a.endAngle,
        endAngle: 2 * axisAngle - a.startAngle,
      );
    case final CadEllipse el:
      final p = reflect(el.cx, el.cy);
      return el.copyWith(cx: p.x, cy: p.y, rotation: 2 * axisAngle - el.rotation);
    case final CadLwPolyline p:
      return p.copyWith(points: p.points.map((v) {
        final q = reflect(v.x, v.y);
        return v.copyWith(x: q.x, y: q.y, bulge: -v.bulge);
      }).toList());
    case final CadPolyline p:
      return p.copyWith(points: p.points.map((v) => reflect(v.x, v.y, v.z)).toList());
    case final CadText t:
      final p = reflect(t.x, t.y);
      return t.copyWith(x: p.x, y: p.y, rotation: 2 * axisAngle - t.rotation);
    case final CadMText t:
      final p = reflect(t.x, t.y);
      return t.copyWith(x: p.x, y: p.y, rotation: 2 * axisAngle - t.rotation);
    case final CadInsert i:
      final p = reflect(i.x, i.y);
      return i.copyWith(
        x: p.x, y: p.y,
        rotation: 2 * axisAngle - i.rotation,
        scaleY: -i.scaleY,
      );
    case final CadPoint pt:
      final p = reflect(pt.x, pt.y);
      return pt.copyWith(x: p.x, y: p.y);
    case final CadHatch h:
      return h.copyWith(boundaries: h.boundaries.map((b) => b.copyWith(
        points: b.points.map((p) => reflect(p.x, p.y, p.z)).toList(),
      )).toList());
    case final CadSpline sp:
      return sp.copyWith(
        controlPoints: sp.controlPoints.map((p) => reflect(p.x, p.y, p.z)).toList(),
        fitPoints: sp.fitPoints?.map((p) => reflect(p.x, p.y, p.z)).toList(),
      );
    case final CadDim d:
      final a = reflect(d.x1, d.y1);
      final b = reflect(d.x2, d.y2);
      final c = reflect(d.x3, d.y3);
      final f = reflect(d.x4, d.y4);
      return d.copyWith(
        x1: a.x, y1: a.y, x2: b.x, y2: b.y,
        x3: c.x, y3: c.y, x4: f.x, y4: f.y,
      );
    case final Cad3dFace f:
      return f.copyWith(corners: f.corners.map((p) => reflect(p.x, p.y, p.z)).toList());
    case final CadSolid s:
      return s.copyWith(corners: s.corners.map((p) => reflect(p.x, p.y, p.z)).toList());
  }
}

"""
if mirror_helper not in s:
    type_anchor = "String _typeLabel(CadEntity e) => switch (e) {"
    if type_anchor not in s:
        raise SystemExit("Could not locate command helper insertion point")
    s = s.replace(type_anchor, mirror_helper + type_anchor, 1)
commands.write_text(s)

patch("lib/controllers/cad_view_model.dart",
      "  copy,\n  measureDistance,",
      "  copy,\n  mirror,\n  measureDistance,", "mirror tool mode")
patch("lib/controllers/cad_view_model.dart",
      "        toolMode != ToolMode.copy &&\n        toolMode != ToolMode.grip)",
      "        toolMode != ToolMode.copy &&\n        toolMode != ToolMode.mirror &&\n        toolMode != ToolMode.grip)", "mirror cursor handling")
patch("lib/controllers/cad_view_model.dart",
      "      case ToolMode.copy:\n        previewDx = wx - base.x;\n        previewDy = wy - base.y;",
      "      case ToolMode.copy:\n      case ToolMode.mirror:\n        previewDx = wx - base.x;\n        previewDy = wy - base.y;", "mirror preview")
patch("lib/controllers/cad_view_model.dart",
      "      case ToolMode.copy:\n        _commitCommand(CommandCopy(_entitiesOf(handles), previewDx, previewDy));",
      "      case ToolMode.mirror:\n        if (previewDx.abs() + previewDy.abs() > 1e-9) {\n          _commitCommand(CommandMirror(handles, base.x, base.y, wx, wy));\n        }\n        _clearTransform();\n        setTool(ToolMode.select);\n      case ToolMode.copy:\n        _commitCommand(CommandCopy(_entitiesOf(handles), previewDx, previewDy));",
      "mirror command commit")

toolbar_path = Path("lib/widgets/toolbar_edit.dart")
toolbar = toolbar_path.read_text()
if "ToolMode.mirror, Icons.flip" not in toolbar:
    copy_anchors = [
        "      (ToolMode.copy, Icons.copy, 'Copy'),",
        "      (ToolMode.copy, Icons.copy, 'Copiar'),",
    ]
    anchor = next((item for item in copy_anchors if item in toolbar), None)
    if anchor is None:
        raise SystemExit("Could not safely locate copy tool in transform toolbar")
    toolbar_path.write_text(toolbar.replace(
        anchor,
        anchor + "\n      (ToolMode.mirror, Icons.flip, 'Mirror'),",
        1,
    ))

patch("lib/screens/viewer_screen.dart",
      "        vm.toolMode == ToolMode.scale ||\n        vm.toolMode == ToolMode.copy)",
      "        vm.toolMode == ToolMode.scale ||\n        vm.toolMode == ToolMode.copy ||\n        vm.toolMode == ToolMode.mirror)",
      "mirror gesture routing")

print("Mirror edit command, geometry transforms, tool mode, and toolbar action added.")
