from pathlib import Path

def patch(path, old, new, label):
    p = Path(path)
    source = p.read_text()
    if new in source:
        return
    if old not in source:
        raise SystemExit(f"Could not safely locate {label} in {path}")
    p.write_text(source.replace(old, new, 1))

patch(
    "lib/utils/geometry.dart",
    "/// Centro del arco definido por un segmento con bulge (para grips/snap).",
    r"""/// Splits one LWPOLYLINE segment at parameter [t] without flattening arcs.
List<LwVertex>? splitLwPolylineSegment(
  LwVertex start,
  LwVertex end,
  double t,
) {
  if (!t.isFinite || t <= 0 || t >= 1) return null;
  if (start.bulge.abs() < epsilon) {
    final x = start.x + (end.x - start.x) * t;
    final y = start.y + (end.y - start.y) * t;
    return [start.copyWith(bulge: 0.0), LwVertex(x, y)];
  }
  final center = bulgeCenter(start.x, start.y, end.x, end.y, start.bulge);
  if (center == null) return null;
  final midpoint = pointOnBulge(
    start.x, start.y, end.x, end.y, start.bulge, t,
  );
  final quarterSweep = math.atan(start.bulge);
  final firstBulge = math.tan(quarterSweep * t);
  final secondBulge = math.tan(quarterSweep * (1 - t));
  if (!firstBulge.isFinite || !secondBulge.isFinite) return null;
  return [
    start.copyWith(bulge: firstBulge),
    LwVertex(midpoint.x, midpoint.y, bulge: secondBulge),
  ];
}

/// Centro del arco definido por un segmento con bulge (para grips/snap).""",
    "bulge-preserving polyline segment split",
)

tests = Path("test/utils/geometry_test.dart")
source = tests.read_text()
if "import 'dart:math' as math;" not in source:
    source = "import 'dart:math' as math;\n" + source
anchor = "  group('pointOnBulge', () {"
new_tests = r"""  group('splitLwPolylineSegment', () {
    test('splits a straight segment at its midpoint', () {
      final result = splitLwPolylineSegment(
        const LwVertex(0, 0), const LwVertex(10, 0), 0.5,
      );
      expect(result, isNotNull);
      expect(result![1].x, 5);
      expect(result[1].y, 0);
      expect(result[0].bulge, 0);
      expect(result[1].bulge, 0);
    });

    test('splits a curved segment into two arcs without flattening it', () {
      const bulge = 0.41421356237309503;
      final result = splitLwPolylineSegment(
        const LwVertex(1, 0, bulge: bulge), const LwVertex(-1, 0), 0.5,
      );
      expect(result, isNotNull);
      final half = math.tan(math.atan(bulge) / 2);
      expect(result![0].bulge, closeTo(half, 1e-9));
      expect(result[1].bulge, closeTo(half, 1e-9));
      final midpoint = pointOnBulge(1, 0, -1, 0, bulge, 0.5);
      expect(result[1].x, closeTo(midpoint.x, 1e-9));
      expect(result[1].y, closeTo(midpoint.y, 1e-9));
    });

    test('splits a curved segment at a non-midpoint parameter', () {
      const bulge = 0.41421356237309503;
      const t = 0.25;
      final result = splitLwPolylineSegment(
        const LwVertex(1, 0, bulge: bulge), const LwVertex(-1, 0), t,
      );
      expect(result, isNotNull);
      final angle = math.atan(bulge);
      expect(result![0].bulge, closeTo(math.tan(angle * t), 1e-9));
      expect(result[1].bulge, closeTo(math.tan(angle * (1 - t)), 1e-9));
      expect(result[0].bulge, isNot(closeTo(result[1].bulge, 1e-9)));
    });

    test('preserves the sign of a clockwise bulge', () {
      const bulge = -0.41421356237309503;
      final result = splitLwPolylineSegment(
        const LwVertex(1, 0, bulge: bulge), const LwVertex(-1, 0), 0.25,
      );
      expect(result, isNotNull);
      expect(result![0].bulge, lessThan(0));
      expect(result[1].bulge, lessThan(0));
    });

    test('rejects invalid split parameters', () {
      expect(splitLwPolylineSegment(
        const LwVertex(0, 0), const LwVertex(1, 0), 0,
      ), isNull);
      expect(splitLwPolylineSegment(
        const LwVertex(0, 0), const LwVertex(1, 0), 1,
      ), isNull);
    });
  });

"""
if "group('splitLwPolylineSegment'" not in source:
    if anchor not in source:
        raise SystemExit("Could not locate geometry test insertion point")
    source = source.replace(anchor, new_tests + anchor, 1)
tests.write_text(source)
print("Added and tested bulge-preserving polyline segment splitting geometry.")
