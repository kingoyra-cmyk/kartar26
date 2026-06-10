# Modul Database: MariaDB & SQLite Fallback
import os
import sqlite3
import pymysql
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash

# Muat file konfigurasi lingkungan (.env) jika ada
load_dotenv()

DB_TYPE = os.getenv('DB_TYPE', 'mariadb').lower()
DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_USER = os.getenv('DB_USER', 'root')
DB_PASSWORD = os.getenv('DB_PASSWORD', '')
DB_NAME = os.getenv('DB_NAME', 'kartar_db')
DB_PORT = int(os.getenv('DB_PORT', 3306))

# Status deteksi database
_use_sqlite = False

if DB_TYPE == 'sqlite':
    _use_sqlite = True
    print("Database: Dipaksa menggunakan SQLite berdasarkan konfigurasi .env")
else:
    # Coba koneksi ke MariaDB
    try:
        conn = pymysql.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASSWORD,
            port=DB_PORT
        )
        cursor = conn.cursor()
        # Buat database jika belum ada
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
        conn.commit()
        conn.close()
        print(f"Database: Berhasil terhubung ke MariaDB di '{DB_HOST}:{DB_PORT}'")
    except Exception as e:
        print(f"Database Warning: Gagal menghubungkan ke MariaDB ({e}).")
        print("Database Fallback: Secara otomatis beralih menggunakan SQLite (.db lokal).")
        _use_sqlite = True

def get_db():
    """Mengembalikan objek koneksi database aktif."""
    if _use_sqlite:
        conn = sqlite3.connect('database.db')
        conn.row_factory = sqlite3.Row
        return conn
    else:
        return pymysql.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME,
            port=DB_PORT,
            cursorclass=pymysql.cursors.DictCursor
        )

def execute_query(sql, params=(), fetch=False, fetchone=False):
    """
    Menjalankan kueri SQL secara aman.
    Mengonversi placeholder '%s' menjadi '?' jika berjalan di atas SQLite.
    """
    conn = get_db()
    cursor = conn.cursor()
    
    # Adaptasi sintaksis parameter untuk SQLite jika diperlukan
    if _use_sqlite:
        sql = sql.replace('%s', '?')
    
    result = None
    try:
        cursor.execute(sql, params)
        if fetch:
            if fetchone:
                res = cursor.fetchone()
                if res and _use_sqlite:
                    result = dict(res)
                else:
                    result = res
            else:
                res = cursor.fetchall()
                if _use_sqlite:
                    result = [dict(r) for r in res]
                else:
                    result = res
        else:
            conn.commit()
            result = cursor.lastrowid if cursor.lastrowid is not None else cursor.rowcount
    except Exception as e:
        if not fetch:
            conn.rollback()
        raise e
    finally:
        cursor.close()
        conn.close()
        
    return result

def init_db():
    """Inisialisasi tabel database dan data seed awal."""
    if _use_sqlite:
        # Buat tabel SQLite
        execute_query('''
            CREATE TABLE IF NOT EXISTS admin (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'admin'
            )
        ''')
        execute_query('''
            CREATE TABLE IF NOT EXISTS anggota (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nama TEXT NOT NULL,
                nik_nim TEXT NOT NULL UNIQUE,
                divisi TEXT NOT NULL,
                jabatan TEXT NOT NULL,
                foto_path TEXT NOT NULL
            )
        ''')
        execute_query('''
            CREATE TABLE IF NOT EXISTS event (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nama_event TEXT NOT NULL,
                tanggal TEXT NOT NULL,
                lokasi TEXT NOT NULL,
                deskripsi TEXT NOT NULL,
                poster_path TEXT DEFAULT NULL
            )
        ''')
        execute_query('''
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL DEFAULT ''
            )
        ''')
    else:
        # Buat tabel MariaDB
        execute_query('''
            CREATE TABLE IF NOT EXISTS admin (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(50) NOT NULL UNIQUE,
                password VARCHAR(255) NOT NULL,
                role VARCHAR(50) NOT NULL DEFAULT 'admin'
            )
        ''')
        execute_query('''
            CREATE TABLE IF NOT EXISTS anggota (
                id INT AUTO_INCREMENT PRIMARY KEY,
                nama VARCHAR(100) NOT NULL,
                nik_nim VARCHAR(50) NOT NULL UNIQUE,
                divisi VARCHAR(100) NOT NULL,
                jabatan VARCHAR(100) NOT NULL,
                foto_path VARCHAR(255) NOT NULL
            )
        ''')
        execute_query('''
            CREATE TABLE IF NOT EXISTS event (
                id INT AUTO_INCREMENT PRIMARY KEY,
                nama_event VARCHAR(150) NOT NULL,
                tanggal DATE NOT NULL,
                lokasi VARCHAR(150) NOT NULL,
                deskripsi TEXT NOT NULL,
                poster_path VARCHAR(255) DEFAULT NULL
            )
        ''')
        execute_query('''
            CREATE TABLE IF NOT EXISTS settings (
                `key` VARCHAR(100) PRIMARY KEY,
                `value` TEXT NOT NULL DEFAULT ''
            )
        ''')

    # Migrasi otomatis untuk database yang sudah ada (menambahkan kolom 'role' jika belum ada)
    try:
        if _use_sqlite:
            execute_query("ALTER TABLE admin ADD COLUMN role TEXT NOT NULL DEFAULT 'admin'")
        else:
            execute_query("ALTER TABLE admin ADD COLUMN role VARCHAR(50) NOT NULL DEFAULT 'admin'")
        print("Database Migration: Berhasil menambahkan kolom 'role' ke tabel 'admin'.")
    except Exception:
        # Abaikan jika kolom sudah ada
        pass

    # Seed default settings jika belum ada
    DEFAULT_SETTINGS = {
        'org_name': 'Karang Taruna RW 07',
        'org_description': 'Organisasi kepemudaan yang aktif dalam kegiatan sosial, budaya, dan pemberdayaan masyarakat di lingkungan RW 07.',
        'org_visi': 'Mewujudkan pemuda-pemudi RW 07 yang bertakwa, berkarakter, kreatif, mandiri, dan aktif berkontribusi dalam pembangunan masyarakat secara inklusif.',
        'org_misi': "Meningkatkan iman dan takwa kepada Tuhan Yang Maha Esa di kalangan pemuda.\nMenyelenggarakan pelatihan kewirausahaan dan iptek untuk kemandirian ekonomi pemuda.\nMengaktifkan peran pemuda dalam pelestarian seni budaya, olahraga, dan kepedulian lingkungan.\nMenjadi mitra strategis pengurus RW dan RT dalam menyukseskan program pembangunan sosial.",
        'org_address': 'Sekretariat Bersama RW 07, Jl. Pemuda Lestari No. 12, Kota Surabaya',
        'instagram_url': '',
        'instagram_username': '@karangtaruna_rw07',
        'tiktok_url': '',
        'tiktok_username': '@karangtaruna.rw07',
        'facebook_url': '',
        'youtube_url': '',
        'whatsapp_number': '',
    }
    try:
        for key, value in DEFAULT_SETTINGS.items():
            existing = execute_query("SELECT * FROM settings WHERE key = %s", (key,), fetch=True, fetchone=True)
            if not existing:
                execute_query("INSERT INTO settings (key, value) VALUES (%s, %s)", (key, value))
        print("Database Seed: Pengaturan default berhasil disematkan.")
    except Exception as e:
        print(f"Database Seed Error: Gagal menyemai pengaturan default ({e})")

    # Buat akun admin default jika tabel kosong
    try:
        admin_data = execute_query("SELECT * FROM admin WHERE username = %s", ('admin',), fetch=True, fetchone=True)
        if not admin_data:
            hashed_pwd = generate_password_hash("admin123")
            execute_query("INSERT INTO admin (username, password) VALUES (%s, %s)", ('admin', hashed_pwd))
            print("Database Seed: Akun admin default berhasil dibuat (admin / admin123).")
    except Exception as e:
        print(f"Database Seed Error: Gagal menyemai akun admin default ({e})")

