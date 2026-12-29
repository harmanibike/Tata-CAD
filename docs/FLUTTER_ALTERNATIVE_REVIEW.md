# Evaluasi Alternatif Flutter untuk Tata CAD

Tanggal pemeriksaan: 2026-12-29

## Status lisensi

Repositori kandidat: https://github.com/siliconvalleyar-oss/cad_viewer_flt

Lisensi **MIT terverifikasi** pada file `LICENSE.md` di root repositori. Metadata GitHub menampilkan `NOASSERTION` karena nama file lisensi bukan nama standar `LICENSE`, tetapi isi `LICENSE.md` secara eksplisit memuat teks MIT. Jika source didistribusikan, pemberitahuan hak cipta dan izin MIT harus tetap disertakan. Source dipertahankan sebagai Git submodule agar asal-usul dan lisensinya tidak terputus.

## Hasil pemeriksaan teknis

- Flutter/Dart; terdapat direktori Android dan konfigurasi Gradle.
- Source memiliki model dokumen/entitas CAD, parser DXF, DXF writer, block/INSERT, layer, selection, command stack, snap engine, renderer, dan panel editor.
- Terdapat direktori test untuk parser, writer, model, controller, dan widget.
- Parser DXF mendokumentasikan dukungan sejumlah entitas termasuk LINE, CIRCLE, ARC, ELLIPSE, LWPOLYLINE/POLYLINE, TEXT/MTEXT, INSERT, HATCH, SPLINE, DIMENSION, 3DFACE, SOLID/TRACE.
- Parser DWG saat ini hanya mendeteksi magic/version dan menampilkan instruksi konversi ke DXF menggunakan ODA File Converter. Ini **bukan** dukungan membuka DWG langsung di aplikasi.
- `pubspec.yaml` menetapkan Dart SDK `>=3.4.0 <4.0.0`.

## Integrasi awal

- Branch ini menambahkan source kandidat sebagai submodule di `third_party/cad_viewer_flt`.
- Workflow GitHub Actions membangun APK debug dari submodule dan mengunggah APK sebagai artifact.
- Source dan branch `main` Tata CAD yang lama tidak dihapus atau ditimpa.
- Identitas Android dan UI masih perlu disesuaikan menjadi Tata CAD setelah build awal berhasil.

## Rencana aman

1. Uji workflow dan hasil APK dari branch ini.
2. Sesuaikan nama aplikasi, applicationId, ikon, dan tampilan.
3. Jalankan seluruh test dan perbaiki kegagalan yang ditemukan.
4. Uji file DXF nyata dari AutoCAD/LibreCAD.
5. DWG hanya dinyatakan didukung setelah parser/konverter yang sah diintegrasikan dan diuji.

## Target fitur Tata CAD

- Membuka dan melihat DXF dengan zoom/pan.
- Layer, seleksi, snap, pengukuran jarak dan luas.
- Menggambar dan mengedit objek.
- Undo/redo.
- Simpan/ekspor DXF.
- DWG melalui konversi lokal jika integrasinya tersedia dan sudah diuji.

Branch ini adalah branch pengembangan/evaluasi; branch `main` tetap menjadi versi lama sampai pengganti lolos pengujian.


## Build compatibility update (29 Dec 2026)

- Flutter stable 3.50.4 requires Android Gradle Plugin 9.1.1 or newer.
- CI now upgrades the candidate submodule's AGP plugin from 9.0.1 to 9.1.1 in the build workspace; upstream submodule contents remain unchanged.
- The Gradle wrapper is upgraded to 9.3.1 in the CI workspace.
