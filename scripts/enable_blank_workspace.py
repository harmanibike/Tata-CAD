from pathlib import Path

# Apply the first-launch blank Model Space experience to the pinned Flutter source.
vm_path = Path('lib/controllers/cad_view_model.dart')
vm = vm_path.read_text()

if 'void createBlankDrawing(' not in vm:
    anchor = '  /// Carga bytes de un archivo (desde FilePicker).'
    method = """  /// Starts a fresh, unsaved DXF drawing for the CAD workspace.
  void createBlankDrawing({String fileName = 'Drawing1.dxf'}) {
    _autosaveTimer?.cancel();
    final layerZero = CadLayer(name: '0', isCurrent: true);
    final file = CadFile(
      fileName: fileName,
      format: FileFormat.dxf,
      version: 'AC1015',
      header: CadHeader(units: units),
      layers: [layerZero],
      entities: const [],
      blocks: const [],
    );
    _document = CadDocument.fromCadFile(file);
    currentPath = null;
    warnings = const [];
    error = null;
    commandStack.clear();
    selection.clear();
    grips = const [];
    activeGripIndex = null;
    toolMode = ToolMode.select;
    measureMode = MeasureMode.none;
    measurePoints.clear();
    draftPoints.clear();
    anchor = null;
    previewPoint = null;
    rotateView = false;
    flipXView = false;
    flipYView = false;
    documentVersion++;
    layersVersion++;
    selectionVersion++;
    commandVersion++;
    transformVersion++;
    _startAutosave();
    notifyListeners();
  }

"""
    if anchor not in vm:
        raise SystemExit('Could not find safe blank drawing insertion point')
    vm = vm.replace(anchor, method + anchor, 1)
    vm_path.write_text(vm)

main_path = Path('lib/main.dart')
main = main_path.read_text()
if "import 'screens/viewer_screen.dart';" not in main:
    main = main.replace("import 'screens/home_screen.dart';", "import 'screens/viewer_screen.dart';")
main = main.replace("home: const SplashGate(child: HomeScreen()),",
                    "home: const SplashGate(child: ViewerScreen()),")
main_path.write_text(main)

viewer_path = Path('lib/screens/viewer_screen.dart')
viewer = viewer_path.read_text()
if "void _newDrawing(" not in viewer:
    anchor = "  Future<void> _save(CadViewModel vm, BuildContext context) async {"
    methods = """  Future<void> _newDrawing(CadViewModel vm, BuildContext context) async {
    if (vm.dirty) {
      final discard = await showDialog<bool>(
        context: context,
        builder: (dialogContext) => AlertDialog(
          title: const Text('Unsaved changes'),
          content: const Text('Start a new drawing and discard the current changes?'),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(dialogContext, false),
              child: const Text('Cancel'),
            ),
            FilledButton(
              onPressed: () => Navigator.pop(dialogContext, true),
              child: const Text('New drawing'),
            ),
          ],
        ),
      );
      if (discard != true || !context.mounted) return;
    }
    vm.createBlankDrawing();
    if (_viewportSize != Size.zero) {
      vm.fitToScreen(_viewportSize.width, _viewportSize.height);
    }
  }

  Future<void> _openDrawing(CadViewModel vm, BuildContext context) async {
    final result = await FilePicker.platform.pickFiles(
      type: FileType.custom,
      allowedExtensions: const ['dxf', 'dwg'],
      allowMultiple: false,
      withData: true,
    );
    if (result == null || result.files.isEmpty || !context.mounted) return;
    final picked = result.files.single;
    final bytes = picked.bytes ?? await picked.xFile.readAsBytes();
    if (!context.mounted) return;
    await vm.loadBytes(bytes, picked.name);
    if (!context.mounted) return;
    if (vm.error != null) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(vm.error!)),
      );
    } else if (vm.hasDocument && _viewportSize != Size.zero) {
      vm.fitToScreen(_viewportSize.width, _viewportSize.height);
    }
  }

"""
    if anchor not in viewer:
        raise SystemExit('Could not find viewer save method insertion point')
    viewer = viewer.replace(anchor, methods + anchor, 1)

# Replace the back-to-home button with a compact New/Open menu.
old = """            IconButton(
              icon: const Icon(Icons.arrow_back),
              tooltip: 'Volver',
              onPressed: () => _back(context, vm),
            ),"""
new = """            PopupMenuButton<String>(
              tooltip: 'Drawing',
              icon: const Icon(Icons.menu),
              onSelected: (value) {
                if (value == 'new') _newDrawing(vm, context);
                if (value == 'open') _openDrawing(vm, context);
              },
              itemBuilder: (context) => const [
                PopupMenuItem(value: 'new', child: ListTile(
                  dense: true, leading: Icon(Icons.note_add_outlined),
                  title: Text('New drawing'),
                )),
                PopupMenuItem(value: 'open', child: ListTile(
                  dense: true, leading: Icon(Icons.folder_open),
                  title: Text('Open DWG / DXF'),
                )),
              ],
            ),"""
if old in viewer:
    viewer = viewer.replace(old, new, 1)
elif "title: 'Drawing'," not in viewer:
    raise SystemExit('Could not find viewer navigation action')
viewer_path.write_text(viewer)
