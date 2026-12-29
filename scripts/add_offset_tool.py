from pathlib import Path

def patch(path, old, new, label):
    p = Path(path)
    s = p.read_text()
    if new in s:
        return
    if old not in s:
        raise SystemExit(f"Could not safely locate {label} in {path}")
    p.write_text(s.replace(old, new, 1))

patch("lib/controllers/cad_view_model.dart",
      "  copy,\n  mirror,\n  measureDistance,",
      "  copy,\n  mirror,\n  offset,\n  measureDistance,", "offset tool mode")
patch("lib/controllers/cad_view_model.dart",
      "      case ToolMode.copy:\n      case ToolMode.mirror:\n        previewDx = wx - base.x;\n        previewDy = wy - base.y;",
      "      case ToolMode.copy:\n      case ToolMode.mirror:\n      case ToolMode.offset:\n        previewDx = wx - base.x;\n        previewDy = wy - base.y;", "offset drag preview")
patch("lib/controllers/cad_view_model.dart",
      "      case ToolMode.copy:\n        _commitCommand(CommandCopy(_entitiesOf(handles), previewDx, previewDy));",
      """      case ToolMode.offset:
        if (handles.length == 1) {
          final entity = _document?.getEntity(handles.first);
          CadEntity? offsetEntity;
          if (entity case final CadLine line) {
            final dx = line.x2 - line.x1;
            final dy = line.y2 - line.y1;
            final length = math.sqrt(dx * dx + dy * dy);
            if (length > 1e-9) {
              final nx = -dy / length;
              final ny = dx / length;
              final amount = previewDx * nx + previewDy * ny;
              if (amount.abs() > 1e-9) {
                offsetEntity = line.copyWith(
                  handle: nextHandle(),
                  x1: line.x1 + nx * amount,
                  y1: line.y1 + ny * amount,
                  x2: line.x2 + nx * amount,
                  y2: line.y2 + ny * amount,
                );
              }
            }
          } else if (entity case final CadCircle circle) {
            final rx = base.x - circle.cx;
            final ry = base.y - circle.cy;
            final radiusAtStart = math.sqrt(rx * rx + ry * ry);
            if (radiusAtStart > 1e-9) {
              final amount = (previewDx * rx + previewDy * ry) / radiusAtStart;
              final radius = circle.radius + amount;
              if (radius > 1e-9 && amount.abs() > 1e-9) {
                offsetEntity = circle.copyWith(
                  handle: nextHandle(),
                  radius: radius,
                );
              }
            }
          }
          if (offsetEntity != null) {
            _commitCommand(CommandCreate([offsetEntity]));
          } else {
            error = 'Offset supports one line or circle. Drag from its edge.';
          }
        } else {
          error = 'Select one line or circle to offset.';
        }
        _clearTransform();
        setTool(ToolMode.select);
      case ToolMode.copy:
        _commitCommand(CommandCopy(_entitiesOf(handles), previewDx, previewDy));""",
      "offset command commit")

patch("lib/widgets/toolbar_edit.dart",
      "      (ToolMode.copy, Icons.copy, 'Copy'),\n      (ToolMode.mirror, Icons.flip, 'Mirror'),",
      "      (ToolMode.copy, Icons.copy, 'Copy'),\n      (ToolMode.mirror, Icons.flip, 'Mirror'),\n      (ToolMode.offset, Icons.double_arrow, 'Offset (Line/Circle)'),",
      "offset toolbar button")

patch("lib/screens/viewer_screen.dart",
      "        vm.toolMode == ToolMode.copy ||\n        vm.toolMode == ToolMode.mirror)",
      "        vm.toolMode == ToolMode.copy ||\n        vm.toolMode == ToolMode.mirror ||\n        vm.toolMode == ToolMode.offset)",
      "offset gesture routing")

print("Added conservative Offset for a single selected line or circle.")
