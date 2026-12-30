# Polyline Vertex Editing

Pro CAD adds focused vertex editing for one selected lightweight polyline (LWPOLYLINE).

## Insert Vertex

1. Select exactly one LWPOLYLINE.
2. Open the **Edit** toolbar and choose **Insert vertex**.
3. Tap within 24 screen pixels of the segment to split.
4. The nearest point on that segment becomes a new vertex.

Straight segments are split by linear interpolation. Bulged segments are split into two bulged arcs using the segment parameter, preserving the original arc rather than flattening it. Taps too close to either endpoint are rejected to avoid duplicate vertices.

## Delete Vertex

1. Select exactly one LWPOLYLINE.
2. Choose **Delete vertex** from the **Edit** toolbar.
3. Tap within 24 screen pixels of the vertex to remove.

The operation is rejected if the polyline would fall below its minimum vertex count (two for open, three for closed), if the layer is locked, or if either adjacent segment is an arc. Arc-adjacent deletion is intentionally protected until exact arc-merge geometry is implemented; the app does not silently replace an arc with a straight segment.

## Editing safety

- Both operations use the CAD command history and are intended to support Undo/Redo.
- The edited polyline remains selected and its grips are refreshed after a successful operation.
- The tools return to Select after the tap is processed.
- These integrations must pass the Android CI workflow and be verified on a device before being treated as release-ready.

## Current limitations

- Vertex editing currently targets one selected LWPOLYLINE, not legacy POLYLINE or other entity types.
- Delete Vertex does not merge adjacent arcs.
- Insert Vertex uses a screen-space hit tolerance of 24 pixels; the nearest segment is selected within that tolerance.
