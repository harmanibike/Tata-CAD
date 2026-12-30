from pathlib import Path
import re

viewer = Path("lib/screens/viewer_screen.dart")
source = viewer.read_text()

toolbar = Path("lib/widgets/mobile_cad_toolbar.dart")
toolbar.write_text(r'''library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../controllers/cad_view_model.dart';
import '../controllers/snap_engine.dart';
import '../models/cad_enums.dart';
import '../theme/app_theme.dart';

class MobileCadControls extends StatelessWidget {
  const MobileCadControls({super.key, this.onLayers});
  final VoidCallback? onLayers;

  @override
  Widget build(BuildContext context) {
    final vm = context.watch<CadViewModel>();
    final palette = AppThemes.byMode(vm.themeMode);
    final snap = vm.snapEngine.settings;
    return Container(
      height: 44,
      padding: const EdgeInsets.symmetric(horizontal: 8),
      color: palette.surfaceElevated,
      child: Row(children: [
        PopupMenuButton<String>(
          tooltip: 'Active layer',
          onSelected: vm.setCurrentLayer,
          itemBuilder: (_) => [
            for (final layer in vm.layers)
              CheckedPopupMenuItem<String>(
                value: layer.name,
                checked: layer.name == vm.currentLayerName,
                child: Text(layer.name),
              ),
          ],
          child: Row(mainAxisSize: MainAxisSize.min, children: [
            const Icon(Icons.layers_outlined, size: 17),
            const SizedBox(width: 4),
            Text(vm.currentLayerName, style: const TextStyle(fontSize: 12)),
            const Icon(Icons.arrow_drop_down, size: 18),
          ]),
        ),
        const Spacer(),
        _ModeChip('Snap', Icons.ads_click, snap.enabled,
            () => vm.setSnapSettings(snap.copyWith(enabled: !snap.enabled))),
        _ModeChip('Ortho', Icons.right_angle, snap.ortho,
            () => vm.setSnapSettings(snap.copyWith(ortho: !snap.ortho))),
        _ModeChip('Grid', Icons.grid_4x4, vm.gridType != GridType.none,
            () => vm.setGridType(vm.gridType == GridType.none
                ? GridType.lines : GridType.none)),
        IconButton(
          tooltip: 'Manage layers',
          onPressed: onLayers,
          icon: const Icon(Icons.tune, size: 19),
          visualDensity: VisualDensity.compact,
        ),
      ]),
    );
  }
}

class _ModeChip extends StatelessWidget {
  const _ModeChip(this.label, this.icon, this.active, this.onTap);
  final String label;
  final IconData icon;
  final bool active;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final palette = AppThemes.byMode(context.watch<CadViewModel>().themeMode);
    return Padding(
      padding: const EdgeInsets.only(left: 3),
      child: ActionChip(
        avatar: Icon(icon, size: 14,
            color: active ? palette.accent : palette.textSecondary),
        label: Text(label, style: const TextStyle(fontSize: 10)),
        onPressed: onTap,
        visualDensity: VisualDensity.compact,
        backgroundColor: active
            ? palette.accent.withValues(alpha: .14)
            : palette.surfaceElevated,
        side: BorderSide.none,
      ),
    );
  }
}

enum _Tab { draw, edit, measure, markup, layer, view }

class MobileCadToolbar extends StatefulWidget {
  const MobileCadToolbar({
    super.key,
    required this.onTool,
    this.onLayers,
    this.onFit,
    this.onZoomIn,
    this.onZoomOut,
  });
  final ValueChanged<ToolMode> onTool;
  final VoidCallback? onLayers;
  final VoidCallback? onFit;
  final VoidCallback? onZoomIn;
  final VoidCallback? onZoomOut;

  @override
  State<MobileCadToolbar> createState() => _MobileCadToolbarState();
}

class _MobileCadToolbarState extends State<MobileCadToolbar> {
  _Tab tab = _Tab.draw;

  @override
  Widget build(BuildContext context) {
    final vm = context.watch<CadViewModel>();
    final palette = AppThemes.byMode(vm.themeMode);
    const labels = ['Draw', 'Edit', 'Measure', 'Markup', 'Layer', 'View'];
    const icons = [
      Icons.edit_outlined, Icons.ads_click, Icons.straighten,
      Icons.rate_review_outlined, Icons.layers_outlined, Icons.visibility_outlined,
    ];
    return Material(
      color: palette.surfaceElevated,
      elevation: 8,
      child: SafeArea(
        top: false,
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          SizedBox(
            height: 48,
            child: Row(
              children: [
                for (var i = 0; i < _Tab.values.length; i++)
                  Expanded(
                    child: InkWell(
                      onTap: () {
                        setState(() => tab = _Tab.values[i]);
                        if (_Tab.values[i] == _Tab.layer) {
                          widget.onLayers?.call();
                        }
                      },
                      child: Container(
                        height: 46,
                        decoration: BoxDecoration(
                          color: tab == _Tab.values[i]
                              ? palette.accent.withValues(alpha: .12)
                              : null,
                          border: Border(
                            top: BorderSide(
                              color: tab == _Tab.values[i]
                                  ? palette.accent : Colors.transparent,
                              width: 2,
                            ),
                          ),
                        ),
                        child: Column(
                          mainAxisAlignment: MainAxisAlignment.center,
                          children: [
                            Icon(icons[i], size: 18,
                                color: tab == _Tab.values[i]
                                    ? palette.accent : palette.textSecondary),
                            Text(labels[i], style: TextStyle(
                              fontSize: 10,
                              color: tab == _Tab.values[i]
                                  ? palette.accent : palette.textSecondary,
                            )),
                          ],
                        ),
                      ),
                    ),
                  ),
              ],
            ),
          ),
          Divider(height: 1, color: palette.textSecondary.withValues(alpha: .12)),
          SizedBox(
            height: 58,
            child: ListView(
              scrollDirection: Axis.horizontal,
              padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 4),
              children: _tools(vm),
            ),
          ),
        ]),
      ),
    );
  }

  List<Widget> _tools(CadViewModel vm) {
    switch (tab) {
      case _Tab.draw:
        return [
          _tool('Select', Icons.near_me_outlined, ToolMode.select, vm),
          _tool('Line', Icons.timeline, ToolMode.line, vm),
          _tool('Polyline', Icons.polyline_outlined, ToolMode.polyline, vm),
          _tool('Circle', Icons.circle_outlined, ToolMode.circle, vm),
          _tool('Arc', Icons.rounded_corner, ToolMode.arc, vm),
          _tool('Ellipse', Icons.panorama_fish_eye, ToolMode.ellipse, vm),
          _tool('Text', Icons.text_fields, ToolMode.text, vm),
          _tool('Point', Icons.adjust, ToolMode.point, vm),
        ];
      case _Tab.edit:
        return [
          _tool('Select', Icons.near_me_outlined, ToolMode.select, vm),
          _tool('Move', Icons.open_with, ToolMode.move, vm),
          _tool('Copy', Icons.copy_outlined, ToolMode.copy, vm),
          _tool('Rotate', Icons.rotate_right, ToolMode.rotate, vm),
          _tool('Scale', Icons.zoom_out_map, ToolMode.scale, vm),
          _action('Delete', Icons.delete_outline,
              vm.selection.isEmpty ? null : vm.deleteSelection),
        ];
      case _Tab.measure:
        return [
          _tool('Distance', Icons.straighten, ToolMode.measureDistance, vm),
          _tool('Angle', Icons.architecture, ToolMode.measureAngle, vm),
          _tool('Area', Icons.square_foot, ToolMode.measureArea, vm),
        ];
      case _Tab.markup:
        return [
          _tool('Text', Icons.text_fields, ToolMode.text, vm),
          _tool('Dimension', Icons.straighten, ToolMode.dimension, vm),
        ];
      case _Tab.layer:
        return [
          _action('Manage layers', Icons.layers_outlined, widget.onLayers),
          for (final layer in vm.layers.take(10))
            _action(layer.name, Icons.layers,
                () => vm.setCurrentLayer(layer.name)),
        ];
      case _Tab.view:
        return [
          _action('Fit', Icons.fit_screen, widget.onFit),
          _action('Zoom +', Icons.add, widget.onZoomIn),
          _action('Zoom −', Icons.remove, widget.onZoomOut),
          _action('Grid', Icons.grid_4x4,
              () => vm.setGridType(vm.gridType == GridType.none
                  ? GridType.lines : GridType.none)),
          _action('Axes', Icons.axis_aligned,
              () => vm.setShowAxes(!vm.showAxes)),
        ];
    }
  }

  Widget _tool(String label, IconData icon, ToolMode mode, CadViewModel vm) =>
      _action(label, icon, () => widget.onTool(mode),
          selected: vm.toolMode == mode);

  Widget _action(String label, IconData icon, VoidCallback? onTap,
      {bool selected = false}) {
    final palette = AppThemes.byMode(context.watch<CadViewModel>().themeMode);
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 3),
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(8),
        child: Container(
          width: 66,
          decoration: BoxDecoration(
            color: selected ? palette.accent.withValues(alpha: .14) : null,
            borderRadius: BorderRadius.circular(8),
          ),
          child: Column(mainAxisAlignment: MainAxisAlignment.center, children: [
            Icon(icon, size: 20,
                color: selected ? palette.accent : palette.textPrimary),
            const SizedBox(height: 3),
            Text(label, maxLines: 1, overflow: TextOverflow.ellipsis,
                style: TextStyle(fontSize: 10,
                    color: selected ? palette.accent : palette.textSecondary)),
          ]),
        ),
      ),
    );
  }
}
''')

if "mobile_cad_toolbar.dart" not in source:
    source = source.replace(
        "import '../widgets/joystick.dart';",
        "import '../widgets/joystick.dart';\nimport '../widgets/mobile_cad_toolbar.dart';",
        1,
    )

pattern = re.compile(
    r"""          Positioned\(
            left: 0,
            right: 0,
            bottom: 52,
            child: Center\(
              child: ToolbarEdit\(
                onTool: \(mode\) \{
                  vm\.setTool\(mode\);
                  setState\(\(\) \{
                    _showPropertyPanel = false;
                  \}\);
                \},
              \),
            \),
          \),"""
)
replacement = """          Positioned(
            left: 0,
            right: 0,
            bottom: 28,
            child: MobileCadToolbar(
              onTool: (mode) {
                vm.setTool(mode);
                setState(() => _showPropertyPanel = false);
              },
              onLayers: () => setState(() => _showLayers = !_showLayers),
              onFit: () => _fit(vm),
              onZoomIn: () => vm.zoomIn(_viewportSize.width, _viewportSize.height),
              onZoomOut: () => vm.zoomOut(_viewportSize.width, _viewportSize.height),
            ),
          ),"""
if "child: MobileCadToolbar(" not in source:
    source, count = pattern.subn(lambda _: replacement, source, count=1)
    if count != 1:
        raise SystemExit("Could not safely locate the old bottom toolbar")

if "child: MobileCadControls(" not in source:
    marker = "          // Status bar.\n          Positioned("
    controls = """          Positioned(
            top: MediaQuery.paddingOf(context).top + 58,
            left: 8,
            right: 8,
            child: MobileCadControls(
              onLayers: () => setState(() => _showLayers = !_showLayers),
            ),
          ),

          // Status bar.
          Positioned("""
    if marker not in source:
        raise SystemExit("Could not locate status bar insertion point")
    source = source.replace(marker, controls, 1)

source = source.replace("bottom: 128,\n              child: Joystick(),", "bottom: 178,\n              child: Joystick(),", 1)
source = source.replace("bottom: 60,\n            child: ZoomControls(", "bottom: 150,\n            child: ZoomControls(", 1)
source = source.replace("bottom: 52,\n            child: CommandBar(),", "bottom: 132,\n            child: CommandBar(),", 1)
viewer.write_text(source)
print("Applied six-category mobile toolbar and Snap/Ortho/Grid controls.")
