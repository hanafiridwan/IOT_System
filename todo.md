# Kesimpulan Alur Kerja Keseluruhan

Berikut adalah gambaran besar bagaimana semua file ini bekerja sama, dari awal hingga akhir:

### 1. Setup Awal
- Jalankan `python init_db.py` sekali untuk membuat database server.
- Jalankan `python init_gateway_db.py` sekali untuk membuat database gateway.

### 2. Menjalankan Sistem
- **Jalankan server**: `python server.py`. 
  - Server akan mulai mendengarkan data dan secara berkala mengirim pembaruan daftar perangkat.
- **Jalankan gateway**: `python gateway.py`. 
  - Gateway akan mulai meminta data dari perangkat dan mendengarkan pembaruan dari server.
- **Jalankan satu atau lebih perangkat**:
  - `python device.py node_D1109`
  - `python device.py node_D1110`
  - `python device.py perangkat-ilegal` (untuk menguji penolakan)

### 3. Alur Data
1.  **Gateway → Device**: Gateway mengirim perintah `SEND_DATA` setiap 5 detik.
2.  **Device → Gateway**: Device (`node_D1109`, `node_D1110`) menerima perintah, membuat data acak, dan mengirimkannya ke Gateway.
3.  **Gateway**: Menerima data, memeriksa apakah device terdaftar di `gateway.db`. 
    - Jika ya, simpan ke `pending_data`. 
    - Jika tidak (`perangkat-ilegal`), abaikan.
4.  **Gateway**: Jika data untuk sebuah device sudah terkumpul 5, hitung rata-ratanya.
5.  **Gateway → Server**: Kirim data rata-rata ke Server.
6.  **Server**: Terima data rata-rata dan simpan ke `koica-iot.db`.

### 4. Alur Sinkronisasi
- **Server → Gateway**: Setiap 60 detik, Server mengirim daftar semua device yang terdaftar di `koica-iot.db` ke Gateway.
- **Gateway**: Menerima daftar baru, menghapus daftar lama di `gateway.db`, dan menyimpannya dengan yang baru. Ini memastikan jika Anda menambah atau menghapus device di server, gateway akan mengetahuinya secara otomatis.