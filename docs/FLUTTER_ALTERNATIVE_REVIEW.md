# Evaluasi Alternatif Flutter untuk Tata CAD

Tanggal pemeriksaan: 2026-12-29

## Status keputusan

Repositori kandidat: https://github.com/siliconvalleyar-oss/cad_viewer_flt

**Belum boleh dimigrasikan atau disalin ke Tata CAD.** Pemeriksaan metadata GitHub menunjukkan `license: NOASSERTION`, dan file `LICENSE` pada root tidak ditemukan. README/dokumentasi yang menyebut lisensi MIT belum cukup untuk membuktikan pemberian lisensi. Minta konfirmasi tertulis dari pemilik atau tunggu lisensi yang jelas sebelum menyalin kode.

## Hasil pemeriksaan teknis

- Flutter/Dart; terdapat direktori Android dan konfigurasi Gradle.
- Source memiliki model dokumen/entitas CAD, parser DXF, DXF writer, block/INSERT, layer, selection, command stack, snap engine, renderer, dan panel editor.
- Terdapat direktori test untuk parser, writer, model, controller, dan widget.
- Parser DXF mendokumentasikan dukungan sejumlah entitas termasuk LINE, CIRCLE, ARC, ELLIPSE, LWPOLYLINE/POLYLINE, TEXT/MTEXT, INSERT, HATCH, SPLINE, DIMENSION, 3DFACE, SOLID/TRACE.
- Parser DWG saat ini hanya mendeteksi magic/version dan menampilkan instruksi konversi ke DXF menggunakan ODA File Converter. Ini **bukan** dukungan membuka DWG langsung di aplikasi.
- `pubspec.yaml` menetapkan Dart SDK `>=3.4.0 <4.0.0`.

## Rencana aman

1. Pertahankan branch `main` Tata CAD yang berisi aplikasi DXF Android saat ini.
2. Gunakan branch ini untuk evaluasi, tanpa menyalin source pihak ketiga yang belum jelas lisensinya.
3. Pilihan migrasi baru dibuka setelah lisensi kandidat terverifikasi atau izin tertulis didapat.
4. Jika tidak ada izin, implementasikan fitur yang dibutuhkan secara independen di Tata CAD.
5. Sebelum APK Flutter dipublikasikan, tambahkan workflow GitHub Actions, jalankan format/analyze/test, lalu build APK debug dan uji hasilnya.

## Target fitur Tata CAD

- Membuka dan melihat DXF dengan zoom/pan.
- Layer, seleksi, snap, pengukuran jarak dan luas.
- Menggambar dan mengedit objek.
- Undo/redo.
- Simpan/ekspor DXF.
- DWG hanya dinyatakan didukung setelah parser/konverter yang sah diintegrasikan dan diuji.

## Catatan

Branch ini adalah branch evaluasi, bukan migrasi aplikasi yang sudah selesai. Branch `main` tidak diubah oleh evaluasi ini.
