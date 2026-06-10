# Website Manajemen Daftar Anggota Karang Taruna (kartar2026)

Aplikasi berbasis web untuk pengelolaan data anggota dan agenda kegiatan Karang Taruna dengan desain modern, responsif, minimalis, dan berestetika tinggi sesuai tren 2026 (Sage Green/Pastel Blue).

---

## 🛠️ Arsitektur Teknologi

- **Frontend**: HTML5, Tailwind CSS (via CDN), Custom CSS3 (Glassmorphism & animations), Vanilla JavaScript (RESTful AJAX).
- **Backend**: Python (Flask) - Ringan, modular, dan aman.
- **Database**: MariaDB dengan **Sistem Fallback SQLite Otomatis** (jika MariaDB tidak aktif/belum terkonfigurasi, aplikasi secara otomatis berjalan di atas SQLite lokal `database.db` agar data tetap tersimpan secara persisten).

---

## 📂 Struktur Folder Proyek

```
kartar2026/
├── .env                  # Konfigurasi database & Flask aktif
├── .env.example          # Template konfigurasi variabel lingkungan
├── requirements.txt      # Dependensi pustaka Python
├── app.py                # Backend Flask (Routing & API RESTful)
├── db.py                 # Pustaka penghubung DB (Dual-Mode)
├── schema.sql            # Skema inisialisasi tabel MariaDB
├── README.md             # Petunjuk instalasi & penggunaan
├── templates/
│   └── index.html        # Single Page App (SPA) Template
└── static/
    ├── css/
    │   └── style.css     # Kustomisasi style (animasi & warna pastel)
    ├── js/
    │   └── app.js        # Logika interaksi & pemanggilan API
    └── uploads/          # Folder file unggahan foto & poster
        ├── members/
        └── events/
```

---

## 🚀 Cara Menjalankan Secara Lokal

### 1. Prasyarat
Pastikan Anda sudah menginstal **Python 3.8+** di komputer Anda.

### 2. Mengaktifkan Environment Virtual & Instalasi Dependensi
Buka terminal/command prompt pada folder `kartar2026` lalu jalankan perintah berikut:

```bash
# Membuat environment virtual .venv
python -m venv .venv

# Mengaktifkan environment virtual
# Untuk Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# Untuk Windows (CMD):
.\.venv\Scripts\activate.bat
# Untuk Linux/macOS:
source .venv/bin/activate

# Menginstal paket dependensi
pip install -r requirements.txt
```

### 3. Konfigurasi Database (Opsional)
Aplikasi ini berjalan dengan **SQLite secara langsung tanpa konfigurasi apapun** jika server MariaDB Anda belum aktif. 

Namun, jika Anda ingin menggunakan **MariaDB**:
1. Pastikan server MariaDB/MySQL Anda berjalan secara lokal.
2. Buat database baru bernama `kartar_db` atau biarkan python membuatnya otomatis.
3. Sesuaikan detail login MariaDB Anda (Host, User, Password) di dalam file `.env`:
   ```env
   DB_TYPE=mariadb
   DB_HOST=localhost
   DB_PORT=3306
   DB_USER=root
   DB_PASSWORD=your_password_here
   DB_NAME=kartar_db
   ```

### 4. Menjalankan Server
Jalankan aplikasi dengan perintah:
```bash
python app.py
```
Buka browser Anda dan akses: **`http://127.0.0.1:5000`**

---

## 🔐 Kredensial Admin Default

- **Username**: `admin`
- **Password**: `admin123`

*Catatan: Akun di atas dibuat secara otomatis oleh sistem saat pertama kali database diinisialisasi.*

---

## 🛡️ Fitur Keamanan Sistem

1. **Sanitasi File Unggahan**: File foto diubah namanya menggunakan UUID unik sebelum disimpan untuk mencegah bentrokan nama dan mencegah serangan *Directory Traversal*.
2. **Validasi Ekstensi & Ukuran**: Hanya memperbolehkan format gambar (`png`, `jpg`, `jpeg`, `gif`, `webp`) dengan batas maksimal ukuran 2MB.
3. **Password Hashing**: Password admin di-hash menggunakan algoritma modern `PBKDF2-SHA256` bawaan Werkzeug.
4. **Proteksi Session**: Endpoint CRUD dilindungi oleh middleware verifikasi session sehingga aman dari akses tidak sah.
