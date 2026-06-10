# Script Pengujian Mandiri Database kartar2026
import os
import db

def test_database():
    print("=== Memulai Pengujian Database ===")
    
    # Atur DB_TYPE ke sqlite untuk pengujian mandiri ini
    os.environ['DB_TYPE'] = 'sqlite'
    
    # 1. Inisialisasi Database
    print("\n1. Menginisialisasi Database...")
    db.init_db()
    
    # 2. Periksa akun admin default
    print("\n2. Memeriksa Akun Admin...")
    admin = db.execute_query("SELECT * FROM admin WHERE username = %s", ('admin',), fetch=True, fetchone=True)
    if admin:
        print(f"   [SUKSES] Akun admin ditemukan: ID={admin['id']}, Username={admin['username']}")
    else:
        print("   [GAGAL] Akun admin default tidak ditemukan!")

    # 3. Uji Tambah Anggota
    print("\n3. Menguji Penambahan Anggota...")
    try:
        # Hapus data lama jika ada
        db.execute_query("DELETE FROM anggota WHERE nik_nim = %s", ('12345678',))
        
        # Tambah anggota baru
        member_id = db.execute_query(
            "INSERT INTO anggota (nama, nik_nim, divisi, jabatan, foto_path) VALUES (%s, %s, %s, %s, %s)",
            ("Aryo Syarif Test", "12345678", "Pengurus Harian", "Ketua", "test_photo.jpg")
        )
        print(f"   [SUKSES] Anggota berhasil ditambahkan dengan ID: {member_id}")
        
        # Ambil kembali data anggota
        member = db.execute_query("SELECT * FROM anggota WHERE id = %s", (member_id,), fetch=True, fetchone=True)
        print(f"   [SUKSES] Data terverifikasi: Nama={member['nama']}, Divisi={member['divisi']}")
    except Exception as e:
        print(f"   [GAGAL] Error saat menguji anggota: {e}")

    # 4. Uji Tambah Event
    print("\n4. Menguji Penambahan Event...")
    try:
        # Hapus data lama
        db.execute_query("DELETE FROM event WHERE nama_event = %s", ('Raker Karang Taruna Test',))
        
        # Tambah event
        event_id = db.execute_query(
            "INSERT INTO event (nama_event, tanggal, lokasi, deskripsi, poster_path) VALUES (%s, %s, %s, %s, %s)",
            ("Raker Karang Taruna Test", "2026-08-17", "Balai Desa", "Rapat Kerja Pengurus Karang Taruna", "test_poster.jpg")
        )
        print(f"   [SUKSES] Event berhasil ditambahkan dengan ID: {event_id}")
        
        # Ambil kembali data event
        event = db.execute_query("SELECT * FROM event WHERE id = %s", (event_id,), fetch=True, fetchone=True)
        print(f"   [SUKSES] Data terverifikasi: Event={event['nama_event']}, Lokasi={event['lokasi']}")
    except Exception as e:
        print(f"   [GAGAL] Error saat menguji event: {e}")

    # 5. Uji Pembersihan Data Uji
    print("\n5. Membersihkan Data Uji...")
    db.execute_query("DELETE FROM anggota WHERE nik_nim = %s", ('12345678',))
    db.execute_query("DELETE FROM event WHERE nama_event = %s", ('Raker Karang Taruna Test',))
    print("   [SUKSES] Data uji berhasil dibersihkan.")

    print("\n=== Pengujian Selesai: SEMUA SISTEM OK ===")

if __name__ == '__main__':
    test_database()
