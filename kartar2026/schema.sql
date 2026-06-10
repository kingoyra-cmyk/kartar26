-- Skrip Inisialisasi Database MariaDB untuk kartar2026
-- Buat database jika belum ada
CREATE DATABASE IF NOT EXISTS kartar_db;
USE kartar_db;

-- 1. Tabel Admin (users / admin)
CREATE TABLE IF NOT EXISTS admin (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    role VARCHAR(50) NOT NULL DEFAULT 'admin'
);

-- 2. Tabel Anggota
CREATE TABLE IF NOT EXISTS anggota (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nama VARCHAR(100) NOT NULL,
    nik_nim VARCHAR(50) NOT NULL UNIQUE,
    divisi VARCHAR(100) NOT NULL,
    jabatan VARCHAR(100) NOT NULL,
    foto_path VARCHAR(255) NOT NULL
);

-- 3. Tabel Event
CREATE TABLE IF NOT EXISTS event (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nama_event VARCHAR(150) NOT NULL,
    tanggal DATE NOT NULL,
    lokasi VARCHAR(150) NOT NULL,
    deskripsi TEXT NOT NULL,
    poster_path VARCHAR(255) DEFAULT NULL
);

-- Catatan:
-- Akun admin default (username: admin, password: admin123) 
-- akan secara otomatis dibuat dan di-hash secara aman oleh backend Python pada saat inisialisasi pertama kali jika tabel admin kosong.
