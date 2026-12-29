from pathlib import Path

def patch(path, old, new, label):
    p = Path(path)
    s = p.read_text()
    if new in s:
        return
    if old not in s:
        raise SystemExit(f"Could not safely locate {label} in {path}")
    p.write_text(s.replace(old, new, 1))

geometry_path = Path("lib/utils/geometry.dart")
geometry_source = geometry_path.read_text()

if "List<CadPoint3>? offsetPolylineVertices(" not in geometry_source:
    patch(
        "lib/utils/geometry.dart",
        "double clampDimTextHeight(",
        r"""/// Offsets a straight-segment polyline to its left by amount.
/// Returns null for degenerate segments or miters exceeding 10× offset.
List<CadPoint3>? offsetPolylineVertices(
  List<CadPoint3> points,
  bool closed,
  double amount,
) {
  if (points.length < 2 || amount.abs() < epsilon) return null;
  if (closed && points.length < 3) return null;

  final count = points.length;
  final segmentCount = closed ? count : count - 1;
  final normals = <CadPoint3>[];
  final directions = <CadPoint3>[];
  for (var i = 0; i < segmentCount; i++) {
    final a = points[i];
    final b = points[(i + 1) % count];
    final dx = b.x - a.x;
    final dy = b.y - a.y;
    final length = math.sqrt(dx * dx + dy * dy);
    if (length < epsilon) return null;
    directions.add(CadPoint3(dx / length, dy / length));
    normals.add(CadPoint3(-dy / length, dx / length));
  }

  final result = <CadPoint3>[];
  for (var i = 0; i < count; i++) {
    final p = points[i];
    if (!closed && i == 0) {
      result.add(CadPoint3(p.x + normals.first.x * amount,
          p.y + normals.first.y * amount, p.z));
      continue;
    }
    if (!closed && i == count - 1) {
      result.add(CadPoint3(p.x + normals.last.x * amount,
          p.y + normals.last.y * amount, p.z));
      continue;
    }

    final prev = (i - 1 + segmentCount) % segmentCount;
    final next = i % segmentCount;
    final n1 = normals[prev];
    final n2 = normals[next];
    final d1 = directions[prev];
    final d2 = directions[next];
    final ax = p.x + n1.x * amount;
    final ay = p.y + n1.y * amount;
    final bx = p.x + n2.x * amount;
    final by = p.y + n2.y * amount;
    final cross = d1.x * d2.y - d1.y * d2.x;

    if (cross.abs() < epsilon) {
      final dot = d1.x * d2.x + d1.y * d2.y;
      if (dot < 0) return null;
      final nx = n1.x + n2.x;
      final ny = n1.y + n2.y;
      final nl = math.sqrt(nx * nx + ny * ny);
      if (nl < epsilon) return null;
      result.add(CadPoint3(p.x + nx / nl * amount,
          p.y + ny / nl * amount, p.z));
      continue;
    }

    final t = ((bx - ax) * d2.y - (by - ay) * d2.x) / cross;
    final x = ax + t * d1.x;
    final y = ay + t * d1.y;
    final miter = distance(p.x, p.y, x, y);
    if (!miter.isFinite || miter > amount.abs() * 10 + epsilon) return null;
    result.add(CadPoint3(x, y, p.z));
  }
  return result;
}

double clampDimTextHeight(""",
        "straight polyline offset helper",
    )

geometry_source = geometry_path.read_text()
if "List<LwVertex>? offsetSingleBulgeArc(" not in geometry_source:
    patch(
        "lib/utils/geometry.dart",
        "double clampDimTextHeight(",
        r"""/// Offsets one open LWPOLYLINE circular bulge segment and preserves bulge.
/// Positive amount is to the left of the arc direction. Mixed line/arc joins
/// and closed curved polylines need a separate intersection solver.
List<LwVertex>? offsetSingleBulgeArc(
  List<LwVertex> points,
  bool closed,
  double amount,
) {
  if (closed || points.length != 2 || amount.abs() < epsilon) return null;
  final bulge = points.first.bulge;
  if (bulge.abs() < epsilon) return null;
  final center = bulgeCenter(
    points.first.x, points.first.y, points.last.x, points.last.y, bulge,
  );
  if (center == null) return null;
  final radius = distance(center.x, center.y, points.first.x, points.first.y);
  final nextRadius = radius - (bulge > 0 ? amount : -amount);
  if (!nextRadius.isFinite || nextRadius < epsilon) return null;

  CadPoint3 shifted(LwVertex point) {
    final angle = math.atan2(point.y - center.y, point.x - center.x);
    return CadPoint3(
      center.x + nextRadius * math.cos(angle),
      center.y + nextRadius * math.sin(angle),
    );
  }

  final start = shifted(points.first);
  final end = shifted(points.last);
  return [
    LwVertex(start.x, start.y, bulge: bulge),
    LwVertex(end.x, end.y, bulge: points.last.bulge),
  ];
}

double clampDimTextHeight(""",
        "single bulge arc offset helper",
    )

patch("lib/controllers/cad_view_model.dart",
      "  copy,\n  mirror,\n  measureDistance,",
      "  copy,\n  mirror,\n  offset,\n  measureDistance,",
      "offset tool mode")
patch("lib/controllers/cad_view_model.dart",
      "      case ToolMode.copy:\n      case ToolMode.mirror:\n        previewDx = wx - base.x;",
      "      case ToolMode.copy:\n      case ToolMode.mirror:\n      case ToolMode.offset:\n        previewDx = wx - base.x;",
      "offset drag preview")

old = """      case ToolMode.copy:
        _commitCommand(CommandCopy(_entitiesOf(handles), previewDx, previewDy));
        _clearTransform();
        setTool(ToolMode.select);"""
new = r"""      case ToolMode.offset:
        CadEntity? offsetEntity;
        if (handles.length == 1) {
          final entity = _document?.getEntity(handles.first);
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
          } else if (entity case final CadLwPolyline poly) {
            if (poly.points.any((v) => v.bulge.abs() > 1e-9)) {
              if (poly.points.length == 2 && !poly.closed &&
                  poly.points.first.bulge.abs() > 1e-9) {
                final first = poly.points.first;
                final last = poly.points.last;
                final center = bulgeCenter(first.x, first.y, last.x, last.y, first.bulge);
                if (center != null) {
                  final rx = base.x - center.x;
                  final ry = base.y - center.y;
                  final radialLength = math.sqrt(rx * rx + ry * ry);
                  if (radialLength > 1e-9) {
                    final side = first.bulge > 0 ? -1.0 : 1.0;
                    final amount = previewDx * side * rx / radialLength +
                        previewDy * side * ry / radialLength;
                    final shifted = offsetSingleBulgeArc(poly.points, poly.closed, amount);
                    if (shifted != null) {
                      offsetEntity = poly.copyWith(
                        handle: nextHandle(),
                        points: shifted,
                      );
                    }
                  }
                }
              } else {
                error = 'Curved Offset currently supports one open bulge-arc segment; mixed or closed arc polylines are not supported yet.';
              }
            } else {
              final vertices = poly.points.map((v) => CadPoint3(v.x, v.y)).toList();
              if (vertices.length >= 2) {
                final dx = vertices[1].x - vertices[0].x;
                final dy = vertices[1].y - vertices[0].y;
                final length = math.sqrt(dx * dx + dy * dy);
                if (length > 1e-9) {
                  final amount = previewDx * (-dy / length) + previewDy * (dx / length);
                  final shifted = offsetPolylineVertices(vertices, poly.closed, amount);
                  if (shifted != null) {
                    offsetEntity = poly.copyWith(
                      handle: nextHandle(),
                      points: List.generate(
                        shifted.length,
                        (i) => LwVertex(shifted[i].x, shifted[i].y, bulge: 0),
                      ),
                    );
                  }
                }
              }
            }
          } else if (entity case final CadPolyline poly) {
            final vertices = poly.points;
            if (vertices.length >= 2) {
              final dx = vertices[1].x - vertices[0].x;
              final dy = vertices[1].y - vertices[0].y;
              final length = math.sqrt(dx * dx + dy * dy);
              if (length > 1e-9) {
                final amount = previewDx * (-dy / length) + previewDy * (dx / length);
                final shifted = offsetPolylineVertices(vertices, poly.closed, amount);
                if (shifted != null) {
                  offsetEntity = poly.copyWith(handle: nextHandle(), points: shifted);
                }
              }
            }
          }
          if (offsetEntity != null) {
            _commitCommand(CommandCreate([offsetEntity]));
          } else if (error == null) {
            error = 'Offset needs one valid line, circle, or straight polyline. Drag from its edge.';
          }
        } else {
          error = 'Select exactly one entity to offset.';
        }
        _clearTransform();
        setTool(ToolMode.select);
      case ToolMode.copy:
        _commitCommand(CommandCopy(_entitiesOf(handles), previewDx, previewDy));
        _clearTransform();
        setTool(ToolMode.select);"""
patch("lib/controllers/cad_view_model.dart", old, new, "polyline offset command")

patch("lib/widgets/toolbar_edit.dart",
      "      (ToolMode.mirror, Icons.flip, 'Mirror'),",
      "      (ToolMode.mirror, Icons.flip, 'Mirror'),\n      (ToolMode.offset, Icons.double_arrow, 'Offset'),",
      "offset toolbar button")

patch("lib/screens/viewer_screen.dart",
      "        vm.toolMode == ToolMode.copy ||\n        vm.toolMode == ToolMode.mirror)",
      "        vm.toolMode == ToolMode.copy ||\n        vm.toolMode == ToolMode.mirror ||\n        vm.toolMode == ToolMode.offset)",
      "offset gesture routing")

test_path = Path("test/utils/geometry_test.dart")
test_source = test_path.read_text()

if "group('offsetPolylineVertices'" not in test_source:
    anchor = "  group('pointOnBulge', () {"
    tests = r"""  group('offsetPolylineVertices', () {
    test('offsets an open L shape with a miter join', () {
      final result = offsetPolylineVertices(
        const [CadPoint3(0, 0), CadPoint3(10, 0), CadPoint3(10, 10)],
        false,
        2,
      );
      expect(result, isNotNull);
      expect(result![0].x, closeTo(0, 1e-6));
      expect(result[0].y, closeTo(2, 1e-6));
      expect(result[1].x, closeTo(8, 1e-6));
      expect(result[1].y, closeTo(2, 1e-6));
      expect(result[2].x, closeTo(8, 1e-6));
      expect(result[2].y, closeTo(10, 1e-6));
    });

    test('offsets a closed square and keeps vertex count', () {
      final result = offsetPolylineVertices(
        const [
          CadPoint3(0, 0), CadPoint3(10, 0),
          CadPoint3(10, 10), CadPoint3(0, 10),
        ],
        true,
        1,
      );
      expect(result, isNotNull);
      expect(result, hasLength(4));
      expect(result![0].x, closeTo(1, 1e-6));
      expect(result[0].y, closeTo(1, 1e-6));
      expect(result[2].x, closeTo(9, 1e-6));
      expect(result[2].y, closeTo(9, 1e-6));
    });

    test('rejects zero-length segments and zero offset', () {
      expect(offsetPolylineVertices(
        const [CadPoint3(0, 0), CadPoint3(0, 0)], false, 2,
      ), isNull);
      expect(offsetPolylineVertices(
        const [CadPoint3(0, 0), CadPoint3(10, 0)], false, 0,
      ), isNull);
    });

    test('rejects a sharp corner with an excessive miter', () {
      expect(offsetPolylineVertices(
        const [
          CadPoint3(0, 0), CadPoint3(10, 0), CadPoint3(0.01, 0.1),
        ],
        false,
        2,
      ), isNull);
    });
  });

"""
    if anchor not in test_source:
        raise SystemExit("Could not locate geometry test insertion point")
    test_source = test_source.replace(anchor, tests + anchor, 1)

if "group('offsetSingleBulgeArc'" not in test_source:
    anchor = "  group('pointOnBulge', () {"
    tests = r"""  group('offsetSingleBulgeArc', () {
    test('offsets a CCW bulge arc inward and preserves bulge', () {
      const bulge = 0.41421356237309503;
      const points = [
        LwVertex(1, 0, bulge: bulge),
        LwVertex(-1, 0),
      ];
      final center = bulgeCenter(1, 0, -1, 0, bulge)!;
      final originalRadius = distance(center.x, center.y, 1, 0);
      final result = offsetSingleBulgeArc(points, false, 0.25);
      expect(result, isNotNull);
      expect(result!.first.bulge, closeTo(bulge, 1e-9));
      expect(
        distance(center.x, center.y, result.first.x, result.first.y),
        closeTo(originalRadius - 0.25, 1e-6),
      );
    });

    test('offsets a CW bulge arc outward', () {
      const bulge = -0.41421356237309503;
      final points = [LwVertex(1, 0, bulge: bulge), const LwVertex(-1, 0)];
      final center = bulgeCenter(1, 0, -1, 0, bulge)!;
      final originalRadius = distance(center.x, center.y, 1, 0);
      final result = offsetSingleBulgeArc(points, false, 0.25);
      expect(result, isNotNull);
      expect(
        distance(center.x, center.y, result!.first.x, result.first.y),
        closeTo(originalRadius + 0.25, 1e-6),
      );
    });

    test('rejects closed or collapsed arc input', () {
      const bulge = 0.41421356237309503;
      final points = [LwVertex(1, 0, bulge: bulge), const LwVertex(-1, 0)];
      expect(offsetSingleBulgeArc(points, true, 0.25), isNull);
      expect(offsetSingleBulgeArc(points, false, 10), isNull);
      expect(offsetSingleBulgeArc(
        [const LwVertex(0, 0), const LwVertex(1, 0)], false, 1,
      ), isNull);
    });
  });

"""
    if anchor not in test_source:
        raise SystemExit("Could not locate bulge test insertion point")
    test_source = test_source.replace(anchor, tests + anchor, 1)

test_path.write_text(test_source)

print("Added straight-segment polyline Offset with miter joins and regression tests.")
