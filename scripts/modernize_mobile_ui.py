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
        _ModeChip('Ortho', Icons.straighten, snap.ortho,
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
          _action('Axes', Icons.grid_on,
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


# Add editable entity style controls to the existing contextual property sheet.
properties = Path("lib/widgets/property_panel.dart")
props = properties.read_text()
if "Widget _styleEditors(" not in props:
    anchor = "        _row('Capa', e.layer),"
    block = """        _styleEditors(context, vm, e, editable: sel.length == 1),
"""
    if anchor not in props:
        raise SystemExit("Entity property insertion anchor missing")
    props = props.replace(anchor, block + anchor, 1)

    method_anchor = "  List<Widget> _geometryRows(CadEntity e, CadViewModel vm) {"
    methods = r'''  Widget _styleEditors(
    BuildContext context,
    CadViewModel vm,
    CadEntity entity, {
    required bool editable,
  }) {
    final layer = vm.layerByName(entity.layer);
    final locked = layer?.locked ?? false;
    final enabled = editable && !locked;
    final layers = vm.layers.where((item) => !item.locked || item.name == entity.layer).toList();
    final linetypes = <String>{
      'Continuous',
      ...?vm.document?.cadFile.lineTypes.keys,
      if (entity.lineType != null) entity.lineType!,
    }.toList()..sort();
    const weights = ['0.13', '0.18', '0.25', '0.35', '0.50', '0.70', '1.00'];

    Widget field(String label, String value, List<DropdownMenuItem<String>> items,
        ValueChanged<String?> onChanged) {
      return Padding(
        padding: const EdgeInsets.only(bottom: 8),
        child: DropdownButtonFormField<String>(
          value: value,
          isExpanded: true,
          decoration: InputDecoration(
            labelText: label,
            isDense: true,
            border: const OutlineInputBorder(),
            contentPadding: const EdgeInsets.symmetric(horizontal: 10, vertical: 9),
          ),
          items: items,
          onChanged: enabled ? onChanged : null,
        ),
      );
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const SizedBox(height: 8),
        Text('Entity style', style: AppType.label),
        if (!editable)
          const Padding(
            padding: EdgeInsets.only(top: 4, bottom: 8),
            child: Text('Select one entity to edit its properties.'),
          ),
        if (locked)
          const Padding(
            padding: EdgeInsets.only(top: 4, bottom: 8),
            child: Text('This entity is on a locked layer. Unlock the layer to edit it.'),
          ),
        field(
          'Layer',
          entity.layer,
          [
            for (final item in layers)
              DropdownMenuItem(value: item.name, child: Text(item.name)),
          ],
          (value) {
            if (value == null || value == entity.layer) return;
            final target = vm.layerByName(value);
            if (target == null || target.locked) return;
            vm.modifyEntity(entity.handle, entity.copyWith(layer: value));
          },
        ),
        field(
          'Color',
          entity.color == null ? 'bylayer' : 'aci:${entity.color}',
          [
            const DropdownMenuItem(value: 'bylayer', child: Text('ByLayer')),
            for (var aci = 1; aci <= 9; aci++)
              DropdownMenuItem(value: 'aci:$aci', child: Text('ACI $aci')),
            if (entity.color != null && (entity.color! < 1 || entity.color! > 9))
              DropdownMenuItem(value: 'aci:${entity.color}', child: Text('ACI ${entity.color}')),
          ],
          (value) {
            if (value == null) return;
            final color = value == 'bylayer' ? null : int.tryParse(value.substring(4));
            vm.modifyEntity(entity.handle, entity.copyWith(color: color));
          },
        ),
        field(
          'Linetype',
          entity.lineType ?? 'bylayer',
          [
            const DropdownMenuItem(value: 'bylayer', child: Text('ByLayer')),
            for (final type in linetypes)
              DropdownMenuItem(value: type, child: Text(type)),
          ],
          (value) {
            if (value == null) return;
            vm.modifyEntity(
              entity.handle,
              entity.copyWith(lineType: value == 'bylayer' ? null : value),
            );
          },
        ),
        field(
          'Lineweight',
          entity.lineWeight == null ? 'bylayer' : entity.lineWeight!.toStringAsFixed(2),
          [
            const DropdownMenuItem(value: 'bylayer', child: Text('ByLayer')),
            for (final weight in weights)
              DropdownMenuItem(value: weight, child: Text('$weight mm')),
            if (entity.lineWeight != null &&
                !weights.contains(entity.lineWeight!.toStringAsFixed(2)))
              DropdownMenuItem(
                value: entity.lineWeight!.toStringAsFixed(2),
                child: Text('${entity.lineWeight!.toStringAsFixed(2)} mm'),
              ),
          ],
          (value) {
            if (value == null) return;
            final weight = value == 'bylayer' ? null : double.tryParse(value);
            vm.modifyEntity(entity.handle, entity.copyWith(lineWeight: weight));
          },
        ),
        const Divider(),
      ],
    );
  }

'''
    if method_anchor not in props:
        raise SystemExit("Entity style editor method anchor missing")
    props = props.replace(method_anchor, methods + method_anchor, 1)
    properties.write_text(props)


# Keep a single edited entity selected so the property sheet remains usable
# for successive style changes. The command itself still uses undo/redo.
view_model = Path("lib/controllers/cad_view_model.dart")
vm_source = view_model.read_text()
old_modify = """  void modifyEntity(String handle, CadEntity updated) {
    final doc = _document;
    final before = doc?.getEntity(handle);
    if (doc == null || before == null) {
      return;
    }
    _commitCommand(CommandModifyProps(handle, before, updated));
  }"""
new_modify = """  void modifyEntity(String handle, CadEntity updated) {
    final doc = _document;
    final before = doc?.getEntity(handle);
    if (doc == null || before == null) {
      return;
    }
    final keepSelection = selection.contains(handle);
    _commitCommand(CommandModifyProps(handle, before, updated));
    if (keepSelection) {
      selection.selectOne(handle);
      _updateGrips();
      selectionVersion++;
      notifyListeners();
    }
  }"""
if old_modify in vm_source:
    vm_source = vm_source.replace(old_modify, new_modify, 1)
    view_model.write_text(vm_source)
elif "final keepSelection = selection.contains(handle);" not in vm_source:
    raise SystemExit("Could not safely patch modifyEntity selection preservation")
