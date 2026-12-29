# Tata CAD

Aplikasi Android CAD offline dengan antarmuka ringan.

## Fitur prototipe saat ini
- Membuka file ASCII DXF melalui pemilih dokumen Android.
- Menampilkan entitas LINE, CIRCLE, dan LWPOLYLINE.
- Geser (pan), tombol zoom, dan reset tampilan.
- Tidak memerlukan akun atau koneksi internet untuk membuka DXF.
- Dibangun otomatis sebagai APK debug melalui GitHub Actions.

## Membuat APK
Buka tab Actions, pilih Build Tata CAD Android, lalu jalankan Run workflow. Setelah berhasil, unduh artifact Tata-CAD-debug.

## Dukungan DWG
Versi ini belum membaca file DWG secara langsung. Pembacaan/penulisan DWG native memerlukan SDK atau komponen konversi yang kompatibel dan berlisensi. Jangan hanya mengganti ekstensi DWG menjadi DXF.

## Batasan prototipe
Belum tersedia pengeditan objek, pengelolaan layer, pengukuran, ekspor, atau dukungan semua entitas DXF. Dukungan sentuhan saat ini berfokus pada geser dan zoom tombol.
