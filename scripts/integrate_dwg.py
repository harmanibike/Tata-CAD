from pathlib import Path

ROOT = Path.cwd()

bridge = ROOT / "android/app/src/main/kotlin/com/harmanibike/tatacad/DwgBridge.kt"
bridge.parent.mkdir(parents=True, exist_ok=True)
bridge.write_text("""package com.harmanibike.tatacad

object DwgBridge {
    init {
        System.loadLibrary("procad_dwg")
    }

    @JvmStatic
    external fun nativeConvert(operation: Int, inputPath: String, outputPath: String): String
}
""")

legacy_activity = ROOT / "android/app/src/main/kotlin/com/example/cad_viewer/MainActivity.kt"
if legacy_activity.exists():
    legacy_activity.unlink()

activity = ROOT / "android/app/src/main/kotlin/com/harmanibike/tatacad/MainActivity.kt"
activity.write_text("""package com.harmanibike.tatacad

import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel
import java.io.File
import java.util.concurrent.Executors

class MainActivity : FlutterActivity() {
    private val dwgExecutor = Executors.newSingleThreadExecutor()

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        MethodChannel(
            flutterEngine.dartExecutor.binaryMessenger,
            "com.harmanibike.tatacad/dwg"
        ).setMethodCallHandler { call, result ->
            if (call.method != "convert") {
                result.notImplemented()
                return@setMethodCallHandler
            }
            val operation = call.argument<Int>("operation")
            val inputPath = call.argument<String>("inputPath")
            val outputPath = call.argument<String>("outputPath")
            if (operation == null || inputPath == null || outputPath == null || operation !in 0..1) {
                result.error("BAD_ARGUMENT", "Invalid DWG conversion arguments", null)
                return@setMethodCallHandler
            }
            val cacheRoot = cacheDir.canonicalPath + File.separator
            val input = File(inputPath).canonicalPath
            val output = File(outputPath).canonicalPath
            if (!input.startsWith(cacheRoot) || !output.startsWith(cacheRoot)) {
                result.error("UNSAFE_PATH", "DWG conversion is limited to app cache files", null)
                return@setMethodCallHandler
            }
            dwgExecutor.execute {
                try {
                    val status = DwgBridge.nativeConvert(operation, input, output)
                    runOnUiThread {
                        if (status == "OK") result.success(status)
                        else result.error("DWG_CONVERSION_FAILED", status, null)
                    }
                } catch (error: Throwable) {
                    runOnUiThread {
                        result.error("DWG_NATIVE_ERROR", error.message ?: "Native DWG error", null)
                    }
                }
            }
        }
    }

    override fun onDestroy() {
        dwgExecutor.shutdown()
        super.onDestroy()
    }
}
""")

service = ROOT / "lib/services/dwg_native_service.dart"
service.parent.mkdir(parents=True, exist_ok=True)
service.write_text("""import 'dart:io';
import 'dart:typed_data';

import 'package:flutter/services.dart';
import 'package:path/path.dart' as p;
import 'package:path_provider/path_provider.dart';

/// Offline DWG/DXF conversion. The existing editor operates on DXF data.
class DwgNativeService {
  static const MethodChannel _channel =
      MethodChannel('com.harmanibike.tatacad/dwg');

  static Future<Uint8List> dwgToDxf(Uint8List bytes) =>
      _convert(bytes, operation: 0, extension: 'dxf');

  static Future<Uint8List> dxfToDwg(Uint8List bytes) =>
      _convert(bytes, operation: 1, extension: 'dwg');

  static Future<Uint8List> _convert(
    Uint8List bytes, {
    required int operation,
    required String extension,
  }) async {
    final directory = await getTemporaryDirectory();
    final token = DateTime.now().microsecondsSinceEpoch.toString();
    final input = File(p.join(directory.path, 'procad_$token.input'));
    final output = File(p.join(directory.path, 'procad_$token.$extension'));
    try {
      await input.writeAsBytes(bytes, flush: true);
      final status = await _channel.invokeMethod<String>('convert', {
        'operation': operation,
        'inputPath': input.path,
        'outputPath': output.path,
      });
      if (status != 'OK' || !await output.exists()) {
        throw StateError('DWG conversion did not produce an output file');
      }
      return await output.readAsBytes();
    } finally {
      if (await input.exists()) await input.delete();
      if (await output.exists()) await output.delete();
    }
  }
}
""")

home = ROOT / "lib/screens/home_screen.dart"
source = home.read_text()
if "import '../services/dwg_native_service.dart';" not in source:
    anchor = "import '../parsers/dwg_parser.dart';"
    if anchor not in source:
        raise SystemExit("HomeScreen service import anchor missing")
    source = source.replace(anchor, anchor + "\nimport '../services/dwg_native_service.dart';", 1)

start = source.find("    if (name.toLowerCase().endsWith('.dwg')) {")
if start >= 0:
    marker = "    if (!context.mounted) {\n      return;\n    }\n    await vm.loadBytes"
    end = source.find(marker, start)
    if end < 0:
        raise SystemExit("HomeScreen DWG branch end anchor missing")
    replacement = """    var drawingBytes = Uint8List.fromList(bytes);
    var drawingName = name;
    if (name.toLowerCase().endsWith('.dwg')) {
      try {
        drawingBytes = await DwgNativeService.dwgToDxf(
          Uint8List.fromList(bytes),
        );
        drawingName = name.replaceFirst(
          RegExp(r'\.dwg, caseSensitive: false),
          '.dxf',
        );
      } catch (error) {
        if (context.mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(content: Text('DWG open failed: $error')),
          );
        }
        return;
      }
    }

"""
    source = source[:start] + replacement + source[end:]
source = source.replace(
    "await vm.loadBytes(Uint8List.fromList(bytes), name);",
    "await vm.loadBytes(drawingBytes, drawingName);",
    1,
)
home.write_text(source)

viewer = ROOT / "lib/screens/viewer_screen.dart"
source = viewer.read_text()
if "import '../services/dwg_native_service.dart';" not in source:
    anchor = "import '../renderers/cad_painter.dart';"
    if anchor not in source:
        raise SystemExit("ViewerScreen service import anchor missing")
    source = source.replace(anchor, anchor + "\nimport '../services/dwg_native_service.dart';", 1)

if "Future<void> _saveDwg(" not in source:
    marker = "  // -------------------------------------------------------------------------\n  // Gestos."
    method = """  Future<void> _saveDwg(CadViewModel vm, BuildContext context) async {
    final content = await vm.exportDxf();
    if (content == null) {
      if (context.mounted && vm.error != null) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(vm.error!)),
        );
      }
      return;
    }
    try {
      final dwgBytes = await DwgNativeService.dxfToDwg(
        Uint8List.fromList(utf8.encode(content)),
      );
      final base = vm.document?.cadFile.fileName ?? 'drawing';
      final name = base.replaceFirst(
        RegExp(r'\.(dxf|dwg), caseSensitive: false),
        '',
      );
      final saved = await FilePicker.platform.saveFile(
        dialogTitle: 'Save drawing as DWG',
        fileName: '$name.dwg',
        type: FileType.custom,
        allowedExtensions: const ['dwg'],
        bytes: dwgBytes,
      );
      if (saved == null) return;
      await vm.recordSaved(saved);
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('DWG saved: $saved')),
        );
      }
    } catch (error) {
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('DWG save failed: $error')),
        );
      }
    }
  }

"""
    if marker not in source:
        raise SystemExit("ViewerScreen save method insertion anchor missing")
    source = source.replace(marker, method + marker, 1)

if "'Save as DWG'" not in source:
    anchor = """            IconButton(
              icon: const Icon(Icons.layers_outlined),"""
    button = """            IconButton(
              icon: const Icon(Icons.save_as_outlined),
              tooltip: 'Save as DWG',
              onPressed: () => _saveDwg(vm, context),
            ),
"""
    if anchor not in source:
        raise SystemExit("ViewerScreen toolbar insertion anchor missing")
    source = source.replace(anchor, button + anchor, 1)
viewer.write_text(source)

print("DWG Android/Flutter bridge integration files generated.")
, caseSensitive: false),
          '.dxf',
        );
      } catch (error) {
        if (context.mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(content: Text('DWG open failed: $error')),
          );
        }
        return;
      }
    }

"""
    source = source[:start] + replacement + source[end:]
source = source.replace(
    "await vm.loadBytes(Uint8List.fromList(bytes), name);",
    "await vm.loadBytes(drawingBytes, drawingName);",
    1,
)
home.write_text(source)

viewer = ROOT / "lib/screens/viewer_screen.dart"
source = viewer.read_text()
if "import '../services/dwg_native_service.dart';" not in source:
    anchor = "import '../renderers/cad_painter.dart';"
    if anchor not in source:
        raise SystemExit("ViewerScreen service import anchor missing")
    source = source.replace(anchor, anchor + "\nimport '../services/dwg_native_service.dart';", 1)

if "Future<void> _saveDwg(" not in source:
    marker = "  // -------------------------------------------------------------------------\n  // Gestos."
    method = """  Future<void> _saveDwg(CadViewModel vm, BuildContext context) async {
    final content = await vm.exportDxf();
    if (content == null) {
      if (context.mounted && vm.error != null) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(vm.error!)),
        );
      }
      return;
    }
    try {
      final dwgBytes = await DwgNativeService.dxfToDwg(
        Uint8List.fromList(utf8.encode(content)),
      );
      final base = vm.document?.cadFile.fileName ?? 'drawing';
      final name = base.replaceFirst(
        RegExp(r'\\.(dxf|dwg)$', caseSensitive: false),
        '',
      );
      final saved = await FilePicker.platform.saveFile(
        dialogTitle: 'Save drawing as DWG',
        fileName: '$name.dwg',
        type: FileType.custom,
        allowedExtensions: const ['dwg'],
        bytes: dwgBytes,
      );
      if (saved == null) return;
      await vm.recordSaved(saved);
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('DWG saved: $saved')),
        );
      }
    } catch (error) {
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('DWG save failed: $error')),
        );
      }
    }
  }

"""
    if marker not in source:
        raise SystemExit("ViewerScreen save method insertion anchor missing")
    source = source.replace(marker, method + marker, 1)

if "'Save as DWG'" not in source:
    anchor = """            IconButton(
              icon: const Icon(Icons.layers_outlined),"""
    button = """            IconButton(
              icon: const Icon(Icons.save_as_outlined),
              tooltip: 'Save as DWG',
              onPressed: () => _saveDwg(vm, context),
            ),
"""
    if anchor not in source:
        raise SystemExit("ViewerScreen toolbar insertion anchor missing")
    source = source.replace(anchor, button + anchor, 1)
viewer.write_text(source)

print("DWG Android/Flutter bridge integration files generated.")
, caseSensitive: false),
        '',
      );
      final saved = await FilePicker.platform.saveFile(
        dialogTitle: 'Save drawing as DWG',
        fileName: '$name.dwg',
        type: FileType.custom,
        allowedExtensions: const ['dwg'],
        bytes: dwgBytes,
      );
      if (saved == null) return;
      await vm.recordSaved(saved);
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('DWG saved: $saved')),
        );
      }
    } catch (error) {
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('DWG save failed: $error')),
        );
      }
    }
  }

"""
    if marker not in source:
        raise SystemExit("ViewerScreen save method insertion anchor missing")
    source = source.replace(marker, method + marker, 1)

if "'Save as DWG'" not in source:
    anchor = """            IconButton(
              icon: const Icon(Icons.layers_outlined),"""
    button = """            IconButton(
              icon: const Icon(Icons.save_as_outlined),
              tooltip: 'Save as DWG',
              onPressed: () => _saveDwg(vm, context),
            ),
"""
    if anchor not in source:
        raise SystemExit("ViewerScreen toolbar insertion anchor missing")
    source = source.replace(anchor, button + anchor, 1)
viewer.write_text(source)

print("DWG Android/Flutter bridge integration files generated.")
, caseSensitive: false),
          '.dxf',
        );
      } catch (error) {
        if (context.mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(content: Text('DWG open failed: $error')),
          );
        }
        return;
      }
    }

"""
    source = source[:start] + replacement + source[end:]
source = source.replace(
    "await vm.loadBytes(Uint8List.fromList(bytes), name);",
    "await vm.loadBytes(drawingBytes, drawingName);",
    1,
)
home.write_text(source)

viewer = ROOT / "lib/screens/viewer_screen.dart"
source = viewer.read_text()
if "import '../services/dwg_native_service.dart';" not in source:
    anchor = "import '../renderers/cad_painter.dart';"
    if anchor not in source:
        raise SystemExit("ViewerScreen service import anchor missing")
    source = source.replace(anchor, anchor + "\nimport '../services/dwg_native_service.dart';", 1)

if "Future<void> _saveDwg(" not in source:
    marker = "  // -------------------------------------------------------------------------\n  // Gestos."
    method = """  Future<void> _saveDwg(CadViewModel vm, BuildContext context) async {
    final content = await vm.exportDxf();
    if (content == null) {
      if (context.mounted && vm.error != null) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(vm.error!)),
        );
      }
      return;
    }
    try {
      final dwgBytes = await DwgNativeService.dxfToDwg(
        Uint8List.fromList(utf8.encode(content)),
      );
      final base = vm.document?.cadFile.fileName ?? 'drawing';
      final name = base.replaceFirst(
        RegExp(r'\\.(dxf|dwg)$', caseSensitive: false),
        '',
      );
      final saved = await FilePicker.platform.saveFile(
        dialogTitle: 'Save drawing as DWG',
        fileName: '$name.dwg',
        type: FileType.custom,
        allowedExtensions: const ['dwg'],
        bytes: dwgBytes,
      );
      if (saved == null) return;
      await vm.recordSaved(saved);
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('DWG saved: $saved')),
        );
      }
    } catch (error) {
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('DWG save failed: $error')),
        );
      }
    }
  }

"""
    if marker not in source:
        raise SystemExit("ViewerScreen save method insertion anchor missing")
    source = source.replace(marker, method + marker, 1)

if "'Save as DWG'" not in source:
    anchor = """            IconButton(
              icon: const Icon(Icons.layers_outlined),"""
    button = """            IconButton(
              icon: const Icon(Icons.save_as_outlined),
              tooltip: 'Save as DWG',
              onPressed: () => _saveDwg(vm, context),
            ),
"""
    if anchor not in source:
        raise SystemExit("ViewerScreen toolbar insertion anchor missing")
    source = source.replace(anchor, button + anchor, 1)
viewer.write_text(source)

print("DWG Android/Flutter bridge integration files generated.")
