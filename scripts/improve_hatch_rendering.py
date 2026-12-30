from pathlib import Path

path = Path('lib/renderers/cad_painter.dart')
source = path.read_text()
old = """  void _paintHatch(Canvas canvas, CadHatch h, Color color) {
    final fill = Paint()
      ..color = color.withValues(alpha: 0.25)
      ..style = PaintingStyle.fill;
    for (final b in h.boundaries) {
      if (b.points.length < 2) {
        continue;
      }
      final path = Path()
        ..moveTo(
          transform.worldToScreenX(b.points.first.x),
          transform.worldToScreenY(b.points.first.y),
        );
      for (final pt in b.points.skip(1)) {
        path.lineTo(transform.worldToScreenX(pt.x), transform.worldToScreenY(pt.y));
      }
      if (b.closed) {
        path.close();
      }
      canvas.drawPath(path, fill);
      canvas.drawPath(
        path,
        Paint()
          ..color = color
          ..style = PaintingStyle.stroke
          ..strokeWidth = 1,
      );
    }
  }"""
new = """  void _paintHatch(Canvas canvas, CadHatch h, Color color) {
    final pattern = h.patternName.trim().toUpperCase();
    final isSolid = pattern == 'SOLID' || pattern.isEmpty;
    final scale = h.scale.isFinite ? h.scale.abs().clamp(0.05, 100.0) : 1.0;
    final spacing = (8.0 * scale).clamp(3.0, 80.0).toDouble();
    final angle = (pattern == 'ANSI31' || pattern.startsWith('ANSI'))
        ? (math.pi / 4) + (h.rotation * math.pi / 180.0)
        : h.rotation * math.pi / 180.0;

    for (final boundary in h.boundaries) {
      if (boundary.points.length < 3 || !boundary.closed) continue;
      final path = Path()
        ..fillType = PathFillType.evenOdd
        ..moveTo(
          transform.worldToScreenX(boundary.points.first.x),
          transform.worldToScreenY(boundary.points.first.y),
        );
      for (final point in boundary.points.skip(1)) {
        path.lineTo(
          transform.worldToScreenX(point.x),
          transform.worldToScreenY(point.y),
        );
      }
      path.close();
      final bounds = path.getBounds();
      if (bounds.isEmpty) continue;

      if (isSolid) {
        canvas.drawPath(
          path,
          Paint()
            ..color = color.withValues(alpha: 0.25)
            ..style = PaintingStyle.fill,
        );
      } else {
        canvas.save();
        canvas.clipPath(path);
        final diagonal = math.sqrt(
          bounds.width * bounds.width + bounds.height * bounds.height,
        ) + spacing * 2;
        canvas.translate(bounds.center.dx, bounds.center.dy);
        canvas.rotate(angle);
        final hatchPaint = Paint()
          ..color = color.withValues(alpha: 0.9)
          ..style = PaintingStyle.stroke
          ..strokeWidth = 0.8
          ..isAntiAlias = true;
        for (var offset = -diagonal; offset <= diagonal; offset += spacing) {
          canvas.drawLine(
            Offset(-diagonal, offset),
            Offset(diagonal, offset),
            hatchPaint,
          );
        }
        canvas.restore();
      }

      // Keep the boundary visible above the fill and hatch strokes.
      canvas.drawPath(
        path,
        Paint()
          ..color = color
          ..style = PaintingStyle.stroke
          ..strokeWidth = 1,
      );
    }
  }"""
if new not in source:
    if old not in source:
        raise SystemExit('Could not locate existing _paintHatch implementation')
    source = source.replace(old, new, 1)
path.write_text(source)

path = Path('lib/parsers/dxf_writer.dart')
source = path.read_text()
source = source.replace("    b.writeln('0.0');\n    b.writeln(' 41');\n    b.writeln('1.0');",
                        "    b.writeln(h.rotation.toString());\n    b.writeln(' 41');\n    b.writeln(h.scale.toString());", 1)
path.write_text(source)

path = Path('lib/parsers/dxf_parser.dart')
source = path.read_text()
old = """    var pattern = 'SOLID';
    final boundaries = <HatchBoundary>[];
    var current = <CadPoint3>[];
    var vertexCount = 0;
    for (final p in entityPairs) {
      switch (p.code) {
        case 2:
          pattern = p.value;
        case 93:
          vertexCount = int.tryParse(p.value) ?? 0;
          if (current.isNotEmpty) {
            boundaries.add(HatchBoundary(points: List.of(current)));
            current = [];
          }
        case 10:
          if (vertexCount == 0 || current.length < vertexCount) {
            current.add(CadPoint3(double.tryParse(p.value) ?? 0, 0));
          }
        case 20:
          if (current.isNotEmpty) {
            final last = current.removeLast();
            current.add(last.copyWith(y: double.tryParse(p.value) ?? 0));
          }
      }
    }
    if (current.isNotEmpty) {
      boundaries.add(HatchBoundary(points: List.of(current)));
    }
    if (boundaries.isEmpty) {
      return null;
    }
    return CadHatch(
      handle: handle, layer: layer, color: color,
      lineType: lineType, lineWeight: lineWeight,
      patternName: pattern, boundaries: boundaries,
    );"""
new = """    var pattern = 'SOLID';
    var scale = 1.0;
    var rotation = 0.0;
    final boundaries = <HatchBoundary>[];
    var current = <CadPoint3>[];
    var vertexCount = 0;
    var pendingX = 0.0;
    var hasPendingX = false;
    for (final pair in entityPairs) {
      switch (pair.code) {
        case 2:
          pattern = pair.value;
        case 41:
          scale = double.tryParse(pair.value) ?? scale;
        case 52:
          rotation = double.tryParse(pair.value) ?? rotation;
        case 93:
          if (current.length >= 3) {
            boundaries.add(HatchBoundary(points: List.of(current)));
          }
          current = [];
          vertexCount = int.tryParse(pair.value) ?? 0;
          hasPendingX = false;
        case 10:
          pendingX = double.tryParse(pair.value) ?? 0;
          hasPendingX = true;
        case 20:
          if (hasPendingX && (vertexCount <= 0 || current.length < vertexCount)) {
            current.add(CadPoint3(pendingX, double.tryParse(pair.value) ?? 0));
            hasPendingX = false;
          }
      }
    }
    if (current.length >= 3) {
      boundaries.add(HatchBoundary(points: List.of(current)));
    }
    if (boundaries.isEmpty) return null;
    return CadHatch(
      handle: handle, layer: layer, color: color,
      lineType: lineType, lineWeight: lineWeight,
      patternName: pattern,
      boundaries: boundaries,
      scale: scale.isFinite && scale > 0 ? scale : 1.0,
      rotation: rotation.isFinite ? rotation : 0.0,
    );"""
if new not in source:
    if old not in source:
        raise SystemExit('Could not locate existing _parseHatch implementation')
    source = source.replace(old, new, 1)
path.write_text(source)
print('Enabled SOLID and diagonal ANSI hatch rendering and preserved HATCH scale/rotation in DXF.')
