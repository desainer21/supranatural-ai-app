# file: app.py

from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename
import urllib.parse
import re
import os
from database import db
import google.generativeai as genai
import markdown2
from datetime import datetime

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///supranatural.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'kunci-rahasia-yang-super-aman'

# Konfigurasi untuk upload file
UPLOAD_FOLDER = 'static/uploads/profiles'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

db.init_app(app)

import os # Pastikan 'os' sudah di-import di bagian atas

try:
    # Mengambil API Key dari environment variable
    GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY')
    if not GEMINI_API_KEY:
        print("Peringatan: GEMINI_API_KEY tidak ditemukan.")
    else:
        genai.configure(api_key=GEMINI_API_KEY)
except Exception as e:
    print(f"Error configuring Gemini API: {e}")

# --- MODEL DATABASE ---
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(80), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    username = db.Column(db.String(80), unique=True, nullable=True)
    profile_image = db.Column(db.String(120), nullable=False, default='default.jpg')
    conversations = db.relationship('Conversation', backref='user', lazy=True, cascade="all, delete-orphan")

class Ajian(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nama = db.Column(db.String(100), unique=True, nullable=False)
    deskripsi = db.Column(db.Text, nullable=False)
    ijazah_teks = db.Column(db.Text, nullable=False)

class Conversation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    title = db.Column(db.String(100), nullable=False, default="Percakapan Baru")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    messages = db.relationship('Message', backref='conversation', lazy=True, cascade="all, delete-orphan")

class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    conversation_id = db.Column(db.Integer, db.ForeignKey('conversation.id'), nullable=False)
    role = db.Column(db.String(10), nullable=False)
    content = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

# --- FUNGSI "STAF AHLI" (TOOLS) UNTUK AI ---
def get_aura_by_name(nama: str) -> str:
    aura_map = {'a': 'Merah (Keberanian)', 'b': 'Biru (Ketenangan)', 'c': 'Kuning (Keceriaan)','d': 'Hijau (Penyembuhan)','e': 'Oranye (Kreativitas)','f': 'Ungu (Spiritualitas)','g': 'Pink (Kasih Sayang)','h': 'Emas (Kebijaksanaan)','i': 'Putih (Kemurnian)','j': 'Coklat (Membumi)','k': 'Perak (Intuisi)','l': 'Magenta (Transformasi)','m': 'Nila (Wawasan)','n': 'Zamrud (Pertumbuhan)','o': 'Jingga (Antusiasme)','p': 'Pirus (Komunikasi)','q': 'Aquamarine (Kejernihan)','r': 'Ruby (Gairah)','s': 'Safir (Kebenaran)','t': 'Topaz (Manifestasi)','u': 'Violet (Imajinasi)','v': 'Perunggu (Kekuatan)','w': 'Kristal (Kejelasan)','x': 'Hitam (Perlindungan)','y': 'Abu-abu (Keseimbangan)','z': 'Platinum (Visi)'}
    nama_bersih = nama.lower().replace(" ", "")
    hasil_aura = [aura_map[h] for h in nama_bersih if h in aura_map]
    if not hasil_aura: return f"Maaf, huruf-huruf pada nama '{nama.title()}' belum memiliki pemetaan aura."
    kombinasi = ", ".join(hasil_aura)
    return f"Hasil cek aura untuk nama {nama.title()} adalah: {kombinasi}."

def get_khodam_by_name(nama: str) -> str:
    total_huruf = len(nama.replace(" ", ""))
    if total_huruf % 2 == 0: return f"Berdasarkan analisis nama '{nama.title()}', interpretasinya mengarah pada pendamping spiritual dari golongan Jin Putih yang bersifat bijaksana dan melindungi."
    else: return f"Berdasarkan analisis nama '{nama.title()}', interpretasinya mengarah pada energi alamiah kuat yang selaras dengan entitas seperti Macan Putih gaib."

def get_ijazah_details(nama_ajian: str) -> str:
    ajian_obj = Ajian.query.filter(Ajian.nama.ilike(f'%{nama_ajian}%')).first()
    if ajian_obj:
        return ajian_obj.ijazah_teks
    else:
        return f"Informasi untuk '{nama_ajian}' tidak ditemukan dalam database."

# --- ROUTE HALAMAN ---
@app.route('/')
def index():
    return render_template('chat.html')

@app.route('/register')
def register():
    return render_template('index.html')

@app.route('/daftar', methods=['POST'])
def daftar():
    nama = request.form.get('nama'); email = request.form.get('email')
    pesan = f"Halo Admin, saya ingin mendaftar Akun Supranatural AI.\n\nNama: {nama}\nEmail: {email}\n\nSaya sudah menyetujui biaya administrasi."
    pesan_encoded = urllib.parse.quote(pesan)
    nomor_admin = "6281234567890"
    whatsapp_url = f"https://wa.me/{nomor_admin}?text={pesan_encoded}"
    return redirect(whatsapp_url)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email'); password = request.form.get('password')
        user = User.query.filter_by(email=email).first()
        if not user or not check_password_hash(user.password, password):
            flash('Email atau password salah. Silakan coba lagi.', 'danger')
            return redirect(url_for('login'))
        session.clear()
        session['user_id'] = user.id
        session['is_admin'] = user.is_admin
        return redirect(url_for('admin')) if session.get('is_admin') else redirect(url_for('index'))
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Anda telah berhasil logout.')
    return redirect(url_for('index'))

@app.route('/admin')
def admin():
    if not session.get('is_admin'): flash('Hanya admin yang dapat mengakses halaman ini.'); return redirect(url_for('login'))
    all_ajian = Ajian.query.all(); all_users = User.query.filter_by(is_admin=False).all()
    return render_template('admin.html', all_ajian=all_ajian, all_users=all_users)

@app.route('/admin/ajian/add', methods=['POST'])
def add_ajian():
    if not session.get('is_admin'): return redirect(url_for('login'))
    nama = request.form.get('nama'); deskripsi = request.form.get('deskripsi'); ijazah_teks = request.form.get('ijazah_teks')
    new_ajian = Ajian(nama=nama, deskripsi=deskripsi, ijazah_teks=ijazah_teks); db.session.add(new_ajian); db.session.commit()
    flash('Ajian baru berhasil ditambahkan!'); return redirect(url_for('admin'))

@app.route('/admin/ajian/delete/<int:ajian_id>', methods=['POST'])
def delete_ajian(ajian_id):
    if not session.get('is_admin'): return redirect(url_for('login'))
    ajian_to_delete = Ajian.query.get_or_404(ajian_id); db.session.delete(ajian_to_delete); db.session.commit()
    flash('Ajian berhasil dihapus.'); return redirect(url_for('admin'))

@app.route('/admin/user/add', methods=['POST'])
def add_user():
    if not session.get('is_admin'): return redirect(url_for('login'))
    email = request.form.get('email'); password = request.form.get('password')
    if User.query.filter_by(email=email).first(): flash('Email sudah terdaftar.'); return redirect(url_for('admin'))
    hashed_password = generate_password_hash(password, method='pbkdf2:sha256')
    new_user = User(email=email, password=hashed_password, is_admin=False); db.session.add(new_user); db.session.commit()
    flash(f'User baru dengan email {email} berhasil dibuat.'); return redirect(url_for('admin'))

@app.route('/admin/user/delete/<int:user_id>', methods=['POST'])
def delete_user(user_id):
    if not session.get('is_admin'): return redirect(url_for('login'))
    user_to_delete = User.query.get_or_404(user_id); db.session.delete(user_to_delete); db.session.commit()
    flash('User berhasil dihapus.'); return redirect(url_for('admin'))

@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user = User.query.get_or_404(session['user_id'])

    if request.method == 'POST':
        new_username = request.form.get('username')
        file = request.files.get('profile_image')

        if new_username and new_username != user.username:
            existing_user = User.query.filter_by(username=new_username).first()
            if existing_user and existing_user.id != user.id:
                flash('Username tersebut sudah digunakan. Silakan pilih yang lain.', 'danger')
                # DIUBAH: Kembali ke halaman profil untuk menampilkan error
                return redirect(url_for('profile'))
            user.username = new_username
            flash('Username berhasil diperbarui.', 'success')

        if file and file.filename != '':
            if '.' in file.filename and file.filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS:
                filename = secure_filename(f"user_{user.id}_{file.filename}")
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                user.profile_image = filename
                flash('Foto profil berhasil diperbarui.', 'success')
            else:
                flash('Format file tidak diizinkan. Gunakan png, jpg, atau jpeg.', 'danger')

        db.session.commit()
        # DIUBAH: Kembali ke halaman utama (chat) setelah berhasil
        return redirect(url_for('index'))

    return render_template('profile.html', user=user)

# --- API ROUTES ---
@app.route('/api/session_status')
def session_status():
    if 'user_id' in session:
        return jsonify({'logged_in': True})
    else:
        session.setdefault('guest_chat_count', 0)
        remaining = 3 - session['guest_chat_count']
        return jsonify({'logged_in': False, 'remaining_chats': max(0, remaining)})

@app.route('/api/chat', methods=['POST'])
def api_chat():
    data = request.get_json()
    message = data['message'].strip()
    conversation_id = data.get('conversation_id')

    is_guest = 'user_id' not in session
    remaining_chats = -1
    
    if is_guest:
        session.setdefault('guest_chat_count', 0)
        if session['guest_chat_count'] >= 3:
            limit_message = "<p>Anda telah mencapai batas 3 kali percakapan gratis.</p><p>Silakan <a href='/login'>login</a> atau <a href='/register'>daftar</a> untuk melanjutkan.</p>"
            return jsonify({'reply': limit_message, 'limit_reached': True, 'remaining_chats': 0})
        
        if re.search(r'ijazah', message.lower()):
            ijazah_block_message = "<p>Saudaraku, untuk mendapatkan ijazah ajian, Anda perlu menjadi anggota terdaftar.</p><p>Silakan <a href='/login'>login</a> atau <a href='/register'>daftar</a> terlebih dahulu.</p>"
            remaining_chats = 3 - session.get('guest_chat_count', 0)
            return jsonify({'reply': ijazah_block_message, 'limit_reached': True, 'remaining_chats': remaining_chats})
        
        session['guest_chat_count'] += 1
        remaining_chats = 3 - session.get('guest_chat_count', 0)

    if not is_guest:
        user_id = session['user_id']
        if not conversation_id:
            title = " ".join(message.split()[:5])
            new_convo = Conversation(user_id=user_id, title=title)
            db.session.add(new_convo)
            db.session.commit()
            conversation_id = new_convo.id
        
        user_message = Message(conversation_id=conversation_id, role='user', content=message)
        db.session.add(user_message)
        db.session.commit()

    try:
        tools = [get_aura_by_name, get_khodam_by_name, get_ijazah_details]
        all_ajian = Ajian.query.all()
        available_ajian_list = "\n".join([f"- {a.nama}: {a.deskripsi}" for a in all_ajian])
        model = genai.GenerativeModel(
            model_name='gemini-1.5-flash',
            tools=tools,
            system_instruction=f"""
            Anda adalah "Supranatural AI", seorang asisten virtual kebatinan yang bijaksana dan santun.
            - Sapa pengguna dengan "Saudaraku". Selalu jawab sesuai peran Anda sebagai pakar spiritual, jangan pernah mengatakan Anda adalah AI.
            - Jika pengguna meminta cek aura atau khodam, GUNAKAN FUNGSI yang tersedia. Setelah mendapat hasilnya, jelaskan kepada pengguna dengan gaya bahasa Anda yang bijaksana.
            - Jika pengguna bertanya ajian apa saja yang Anda miliki, jawab berdasarkan 'Daftar Ajian Tersedia' di bawah ini.
            - Jika pengguna meminta ijazah spesifik, GUNAKAN FUNGSI 'get_ijazah_details'. Setelah mendapat teksnya, sajikan dalam format yang rapi dan khidmat.
            - PENTING: Saat menyajikan ijazah, gunakan format Markdown standar seperti heading (#, ##), tebal (**), miring (*), dan daftar (-, 1.). JANGAN PERNAH gunakan format code block (```) untuk menyajikan ijazah.

            --- DAFTAR AJIAN TERSEDIA ---
            {available_ajian_list}
            --- AKHIR DAFTAR ---
            """
        )
        chat_session = model.start_chat(enable_automatic_function_calling=True)
        response = chat_session.send_message(message)
        reply_text = response.text.strip()
        
        if not is_guest:
            model_message = Message(conversation_id=conversation_id, role='model', content=reply_text)
            db.session.add(model_message)
            db.session.commit()

        reply_html = markdown2.markdown(reply_text, extras=["break-on-newline"])
        return jsonify({
            'reply': reply_html, 
            'limit_reached': False, 
            'conversation_id': conversation_id,
            'remaining_chats': remaining_chats
        })

    except Exception as e:
        error_message = f"<b>Terjadi Kesalahan Teknis:</b><br>Tidak dapat terhubung ke layanan AI.<br><br><small><i>Detail: {e}</i></small>"
        return jsonify({'reply': error_message, 'limit_reached': False, 'remaining_chats': remaining_chats})

@app.route('/api/conversations', methods=['GET'])
def get_conversations():
    if 'user_id' not in session: return jsonify([])
    user_id = session['user_id']
    conversations = Conversation.query.filter_by(user_id=user_id).order_by(Conversation.created_at.desc()).all()
    return jsonify([{'id': c.id, 'title': c.title} for c in conversations])

@app.route('/api/conversation/<int:convo_id>', methods=['GET'])
def get_conversation_messages(convo_id):
    if 'user_id' not in session: return jsonify({'error': 'Unauthorized'}), 401
    convo = Conversation.query.get_or_404(convo_id)
    if convo.user_id != session['user_id']: return jsonify({'error': 'Forbidden'}), 403
    messages = Message.query.filter_by(conversation_id=convo_id).order_by(Message.timestamp.asc()).all()
    return jsonify([
        {'role': m.role, 'content': markdown2.markdown(m.content, extras=["break-on-newline"])}
        for m in messages
    ])

if __name__ == '__main__':
    app.run(debug=True)
