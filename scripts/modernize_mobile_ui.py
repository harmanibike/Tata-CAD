from pathlib import Path
import re

viewer = Path("lib/screens/viewer_screen.dart")
source = viewer.read_text()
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
            bottom: 52,
            child: Center(
              child: ConstrainedBox(
                constraints: BoxConstraints(
                  maxWidth: MediaQuery.sizeOf(context).width - 24,
                ),
                child: SingleChildScrollView(
                  scrollDirection: Axis.horizontal,
                  child: ToolbarEdit(
                    onTool: (mode) {
                      vm.setTool(mode);
                      setState(() {
                        _showPropertyPanel = false;
                      });
                    },
                  ),
                ),
              ),
            ),
          ),"""
if "maxWidth: MediaQuery.sizeOf(context).width - 24" not in source:
    source, count = pattern.subn(lambda _: replacement, source, count=1)
    if count != 1:
        raise SystemExit("Could not safely locate the bottom CAD toolbar block")
    viewer.write_text(source)

toolbar = Path("lib/widgets/toolbar_edit.dart")
source = toolbar.read_text()
source = source.replace("import 'dart:ui' show ImageFilter;\n\n", "")
source = source.replace(
    """      child: BackdropFilter(
        filter: ImageFilter.blur(sigmaX: 20, sigmaY: 20),
        child: Container(""",
    """      child: Container(""",
    1,
)
# The removed BackdropFilter leaves one extra closing parenthesis at the
# toolbar Container boundary; remove only the matching wrapper close.
source = source.replace(
    """          ),
        ),
      ),
    );
  }

  List<Widget> _drawTools""",
    """          ),
      ),
    );
  }

  List<Widget> _drawTools""",
    1,
)
source = source.replace(
    "padding: const EdgeInsets.symmetric(horizontal: AppSpacing.sm),",
    "padding: const EdgeInsets.symmetric(horizontal: AppSpacing.xs),",
    1,
)
source = source.replace("height: 52,", "height: 48,", 1)
source = source.replace(
    "BoxConstraints.tightFor(width: 44, height: 44)",
    "BoxConstraints.tightFor(width: 40, height: 40)",
)
toolbar.write_text(source)
print("Modern mobile CAD toolbar: horizontal scroll, compact controls, blur removed.")


# Keep the layer manager usable on narrow Android screens.
layer_panel = Path("lib/screens/layer_panel.dart")
source = layer_panel.read_text()
old_width = "          width: 320,"
new_width = """          width: MediaQuery.sizeOf(context).width < 420
              ? MediaQuery.sizeOf(context).width * 0.92
              : 320,"""
if new_width not in source:
    if old_width not in source:
        raise SystemExit("Could not safely locate the layer panel width")
    source = source.replace(old_width, new_width, 1)
    layer_panel.write_text(source)
print("Layer panel width adapts to narrow Android screens.")
