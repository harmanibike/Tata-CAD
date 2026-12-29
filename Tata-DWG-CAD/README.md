# Tata DWG CAD

Android CAD viewer project stored separately from the Tata Retro game source.

## Current prototype
- Offline DXF viewer for ASCII DXF entities: LINE, CIRCLE, LWPOLYLINE.
- Pan and zoom controls.
- Android document picker.
- GitHub Actions debug APK build.

## Build
Open Actions → Build Tata DWG CAD Android → Run workflow. Download the `Tata-DWG-CAD-debug` artifact.

## DWG status
Native DWG parsing is not included yet. DWG is a proprietary format and requires a compatible licensed SDK or a tested conversion component. This prototype does not pretend that renaming DWG to DXF will work.

## License
GPL-3.0-or-later for this original application code. Third-party SDKs and dependencies must retain their own license terms.
