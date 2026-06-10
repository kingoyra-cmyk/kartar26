import urllib.request
import urllib.parse
import json
import unittest

BASE_URL = "http://127.0.0.1:5000"

class TestRolesAndPermissions(unittest.TestCase):
    def setUp(self):
        # Create opener with cookie handling
        self.cookie_handler_admin = urllib.request.HTTPCookieProcessor()
        self.opener_admin = urllib.request.build_opener(self.cookie_handler_admin)
        
        self.cookie_handler_mod = urllib.request.HTTPCookieProcessor()
        self.opener_mod = urllib.request.build_opener(self.cookie_handler_mod)
        
    def request(self, opener, path, method="GET", data=None, files=None):
        url = f"{BASE_URL}{path}"
        headers = {}
        
        if files:
            boundary = b'----WebKitFormBoundary7MA4YWxkTrZu0gW'
            body = []
            for k, v in data.items():
                body.append(b'--' + boundary)
                body.append(f'Content-Disposition: form-data; name="{k}"'.encode('utf-8'))
                body.append(b'')
                body.append(str(v).encode('utf-8'))
            for k, (fileobj, filename) in files.items():
                body.append(b'--' + boundary)
                body.append(f'Content-Disposition: form-data; name="{k}"; filename="{filename}"'.encode('utf-8'))
                body.append(b'Content-Type: image/jpeg')
                body.append(b'')
                body.append(fileobj.read())
            body.append(b'--' + boundary + b'--')
            body.append(b'')
            req_data = b'\r\n'.join(body)
            headers['Content-Type'] = f'multipart/form-data; boundary={boundary.decode("utf-8")}'
        elif data is not None:
            req_data = json.dumps(data).encode('utf-8')
            headers['Content-Type'] = 'application/json'
        else:
            req_data = None
            
        req = urllib.request.Request(url, data=req_data, headers=headers, method=method)
        try:
            with opener.open(req) as f:
                return f.status, json.loads(f.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            try:
                body = json.loads(e.read().decode('utf-8'))
            except:
                body = e.reason
            return e.code, body

    def test_role_based_flow(self):
        print("\n=== Menjalankan Uji Peran (Admin vs Moderator) ===")
        
        # 1. Login sebagai Admin Default
        print("-> Login sebagai Admin...")
        status, data = self.request(self.opener_admin, "/api/login", "POST", {
            "username": "admin",
            "password": "admin123"
        })
        self.assertEqual(status, 200)
        self.assertEqual(data["role"], "admin")
        print("   [OK] Berhasil login sebagai Admin.")

        # 2. Admin mengambil daftar user
        print("-> Admin mengambil daftar user...")
        status, data = self.request(self.opener_admin, "/api/users", "GET")
        self.assertEqual(status, 200)
        users = data["data"]
        print(f"   [OK] Daftar user didapatkan. Jumlah user: {len(users)}")

        # Hapus user mod lama jika ada
        for u in users:
            if u["username"] == "verify_mod":
                self.request(self.opener_admin, f"/api/users/{u['id']}", "DELETE")

        # 3. Admin membuat Moderator baru
        print("-> Admin membuat user Moderator baru...")
        status, data = self.request(self.opener_admin, "/api/users", "POST", {
            "username": "verify_mod",
            "password": "modpassword",
            "role": "moderator"
        })
        self.assertEqual(status, 200)
        print("   [OK] Moderator baru 'verify_mod' berhasil dibuat.")

        # 4. Login sebagai Moderator baru
        print("-> Login sebagai Moderator...")
        status, data = self.request(self.opener_mod, "/api/login", "POST", {
            "username": "verify_mod",
            "password": "modpassword"
        })
        self.assertEqual(status, 200)
        self.assertEqual(data["role"], "moderator")
        print("   [OK] Berhasil login sebagai Moderator.")

        # 5. Uji Akses: Moderator mencoba mengakses kelola user (HARUS BLOCKED)
        print("-> Moderator mengakses GET /api/users...")
        status, data = self.request(self.opener_mod, "/api/users", "GET")
        self.assertEqual(status, 403)
        print("   [OK] Diblokir dengan status 403 (Akses ditolak).")

        # 6. Uji Akses: Moderator mencoba menambah user baru (HARUS BLOCKED)
        print("-> Moderator mengakses POST /api/users...")
        status, data = self.request(self.opener_mod, "/api/users", "POST", {
            "username": "hacker_mod",
            "password": "somepassword",
            "role": "admin"
        })
        self.assertEqual(status, 403)
        print("   [OK] Diblokir dengan status 403 (Akses ditolak).")

        # 7. Tambah anggota baru (Admin)
        print("-> Admin menambahkan anggota uji...")
        import io
        foto_dummy = io.BytesIO(b"dummy image data")
        status, data = self.request(self.opener_admin, "/api/members", "POST", 
            data={
                "nama": "Anggota Pengujian Peran",
                "nik_nim": "999888777",
                "divisi": "Divisi Humas & Kemitraan",
                "jabatan": "Staf Humas"
            },
            files={"foto": (foto_dummy, "test.jpg")}
        )
        self.assertEqual(status, 200)
        print("   [OK] Anggota uji berhasil ditambahkan.")

        # Dapatkan ID anggota uji
        status, data = self.request(self.opener_admin, "/api/members", "GET")
        self.assertEqual(status, 200)
        members = data["data"]
        test_member_id = None
        for m in members:
            if m["nik_nim"] == "999888777":
                test_member_id = m["id"]
                break
        self.assertIsNotNone(test_member_id)

        # 8. Uji Akses: Moderator mencoba menghapus anggota (HARUS BLOCKED)
        print(f"-> Moderator mencoba menghapus anggota ID {test_member_id}...")
        status, data = self.request(self.opener_mod, f"/api/members/{test_member_id}", "DELETE")
        self.assertEqual(status, 403)
        print("   [OK] Diblokir dengan status 403 (Moderator tidak diizinkan menghapus anggota).")

        # 9. Uji Akses: Admin menghapus anggota uji (HARUS BERHASIL)
        print(f"-> Admin menghapus anggota ID {test_member_id}...")
        status, data = self.request(self.opener_admin, f"/api/members/{test_member_id}", "DELETE")
        self.assertEqual(status, 200)
        print("   [OK] Berhasil dihapus oleh Admin.")

        # 10. Bersihkan user Moderator uji
        status, data = self.request(self.opener_admin, "/api/users", "GET")
        self.assertEqual(status, 200)
        users = data["data"]
        mod_user_id = None
        for u in users:
            if u["username"] == "verify_mod":
                mod_user_id = u["id"]
                break
        self.assertIsNotNone(mod_user_id)

        print(f"-> Admin menghapus user Moderator uji ID {mod_user_id}...")
        status, data = self.request(self.opener_admin, f"/api/users/{mod_user_id}", "DELETE")
        self.assertEqual(status, 200)
        print("   [OK] User Moderator berhasil dihapus oleh Admin.")

if __name__ == "__main__":
    unittest.main()
