# Script Verifikasi Integrasi Endpoint API Flask kartar2026
import io
import os
import json
import unittest
from app import app
import db

class KartarApiTestCase(unittest.TestCase):
    def setUp(self):
        # Konfigurasi mode pengujian
        app.config['TESTING'] = True
        os.environ['DB_TYPE'] = 'sqlite'
        self.client = app.test_client()
        
        # Inisialisasi basis data pengujian
        db.init_db()

    def tearDown(self):
        # Bersihkan file uji jika terbentuk
        pass

    def test_01_public_routes(self):
        print("\n-> Menguji Route Publik...")
        # Test Home Page
        res = self.client.get('/')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Karang Taruna', res.data)
        print("   [OK] Halaman utama dapat diakses dengan sukses.")

        # Test Get Members
        res = self.client.get('/api/members')
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.data)
        self.assertEqual(data['status'], 'success')
        print("   [OK] API Daftar Anggota dapat diakses.")

        # Test Get Events
        res = self.client.get('/api/events')
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.data)
        self.assertEqual(data['status'], 'success')
        print("   [OK] API Daftar Event dapat diakses.")

    def test_02_login_flow(self):
        print("\n-> Menguji Alur Autentikasi Admin...")
        # 1. Login salah
        res = self.client.post('/api/login', json={
            'username': 'admin',
            'password': 'password_salah'
        })
        self.assertEqual(res.status_code, 401)
        data = json.loads(res.data)
        self.assertEqual(data['status'], 'error')
        print("   [OK] Penolakan password salah terverifikasi.")

        # 2. Login benar
        res = self.client.post('/api/login', json={
            'username': 'admin',
            'password': 'admin123'
        })
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.data)
        self.assertEqual(data['status'], 'success')
        print("   [OK] Otentikasi admin sukses terverifikasi.")

        # 3. Cek Status Login
        res = self.client.get('/api/auth-check')
        data = json.loads(res.data)
        self.assertEqual(data['status'], 'authenticated')
        print("   [OK] Status session teridentifikasi sebagai admin.")

        # 4. Logout
        res = self.client.post('/api/logout')
        self.assertEqual(res.status_code, 200)
        
        # 5. Cek Status Login lagi
        res = self.client.get('/api/auth-check')
        data = json.loads(res.data)
        self.assertEqual(data['status'], 'unauthenticated')
        print("   [OK] Proses logout dan penghancuran session berhasil.")

    def test_03_crud_operations(self):
        print("\n-> Menguji Operasi CRUD (Anggota & Event)...")
        # Login terlebih dahulu untuk session CRUD
        self.client.post('/api/login', json={
            'username': 'admin',
            'password': 'admin123'
        })

        # 1. TAMBAH ANGGOTA
        # Membuat file foto dummy untuk upload
        dummy_foto = (io.BytesIO(b"dummy image data"), "foto_pengurus.jpg")
        
        res = self.client.post('/api/members', data={
            'nama': 'Budi Santoso',
            'nik_nim': '32010203040506',
            'divisi': 'Divisi Humas & Kemitraan',
            'jabatan': 'Staf Humas',
            'foto': dummy_foto
        }, content_type='multipart/form-data')
        
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.data)
        self.assertEqual(data['status'], 'success')
        print("   [OK] Berhasil menambahkan anggota baru.")

        # Ambil daftar anggota untuk mencocokkan & mencari ID
        res = self.client.get('/api/members')
        data = json.loads(res.data)
        members = data['data']
        budi = next((m for m in members if m['nik_nim'] == '32010203040506'), None)
        self.assertIsNotNone(budi)
        budi_id = budi['id']

        # 2. EDIT ANGGOTA
        dummy_foto_edit = (io.BytesIO(b"new dummy image data"), "new_foto.png")
        res = self.client.put(f'/api/members/{budi_id}', data={
            'nama': 'Budi Santoso Edit',
            'nik_nim': '32010203040506',
            'divisi': 'Divisi Humas & Kemitraan',
            'jabatan': 'Kepala Divisi Humas',
            'foto': dummy_foto_edit
        }, content_type='multipart/form-data')
        
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.data)
        self.assertEqual(data['status'], 'success')
        
        # Verifikasi edit
        res = self.client.get('/api/members')
        data = json.loads(res.data)
        budi_updated = next((m for m in data['data'] if m['id'] == budi_id), None)
        self.assertEqual(budi_updated['nama'], 'Budi Santoso Edit')
        self.assertEqual(budi_updated['jabatan'], 'Kepala Divisi Humas')
        print("   [OK] Berhasil memperbarui data anggota.")

        # 3. TAMBAH EVENT
        dummy_poster = (io.BytesIO(b"dummy poster data"), "poster_event.jpg")
        res = self.client.post('/api/events', data={
            'nama_event': 'Jalan Sehat HUT RI',
            'tanggal': '2026-08-16',
            'lokasi': 'Lapangan Utama RW 05',
            'deskripsi': 'Acara jalan sehat pemuda-pemudi Karang Taruna.',
            'poster': dummy_poster
        }, content_type='multipart/form-data')
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.data)
        self.assertEqual(data['status'], 'success')
        print("   [OK] Berhasil menambahkan event baru.")

        # Dapatkan ID event
        res = self.client.get('/api/events')
        data = json.loads(res.data)
        events = data['data']
        event_jalan = next((e for e in events if e['nama_event'] == 'Jalan Sehat HUT RI'), None)
        self.assertIsNotNone(event_jalan)
        event_id = event_jalan['id']

        # 4. HAPUS EVENT
        res = self.client.delete(f'/api/events/{event_id}')
        self.assertEqual(res.status_code, 200)
        print("   [OK] Berhasil menghapus event.")

        # 5. HAPUS ANGGOTA
        res = self.client.delete(f'/api/members/{budi_id}')
        self.assertEqual(res.status_code, 200)
        print("   [OK] Berhasil menghapus anggota.")

if __name__ == '__main__':
    print("=== Memulai Pengujian Endpoint API Flask ===")
    unittest.main()
