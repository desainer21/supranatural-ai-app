# file: init_db.py
from app import app, db, User, Ajian, Conversation, Message
from werkzeug.security import generate_password_hash

with app.app_context():
    # Hapus semua tabel yang ada dan buat ulang
    db.drop_all()
    db.create_all()

    # Buat user admin
    admin_pass = generate_password_hash('admin123', method='pbkdf2:sha256')
    admin = User(email='admin@app.com', password=admin_pass, is_admin=True, username='Admin')
    db.session.add(admin)

    # Tambahkan contoh ajian
    ajian1 = Ajian(
        nama='Sabda Sulaiman',
        deskripsi='Ilmu legendaris untuk kewibawaan dan pemahaman bahasa.',
        ijazah_teks='Bismillah... (isi lengkap ijazah ajian Sabda Sulaiman di sini)... Aamiin.'
    )
    ajian2 = Ajian(
        nama='Asma Samawat',
        deskripsi='Kekuatan spiritual tingkat tinggi untuk perlindungan.',
        ijazah_teks='Bismillah... (isi lengkap ijazah ajian Asma Samawat di sini)... Aamiin.'
    )
    db.session.add(ajian1)
    db.session.add(ajian2)

    # Simpan perubahan ke database
    db.session.commit()
    print("Database berhasil diinisialisasi dengan tabel baru dan kolom profil.")