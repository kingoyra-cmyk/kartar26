import os
import uuid
from flask import Flask, request, jsonify, session, render_template, send_from_directory
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename
from dotenv import load_dotenv
import db

# Muat variabel lingkungan
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'default-kartar-secret-key-2026')

# Konfigurasi Upload File
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
MEMBER_UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads', 'members')
EVENT_UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads', 'events')

app.config['MEMBER_UPLOAD_FOLDER'] = MEMBER_UPLOAD_FOLDER
app.config['EVENT_UPLOAD_FOLDER'] = EVENT_UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 2 * 1024 * 1024  # Batas ukuran file 2MB

# Buat folder upload jika belum ada
os.makedirs(MEMBER_UPLOAD_FOLDER, exist_ok=True)
os.makedirs(EVENT_UPLOAD_FOLDER, exist_ok=True)

# Inisialisasi Database
with app.app_context():
    db.init_db()

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

def allowed_file(filename):
    """Memvalidasi ekstensi file."""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def save_file(file, folder):
    """Menyimpan file secara aman dengan nama acak unik (UUID)."""
    if not file or file.filename == '':
        return None
    
    if not allowed_file(file.filename):
        raise ValueError("Format file tidak didukung! Hanya diperbolehkan png, jpg, jpeg, gif, webp.")
    
    # Dapatkan ekstensi file asli secara aman
    ext = file.filename.rsplit('.', 1)[1].lower()
    # Buat nama file unik untuk mencegah bentrokan nama dan directory traversal
    unique_name = f"{uuid.uuid4().hex}.{ext}"
    file_path = os.path.join(folder, unique_name)
    file.save(file_path)
    
    return unique_name

def delete_file(filename, folder):
    """Menghapus file dari direktori penyimpanan."""
    if not filename:
        return
    try:
        file_path = os.path.join(folder, filename)
        if os.path.exists(file_path):
            os.remove(file_path)
    except Exception as e:
        print(f"Gagal menghapus file {filename}: {e}")

# Decorator pembantu untuk otentikasi
def login_required(f):
    def wrapper(*args, **kwargs):
        if not session.get('logged_in'):
            return jsonify({"status": "error", "message": "Akses ditolak. Silakan login sebagai admin."}), 401
        return f(*args, **kwargs)
    # Ganti nama fungsi wrapper agar tidak bentrok di Flask routing
    wrapper.__name__ = f.__name__
    return wrapper

def admin_required(f):
    def wrapper(*args, **kwargs):
        if not session.get('logged_in'):
            return jsonify({"status": "error", "message": "Akses ditolak. Silakan login."}), 401
        if session.get('role') != 'admin':
            return jsonify({"status": "error", "message": "Akses ditolak. Fitur ini hanya untuk Admin tingkat tertinggi."}), 403
        return f(*args, **kwargs)
    wrapper.__name__ = f.__name__
    return wrapper

# ----------------- ROUTING HALAMAN -----------------
@app.route('/')
def index():
    """Melayani halaman utama website."""
    return render_template('index.html')

# ----------------- REST API: AUTENTIKASI -----------------
@app.route('/api/login', methods=['POST'])
def login():
    """Proses login admin."""
    data = request.json or {}
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({"status": "error", "message": "Username dan password wajib diisi!"}), 400
    
    try:
        admin = db.execute_query("SELECT * FROM admin WHERE username = %s", (username,), fetch=True, fetchone=True)
        if admin and check_password_hash(admin['password'], password):
            session['logged_in'] = True
            session['username'] = username
            session['role'] = admin.get('role', 'admin')
            return jsonify({"status": "success", "message": "Login berhasil!", "username": username, "role": admin.get('role', 'admin')})
        else:
            return jsonify({"status": "error", "message": "Username atau password salah!"}), 401
    except Exception as e:
        return jsonify({"status": "error", "message": f"Terjadi kesalahan server: {str(e)}"}), 500

@app.route('/api/logout', methods=['POST'])
def logout():
    """Proses logout admin."""
    session.clear()
    return jsonify({"status": "success", "message": "Logout berhasil!"})

@app.route('/api/auth-check', methods=['GET'])
def auth_check():
    """Memeriksa status login session admin."""
    if session.get('logged_in'):
        return jsonify({
            "status": "authenticated",
            "username": session.get('username'),
            "role": session.get('role', 'admin')
        })
    return jsonify({"status": "unauthenticated"}), 200

# ----------------- REST API: USER MANAGEMENT (ADMIN ONLY) -----------------
@app.route('/api/users', methods=['GET'])
@admin_required
def get_users():
    """Mendapatkan daftar semua user/admin."""
    try:
        users = db.execute_query("SELECT id, username, role FROM admin ORDER BY username ASC", fetch=True)
        return jsonify({"status": "success", "data": users})
    except Exception as e:
        return jsonify({"status": "error", "message": f"Gagal mengambil data user: {str(e)}"}), 500

@app.route('/api/users', methods=['POST'])
@admin_required
def add_user():
    """Menambahkan user/admin baru."""
    data = request.json or {}
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()
    role = data.get('role', 'moderator').strip()
    
    if not (username and password and role):
        return jsonify({"status": "error", "message": "Semua data form (Username, Password, Role) wajib diisi!"}), 400
        
    if role not in ('admin', 'moderator'):
        return jsonify({"status": "error", "message": "Role tidak valid!"}), 400
        
    try:
        existing = db.execute_query("SELECT * FROM admin WHERE username = %s", (username,), fetch=True, fetchone=True)
        if existing:
            return jsonify({"status": "error", "message": f"Username '{username}' sudah terdaftar!"}), 400
            
        hashed_pwd = generate_password_hash(password)
        db.execute_query(
            "INSERT INTO admin (username, password, role) VALUES (%s, %s, %s)",
            (username, hashed_pwd, role)
        )
        return jsonify({"status": "success", "message": f"User '{username}' dengan role '{role}' berhasil ditambahkan!"})
    except Exception as e:
        return jsonify({"status": "error", "message": f"Gagal menambahkan user: {str(e)}"}), 500

@app.route('/api/users/<int:user_id>', methods=['DELETE'])
@admin_required
def delete_user(user_id):
    """Menghapus user/admin."""
    try:
        user = db.execute_query("SELECT * FROM admin WHERE id = %s", (user_id,), fetch=True, fetchone=True)
        if not user:
            return jsonify({"status": "error", "message": "User tidak ditemukan!"}), 404
            
        if session.get('username') == user['username']:
            return jsonify({"status": "error", "message": "Akses ditolak. Anda tidak bisa menghapus akun Anda sendiri yang sedang digunakan!"}), 400
            
        db.execute_query("DELETE FROM admin WHERE id = %s", (user_id,))
        return jsonify({"status": "success", "message": f"User '{user['username']}' berhasil dihapus!"})
    except Exception as e:
        return jsonify({"status": "error", "message": f"Gagal menghapus user: {str(e)}"}), 500


# ----------------- REST API: SETTINGS (Pengaturan Organisasi) -----------------
@app.route('/api/settings', methods=['GET'])
def get_settings():
    """Mendapatkan semua pengaturan organisasi (publik)."""
    try:
        rows = db.execute_query("SELECT key, value FROM settings", fetch=True)
        settings = {row['key']: row['value'] for row in rows} if rows else {}
        return jsonify({"status": "success", "data": settings})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/settings', methods=['PUT'])
@login_required
def update_settings():
    """Memperbarui pengaturan organisasi (Admin & Moderator)."""
    data = request.json or {}
    ALLOWED_KEYS = {
        'org_name', 'org_description',
        'org_visi', 'org_misi', 'org_address',
        'instagram_url', 'instagram_username',
        'tiktok_url', 'tiktok_username',
        'facebook_url', 'youtube_url', 'whatsapp_number'
    }
    try:
        updated = []
        for key, value in data.items():
            if key not in ALLOWED_KEYS:
                continue
            existing = db.execute_query("SELECT * FROM settings WHERE key = %s", (key,), fetch=True, fetchone=True)
            if existing:
                db.execute_query("UPDATE settings SET value = %s WHERE key = %s", (value, key))
            else:
                db.execute_query("INSERT INTO settings (key, value) VALUES (%s, %s)", (key, value))
            updated.append(key)
        return jsonify({"status": "success", "message": f"Pengaturan berhasil disimpan!", "updated": updated})
    except Exception as e:
        return jsonify({"status": "error", "message": f"Gagal menyimpan pengaturan: {str(e)}"}), 500


# ----------------- REST API: ANGGOTA (CRUD) -----------------
@app.route('/api/members', methods=['GET'])
def get_members():
    """Mendapatkan daftar anggota dengan filter pencarian dan divisi."""
    search = request.args.get('search', '').strip()
    divisi = request.args.get('divisi', '').strip()
    
    sql = "SELECT * FROM anggota WHERE 1=1"
    params = []
    
    if search:
        sql += " AND nama LIKE %s"
        params.append(f"%{search}%")
        
    if divisi and divisi != 'Semua':
        sql += " AND divisi = %s"
        params.append(divisi)
        
    sql += """ ORDER BY CASE
        WHEN LOWER(jabatan) IN ('ketua', 'ketua umum') THEN 1
        WHEN LOWER(jabatan) LIKE 'wakil ketua 1%' OR LOWER(jabatan) LIKE 'wakil ketua i%' OR LOWER(jabatan) LIKE 'wakil 1%' THEN 2
        WHEN LOWER(jabatan) LIKE 'wakil ketua 2%' OR LOWER(jabatan) LIKE 'wakil ketua ii%' OR LOWER(jabatan) LIKE 'wakil 2%' THEN 3
        WHEN LOWER(jabatan) LIKE 'wakil ketua%' OR LOWER(jabatan) LIKE 'wakil%' THEN 4
        WHEN LOWER(jabatan) LIKE 'sekretaris%' OR LOWER(jabatan) LIKE 'sekertaris%' THEN 5
        WHEN LOWER(jabatan) LIKE 'bendahara%' THEN 6
        WHEN LOWER(jabatan) LIKE 'koordinator%' OR LOWER(jabatan) LIKE 'ketua divisi%' OR LOWER(jabatan) LIKE 'ketua bidang%' OR LOWER(jabatan) LIKE 'kepala%' THEN 7
        WHEN LOWER(jabatan) LIKE 'anggota%' OR LOWER(jabatan) LIKE 'staf%' OR LOWER(jabatan) LIKE 'staff%' THEN 9
        ELSE 8
    END ASC, nama ASC"""
    
    try:
        members = db.execute_query(sql, tuple(params), fetch=True)
        return jsonify({"status": "success", "data": members})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/members', methods=['POST'])
@login_required
def add_member():
    """Menambahkan anggota baru."""
    nama = request.form.get('nama', '').strip()
    nik_nim = request.form.get('nik_nim', '').strip()
    divisi = request.form.get('divisi', '').strip()
    jabatan = request.form.get('jabatan', '').strip()
    foto = request.files.get('foto')
    
    if not (nama and nik_nim and divisi and jabatan):
        return jsonify({"status": "error", "message": "Semua data form (Nama, NIK/NIM, Divisi, Jabatan) wajib diisi!"}), 400
        
    if not foto or foto.filename == '':
        return jsonify({"status": "error", "message": "Foto profil wajib diunggah!"}), 400
        
    filename = None
    try:
        # Simpan file foto secara aman
        filename = save_file(foto, app.config['MEMBER_UPLOAD_FOLDER'])
        
        # Simpan ke Database
        db.execute_query(
            "INSERT INTO anggota (nama, nik_nim, divisi, jabatan, foto_path) VALUES (%s, %s, %s, %s, %s)",
            (nama, nik_nim, divisi, jabatan, filename)
        )
        return jsonify({"status": "success", "message": "Anggota baru berhasil ditambahkan!"})
    except ValueError as ve:
        # Error validasi tipe file
        return jsonify({"status": "error", "message": str(ve)}), 400
    except Exception as e:
        # Hapus file yang sudah terlanjur diunggah jika query DB gagal
        if filename:
            delete_file(filename, app.config['MEMBER_UPLOAD_FOLDER'])
            
        # Periksa duplikasi NIK/NIM
        error_msg = str(e).lower()
        if 'duplicate' in error_msg or 'unique' in error_msg:
            return jsonify({"status": "error", "message": f"NIK/NIM '{nik_nim}' sudah terdaftar dalam sistem!"}), 400
            
        return jsonify({"status": "error", "message": f"Gagal menyimpan data ke database: {str(e)}"}), 500

@app.route('/api/members/<int:member_id>', methods=['PUT'])
@login_required
def update_member(member_id):
    """Mengedit data anggota yang sudah ada."""
    nama = request.form.get('nama', '').strip()
    nik_nim = request.form.get('nik_nim', '').strip()
    divisi = request.form.get('divisi', '').strip()
    jabatan = request.form.get('jabatan', '').strip()
    foto = request.files.get('foto')
    
    if not (nama and nik_nim and divisi and jabatan):
        return jsonify({"status": "error", "message": "Semua data form wajib diisi!"}), 400
        
    try:
        # Cari data anggota lama
        old_member = db.execute_query("SELECT * FROM anggota WHERE id = %s", (member_id,), fetch=True, fetchone=True)
        if not old_member:
            return jsonify({"status": "error", "message": "Anggota tidak ditemukan!"}), 404
            
        filename = old_member['foto_path']
        new_file_uploaded = False
        
        # Jika ada unggahan foto baru
        if foto and foto.filename != '':
            new_filename = save_file(foto, app.config['MEMBER_UPLOAD_FOLDER'])
            # Hapus foto lama
            delete_file(old_member['foto_path'], app.config['MEMBER_UPLOAD_FOLDER'])
            filename = new_filename
            new_file_uploaded = True
            
        # Update Database
        db.execute_query(
            "UPDATE anggota SET nama = %s, nik_nim = %s, divisi = %s, jabatan = %s, foto_path = %s WHERE id = %s",
            (nama, nik_nim, divisi, jabatan, filename, member_id)
        )
        return jsonify({"status": "success", "message": "Data anggota berhasil diperbarui!"})
        
    except ValueError as ve:
        return jsonify({"status": "error", "message": str(ve)}), 400
    except Exception as e:
        # Jika gagal update ke database, hapus file baru yang baru diupload
        if new_file_uploaded and 'new_filename' in locals():
            delete_file(new_filename, app.config['MEMBER_UPLOAD_FOLDER'])
            
        error_msg = str(e).lower()
        if 'duplicate' in error_msg or 'unique' in error_msg:
            return jsonify({"status": "error", "message": f"NIK/NIM '{nik_nim}' sudah digunakan oleh anggota lain!"}), 400
            
        return jsonify({"status": "error", "message": f"Gagal memperbarui data: {str(e)}"}), 500

@app.route('/api/members/<int:member_id>', methods=['DELETE'])
@login_required
def delete_member(member_id):
    """Menghapus anggota."""
    # Proteksi: Hanya Admin yang boleh menghapus anggota (Moderator tidak boleh)
    if session.get('role') == 'moderator':
        return jsonify({"status": "error", "message": "Akses ditolak! Moderator tidak diizinkan menghapus anggota."}), 403

    try:
        member = db.execute_query("SELECT * FROM anggota WHERE id = %s", (member_id,), fetch=True, fetchone=True)
        if not member:
            return jsonify({"status": "error", "message": "Anggota tidak ditemukan!"}), 404
            
        # Hapus foto dari disk
        delete_file(member['foto_path'], app.config['MEMBER_UPLOAD_FOLDER'])
        
        # Hapus record dari database
        db.execute_query("DELETE FROM anggota WHERE id = %s", (member_id,))
        return jsonify({"status": "success", "message": f"Anggota '{member['nama']}' berhasil dihapus!"})
    except Exception as e:
        return jsonify({"status": "error", "message": f"Gagal menghapus anggota: {str(e)}"}), 500


# ----------------- REST API: EVENT (CRUD) -----------------
@app.route('/api/events', methods=['GET'])
def get_events():
    """Mendapatkan daftar semua event."""
    try:
        events = db.execute_query("SELECT * FROM event ORDER BY tanggal ASC", fetch=True)
        return jsonify({"status": "success", "data": events})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/events', methods=['POST'])
@login_required
def add_event():
    """Menambahkan event baru."""
    nama_event = request.form.get('nama_event', '').strip()
    tanggal = request.form.get('tanggal', '').strip()
    lokasi = request.form.get('lokasi', '').strip()
    deskripsi = request.form.get('deskripsi', '').strip()
    poster = request.files.get('poster')
    
    if not (nama_event and tanggal and lokasi and deskripsi):
        return jsonify({"status": "error", "message": "Semua data form (Nama Event, Tanggal, Tempat, Deskripsi) wajib diisi!"}), 400
        
    filename = None
    try:
        # Simpan file poster jika ada
        if poster and poster.filename != '':
            filename = save_file(poster, app.config['EVENT_UPLOAD_FOLDER'])
            
        # Simpan ke database
        db.execute_query(
            "INSERT INTO event (nama_event, tanggal, lokasi, deskripsi, poster_path) VALUES (%s, %s, %s, %s, %s)",
            (nama_event, tanggal, lokasi, deskripsi, filename)
        )
        return jsonify({"status": "success", "message": "Event baru berhasil ditambahkan!"})
    except ValueError as ve:
        return jsonify({"status": "error", "message": str(ve)}), 400
    except Exception as e:
        if filename:
            delete_file(filename, app.config['EVENT_UPLOAD_FOLDER'])
        return jsonify({"status": "error", "message": f"Gagal menyimpan event: {str(e)}"}), 500

@app.route('/api/events/<int:event_id>', methods=['DELETE'])
@login_required
def delete_event(event_id):
    """Menghapus event."""
    try:
        event = db.execute_query("SELECT * FROM event WHERE id = %s", (event_id,), fetch=True, fetchone=True)
        if not event:
            return jsonify({"status": "error", "message": "Event tidak ditemukan!"}), 404
            
        # Hapus poster dari disk jika ada
        if event['poster_path']:
            delete_file(event['poster_path'], app.config['EVENT_UPLOAD_FOLDER'])
            
        # Hapus record dari database
        db.execute_query("DELETE FROM event WHERE id = %s", (event_id,))
        return jsonify({"status": "success", "message": f"Event '{event['nama_event']}' berhasil dihapus!"})
    except Exception as e:
        return jsonify({"status": "error", "message": f"Gagal menghapus event: {str(e)}"}), 500


# Jalankan Flask Server secara lokal
if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('DEBUG', 'True').lower() == 'true'
    print(f"Menjalankan server Karang Taruna di http://127.0.0.1:{port}")
    app.run(host='0.0.0.0', port=port, debug=debug)
