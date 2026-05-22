from flask import Flask, render_template, jsonify, send_file, request, redirect, session
import psycopg2
import psycopg2.extras
from openpyxl import Workbook
from io import BytesIO

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from docx import Document

app = Flask(__name__)
app.secret_key = "arn_belediye_secret_key"

def get_db_connection():
    return psycopg2.connect(
        host="localhost",
        dbname="arn_belediye",
        user="postgres",
        password="1234",
        port="5432"
    )

# Ana sayfa
@app.route("/")
def index():

    if "username" not in session:
        return redirect("/login")

    return render_template("index.html")

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

        cur.execute("""
            SELECT * FROM users
            WHERE (username = %s OR email = %s) AND password = %s
        """, (username, username, password))

        user = cur.fetchone()

        cur.close()
        conn.close()

        if user:
            session["username"] = user["username"]
            session["role"] = user["role"]
            session["department"] = user["department"]
            session["email"] = user["email"]

            return redirect("/")

        return render_template(
            "login.html",
            error="Kullanıcı adı veya şifre hatalı."
        )

    return render_template("login.html")

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":
        username = request.form["username"]
        email = request.form["email"]
        password = request.form["password"]
        password_repeat = request.form["password_repeat"]

        if password != password_repeat:
            return render_template("register.html", error="Şifreler eşleşmiyor.")

        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

        cur.execute("""
            SELECT * FROM users
            WHERE username = %s OR email = %s
        """, (username, email))

        existing_user = cur.fetchone()

        if existing_user:
            cur.close()
            conn.close()
            return render_template("register.html", error="Bu kullanıcı adı veya e-posta zaten kayıtlı.")
        
        department = request.form["department"]

        cur.execute("""
            INSERT INTO users (username, email, password, role, department)
            VALUES (%s, %s, %s, %s, %s)
        """, (username, email, password, "user", department))

    

        conn.commit()
        cur.close()
        conn.close()

        return redirect("/login")

    return render_template("register.html")

@app.route("/logout")
def logout():

    session.clear()

    return redirect("/login")

# Müdürlükler
@app.route("/api/mudurlukler")
def mudurlukler():
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

    cur.execute("""
        SELECT mudurluk_id, mudurluk_adi
        FROM mudurluk
        WHERE aktif_mi = true
        ORDER BY mudurluk_adi
    """)

    data = cur.fetchall()
    cur.close()
    conn.close()

    return jsonify(data)

# Raporlar
@app.route("/api/raporlar/<int:mudurluk_id>")
def raporlar(mudurluk_id):
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

    cur.execute("""
        SELECT rapor_id, rapor_adi, rapor_kodu, aktif_mi
        FROM rapor
        WHERE mudurluk_id = %s
        ORDER BY rapor_adi
    """, (mudurluk_id,))

    data = cur.fetchall()
    cur.close()
    conn.close()

    return jsonify(data)

# Rapor Detay
@app.route("/api/rapor-detay/<int:rapor_id>")
def rapor_detay(rapor_id):
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

    cur.execute("""
        SELECT donem, kategori, deger
        FROM rapor_veri
        WHERE rapor_id = %s
        ORDER BY donem
    """, (rapor_id,))

    veriler = cur.fetchall()
    cur.close()
    conn.close()

    kayitlar = []
    aktif_kayit = 0
    pasif_kayit = 0

    #  Grafik için
    donem_labels = []
    donem_values = []

    for veri in veriler:
        donem_labels.append(str(veri["donem"]))
        donem_values.append(veri["deger"])

    #  Tablo için
    for i, veri in enumerate(veriler, start=1):
        durum = "Aktif" if veri["deger"] > 0 else "Pasif"

        if durum == "Aktif":
            aktif_kayit += 1
        else:
            pasif_kayit += 1

        kayitlar.append({
            "kayit_no": i,
            "aciklama": veri["kategori"],
            "tarih": veri["donem"],
            "durum": durum
        })

    sonuc = {
        "toplam_kayit": len(kayitlar),
        "aktif_kayit": aktif_kayit,
        "pasif_kayit": pasif_kayit,
        "kayitlar": kayitlar,
        "donem_labels": donem_labels,
        "donem_values": donem_values
    }

    return jsonify(sonuc)

@app.route("/excel/rapor/<int:rapor_id>")
def excel_rapor_indir(rapor_id):
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

    cur.execute("""
        SELECT r.rapor_adi, r.rapor_kodu, rv.donem, rv.kategori, rv.deger
        FROM rapor r
        LEFT JOIN rapor_veri rv ON r.rapor_id = rv.rapor_id
        WHERE r.rapor_id = %s
        ORDER BY rv.veri_id
    """, (rapor_id,))

    veriler = cur.fetchall()
    cur.close()
    conn.close()

    wb = Workbook()
    ws = wb.active
    ws.title = "Rapor"

    ws.append(["Rapor Adı", "Rapor Kodu", "Dönem", "Kategori", "Değer", "Durum"])

    for veri in veriler:
        durum = "Aktif" if veri["deger"] and veri["deger"] > 0 else "Pasif"
        ws.append([
            veri["rapor_adi"],
            veri["rapor_kodu"],
            veri["donem"],
            veri["kategori"],
            veri["deger"],
            durum
        ])

    dosya = BytesIO()
    wb.save(dosya)
    dosya.seek(0)

    return send_file(
        dosya,
        as_attachment=True,
        download_name=f"rapor_{rapor_id}.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

@app.route("/pdf/rapor/<int:rapor_id>")
def pdf_rapor_indir(rapor_id):
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

    cur.execute("""
        SELECT r.rapor_adi, r.rapor_kodu, rv.donem, rv.kategori, rv.deger
        FROM rapor r
        LEFT JOIN rapor_veri rv ON r.rapor_id = rv.rapor_id
        WHERE r.rapor_id = %s
        ORDER BY rv.veri_id
    """, (rapor_id,))

    veriler = cur.fetchall()
    cur.close()
    conn.close()

    dosya = BytesIO()
    pdf = canvas.Canvas(dosya, pagesize=A4)

    y = 800

    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(50, y, f"Rapor ID: {rapor_id}")

    y -= 40

    pdf.setFont("Helvetica", 10)

    for veri in veriler:
        durum = "Aktif" if veri["deger"] and veri["deger"] > 0 else "Pasif"

        satir = (
            f"{veri['rapor_adi']} | "
            f"{veri['rapor_kodu']} | "
            f"{veri['donem']} | "
            f"{veri['kategori']} | "
            f"{veri['deger']} | "
            f"{durum}"
        )

        pdf.drawString(50, y, satir[:100])

        y -= 20

        if y < 50:
            pdf.showPage()
            y = 800
            pdf.setFont("Helvetica", 10)

    pdf.save()

    dosya.seek(0)

    return send_file(
        dosya,
        as_attachment=True,
        download_name=f"rapor_{rapor_id}.pdf",
        mimetype="application/pdf"
    )

@app.route("/word/rapor/<int:rapor_id>")
def word_rapor_indir(rapor_id):
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

    cur.execute("""
        SELECT r.rapor_adi, r.rapor_kodu, rv.donem, rv.kategori, rv.deger
        FROM rapor r
        LEFT JOIN rapor_veri rv ON r.rapor_id = rv.rapor_id
        WHERE r.rapor_id = %s
        ORDER BY rv.veri_id
    """, (rapor_id,))

    veriler = cur.fetchall()

    cur.close()
    conn.close()

    document = Document()

    document.add_heading(f"Rapor ID: {rapor_id}", level=1)

    table = document.add_table(rows=1, cols=6)

    headers = [
        "Rapor Adı",
        "Rapor Kodu",
        "Dönem",
        "Kategori",
        "Değer",
        "Durum"
    ]

    for i, header in enumerate(headers):
        table.rows[0].cells[i].text = header

    for veri in veriler:
        durum = "Aktif" if veri["deger"] and veri["deger"] > 0 else "Pasif"

        row = table.add_row().cells

        row[0].text = str(veri["rapor_adi"])
        row[1].text = str(veri["rapor_kodu"])
        row[2].text = str(veri["donem"])
        row[3].text = str(veri["kategori"])
        row[4].text = str(veri["deger"])
        row[5].text = durum

    dosya = BytesIO()

    document.save(dosya)

    dosya.seek(0)

    return send_file(
        dosya,
        as_attachment=True,
        download_name=f"rapor_{rapor_id}.docx",
        mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )

@app.route("/profil")
def profil():

    if "username" not in session:
        return redirect("/login")

    return render_template("profil.html")

@app.route("/sifremi-unuttum", methods=["GET", "POST"])
def sifremi_unuttum():

    if request.method == "POST":
        email = request.form["email"]

        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

        cur.execute("""
            SELECT * FROM users
            WHERE email = %s
        """, (email,))

        user = cur.fetchone()

        cur.close()
        conn.close()

        if user:
            return render_template(
                "sifremi_unuttum.html",
                success="Şifre yenileme bağlantısı kayıtlı e-posta adresinize gönderilmiştir."
            )

        return render_template(
            "sifremi_unuttum.html",
            error="Bu e-posta adresiyle kayıtlı kullanıcı bulunamadı."
        )

    return render_template("sifremi_unuttum.html")

# Çalıştır
if __name__ == "__main__":
    app.run(debug=True)

