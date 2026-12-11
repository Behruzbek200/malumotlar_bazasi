import os
import sqlite3
import random
import re
import string
import json
from flask import Flask, request, jsonify, render_template_string, session

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "mysql_master_studio_secret_2026")

TEACHER_LOGIN = os.environ.get("TEACHER_LOGIN", "admin")
TEACHER_PASSWORD = os.environ.get("TEACHER_PASSWORD", "12345")

DB_PATH = "sql_studio_user.db"
QUESTIONS_FILE = "savollar.txt"

TOPICS = [
    "1. SQL Asoslari & SELECT",
    "2. Filtrlash: WHERE, LIKE, IN, BETWEEN",
    "3. Tartiblash va Cheklash: ORDER BY, LIMIT",
    "4. Agregat Funksiyalar: COUNT, SUM, AVG, GROUP BY",
    "5. Jadvallarni Bog'lash: INNER, LEFT, RIGHT JOIN",
    "6. Subquery & UNION",
    "7. Jadval Yaratish va Tuzilma: CREATE, ALTER, DROP",
    "8. Ma'lumotlarni Boshqarish: INSERT, UPDATE, DELETE",
    "9. Cheklovlar (Constraints): PRIMARY KEY, FOREIGN KEY",
    "10. Indekslar (INDEX) va Ko'rinishlar (VIEW)",
    "11. Tranzaksiyalar (ACID): COMMIT, ROLLBACK",
    "12. Funksiyalar: Matn, Sana va CASE WHEN"
]

GAME_MODES = [
    {"id": "blocks_9_2", "icon": "🧱", "title": "9 Blokdan 2 Tasini Olib Tashlash (7 Blok)", "desc": "9 ta SQL blok ichidan 2 tasi olib tashlanadi (7 tasi qoladi). Kerakli bloklarni to'g'ri tartibda tering."},
    {"id": "fill_blocks", "icon": "🧩", "title": "Bo'sh Joyni To'ldirish (4 Blok)", "desc": "SQL so'rovdagi tushirib qoldirilgan joyga 4 ta blokdan mosini tanlab qo'ying."},
    {"id": "sprint", "icon": "⚡", "title": "Tezkor SQL Sprint", "desc": "Belgilangan soniyalar ichida 4 ta variantdan to'g'ri SQL so'rovni toping."},
    {"id": "syntax_hunter", "icon": "🎯", "title": "To'g'ri Sintaksisni Topish", "desc": "O'xshash variantlar orasidan sintaktik xatosiz SQL buyruqni aniqlang."},
    {"id": "bug_hunter", "icon": "🐞", "title": "Xatoni Topish (SQL Debug)", "desc": "Ataylab xato yozilgan SQL kod beriladi — qaysi qismida xato borligini toping."},
    {"id": "output_predict", "icon": "🔮", "title": "Natijani Bashorat Qilish", "desc": "Berilgan SQL so'rov bajarilganda qanday natija yoki ustun qaytishini toping."},
    {"id": "sql_match", "icon": "🔗", "title": "Juftliklarni Moslashtirish", "desc": "SQL operator va kalit so'zlarni ularning aniq vazifasiga moslashtiring."},
    {"id": "true_false", "icon": "⚖️", "title": "To'g'ri / Noto'g'ri (Blitz)", "desc": "Berilgan SQL kod va ta'rif mos kelishini tezkor To'g'ri yoki Noto'g'ri deb baholang."},
    {"id": "write_sql", "icon": "⌨️", "title": "Kodni Qo'lda Yozish (Live SQL)", "desc": "Topshiriq shartiga mos SQL so'rovni klaviaturada o'zingiz yozib tekshiring."}
]

LESSONS_DATA = {
    "1. SQL Asoslari & SELECT": {
        "title": "1-Mavzu: SQL Asoslari va SELECT Operatori",
        "desc": "SQL (Structured Query Language) - relyatsion ma'lumotlar bazalarini boshqarish tili. SELECT operatori jadvaldan ma'lumotlarni o'qish va tanlab olish uchun ishlatiladi.",
        "syntax": "SELECT ustun1, ustun2 FROM jadval_nomi;\nSELECT * FROM jadval_nomi;\nSELECT DISTINCT ustun1 FROM jadval_nomi;",
        "points": [
            "SELECT * - jadvaldagi barcha ustunlarni chiqaradi.",
            "DISTINCT - takrorlanuvchi qiymatlarni olib tashlab, faqat noyoblarini ko'rsatadi.",
            "AS - ustun yoki jadvalga vaqtinchalik taxallus (alias) berish uchun ishlatiladi."
        ],
        "example": "SELECT ism AS xodim_ismi, lavozim FROM xodimlar;"
    },
    "2. Filtrlash: WHERE, LIKE, IN, BETWEEN": {
        "title": "2-Mavzu: Ma'lumotlarni Filtrlash (WHERE, LIKE, IN, BETWEEN)",
        "desc": "WHERE kalit so'zi faqat berilgan shartga javob beruvchi qatorlarni ajratib olish imkonini beradi.",
        "syntax": "SELECT * FROM jadval WHERE shart;\nSELECT * FROM jadval WHERE ustun BETWEEN 10 AND 50;\nSELECT * FROM jadval WHERE ustun LIKE 'A%';",
        "points": [
            "BETWEEN a AND b - a dan b gacha bo'lgan oraliqni (chegaralar bilan) tekshiradi.",
            "IN (v1, v2, ...) - qiymat ro'yxatdagi elementlardan biriga tengligini tekshiradi.",
            "LIKE - matnli qidiruv (% - istalgan belgilar ketma-ketligi, _ - bitta belgi).",
            "IS NULL / IS NOT NULL - bo'sh qiymatlarni tekshirish uchun ishlatiladi."
        ],
        "example": "SELECT * FROM mahsulotlar WHERE narx BETWEEN 50000 AND 200000 AND nomi LIKE 'N%';"
    },
    "3. Tartiblash va Cheklash: ORDER BY, LIMIT": {
        "title": "3-Mavzu: Natijalarni Tartiblash (ORDER BY) va Cheklash (LIMIT)",
        "desc": "ORDER BY natijalarni o'sish (ASC) yoki kamayish (DESC) tartibida saralaydi, LIMIT esa chiqariladigan qatorlar sonini cheklaydi.",
        "syntax": "SELECT * FROM jadval ORDER BY ustun DESC LIMIT 10 OFFSET 5;",
        "points": [
            "ASC - o'sish tartibi (sukut bo'yicha).",
            "DESC - kamayish tartibi (katta qiymatdan kichik qiymatga).",
            "LIMIT N - faqat N ta qatorni qaytaradi.",
            "OFFSET M - dastlabki M ta qatorni o'tkazib yuboradi (sahifalash uchun qulay)."
        ],
        "example": "SELECT * FROM xodimlar ORDER BY maosh DESC LIMIT 5;"
    },
    "4. Agregat Funksiyalar: COUNT, SUM, AVG, GROUP BY": {
        "title": "4-Mavzu: Agregat Funksiyalar va Guruhlash (GROUP BY, HAVING)",
        "desc": "Agregat funksiyalar bir nechta qatorlar ustida hisob-kitob bajarib, bitta umumiy natija qaytaradi.",
        "syntax": "SELECT bolim, COUNT(*), AVG(maosh) FROM xodimlar GROUP BY bolim HAVING AVG(maosh) > 5000000;",
        "points": [
            "COUNT(*) - qatorlar sonini hisoblaydi.",
            "SUM(ustun) - raqamli ustun yig'indisini topadi.",
            "AVG(ustun) - o'rtacha qiymatni hisoblaydi; MIN() va MAX() - eng kichik va eng katta qiymatlar.",
            "HAVING - GROUP BY bilan guruhlangan natijalarga shart qo'yish uchun ishlatiladi."
        ],
        "example": "SELECT kategoriya, SUM(miqdor) AS jami FROM buyurtmalar GROUP BY kategoriya;"
    },
    "5. Jadvallarni Bog'lash: INNER, LEFT, RIGHT JOIN": {
        "title": "5-Mavzu: Jadvallarni O'zaro Bog'lash (JOIN Turlari)",
        "desc": "Relyatsion bazalarda ma'lumotlar bir nechta jadvallarga bo'linadi. JOIN ularni umumiy kalit ustun orqali birlashtiradi.",
        "syntax": "SELECT a.ism, b.summa FROM mijozlar a INNER JOIN buyurtmalar b ON a.id = b.mijoz_id;",
        "points": [
            "INNER JOIN - har ikkala jadvalda ham mos keluvchi qatorlarni qaytaradi.",
            "LEFT JOIN - chap jadvaldagi barcha qatorlarni va o'ng jadvaldan moslarini qaytaradi.",
            "RIGHT JOIN - o'ng jadvaldagi barcha qatorlarni va chap jadvaldan moslarini qaytaradi.",
            "CROSS JOIN - ikki jadvalning barcha mumkin bo'lgan juftliklarini (Dekart ko'paytma) yaratadi."
        ],
        "example": "SELECT x.ism, b.miqdor FROM xodimlar x LEFT JOIN buyurtmalar b ON x.id = b.xodim_id;"
    },
    "6. Subquery & UNION": {
        "title": "6-Mavzu: Ichki So'rovlar (Subquery) va UNION",
        "desc": "Subquery - bir SQL so'rov ichida yozilgan ikkinchi SELECT so'rovdir. UNION esa bir nechta SELECT natijalarini birlashtiradi.",
        "syntax": "SELECT * FROM xodimlar WHERE maosh > (SELECT AVG(maosh) FROM xodimlar);\nSELECT ism FROM talabalar UNION SELECT ism FROM oqituvchilar;",
        "points": [
            "Subquery WHERE, FROM yoki SELECT ichida ishlatilishi mumkin.",
            "UNION - natijalarni birlashtiradi va dublikatlarni olib tashlaydi.",
            "UNION ALL - barcha qatorlarni dublikatlari bilan birga birlashtiradi (tezroq ishlaydi)."
        ],
        "example": "SELECT nomi, narx FROM mahsulotlar WHERE narx = (SELECT MAX(narx) FROM mahsulotlar);"
    },
    "7. Jadval Yaratish va Tuzilma: CREATE, ALTER, DROP": {
        "title": "7-Mavzu: DDL Buyruqlari (CREATE, ALTER, DROP, TRUNCATE)",
        "desc": "DDL (Data Definition Language) buyruqlari ma'lumotlar bazasi ob'ektlari tuzilmasini yaratish va o'zgartirish uchun xizmat qiladi.",
        "syntax": "CREATE TABLE talabalar (id INTEGER PRIMARY KEY AUTOINCREMENT, ism TEXT, ball INTEGER);\nALTER TABLE talabalar ADD guruh TEXT;\nDROP TABLE talabalar;",
        "points": [
            "CREATE TABLE - yangi jadval va uning ustunlarini yaratadi.",
            "ALTER TABLE - mavjud jadvalga ustun qo'shadi, o'zgartiradi yoki o'chiradi.",
            "DROP TABLE - jadvalni va undagi barcha ma'lumotlarni butunlay o'chiradi.",
            "TRUNCATE TABLE - jadval tuzilmasini saqlab, ichidagi barcha qatorlarni tozalaydi."
        ],
        "example": "CREATE TABLE kurslar (id INTEGER PRIMARY KEY AUTOINCREMENT, nomi TEXT NOT NULL, narx INTEGER);"
    },
    "8. Ma'lumotlarni Boshqarish: INSERT, UPDATE, DELETE": {
        "title": "8-Mavzu: DML Buyruqlari (INSERT, UPDATE, DELETE)",
        "desc": "DML (Data Manipulation Language) jadval ichidagi yozuvlarni qo'shish, yangilash va o'chirish imkonini beradi.",
        "syntax": "INSERT INTO jadval (ustun1, ustun2) VALUES ('qiymat1', 100);\nUPDATE jadval SET ustun1 = 'yangi' WHERE id = 1;\nDELETE FROM jadval WHERE id = 1;",
        "points": [
            "INSERT INTO - jadvalga yangi qator(lar) kiritadi.",
            "UPDATE ... SET ... WHERE - shartga mos qatorlarni yangilaydi (WHERE unutilsa barcha qatorlar o'zgaradi!).",
            "DELETE FROM ... WHERE - shartga mos qatorlarni o'chiradi."
        ],
        "example": "UPDATE xodimlar SET maosh = maosh * 1.15 WHERE bolim = 'IT';"
    },
    "9. Cheklovlar (Constraints): PRIMARY KEY, FOREIGN KEY": {
        "title": "9-Mavzu: Ma'lumotlar Yaxlitligi Cheklovlari (Constraints)",
        "desc": "Cheklovlar jadvalga noto'g'ri yoki takroriy ma'lumotlar kiritilishining oldini oladi.",
        "syntax": "CREATE TABLE buyurtma (id INTEGER PRIMARY KEY, mijoz_id INTEGER REFERENCES mijozlar(id), soni INTEGER CHECK(soni > 0));",
        "points": [
            "PRIMARY KEY - har bir qatorni yagona identifikatsiya qiladi (NULL bo'lmaydi va takrorlanmaydi).",
            "FOREIGN KEY - ikki jadval o'rtasidagi bog'liqlikni ta'minlaydi.",
            "UNIQUE - ustundagi barcha qiymatlar turlicha bo'lishini talab qiladi.",
            "NOT NULL va DEFAULT - majburiy maydon va boshlang'ich qiymat berish."
        ],
        "example": "CREATE TABLE users (id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT UNIQUE NOT NULL);"
    },
    "10. Indekslar (INDEX) va Ko'rinishlar (VIEW)": {
        "title": "10-Mavzu: Indekslar (INDEX) va Virtual Jadvallar (VIEW)",
        "desc": "Katta hajmli jadvallarda qidiruvni tezlashtirish uchun INDEX, murakkab so'rovlarni soddalashtirish uchun VIEW ishlatiladi.",
        "syntax": "CREATE INDEX idx_ism ON xodimlar(ism);\nCREATE VIEW it_xodimlar AS SELECT * FROM xodimlar WHERE bolim = 'IT';",
        "points": [
            "INDEX - SELECT va WHERE qidiruvlarini o'nlab barobar tezlashtiradi.",
            "VIEW - saqlangan SELECT so'rov bo'lib, oddiy jadval kabi chaqiriladi.",
            "DROP INDEX / DROP VIEW - indeks yoki ko'rinishni o'chiradi."
        ],
        "example": "CREATE INDEX idx_mahsulot_nomi ON mahsulotlar(nomi);"
    },
    "11. Tranzaksiyalar (ACID): COMMIT, ROLLBACK": {
        "title": "11-Mavzu: Tranzaksiyalar va ACID Tamoyillari",
        "desc": "Tranzaksiya - bir nechta SQL amallarning yagona bo'linmas mantiqiy birligi (masalan, bank o'tkazmalari).",
        "syntax": "BEGIN TRANSACTION;\nUPDATE hisoblar SET balans = balans - 500 WHERE id = 1;\nUPDATE hisoblar SET balans = balans + 500 WHERE id = 2;\nCOMMIT;",
        "points": [
            "COMMIT - tranzaksiya ichidagi barcha o'zgarishlarni bazaga doimiy saqlaydi.",
            "ROLLBACK - xatolik yuz berganda barcha o'zgarishlarni bekor qilib, boshlang'ich holatga qaytaradi.",
            "ACID - Atomicity (Atomarlik), Consistency (Izchillik), Isolation (Izolyatsiya), Durability (Barqarorlik)."
        ],
        "example": "BEGIN TRANSACTION; DELETE FROM arxiv; ROLLBACK;"
    },
    "12. Funksiyalar: Matn, Sana va CASE WHEN": {
        "title": "12-Mavzu: SQL Funksiyalari va Shartli Mantiq (CASE WHEN)",
        "desc": "SQL ichida matnlar, sanalar va shartli tarmoqlanishlar bilan ishlash uchun o'rnatilgan funksiyalar mavjud.",
        "syntax": "SELECT UPPER(ism), COALESCE(telefon, 'Kiritilmagan'),\nCASE WHEN maosh > 8000000 THEN 'Yuqori' ELSE 'Standart' END AS daraja FROM xodimlar;",
        "points": [
            "UPPER() / LOWER() / LENGTH() - matnni katta-kichik harfga o'tkazish va uzunligini topish.",
            "COALESCE(a, b) - birinchi NULL bo'lmagan qiymatni qaytaradi.",
            "CASE WHEN ... THEN ... ELSE ... END - SQL so'rov ichida IF-ELSE shartini bajaradi."
        ],
        "example": "SELECT nomi, CASE WHEN zaxira = 0 THEN 'Tugagan' ELSE 'Mavjud' END AS holat FROM mahsulotlar;"
    }
}

QUESTIONS_BY_TOPIC = {t: [] for t in TOPICS}
ALL_QUESTIONS = []

def clean_question_text(text: str) -> str:
    """Savol boshidagi 1., 1), 1-, Savol 1:, #1 kabi raqamlarni tozalaydi."""
    cleaned = text.strip()
    cleaned = re.sub(r"^(?:savol\s*)?#?\d+\s*[\.\)\:\-\]]\s*", "", cleaned, flags=re.IGNORECASE)
    return cleaned.strip()

def load_questions():
    global QUESTIONS_BY_TOPIC, ALL_QUESTIONS
    QUESTIONS_BY_TOPIC = {t: [] for t in TOPICS}
    ALL_QUESTIONS = []
    if os.path.exists(QUESTIONS_FILE):
        with open(QUESTIONS_FILE, "r", encoding="utf-8") as f:
            for line in f:
                parts = line.rstrip("\n").split("|")
                if len(parts) >= 8:
                    q_obj = {
                        "topic": parts[0],
                        "question": clean_question_text(parts[1]),
                        "options": [parts[2], parts[3], parts[4], parts[5]],
                        "correct": int(parts[6]),
                        "sql_answer": parts[7]
                    }
                    if parts[0] in QUESTIONS_BY_TOPIC:
                        QUESTIONS_BY_TOPIC[parts[0]].append(q_obj)
                    ALL_QUESTIONS.append(q_obj)

load_questions()

def get_db():
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    return conn

def init_rooms_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS game_rooms (
            room_code TEXT PRIMARY KEY,
            host_name TEXT NOT NULL,
            mode TEXT NOT NULL,
            count INTEGER NOT NULL,
            time_per_q INTEGER NOT NULL,
            questions_json TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'active'
        );
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS room_players (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_code TEXT NOT NULL,
            player_name TEXT NOT NULL,
            correct_count INTEGER NOT NULL DEFAULT 0,
            wrong_count INTEGER NOT NULL DEFAULT 0,
            score INTEGER NOT NULL DEFAULT 0,
            total_time_sec INTEGER NOT NULL DEFAULT 0,
            current_q INTEGER NOT NULL DEFAULT 0,
            finished INTEGER NOT NULL DEFAULT 0,
            details_json TEXT NOT NULL DEFAULT '[]',
            UNIQUE(room_code, player_name)
        );
    """)
    conn.commit()
    conn.close()

init_rooms_db()

def get_user_tables():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT name FROM sqlite_master
        WHERE type='table'
          AND name NOT LIKE 'sqlite_%'
          AND name NOT IN ('game_rooms', 'room_players')
        ORDER BY name;
    """)
    tables = []
    for row in cur.fetchall():
        t_name = row["name"]
        cur.execute(f'PRAGMA table_info("{t_name}");')
        cols = [{"name": c["name"], "type": c["type"] or "TEXT", "pk": bool(c["pk"])} for c in cur.fetchall()]
        cur.execute(f'SELECT COUNT(*) as cnt FROM "{t_name}";')
        cnt = cur.fetchone()["cnt"]
        tables.append({"name": t_name, "columns": cols, "count": cnt})
    conn.close()
    return tables

@app.route("/api/teacher/status", methods=["GET"])
def api_teacher_status():
    return jsonify({"authenticated": bool(session.get("is_teacher"))})

@app.route("/api/teacher/login", methods=["POST"])
def api_teacher_login():
    data = request.get_json(force=True)
    login = (data.get("login") or "").strip()
    password = (data.get("password") or "").strip()
    if login == TEACHER_LOGIN and password == TEACHER_PASSWORD:
        session["is_teacher"] = True
        return jsonify({"ok": True})
    return jsonify({"ok": False, "error": "Login yoki parol noto'g'ri!"})

@app.route("/api/teacher/logout", methods=["POST"])
def api_teacher_logout():
    session.pop("is_teacher", None)
    return jsonify({"ok": True})

@app.route("/api/tables", methods=["GET"])
def api_tables():
    return jsonify({"tables": get_user_tables()})

@app.route("/api/create_table", methods=["POST"])
def api_create_table():
    data = request.get_json(force=True)
    table_name = (data.get("table_name") or "").strip()
    columns = data.get("columns") or []
    if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", table_name):
        return jsonify({"ok": False, "error": "Jadval nomi faqat lotin harflari, raqamlar va '_' belgisidan iborat bo'lishi kerak (raqam bilan boshlanmasin)."})
    if not columns:
        return jsonify({"ok": False, "error": "Kamida 1 ta ustun qo'shing!"})
    col_defs = []
    for col in columns:
        cname = (col.get("name") or "").strip()
        ctype = (col.get("type") or "TEXT").strip().upper()
        pk = bool(col.get("pk"))
        ai = bool(col.get("ai"))
        if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", cname):
            return jsonify({"ok": False, "error": f"Ustun nomi noto'g'ri: '{cname}'"})
        if ctype not in ("INTEGER", "TEXT", "REAL", "NUMERIC", "BLOB"):
            ctype = "TEXT"
        part = f'"{cname}" {ctype}'
        if pk:
            part += " PRIMARY KEY"
            if ai and ctype == "INTEGER":
                part += " AUTOINCREMENT"
        col_defs.append(part)
    sql = f'CREATE TABLE "{table_name}" ({", ".join(col_defs)});'
    try:
        conn = get_db()
        conn.execute(sql)
        conn.commit()
        conn.close()
        return jsonify({"ok": True, "sql": sql, "tables": get_user_tables()})
    except Exception as e:
        return jsonify({"ok": False, "error": f"Jadval yaratishda xatolik: {str(e)}"})

@app.route("/api/drop_table", methods=["POST"])
def api_drop_table():
    data = request.get_json(force=True)
    t_name = (data.get("table_name") or "").strip()
    if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", t_name):
        return jsonify({"ok": False, "error": "Noto'g'ri jadval nomi!"})
    try:
        conn = get_db()
        conn.execute(f'DROP TABLE IF EXISTS "{t_name}";')
        conn.commit()
        conn.close()
        return jsonify({"ok": True, "tables": get_user_tables()})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)})

@app.route("/api/run_sql", methods=["POST"])
def api_run_sql():
    data = request.get_json(force=True)
    raw_sql = (data.get("sql") or "").strip()
    if not raw_sql:
        return jsonify({"ok": False, "error": "SQL kod kiritilmadi! Kod yozish maydoniga SQL so'rov yozing."})
    conn = get_db()
    cur = conn.cursor()
    statements = [s.strip() for s in raw_sql.split(";") if s.strip()]
    last_headers = []
    last_rows = []
    affected = 0
    executed_count = 0
    try:
        for idx, stmt in enumerate(statements, 1):
            cur.execute(stmt)
            executed_count += 1
            if cur.description:
                last_headers = [d[0] for d in cur.description]
                last_rows = [list(r) for r in cur.fetchall()]
            else:
                affected += cur.rowcount if cur.rowcount and cur.rowcount > 0 else 0
        conn.commit()
        conn.close()
        return jsonify({
            "ok": True,
            "headers": last_headers,
            "rows": last_rows,
            "affected": affected,
            "executed": executed_count,
            "tables": get_user_tables()
        })
    except Exception as e:
        conn.rollback()
        conn.close()
        err_msg = str(e)
        return jsonify({
            "ok": False,
            "error": f"SQL Xatolik ({executed_count + 1}-buyruqda): {err_msg}",
            "bad_statement": statements[executed_count] if executed_count < len(statements) else raw_sql
        })

def build_nine_blocks_drop_two(sql_ans: str):
    """9 ta SQL blok tuzadi va 2 tasini olib tashlaydi (7 ta blok qoladi)."""
    distractors = [
        "SELECT *", "FROM jadval", "WHERE id = 1", "ORDER BY id DESC",
        "GROUP BY id", "LIMIT 10;", "HAVING COUNT(*) > 1", "AS natija",
        "DISTINCT", "INNER JOIN t2 ON t1.id = t2.id", "IS NOT NULL", "ASC"
    ]
    random.shuffle(distractors)
    tokens = sql_ans.replace(";", " ;").split()
    pieces = []
    if len(tokens) >= 4:
        k, m = divmod(len(tokens), 4)
        start = 0
        for i in range(4):
            end = start + k + (1 if i < m else 0)
            chunk = " ".join(tokens[start:end]).replace(" ;", ";").strip()
            if chunk:
                pieces.append(chunk)
            start = end
    else:
        pieces = [sql_ans]

    nine_blocks = list(dict.fromkeys(pieces + distractors))
    while len(nine_blocks) < 9:
        nine_blocks.append(f"LIMIT {random.randint(2, 50)};")
    nine_blocks = nine_blocks[:9]

    removable_indices = [i for i, b in enumerate(nine_blocks) if b not in pieces]
    if len(removable_indices) >= 2:
        to_remove = set(random.sample(removable_indices, 2))
    else:
        to_remove = set(random.sample(list(range(len(nine_blocks))), 2))

    remaining_seven = [b for i, b in enumerate(nine_blocks) if i not in to_remove]
    random.shuffle(remaining_seven)
    return remaining_seven

def generate_question_pack(selected_topics, count):
    pool = []
    for t in selected_topics:
        pool.extend(QUESTIONS_BY_TOPIC.get(t, []))
    if not pool:
        pool = ALL_QUESTIONS
    if not pool:
        return []

    if len(pool) >= count:
        chosen = random.sample(pool, count)
    else:
        chosen = [random.choice(pool) for _ in range(count)]

    result = []
    for q in chosen:
        sql_ans = q["sql_answer"]
        clean_q = clean_question_text(q["question"])
        blocks_seven = build_nine_blocks_drop_two(sql_ans)

        raw_words = [w for w in sql_ans.rstrip(";").split() if len(w) >= 2]
        target_word = random.choice(raw_words) if raw_words else sql_ans
        blanked_sql = sql_ans.replace(target_word, "________", 1)
        blank_distractors = ["SELECT", "WHERE", "FROM", "GROUP BY", "ORDER BY", "HAVING", "DISTINCT", "LIMIT", "INNER JOIN", "UPDATE", "DELETE", "VALUES", "COUNT(*)", "AVG(narx)"]
        blank_opts = [target_word] + random.sample([d for d in blank_distractors if d.upper() != target_word.upper()], 3)
        random.shuffle(blank_opts)

        # Bug hunter (ataylab xato qilingan SQL va xato qismi)
        bug_replacements = [
            ("SELECT", "SELEC"), ("FROM", "FORM"), ("WHERE", "WHER"),
            ("GROUP BY", "GROUP"), ("ORDER BY", "ORDER"), ("VALUES", "VALUE"),
            ("UPDATE", "UPDAT"), ("DELETE", "DELET"), ("JOIN", "JION")
        ]
        buggy_sql = sql_ans
        bug_part = "Sintaksis xatosi"
        for orig, broken in bug_replacements:
            if re.search(rf"\b{orig}\b", buggy_sql, flags=re.IGNORECASE):
                buggy_sql = re.sub(rf"\b{orig}\b", broken, buggy_sql, count=1, flags=re.IGNORECASE)
                bug_part = f"'{broken}' (to'g'risi: {orig})"
                break
        if buggy_sql == sql_ans:
            buggy_sql = sql_ans.rstrip(";") + " WHER id = 1;"
            bug_part = "'WHER' (to'g'risi: WHERE)"
        bug_distractors = ["Jadval nomi", "Ustun tipi", "Nuqta-vergul (;)", "Qavslar tartibi", "Alias nomi"]
        bug_opts = [bug_part] + random.sample(bug_distractors, 3)
        random.shuffle(bug_opts)

        # True/False blitz
        is_true_stmt = random.choice([True, False])
        shown_tf_sql = sql_ans if is_true_stmt else q["options"][(q["correct"] + 1) % 4]

        result.append({
            "topic": q["topic"],
            "question": clean_q,
            "options": q["options"],
            "correct": q["correct"],
            "sql_answer": sql_ans,
            "blocks_seven": blocks_seven,
            "blanked_sql": blanked_sql,
            "blank_answer": target_word,
            "blank_options": blank_opts,
            "buggy_sql": buggy_sql,
            "bug_answer": bug_part,
            "bug_options": bug_opts,
            "tf_sql": shown_tf_sql,
            "tf_is_true": is_true_stmt
        })
    return result

@app.route("/api/questions", methods=["POST"])
def api_questions():
    data = request.get_json(force=True)
    selected_topics = data.get("topics") or TOPICS
    try:
        count = int(data.get("count", 10))
    except Exception:
        count = 10
    count = max(1, min(100, count))
    qs = generate_question_pack(selected_topics, count)
    return jsonify({"questions": qs, "total_in_db": len(ALL_QUESTIONS)})

@app.route("/api/add_question", methods=["POST"])
def api_add_question():
    if not session.get("is_teacher"):
        return jsonify({"ok": False, "error": "Ruxsat yo'q! Avval o'qituvchi login va paroli bilan kiring."}), 403

    data = request.get_json(force=True)
    topic = data.get("topic") if data.get("topic") in TOPICS else TOPICS[0]
    question = clean_question_text(data.get("question") or "")
    opts = [
        (data.get("opt_a") or "").strip(),
        (data.get("opt_b") or "").strip(),
        (data.get("opt_c") or "").strip(),
        (data.get("opt_d") or "").strip(),
    ]
    correct = int(data.get("correct", 0))
    if not question or any(not o for o in opts):
        return jsonify({"ok": False, "error": "Savol va barcha 4 ta variantni to'ldiring!"})
    sql_ans = opts[correct]
    line = f"{topic}|{question}|{opts[0]}|{opts[1]}|{opts[2]}|{opts[3]}|{correct}|{sql_ans}\n"
    with open(QUESTIONS_FILE, "a", encoding="utf-8") as f:
        f.write(line)
    q_obj = {"topic": topic, "question": question, "options": opts, "correct": correct, "sql_answer": sql_ans}
    QUESTIONS_BY_TOPIC[topic].append(q_obj)
    ALL_QUESTIONS.append(q_obj)
    return jsonify({"ok": True, "total": len(ALL_QUESTIONS)})

def gen_room_code():
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=6))

@app.route("/api/room/create", methods=["POST"])
def api_room_create():
    if not session.get("is_teacher"):
        return jsonify({"ok": False, "error": "Xona ochish uchun avval o'qituvchi login-paroli bilan kiring!"}), 403

    data = request.get_json(force=True)
    host_name = (data.get("host_name") or "O'qituvchi").strip()[:30] or "O'qituvchi"
    mode = data.get("mode") or "blocks_9_2"
    selected_topics = data.get("topics") or TOPICS
    count = max(1, min(100, int(data.get("count", 10))))
    time_per_q = max(5, min(300, int(data.get("time_per_q", 20))))

    questions_pack = generate_question_pack(selected_topics, count)
    if not questions_pack:
        return jsonify({"ok": False, "error": "Tanlangan mavzularda savollar topilmadi!"})

    conn = get_db()
    cur = conn.cursor()
    code = gen_room_code()
    while cur.execute("SELECT 1 FROM game_rooms WHERE room_code = ?", (code,)).fetchone():
        code = gen_room_code()

    cur.execute(
        "INSERT INTO game_rooms (room_code, host_name, mode, count, time_per_q, questions_json, status) VALUES (?, ?, ?, ?, ?, ?, 'active')",
        (code, host_name, mode, count, time_per_q, json.dumps(questions_pack, ensure_ascii=False))
    )
    conn.commit()
    conn.close()
    return jsonify({
        "ok": True,
        "room_code": code,
        "host_name": host_name,
        "mode": mode,
        "count": count,
        "time_per_q": time_per_q
    })

@app.route("/api/room/close", methods=["POST"])
def api_room_close():
    if not session.get("is_teacher"):
        return jsonify({"ok": False}), 403
    data = request.get_json(force=True)
    code = (data.get("room_code") or "").strip().upper()
    conn = get_db()
    conn.execute("UPDATE game_rooms SET status = 'closed' WHERE room_code = ?", (code,))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})

@app.route("/api/room/join", methods=["POST"])
def api_room_join():
    data = request.get_json(force=True)
    code = (data.get("room_code") or "").strip().upper()
    player_name = (data.get("player_name") or "").strip()[:35]
    if not code or not player_name:
        return jsonify({"ok": False, "error": "Xona kodi va ism-familiyangizni kiriting!"})

    conn = get_db()
    cur = conn.cursor()
    room = cur.execute("SELECT * FROM game_rooms WHERE room_code = ?", (code,)).fetchone()
    if not room:
        conn.close()
        return jsonify({"ok": False, "error": "Bunday xona kodi topilmadi!"})
    if room["status"] != "active":
        conn.close()
        return jsonify({"ok": False, "error": "Bu xona o'qituvchi tomonidan yakunlangan!"})

    existing = cur.execute("SELECT * FROM room_players WHERE room_code = ? AND player_name = ?", (code, player_name)).fetchone()
    if not existing:
        cur.execute(
            "INSERT INTO room_players (room_code, player_name, correct_count, wrong_count, score, total_time_sec, current_q, finished, details_json) VALUES (?, ?, 0, 0, 0, 0, 0, 0, '[]')",
            (code, player_name)
        )
        conn.commit()

    questions_pack = json.loads(room["questions_json"])
    conn.close()
    return jsonify({
        "ok": True,
        "room_code": code,
        "player_name": player_name,
        "mode": room["mode"],
        "count": room["count"],
        "time_per_q": room["time_per_q"],
        "questions": questions_pack
    })

@app.route("/api/room/report", methods=["POST"])
def api_room_report():
    data = request.get_json(force=True)
    code = (data.get("room_code") or "").strip().upper()
    player_name = (data.get("player_name") or "").strip()
    is_correct = bool(data.get("is_correct"))
    spent_sec = max(0, int(data.get("spent_sec", 0)))
    q_text = clean_question_text(data.get("q_text") or "")
    current_q = int(data.get("current_q", 0))
    finished = 1 if data.get("finished") else 0

    if not code or not player_name:
        return jsonify({"ok": False})

    conn = get_db()
    cur = conn.cursor()
    row = cur.execute("SELECT details_json FROM room_players WHERE room_code = ? AND player_name = ?", (code, player_name)).fetchone()
    if not row:
        conn.close()
        return jsonify({"ok": False})

    details = json.loads(row["details_json"] or "[]")
    if q_text:
        details.append({
            "question": q_text,
            "is_correct": is_correct,
            "spent_sec": spent_sec
        })

    if is_correct:
        cur.execute("""
            UPDATE room_players
            SET correct_count = correct_count + 1,
                score = score + 10,
                total_time_sec = total_time_sec + ?,
                current_q = ?,
                finished = CASE WHEN finished = 1 THEN 1 ELSE ? END,
                details_json = ?
            WHERE room_code = ? AND player_name = ?
        """, (spent_sec, current_q, finished, json.dumps(details, ensure_ascii=False), code, player_name))
    else:
        cur.execute("""
            UPDATE room_players
            SET wrong_count = wrong_count + 1,
                total_time_sec = total_time_sec + ?,
                current_q = ?,
                finished = CASE WHEN finished = 1 THEN 1 ELSE ? END,
                details_json = ?
            WHERE room_code = ? AND player_name = ?
        """, (spent_sec, current_q, finished, json.dumps(details, ensure_ascii=False), code, player_name))

    conn.commit()
    conn.close()
    return jsonify({"ok": True})

@app.route("/api/room/stats/<room_code>", methods=["GET"])
def api_room_stats(room_code):
    code = room_code.strip().upper()
    conn = get_db()
    cur = conn.cursor()
    room = cur.execute("SELECT * FROM game_rooms WHERE room_code = ?", (code,)).fetchone()
    if not room:
        conn.close()
        return jsonify({"ok": False, "error": "Xona topilmadi"})

    rows = cur.execute("""
        SELECT player_name, correct_count, wrong_count, score, total_time_sec, current_q, finished, details_json
        FROM room_players
        WHERE room_code = ?
        ORDER BY score DESC, correct_count DESC, total_time_sec ASC, wrong_count ASC, id ASC
    """, (code,)).fetchall()
    conn.close()

    leaderboard = []
    for idx, r in enumerate(rows, 1):
        leaderboard.append({
            "rank": idx,
            "player_name": r["player_name"],
            "correct_count": r["correct_count"],
            "wrong_count": r["wrong_count"],
            "score": r["score"],
            "total_time_sec": r["total_time_sec"],
            "current_q": r["current_q"],
            "finished": bool(r["finished"]),
            "details": json.loads(r["details_json"] or "[]")
        })

    return jsonify({
        "ok": True,
        "room_code": code,
        "status": room["status"],
        "mode": room["mode"],
        "total_questions": room["count"],
        "players_count": len(leaderboard),
        "leaderboard": leaderboard
    })

HTML_TEMPLATE = '''<!DOCTYPE html>
<html lang="uz">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>MySQL Master Studio - Real-Time SQL Platforma</title>
<style>
  :root {
    --bg-main: #060b19;
    --bg-card: #0d152a;
    --bg-panel: #131e3a;
    --bg-input: #091022;
    --border: #1e2d52;
    --primary: #3b82f6;
    --accent: #10b981;
    --danger: #ef4444;
    --warning: #f59e0b;
    --text-main: #f1f5f9;
    --text-muted: #94a3b8;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; }
  body { background: radial-gradient(circle at top right, #0f1c3f, var(--bg-main) 55%); color: var(--text-main); min-height: 100vh; padding-bottom: 40px; }
  .container { max-width: 1380px; margin: 0 auto; padding: 16px; }

  .topbar { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 14px; background: rgba(13, 21, 42, 0.92); backdrop-filter: blur(12px); border: 1px solid var(--border); border-radius: 18px; padding: 14px 20px; margin-bottom: 20px; box-shadow: 0 10px 30px rgba(0,0,0,0.35); }
  .brand { display: flex; align-items: center; gap: 12px; }
  .logo-badge { width: 44px; height: 44px; border-radius: 12px; background: linear-gradient(135deg, #0ea5e9, #2563eb); display: flex; align-items: center; justify-content: center; font-weight: 800; font-size: 16px; color: #fff; box-shadow: 0 4px 15px rgba(14,165,233,0.4); }
  .brand h1 { font-size: 19px; font-weight: 700; letter-spacing: -0.3px; }
  .brand span { font-size: 12px; color: var(--text-muted); display: block; margin-top: 2px; }

  .nav-tabs { display: flex; flex-wrap: wrap; gap: 8px; }
  .nav-btn { background: var(--bg-panel); color: var(--text-muted); border: 1px solid var(--border); padding: 10px 15px; border-radius: 12px; font-size: 13.5px; font-weight: 600; cursor: pointer; transition: all 0.2s ease; display: flex; align-items: center; gap: 6px; }
  .nav-btn:hover { color: #fff; border-color: var(--primary); transform: translateY(-1px); }
  .nav-btn.active { background: linear-gradient(135deg, #2563eb, #1d4ed8); color: #fff; border-color: #3b82f6; box-shadow: 0 4px 15px rgba(37,99,235,0.4); }

  .section { display: none; animation: fadeIn 0.25s ease; }
  .section.active { display: block; }
  @keyframes fadeIn { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: translateY(0); } }

  .card { background: var(--bg-card); border: 1px solid var(--border); border-radius: 18px; padding: 20px; box-shadow: 0 10px 30px rgba(0,0,0,0.25); }
  .card-title { font-size: 18px; font-weight: 700; margin-bottom: 6px; display: flex; align-items: center; gap: 8px; }
  .card-sub { font-size: 13px; color: var(--text-muted); margin-bottom: 16px; }

  .split-layout { display: grid; grid-template-columns: 320px 1fr; gap: 18px; }
  .topic-menu { display: flex; flex-direction: column; gap: 8px; max-height: 75vh; overflow-y: auto; padding-right: 4px; }
  .topic-item { text-align: left; background: var(--bg-panel); border: 1px solid var(--border); color: var(--text-main); padding: 12px 14px; border-radius: 12px; font-size: 13.5px; font-weight: 600; cursor: pointer; transition: 0.2s; }
  .topic-item:hover { border-color: var(--primary); }
  .topic-item.active { background: linear-gradient(135deg, rgba(37,99,235,0.25), rgba(14,165,233,0.15)); border-color: #38bdf8; color: #38bdf8; }
  .code-box { background: #050914; border: 1px solid #1e293b; border-radius: 12px; padding: 14px; font-family: 'Fira Code', Consolas, monospace; font-size: 13.5px; color: #38bdf8; overflow-x: auto; white-space: pre-wrap; margin: 12px 0; line-height: 1.55; }
  .bullet-list { padding-left: 20px; color: #cbd5e1; line-height: 1.7; font-size: 14px; margin: 10px 0; }

  .ide-grid { display: grid; grid-template-columns: 1.35fr 1fr; gap: 18px; }
  textarea.sql-editor { width: 100%; min-height: 200px; background: #050914; color: #38bdf8; border: 1px solid var(--border); border-radius: 14px; padding: 16px; font-family: 'Fira Code', Consolas, monospace; font-size: 14.5px; line-height: 1.6; resize: vertical; outline: none; }
  textarea.sql-editor:focus { border-color: var(--primary); box-shadow: 0 0 0 3px rgba(59,130,246,0.15); }
  .btn { border: none; border-radius: 11px; padding: 11px 18px; font-size: 14px; font-weight: 600; cursor: pointer; transition: 0.2s; display: inline-flex; align-items: center; justify-content: center; gap: 7px; }
  .btn-success { background: linear-gradient(135deg, #10b981, #059669); color: #fff; }
  .btn-success:hover { filter: brightness(1.08); transform: translateY(-1px); }
  .btn-primary { background: linear-gradient(135deg, #3b82f6, #2563eb); color: #fff; }
  .btn-primary:hover { filter: brightness(1.08); transform: translateY(-1px); }
  .btn-warning { background: linear-gradient(135deg, #f59e0b, #d97706); color: #fff; }
  .btn-warning:hover { filter: brightness(1.08); transform: translateY(-1px); }
  .btn-secondary { background: var(--bg-panel); color: var(--text-main); border: 1px solid var(--border); }
  .btn-secondary:hover { border-color: var(--primary); }
  .btn-danger { background: rgba(239,68,68,0.15); color: #f87171; border: 1px solid rgba(239,68,68,0.35); }
  .btn-danger:hover { background: rgba(239,68,68,0.28); }

  .error-banner { background: rgba(239, 68, 68, 0.14); border: 1.5px solid #ef4444; color: #fca5a5; padding: 14px 16px; border-radius: 12px; margin-top: 14px; font-size: 13.5px; line-height: 1.5; }
  .error-banner strong { color: #f87171; display: block; margin-bottom: 4px; font-size: 14px; }
  .success-banner { background: rgba(16, 185, 129, 0.12); border: 1px solid rgba(16, 185, 129, 0.4); color: #6ee7b7; padding: 10px 14px; border-radius: 10px; margin-top: 14px; font-size: 13px; }

  .table-wrap { overflow-x: auto; margin-top: 12px; border: 1px solid var(--border); border-radius: 12px; }
  table.res-table { width: 100%; border-collapse: collapse; font-size: 13.5px; }
  table.res-table th { background: #131f3d; color: #38bdf8; text-align: left; padding: 11px 14px; border-bottom: 1px solid var(--border); font-weight: 600; }
  table.res-table td { padding: 10px 14px; border-bottom: 1px solid rgba(30,45,82,0.6); color: #e2e8f0; }
  table.res-table tr:hover td { background: rgba(59,130,246,0.06); }

  /* Chiroyli stikerli va medalli o'rin nishonlari */
  .rank-pill { display: inline-flex; align-items: center; gap: 6px; padding: 5px 12px; border-radius: 999px; font-weight: 800; font-size: 13px; letter-spacing: 0.2px; }
  .rank-gold { background: linear-gradient(135deg, rgba(250, 204, 21, 0.24), rgba(234, 179, 8, 0.12)); border: 1.5px solid #facc15; color: #fde047; box-shadow: 0 0 14px rgba(250, 204, 21, 0.25); }
  .rank-silver { background: linear-gradient(135deg, rgba(226, 232, 240, 0.22), rgba(148, 163, 184, 0.12)); border: 1.5px solid #cbd5e1; color: #f1f5f9; box-shadow: 0 0 12px rgba(203, 213, 225, 0.2); }
  .rank-bronze { background: linear-gradient(135deg, rgba(251, 146, 60, 0.22), rgba(194, 65, 12, 0.12)); border: 1.5px solid #fb923c; color: #fdba74; box-shadow: 0 0 12px rgba(251, 146, 60, 0.2); }
  .rank-other { background: rgba(56, 189, 248, 0.12); border: 1px solid rgba(56, 189, 248, 0.35); color: #7dd3fc; }

  .input-field, .select-field { background: var(--bg-input); border: 1px solid var(--border); color: var(--text-main); padding: 10px 12px; border-radius: 10px; font-size: 13.5px; outline: none; width: 100%; }
  .input-field:focus, .select-field:focus { border-color: var(--primary); }
  .col-builder-row { display: grid; grid-template-columns: 1.4fr 1.1fr auto auto; gap: 8px; align-items: center; margin-bottom: 8px; background: var(--bg-panel); padding: 8px; border-radius: 10px; border: 1px solid var(--border); }
  .user-table-card { background: var(--bg-panel); border: 1px solid var(--border); border-radius: 12px; padding: 12px; margin-bottom: 10px; }

  .config-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 16px; }
  .topics-checkbox-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 10px; margin-top: 10px; }
  .topic-chk { display: flex; align-items: center; gap: 9px; background: var(--bg-panel); border: 1px solid var(--border); padding: 10px 12px; border-radius: 11px; cursor: pointer; font-size: 13px; transition: 0.2s; }
  .topic-chk:hover { border-color: var(--primary); }
  .topic-chk input { width: 16px; height: 16px; accent-color: var(--primary); }

  .timer-pill { background: rgba(245, 158, 11, 0.14); border: 1.5px solid #f59e0b; color: #fbbf24; font-weight: 800; font-size: 18px; padding: 8px 16px; border-radius: 12px; font-variant-numeric: tabular-nums; }
  .timer-pill.danger { background: rgba(239, 68, 68, 0.2); border-color: #ef4444; color: #f87171; animation: pulse 0.8s infinite; }
  @keyframes pulse { 50% { opacity: 0.6; } }

  .question-box { background: linear-gradient(145deg, #0f1a36, #0a1124); border: 1px solid #263966; border-radius: 16px; padding: 22px; margin: 16px 0; }
  .q-topic-tag { display: inline-block; background: rgba(56, 189, 248, 0.14); color: #38bdf8; font-size: 12px; font-weight: 700; padding: 4px 10px; border-radius: 8px; margin-bottom: 10px; }
  .q-text { font-size: 18px; font-weight: 700; line-height: 1.5; color: #fff; }

  .options-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-top: 16px; }
  .opt-btn { text-align: left; background: var(--bg-panel); border: 1.5px solid var(--border); color: var(--text-main); padding: 15px 18px; border-radius: 13px; font-size: 14.5px; font-weight: 600; cursor: pointer; transition: 0.2s; font-family: 'Fira Code', Consolas, monospace; }
  .opt-btn:hover { border-color: #38bdf8; background: #182649; transform: translateY(-1px); }
  .opt-btn.correct { background: rgba(16, 185, 129, 0.2) !important; border-color: #10b981 !important; color: #6ee7b7 !important; }
  .opt-btn.wrong { background: rgba(239, 68, 68, 0.2) !important; border-color: #ef4444 !important; color: #fca5a5 !important; }

  .drop-zone { min-height: 64px; border: 2px dashed #334155; background: #070d1d; border-radius: 14px; padding: 14px; display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin: 14px 0; }
  .blocks-pool { display: flex; flex-wrap: wrap; gap: 10px; margin: 14px 0; }
  .sql-chip { background: linear-gradient(135deg, #1e293b, #0f172a); border: 1.5px solid #38bdf8; color: #e0f2fe; padding: 11px 16px; border-radius: 11px; font-family: 'Fira Code', Consolas, monospace; font-size: 14px; font-weight: 600; cursor: pointer; transition: 0.15s; user-select: none; }
  .sql-chip:hover { transform: translateY(-2px); box-shadow: 0 5px 15px rgba(56,189,248,0.25); }
  .sql-chip.selected { background: #2563eb; border-color: #60a5fa; color: #fff; }

  .games-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 16px; }
  .game-card { background: linear-gradient(160deg, #101b36, #0b1224); border: 1px solid var(--border); border-radius: 16px; padding: 20px; transition: 0.25s; display: flex; flex-direction: column; justify-content: space-between; }
  .game-card:hover { border-color: #38bdf8; transform: translateY(-3px); box-shadow: 0 12px 28px rgba(0,0,0,0.4); }
  .game-icon { font-size: 30px; margin-bottom: 10px; }

  .room-bar { background: linear-gradient(135deg, rgba(37,99,235,0.16), rgba(16,185,129,0.12)); border: 1px solid #2b4c7e; border-radius: 16px; padding: 18px 20px; margin-bottom: 18px; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 14px; }
  .live-badge { display: inline-flex; align-items: center; gap: 6px; background: rgba(16,185,129,0.18); color: #6ee7b7; border: 1px solid rgba(16,185,129,0.45); padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 700; }
  .live-dot { width: 8px; height: 8px; border-radius: 50%; background: #10b981; animation: pulse 1s infinite; }

  .modal-backdrop { position: fixed; inset: 0; background: rgba(2, 6, 23, 0.82); backdrop-filter: blur(6px); display: none; align-items: center; justify-content: center; z-index: 999; padding: 16px; }
  .modal-backdrop.open { display: flex; }
  .modal-box { background: var(--bg-card); border: 1px solid #2e4375; border-radius: 20px; max-width: 780px; width: 100%; max-height: 90vh; overflow-y: auto; padding: 24px; box-shadow: 0 25px 60px rgba(0,0,0,0.65); }

  @media (max-width: 960px) {
    .split-layout, .ide-grid { grid-template-columns: 1fr; }
    .topic-menu { max-height: 240px; }
  }
  @media (max-width: 640px) {
    .config-grid, .options-grid { grid-template-columns: 1fr; }
    .topbar { padding: 12px; }
    .nav-btn { padding: 8px 11px; font-size: 12.5px; }
    .q-text { font-size: 16px; }
    .col-builder-row { grid-template-columns: 1fr 1fr; }
  }
</style>
</head>
<body>
<div class="container">
  <header class="topbar">
    <div class="brand">
      <div class="logo-badge">SQL</div>
      <div>
        <h1>MySQL Master Studio</h1>
        <span id="dbCounter">{{ total_questions }} ta Savol | 12 Mavzu | 9 O'yin & Real-Time</span>
      </div>
    </div>
    <nav class="nav-tabs">
      <button class="nav-btn active" onclick="switchTab('darslar', this)">📚 Darslar (0-Pro)</button>
      <button class="nav-btn" onclick="switchTab('qollanma', this)">📖 To'liq Qo'llanma</button>
      <button class="nav-btn" onclick="switchTab('ide', this)">💻 SQL IDE</button>
      <button class="nav-btn" onclick="switchTab('testlar', this)">📝 Blokli Testlar</button>
      <button class="nav-btn" onclick="switchTab('oyinlar', this)">🎮 O'yinlar & Xona</button>
      <button class="nav-btn" onclick="switchTab('qoshish', this)">🔐 O'qituvchi / Savol</button>
    </nav>
  </header>

  <section id="sec-darslar" class="section active">
    <div class="split-layout">
      <div class="card">
        <div class="card-title">📚 Bosqichma-bosqich Darslar</div>
        <div class="card-sub">Mavzuni tanlang va o'rganing</div>
        <div class="topic-menu" id="darslarMenu"></div>
      </div>
      <div class="card" id="darslarContent"></div>
    </div>
  </section>

  <section id="sec-qollanma" class="section">
    <div class="split-layout">
      <div class="card">
        <div class="card-title">📖 SQL To'liq Qo'llanma</div>
        <div class="card-sub">Har bir bo'limni bosib to'liq ma'lumot oling</div>
        <div class="topic-menu" id="qollanmaMenu"></div>
      </div>
      <div class="card" id="qollanmaContent"></div>
    </div>
  </section>

  <section id="sec-ide" class="section">
    <div class="ide-grid">
      <div class="card">
        <div class="card-title">💻 SQL Kod Yozish Oynasi</div>
        <div class="card-sub">O'zingiz yaratgan jadvallar ustida xohlagancha SQL kod yozib sinab ko'ring</div>
        <textarea id="sqlEditor" class="sql-editor" placeholder="Masalan:
INSERT INTO talabalar (ism, yosh) VALUES ('Ali', 20);
SELECT * FROM talabalar;"></textarea>
        <div style="display:flex; gap:10px; flex-wrap:wrap; margin-top:12px;">
          <button class="btn btn-success" onclick="runSQL()">▶ Kodni Bajarish (Run SQL)</button>
          <button class="btn btn-secondary" onclick="document.getElementById('sqlEditor').value=''; document.getElementById('sqlOutput').innerHTML='';">🧹 Tozalash</button>
        </div>
        <div id="sqlOutput"></div>
      </div>

      <div class="card">
        <div class="card-title">🛠️ Jadval Yaratish (Table Builder)</div>
        <div class="card-sub">Jadval nomi, ustun va tipini tanlab o'z jadvalingizni yarating</div>
        <div style="margin-bottom:10px;">
          <input type="text" id="newTableName" class="input-field" placeholder="Jadval nomi (masalan: talabalar)">
        </div>
        <div id="columnsContainer"></div>
        <div style="display:flex; gap:8px; flex-wrap:wrap; margin:10px 0 16px;">
          <button class="btn btn-secondary" onclick="addColumnRow()">➕ Ustun Qo'shish</button>
          <button class="btn btn-primary" onclick="createCustomTable()">✅ Jadvalni Yaratish</button>
        </div>
        <div id="builderMsg"></div>

        <hr style="border-color: var(--border); margin: 16px 0;">
        <div class="card-title" style="font-size:16px;">🗂️ Sizning Jadvallaringiz</div>
        <div id="userTablesList" style="margin-top:10px; max-height:340px; overflow-y:auto;"></div>
      </div>
    </div>
  </section>

  <section id="sec-testlar" class="section">
    <div id="testSetupCard" class="card">
      <div class="card-title">📝 Shaxsiy Test Konstruktori</div>
      <div class="card-sub">Mavzularni, savollar sonini (1-100) va 1 ta savol uchun ajratiladigan vaqtni tanlang</div>
      <div class="config-grid">
        <div>
          <label style="font-size:13px; color:var(--text-muted); display:block; margin-bottom:6px;">Savollar soni (1 dan 100 gacha):</label>
          <input type="number" id="testCount" class="input-field" min="1" max="100" value="15">
        </div>
        <div>
          <label style="font-size:13px; color:var(--text-muted); display:block; margin-bottom:6px;">1 ta savol uchun vaqt (soniyada):</label>
          <select id="testTimePerQ" class="select-field">
            <option value="10">10 soniya (Tezkor)</option>
            <option value="15">15 soniya</option>
            <option value="20" selected>20 soniya</option>
            <option value="30">30 soniya</option>
            <option value="45">45 soniya</option>
            <option value="60">60 soniya (1 daqiqa)</option>
          </select>
        </div>
      </div>
      <div style="display:flex; justify-content:space-between; align-items:center; margin-top:10px;">
        <span style="font-size:13.5px; font-weight:600;">Qaysi mavzulardan test tushsin?</span>
        <div style="display:flex; gap:8px;">
          <button class="btn btn-secondary" style="padding:6px 10px; font-size:12px;" onclick="toggleAllCheckboxes('testTopicChk', true)">Barchasi</button>
          <button class="btn btn-secondary" style="padding:6px 10px; font-size:12px;" onclick="toggleAllCheckboxes('testTopicChk', false)">Tozalash</button>
        </div>
      </div>
      <div class="topics-checkbox-grid" id="testTopicsGrid"></div>
      <button class="btn btn-primary" style="width:100%; margin-top:18px; padding:14px; font-size:15px;" onclick="startBlockTest()">🚀 Testni Boshlash</button>
    </div>

    <div id="testActiveCard" class="card" style="display:none;">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
        <div>
          <span id="testProgressText" style="font-weight:700; color:#38bdf8; font-size:15px;">Jarayon</span>
          <div style="height:6px; width:220px; background:#1e293b; border-radius:6px; margin-top:6px; overflow:hidden;">
            <div id="testProgressBar" style="height:100%; width:10%; background:#3b82f6; transition:0.3s;"></div>
          </div>
        </div>
        <div style="display:flex; align-items:center; gap:12px;">
          <div id="testTimer" class="timer-pill">00:20</div>
          <button class="btn btn-danger" onclick="finishBlockTest()">Yakunlash</button>
        </div>
      </div>

      <div class="question-box">
        <div id="testQTopic" class="q-topic-tag">Mavzu</div>
        <div id="testQText" class="q-text">Savol matni</div>
        <div id="testOptions" class="options-grid"></div>
        <div id="testFeedback" style="margin-top:14px;"></div>
      </div>
    </div>

    <div id="testResultCard" class="card" style="display:none; text-align:center;">
      <h2 style="font-size:24px; margin-bottom:10px;">📊 Test Yakunlandi!</h2>
      <p id="testSummaryText" style="font-size:16px; color:#cbd5e1; margin-bottom:20px;"></p>
      <button class="btn btn-primary" onclick="resetBlockTest()">🔄 Yangi Test Tuzish</button>
    </div>
  </section>

  <section id="sec-oyinlar" class="section">
    <div class="room-bar">
      <div>
        <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
          <strong style="font-size:16px; color:#38bdf8;">🌐 Talabalar Uchun Real-Time Xonaga Kirish</strong>
          <span class="live-badge"><span class="live-dot"></span> JONLI REYTING</span>
        </div>
        <div style="font-size:13px; color:#cbd5e1; margin-top:4px;">
          O'qituvchi bergan xona kodi va ism-familiyangizni kiriting. O'qituvchi xona ochish uchun <b>"🔐 O'qituvchi / Savol"</b> bo'limidan foydalanadi.
        </div>
      </div>
      <div style="display:flex; flex-wrap:wrap; gap:8px; align-items:center;">
        <input type="text" id="roomPlayerName" class="input-field" style="width:190px;" placeholder="Ism-familiyangiz...">
        <input type="text" id="joinRoomCodeInput" class="input-field" style="width:135px; text-transform:uppercase;" placeholder="XONA KODI">
        <button class="btn btn-success" onclick="joinExistingRoom()">🚪 Xonaga Kirish</button>
      </div>
    </div>

    <div id="gamesHub">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:14px; flex-wrap:wrap; gap:8px;">
        <h2 style="font-size:18px; color:#fff;">🎮 9 Ta Interaktiv SQL O'yin (Yakka mashq yoki O'qituvchi xonasi uchun)</h2>
      </div>
      <div class="games-grid" id="gamesCardsGrid"></div>
    </div>

    <div id="activeGameArena" class="card" style="display:none;">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
        <button class="btn btn-secondary" onclick="exitGame()">← O'yinlarga Qaytish</button>
        <div style="text-align:center;">
          <h3 id="gameActiveTitle" style="font-size:18px; color:#38bdf8;">O'yin</h3>
          <span id="gameActiveProgress" style="font-size:13px; color:#fbbf24;"></span>
        </div>
        <div id="gameTimer" class="timer-pill">00:15</div>
      </div>

      <div class="question-box">
        <div id="gameQTopic" class="q-topic-tag">Mavzu</div>
        <div id="gameQText" class="q-text">Topshiriq</div>
        <div id="gameDynamicBody" style="margin-top:16px;"></div>
        <div id="gameFeedback" style="margin-top:14px;"></div>
      </div>
    </div>
  </section>

  <section id="sec-qoshish" class="section">
    <div id="teacherLoginCard" class="card" style="max-width:460px; margin:20px auto;">
      <div class="card-title">🔐 O'qituvchi Tizimga Kirishi</div>
      <div class="card-sub">Savol qo'shish va Real-Time xona ochib talabalar statistikasini kuzatish uchun login va parolni kiriting</div>
      <div style="display:flex; flex-direction:column; gap:12px;">
        <input type="text" id="teacherLoginInput" class="input-field" placeholder="Login (standart: admin)">
        <input type="password" id="teacherPassInput" class="input-field" placeholder="Parol (standart: 12345)">
        <button class="btn btn-primary" onclick="teacherLogin()">🔓 Kirish</button>
        <div id="teacherLoginMsg"></div>
      </div>
    </div>

    <div id="teacherDashboard" style="display:none;">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:16px;">
        <div style="display:flex; align-items:center; gap:10px;">
          <span style="font-size:22px;">👨‍🏫</span>
          <div>
            <h2 style="font-size:19px; color:#38bdf8;">O'qituvchi Boshqaruv Paneli</h2>
            <span style="font-size:12.5px; color:var(--text-muted);">9 ta o'yindan xona ochish, jonli reytingni kuzatish va bazaga savol qo'shish</span>
          </div>
        </div>
        <button class="btn btn-danger" onclick="teacherLogout()">🚪 Chiqish</button>
      </div>

      <div class="split-layout">
        <div class="card">
          <div class="card-title">➕ Bazaga Yangi Savol Qo'shish</div>
          <div class="card-sub">Faqat o'qituvchi ruxsati bilan ishlaydi</div>
          <div style="display:flex; flex-direction:column; gap:11px;">
            <select id="addTopic" class="select-field"></select>
            <input type="text" id="addQText" class="input-field" placeholder="Savol matnini kiriting (raqamsiz)...">
            <input type="text" id="addOptA" class="input-field" placeholder="A variant (SQL kod)">
            <input type="text" id="addOptB" class="input-field" placeholder="B variant (SQL kod)">
            <input type="text" id="addOptC" class="input-field" placeholder="C variant (SQL kod)">
            <input type="text" id="addOptD" class="input-field" placeholder="D variant (SQL kod)">
            <select id="addCorrect" class="select-field">
              <option value="0">To'g'ri javob: A variant</option>
              <option value="1">To'g'ri javob: B variant</option>
              <option value="2">To'g'ri javob: C variant</option>
              <option value="3">To'g'ri javob: D variant</option>
            </select>
            <button class="btn btn-success" onclick="submitNewQuestion()">💾 Savolni Saqlash</button>
            <div id="addQMsg"></div>
          </div>
        </div>

        <div class="card">
          <div class="card-title">🌐 9 Ta O'yindan Real-Time Xona Ochish</div>
          <div class="card-sub">O'yin turini, savollar sonini va vaqtni tanlang — xona kodi avtomatik yaratiladi</div>

          <div class="config-grid">
            <div>
              <label style="font-size:12.5px; color:var(--text-muted); display:block; margin-bottom:5px;">O'yin turini tanlang (9 tadan biri):</label>
              <select id="teacherGameModeSelect" class="select-field"></select>
            </div>
            <div>
              <label style="font-size:12.5px; color:var(--text-muted); display:block; margin-bottom:5px;">Savollar soni (1-100) va Vaqt (soniya):</label>
              <div style="display:grid; grid-template-columns:1fr 1fr; gap:8px;">
                <input type="number" id="teacherRoomCount" class="input-field" min="1" max="100" value="10" title="Savollar soni">
                <input type="number" id="teacherRoomTime" class="input-field" min="5" max="300" value="20" title="1 savol uchun soniya">
              </div>
            </div>
          </div>

          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
            <span style="font-size:13px; font-weight:600;">Mavzularni tanlang:</span>
            <div style="display:flex; gap:6px;">
              <button class="btn btn-secondary" style="padding:4px 9px; font-size:11.5px;" onclick="toggleAllCheckboxes('teacherTopicChk', true)">Barchasi</button>
              <button class="btn btn-secondary" style="padding:4px 9px; font-size:11.5px;" onclick="toggleAllCheckboxes('teacherTopicChk', false)">Tozalash</button>
            </div>
          </div>
          <div class="topics-checkbox-grid" id="teacherTopicsGrid" style="max-height:170px; overflow-y:auto; margin-bottom:14px;"></div>

          <div style="display:flex; gap:10px; flex-wrap:wrap; align-items:center;">
            <button class="btn btn-success" onclick="createTeacherRoom()">🚀 Yangi Xona Ochish</button>
            <button id="closeTeacherRoomBtn" class="btn btn-danger" style="display:none;" onclick="closeTeacherRoom()">⛔ Xonani Yakunlash</button>
          </div>

          <div id="teacherRoomBanner" style="display:none; margin-top:16px; background:#091022; border:1.5px solid #2563eb; border-radius:14px; padding:16px;">
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:12px;">
              <div>
                <span style="font-size:12.5px; color:#94a3b8;">Talabalar kirishi uchun XONA KODI:</span>
                <div id="teacherRoomCodeDisplay" style="font-size:28px; font-weight:900; color:#fbbf24; letter-spacing:3px;">------</div>
              </div>
              <div style="text-align:right;">
                <span class="live-badge"><span class="live-dot"></span> REAL-TIME STATISTIKA</span>
                <div id="teacherRoomSummary" style="font-size:12.5px; color:#cbd5e1; margin-top:6px;"></div>
              </div>
            </div>

            <div id="teacherStatsTableWrap"></div>
          </div>
        </div>
      </div>
    </div>
  </section>
</div>

<div id="gameSetupModal" class="modal-backdrop">
  <div class="modal-box">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:14px;">
      <h2 id="modalGameTitle" style="font-size:20px; color:#38bdf8;">⚙️ Yakka Mashq Sozlamalari</h2>
      <button class="btn btn-secondary" style="padding:6px 12px;" onclick="closeGameSetup()">✕</button>
    </div>
    <div class="config-grid">
      <div>
        <label style="font-size:13px; color:var(--text-muted); display:block; margin-bottom:6px;">Savollar soni (1 dan 100 gacha):</label>
        <input type="number" id="gameCountInput" class="input-field" min="1" max="100" value="10">
      </div>
      <div>
        <label style="font-size:13px; color:var(--text-muted); display:block; margin-bottom:6px;">1 ta savol uchun vaqt (soniya):</label>
        <input type="number" id="gameTimeInput" class="input-field" min="5" max="300" value="20">
      </div>
    </div>
    <div style="display:flex; justify-content:space-between; align-items:center; margin-top:10px;">
      <span style="font-size:13.5px; font-weight:600;">Mavzularni tanlang:</span>
      <div style="display:flex; gap:8px;">
        <button class="btn btn-secondary" style="padding:5px 10px; font-size:12px;" onclick="toggleAllCheckboxes('gameTopicChk', true)">Barchasi</button>
        <button class="btn btn-secondary" style="padding:5px 10px; font-size:12px;" onclick="toggleAllCheckboxes('gameTopicChk', false)">Tozalash</button>
      </div>
    </div>
    <div class="topics-checkbox-grid" id="gameTopicsGrid"></div>
    <div style="display:flex; gap:10px; justify-content:flex-end; margin-top:20px;">
      <button class="btn btn-secondary" onclick="closeGameSetup()">Bekor qilish</button>
      <button class="btn btn-primary" onclick="launchSoloGame()">▶ Boshlash</button>
    </div>
  </div>
</div>

<div id="playerDetailModal" class="modal-backdrop">
  <div class="modal-box">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
      <h3 id="detailModalTitle" style="font-size:18px; color:#38bdf8;">Talaba natijalari</h3>
      <button class="btn btn-secondary" style="padding:5px 11px;" onclick="document.getElementById('playerDetailModal').classList.remove('open')">✕</button>
    </div>
    <div id="detailModalBody"></div>
  </div>
</div>

<script>
const TOPICS = {{ topics | tojson }};
const LESSONS = {{ lessons | tojson }};
const GAME_MODES = {{ game_modes | tojson }};

function formatRankBadge(rank) {
  if (rank === 1) return `<span class="rank-pill rank-gold">🥇 1-o'rin</span>`;
  if (rank === 2) return `<span class="rank-pill rank-silver">🥈 2-o'rin</span>`;
  if (rank === 3) return `<span class="rank-pill rank-bronze">🥉 3-o'rin</span>`;
  if (rank === 4) return `<span class="rank-pill rank-other">🏅 4-o'rin</span>`;
  if (rank === 5) return `<span class="rank-pill rank-other">🎖️ 5-o'rin</span>`;
  return `<span class="rank-pill rank-other">⭐ ${rank}-o'rin</span>`;
}

function formatDuration(sec) {
  const s = Math.max(0, parseInt(sec) || 0);
  const m = Math.floor(s / 60);
  const rem = s % 60;
  return `${String(m).padStart(2, '0')}:${String(rem).padStart(2, '0')}`;
}

function stripQuestionNumber(qText) {
  return (qText || '').replace(/^(?:savol\s*)?#?\d+\s*[\.\)\:\-\]]\s*/i, '').trim();
}

function switchTab(tabId, btn) {
  document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));
  document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
  document.getElementById('sec-' + tabId).classList.add('active');
  if (btn) btn.classList.add('active');
  if (tabId === 'ide') loadUserTables();
  if (tabId === 'qoshish') checkTeacherAuth();
}

function initMenus() {
  const dMenu = document.getElementById('darslarMenu');
  const qMenu = document.getElementById('qollanmaMenu');
  const testGrid = document.getElementById('testTopicsGrid');
  const gameGrid = document.getElementById('gameTopicsGrid');
  const teacherGrid = document.getElementById('teacherTopicsGrid');
  const addSel = document.getElementById('addTopic');
  const teacherModeSel = document.getElementById('teacherGameModeSelect');
  const gamesCardsGrid = document.getElementById('gamesCardsGrid');

  GAME_MODES.forEach((gm, idx) => {
    teacherModeSel.innerHTML += `<option value="${gm.id}">${gm.icon} ${gm.title}</option>`;
    gamesCardsGrid.innerHTML += `
      <div class="game-card">
        <div>
          <div class="game-icon">${gm.icon}</div>
          <div class="card-title">${gm.title}</div>
          <div class="card-sub">${gm.desc}</div>
        </div>
        <button class="btn btn-primary" onclick="openGameSetup('${gm.id}')">⚙️ Yakka Mashq</button>
      </div>
    `;
  });

  TOPICS.forEach((t, idx) => {
    const b1 = document.createElement('button');
    b1.className = 'topic-item' + (idx === 0 ? ' active' : '');
    b1.textContent = t;
    b1.onclick = () => selectLesson('darslar', t, b1);
    dMenu.appendChild(b1);

    const b2 = document.createElement('button');
    b2.className = 'topic-item' + (idx === 0 ? ' active' : '');
    b2.textContent = t;
    b2.onclick = () => selectLesson('qollanma', t, b2);
    qMenu.appendChild(b2);

    testGrid.innerHTML += `<label class="topic-chk"><input type="checkbox" class="testTopicChk" value="${t}" checked><span>${t}</span></label>`;
    gameGrid.innerHTML += `<label class="topic-chk"><input type="checkbox" class="gameTopicChk" value="${t}" checked><span>${t}</span></label>`;
    teacherGrid.innerHTML += `<label class="topic-chk"><input type="checkbox" class="teacherTopicChk" value="${t}" checked><span>${t}</span></label>`;
    addSel.innerHTML += `<option value="${t}">${t}</option>`;
  });

  renderLessonContent('darslarContent', TOPICS[0], false);
  renderLessonContent('qollanmaContent', TOPICS[0], true);
}

function selectLesson(sectionType, topic, btn) {
  const menuId = sectionType === 'darslar' ? 'darslarMenu' : 'qollanmaMenu';
  const contentId = sectionType === 'darslar' ? 'darslarContent' : 'qollanmaContent';
  document.querySelectorAll('#' + menuId + ' .topic-item').forEach(el => el.classList.remove('active'));
  btn.classList.add('active');
  renderLessonContent(contentId, topic, sectionType === 'qollanma');
}

function renderLessonContent(containerId, topic, isFullGuide) {
  const data = LESSONS[topic];
  if (!data) return;
  const pts = data.points.map(p => `<li>${p}</li>`).join('');
  document.getElementById(containerId).innerHTML = `
    <div class="q-topic-tag">${isFullGuide ? "To'liq Qo'llanma Bo'limi" : "Interaktiv Dars"}</div>
    <h2 style="font-size:22px; margin-bottom:10px; color:#fff;">${data.title}</h2>
    <p style="color:#cbd5e1; line-height:1.65; font-size:14.5px; margin-bottom:14px;">${data.desc}</p>
    <h4 style="color:#38bdf8; margin-top:14px;">📌 Asosiy Sintaksis:</h4>
    <div class="code-box">${data.syntax}</div>
    <h4 style="color:#38bdf8; margin-top:14px;">💡 Muhim Qoidalar va Tushuntirishlar:</h4>
    <ul class="bullet-list">${pts}</ul>
    <h4 style="color:#10b981; margin-top:14px;">✅ Amaliy Misol (SQL IDE da sinab ko'ring):</h4>
    <div class="code-box" style="color:#6ee7b7;">${data.example}</div>
    <button class="btn btn-primary" style="margin-top:10px;" onclick="tryInIDE(\`${data.example.replace(/`/g, '')}\`)">💻 SQL IDE da Ochish</button>
  `;
}

function tryInIDE(sql) {
  document.getElementById('sqlEditor').value = sql;
  const ideBtn = document.querySelectorAll('.nav-btn')[2];
  switchTab('ide', ideBtn);
}

function addColumnRow(defaultName = '', defaultType = 'TEXT', isPk = false) {
  const container = document.getElementById('columnsContainer');
  const row = document.createElement('div');
  row.className = 'col-builder-row';
  row.innerHTML = `
    <input type="text" class="input-field col-name" placeholder="Ustun nomi (masalan: ism)" value="${defaultName}">
    <select class="select-field col-type">
      <option value="INTEGER" ${defaultType === 'INTEGER' ? 'selected' : ''}>INTEGER (Son)</option>
      <option value="TEXT" ${defaultType === 'TEXT' ? 'selected' : ''}>TEXT (Matn)</option>
      <option value="REAL" ${defaultType === 'REAL' ? 'selected' : ''}>REAL (Kasr)</option>
      <option value="NUMERIC" ${defaultType === 'NUMERIC' ? 'selected' : ''}>NUMERIC</option>
    </select>
    <label style="font-size:12px; display:flex; align-items:center; gap:4px; white-space:nowrap;">
      <input type="checkbox" class="col-pk" ${isPk ? 'checked' : ''}> PK
    </label>
    <button class="btn btn-danger" style="padding:7px 10px;" onclick="this.parentElement.remove()">✕</button>
  `;
  container.appendChild(row);
}

async function createCustomTable() {
  const tableName = document.getElementById('newTableName').value.trim();
  const rows = document.querySelectorAll('#columnsContainer .col-builder-row');
  const cols = [];
  rows.forEach(r => {
    const name = r.querySelector('.col-name').value.trim();
    const type = r.querySelector('.col-type').value;
    const pk = r.querySelector('.col-pk').checked;
    if (name) cols.push({ name, type, pk, ai: pk && type === 'INTEGER' });
  });

  const res = await fetch('/api/create_table', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ table_name: tableName, columns: cols })
  });
  const data = await res.json();
  const msg = document.getElementById('builderMsg');
  if (!data.ok) {
    msg.innerHTML = `<div class="error-banner"><strong>❌ Xatolik:</strong>${data.error}</div>`;
  } else {
    msg.innerHTML = `<div class="success-banner">✅ <b>${tableName}</b> jadvali muvaffaqiyatli yaratildi!</div>`;
    document.getElementById('newTableName').value = '';
    renderUserTables(data.tables);
  }
}

async function loadUserTables() {
  const res = await fetch('/api/tables');
  const data = await res.json();
  renderUserTables(data.tables);
}

function renderUserTables(tables) {
  const box = document.getElementById('userTablesList');
  if (!tables || tables.length === 0) {
    box.innerHTML = `<div style="color:var(--text-muted); font-size:13px;">Hali jadval yaratilmagan.</div>`;
    return;
  }
  box.innerHTML = tables.map(t => `
    <div class="user-table-card">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
        <strong style="color:#38bdf8; font-size:14.5px;">📋 ${t.name} <span style="color:#94a3b8; font-weight:400; font-size:12px;">(${t.count} qator)</span></strong>
        <div style="display:flex; gap:6px;">
          <button class="btn btn-secondary" style="padding:4px 9px; font-size:12px;" onclick="insertSelectQuery('${t.name}')">SELECT *</button>
          <button class="btn btn-danger" style="padding:4px 9px; font-size:12px;" onclick="dropUserTable('${t.name}')">O'chirish</button>
        </div>
      </div>
      <div style="font-size:12.5px; color:#cbd5e1; font-family:monospace;">
        ${t.columns.map(c => `${c.pk ? '🔑 ' : '• '}${c.name} <span style="color:#64748b;">(${c.type})</span>`).join('  |  ')}
      </div>
    </div>
  `).join('');
}

function insertSelectQuery(tName) {
  document.getElementById('sqlEditor').value = `SELECT * FROM ${tName};`;
  runSQL();
}

async function dropUserTable(tName) {
  const res = await fetch('/api/drop_table', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ table_name: tName })
  });
  const data = await res.json();
  if (data.ok) renderUserTables(data.tables);
}

async function runSQL() {
  const sql = document.getElementById('sqlEditor').value;
  const out = document.getElementById('sqlOutput');
  const res = await fetch('/api/run_sql', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ sql })
  });
  const data = await res.json();
  if (!data.ok) {
    out.innerHTML = `
      <div class="error-banner">
        <strong>❌ Xatolik aniqlandi:</strong>
        <div>${data.error}</div>
        ${data.bad_statement ? `<div style="margin-top:6px; font-family:monospace; background:rgba(0,0,0,0.35); padding:8px; border-radius:8px; color:#fecaca;">${data.bad_statement}</div>` : ''}
      </div>
    `;
    return;
  }
  renderUserTables(data.tables);
  if (data.headers && data.headers.length > 0) {
    const ths = data.headers.map(h => `<th>${h}</th>`).join('');
    const trs = data.rows.length
      ? data.rows.map(r => `<tr>${r.map(v => `<td>${v === null ? '<i style="color:#64748b">NULL</i>' : v}</td>`).join('')}</tr>`).join('')
      : `<tr><td colspan="${data.headers.length}" style="text-align:center; color:#94a3b8;">Jadval bo'sh (0 ta qator topildi)</td></tr>`;
    out.innerHTML = `
      <div class="success-banner">✅ Natija: <b>${data.rows.length} ta qator</b> chiqarildi</div>
      <div class="table-wrap"><table class="res-table"><thead><tr>${ths}</tr></thead><tbody>${trs}</tbody></table></div>
    `;
  } else {
    out.innerHTML = `<div class="success-banner">✅ So'rov muvaffaqiyatli bajarildi! (${data.executed} ta buyruq, ${data.affected} ta qatorga ta'sir qildi)</div>`;
  }
}

function toggleAllCheckboxes(cls, state) {
  document.querySelectorAll('.' + cls).forEach(cb => cb.checked = state);
}

/* ================= BLOKLI TESTLAR ================= */
let testQuestions = [];
let testIdx = 0;
let testCorrectCount = 0;
let testTimePerQ = 20;
let testRemaining = 20;
let testInterval = null;
let testLocked = false;

async function startBlockTest() {
  const topics = Array.from(document.querySelectorAll('.testTopicChk:checked')).map(c => c.value);
  let count = parseInt(document.getElementById('testCount').value) || 10;
  count = Math.max(1, Math.min(100, count));
  document.getElementById('testCount').value = count;
  testTimePerQ = parseInt(document.getElementById('testTimePerQ').value) || 20;

  const res = await fetch('/api/questions', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ topics, count })
  });
  const data = await res.json();
  testQuestions = data.questions;
  testIdx = 0;
  testCorrectCount = 0;

  document.getElementById('testSetupCard').style.display = 'none';
  document.getElementById('testResultCard').style.display = 'none';
  document.getElementById('testActiveCard').style.display = 'block';
  renderTestQuestion();
}

function renderTestQuestion() {
  clearInterval(testInterval);
  if (testIdx >= testQuestions.length) {
    finishBlockTest();
    return;
  }
  testLocked = false;
  const q = testQuestions[testIdx];
  document.getElementById('testProgressText').textContent = `Jarayon: ${testIdx + 1} / ${testQuestions.length}`;
  document.getElementById('testProgressBar').style.width = `${((testIdx + 1) / testQuestions.length) * 100}%`;
  document.getElementById('testQTopic').textContent = q.topic;
  document.getElementById('testQText').textContent = stripQuestionNumber(q.question);
  document.getElementById('testFeedback').innerHTML = '';

  const letters = ['A', 'B', 'C', 'D'];
  document.getElementById('testOptions').innerHTML = q.options.map((opt, i) => `
    <button class="opt-btn" onclick="answerTestOption(${i}, this)"><b>${letters[i]})</b> ${opt}</button>
  `).join('');

  testRemaining = testTimePerQ;
  updateTimerDisplay('testTimer', testRemaining);
  testInterval = setInterval(() => {
    testRemaining--;
    updateTimerDisplay('testTimer', testRemaining);
    if (testRemaining <= 0) {
      clearInterval(testInterval);
      handleTestTimeout();
    }
  }, 1000);
}

function answerTestOption(chosenIdx, btn) {
  if (testLocked) return;
  testLocked = true;
  clearInterval(testInterval);
  const q = testQuestions[testIdx];
  const btns = document.querySelectorAll('#testOptions .opt-btn');
  btns[q.correct].classList.add('correct');

  if (chosenIdx === q.correct) {
    testCorrectCount++;
    document.getElementById('testFeedback').innerHTML = `<div class="success-banner">✅ To'g'ri!</div>`;
  } else {
    btn.classList.add('wrong');
    document.getElementById('testFeedback').innerHTML = `<div class="error-banner"><strong>❌ Noto'g'ri!</strong>To'g'ri javob: <code>${q.options[q.correct]}</code></div>`;
  }
  setTimeout(() => { testIdx++; renderTestQuestion(); }, 1100);
}

function handleTestTimeout() {
  if (testLocked) return;
  testLocked = true;
  const q = testQuestions[testIdx];
  const btns = document.querySelectorAll('#testOptions .opt-btn');
  if (btns[q.correct]) btns[q.correct].classList.add('correct');
  document.getElementById('testFeedback').innerHTML = `<div class="error-banner"><strong>⏰ Vaqt tugadi!</strong>To'g'ri javob: <code>${q.options[q.correct]}</code></div>`;
  setTimeout(() => { testIdx++; renderTestQuestion(); }, 1500);
}

function finishBlockTest() {
  clearInterval(testInterval);
  document.getElementById('testActiveCard').style.display = 'none';
  document.getElementById('testResultCard').style.display = 'block';
  const pct = testQuestions.length ? Math.round((testCorrectCount / testQuestions.length) * 100) : 0;
  document.getElementById('testSummaryText').innerHTML = `Jami <b>${testQuestions.length}</b> ta savoldan <b>${testCorrectCount}</b> tasiga to'g'ri javob berdingiz (<b>${pct}%</b>).`;
}

function resetBlockTest() {
  document.getElementById('testResultCard').style.display = 'none';
  document.getElementById('testSetupCard').style.display = 'block';
}

/* ================= O'QITUVCHI LOGIN VA XONA STATISTIKASI ================= */
let activeTeacherRoomCode = null;
let teacherStatsTimer = null;
let latestLeaderboardCache = [];

async function checkTeacherAuth() {
  const res = await fetch('/api/teacher/status');
  const data = await res.json();
  if (data.authenticated) {
    document.getElementById('teacherLoginCard').style.display = 'none';
    document.getElementById('teacherDashboard').style.display = 'block';
  } else {
    document.getElementById('teacherLoginCard').style.display = 'block';
    document.getElementById('teacherDashboard').style.display = 'none';
  }
}

async function teacherLogin() {
  const login = document.getElementById('teacherLoginInput').value;
  const password = document.getElementById('teacherPassInput').value;
  const res = await fetch('/api/teacher/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ login, password })
  });
  const data = await res.json();
  if (!data.ok) {
    document.getElementById('teacherLoginMsg').innerHTML = `<div class="error-banner">${data.error}</div>`;
  } else {
    document.getElementById('teacherLoginMsg').innerHTML = '';
    checkTeacherAuth();
  }
}

async function teacherLogout() {
  await fetch('/api/teacher/logout', { method: 'POST' });
  clearInterval(teacherStatsTimer);
  checkTeacherAuth();
}

async function createTeacherRoom() {
  const mode = document.getElementById('teacherGameModeSelect').value;
  const count = Math.max(1, Math.min(100, parseInt(document.getElementById('teacherRoomCount').value) || 10));
  const time_per_q = Math.max(5, Math.min(300, parseInt(document.getElementById('teacherRoomTime').value) || 20));
  const topics = Array.from(document.querySelectorAll('.teacherTopicChk:checked')).map(c => c.value);

  const res = await fetch('/api/room/create', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ mode, count, time_per_q, topics })
  });
  const data = await res.json();
  if (!data.ok) {
    alert(data.error || "Xona ochishda xatolik");
    return;
  }
  activeTeacherRoomCode = data.room_code;
  document.getElementById('teacherRoomBanner').style.display = 'block';
  document.getElementById('closeTeacherRoomBtn').style.display = 'inline-flex';
  document.getElementById('teacherRoomCodeDisplay').textContent = activeTeacherRoomCode;

  clearInterval(teacherStatsTimer);
  pollTeacherRoomStats();
  teacherStatsTimer = setInterval(pollTeacherRoomStats, 1500);
}

async function closeTeacherRoom() {
  if (!activeTeacherRoomCode) return;
  await fetch('/api/room/close', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ room_code: activeTeacherRoomCode })
  });
  document.getElementById('closeTeacherRoomBtn').style.display = 'none';
  pollTeacherRoomStats();
}

async function pollTeacherRoomStats() {
  if (!activeTeacherRoomCode) return;
  try {
    const res = await fetch(`/api/room/stats/${activeTeacherRoomCode}`);
    const data = await res.json();
    if (!data.ok) return;
    latestLeaderboardCache = data.leaderboard || [];
    const modeInfo = GAME_MODES.find(m => m.id === data.mode);
    document.getElementById('teacherRoomSummary').innerHTML =
      `O'yin: <b>${modeInfo ? modeInfo.title : data.mode}</b> | Ishtirokchilar: <b>${data.players_count} ta</b> | Holat: <b>${data.status === 'active' ? 'Faol 🟢' : 'Yakunlangan 🔴'}</b>`;

    if (!latestLeaderboardCache.length) {
      document.getElementById('teacherStatsTableWrap').innerHTML =
        `<div style="color:#94a3b8; font-size:13px; padding:10px;">Talabalar <b>${activeTeacherRoomCode}</b> kodi orqali kirishi kutilmoqda...</div>`;
      return;
    }

    const rowsHtml = latestLeaderboardCache.map((p, idx) => `
      <tr>
        <td>${formatRankBadge(p.rank)}</td>
        <td><b>${p.player_name}</b></td>
        <td><b>${Math.min(p.current_q, data.total_questions)} / ${data.total_questions}</b></td>
        <td style="color:#6ee7b7; font-weight:700;">✅ ${p.correct_count}</td>
        <td style="color:#fca5a5; font-weight:700;">❌ ${p.wrong_count}</td>
        <td style="color:#fbbf24; font-weight:700;">⏱️ ${formatDuration(p.total_time_sec)}</td>
        <td style="color:#38bdf8; font-weight:800;">${p.score} ball</td>
        <td>
          ${p.finished ? '<span style="color:#10b981; font-weight:600;">Yakunladi</span>' : '<span style="color:#38bdf8;">Ishlamoqda...</span>'}
          <button class="btn btn-secondary" style="padding:4px 8px; font-size:11.5px; margin-left:6px;" onclick="showPlayerDetails(${idx})">Tahlil</button>
        </td>
      </tr>
    `).join('');

    document.getElementById('teacherStatsTableWrap').innerHTML = `
      <div class="table-wrap" style="margin-top:0;">
        <table class="res-table">
          <thead>
            <tr>
              <th>O'rin</th>
              <th>Talaba</th>
              <th>Ishladi</th>
              <th>To'g'ri</th>
              <th>Noto'g'ri</th>
              <th>Sarflangan vaqt</th>
              <th>Ball</th>
              <th>Holat</th>
            </tr>
          </thead>
          <tbody>${rowsHtml}</tbody>
        </table>
      </div>
    `;
  } catch (e) {}
}

function showPlayerDetails(idx) {
  const p = latestLeaderboardCache[idx];
  if (!p) return;
  document.getElementById('detailModalTitle').innerHTML = `${formatRankBadge(p.rank)} — ${p.player_name}`;
  if (!p.details || !p.details.length) {
    document.getElementById('detailModalBody').innerHTML = `<p style="color:#94a3b8;">Hali javob yuborilmagan.</p>`;
  } else {
    document.getElementById('detailModalBody').innerHTML = p.details.map(d => `
      <div style="background:#091022; border:1px solid ${d.is_correct ? '#10b981' : '#ef4444'}; border-radius:10px; padding:10px 12px; margin-bottom:8px;">
        <div style="display:flex; justify-content:space-between; font-size:12.5px; margin-bottom:4px;">
          <span style="color:${d.is_correct ? '#6ee7b7' : '#fca5a5'}; font-weight:700;">${d.is_correct ? "✅ To'g'ri" : "❌ Noto'g'ri"}</span>
          <span style="color:#fbbf24;">⏱️ ${d.spent_sec} soniya sarfladi</span>
        </div>
        <div style="font-size:13.5px; color:#f1f5f9;">${stripQuestionNumber(d.question)}</div>
      </div>
    `).join('');
  }
  document.getElementById('playerDetailModal').classList.add('open');
}

/* ================= TALABA VA YAKKA O'YIN MANTIQI (9 O'YIN) ================= */
let currentGameMode = 'blocks_9_2';
let gameQuestions = [];
let gameIdx = 0;
let gameCorrect = 0;
let gameWrong = 0;
let gameTotalSpentSec = 0;
let questionStartTimeMs = 0;
let gameTimePerQ = 20;
let gameRemaining = 20;
let gameInterval = null;
let gameLocked = false;
let selectedBlocks = [];
let selectedFillBlock = null;

let joinedRoomCode = null;
let joinedPlayerName = null;

function openGameSetup(mode) {
  currentGameMode = mode;
  const info = GAME_MODES.find(m => m.id === mode);
  document.getElementById('modalGameTitle').textContent = `⚙️ ${info ? info.title : "O'yin"}`;
  document.getElementById('gameSetupModal').classList.add('open');
}

function closeGameSetup() {
  document.getElementById('gameSetupModal').classList.remove('open');
}

async function launchSoloGame() {
  const topics = Array.from(document.querySelectorAll('.gameTopicChk:checked')).map(c => c.value);
  let count = Math.max(1, Math.min(100, parseInt(document.getElementById('gameCountInput').value) || 10));
  gameTimePerQ = Math.max(5, Math.min(300, parseInt(document.getElementById('gameTimeInput').value) || 20));
  closeGameSetup();

  const res = await fetch('/api/questions', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ topics, count })
  });
  const data = await res.json();
  joinedRoomCode = null;
  joinedPlayerName = null;
  startArenaWithQuestions(data.questions);
}

async function joinExistingRoom() {
  const code = (document.getElementById('joinRoomCodeInput').value || '').trim().toUpperCase();
  const pName = (document.getElementById('roomPlayerName').value || '').trim();
  if (!code || !pName) {
    alert("Ism-familiyangiz va xona kodini kiriting!");
    return;
  }
  const res = await fetch('/api/room/join', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ room_code: code, player_name: pName })
  });
  const data = await res.json();
  if (!data.ok) {
    alert(data.error || "Xonaga kirishda xatolik");
    return;
  }
  joinedRoomCode = data.room_code;
  joinedPlayerName = data.player_name;
  currentGameMode = data.mode;
  gameTimePerQ = data.time_per_q;
  startArenaWithQuestions(data.questions);
}

function startArenaWithQuestions(qs) {
  gameQuestions = qs || [];
  gameIdx = 0;
  gameCorrect = 0;
  gameWrong = 0;
  gameTotalSpentSec = 0;

  const info = GAME_MODES.find(m => m.id === currentGameMode);
  document.getElementById('gamesHub').style.display = 'none';
  document.getElementById('activeGameArena').style.display = 'block';
  document.getElementById('gameActiveTitle').textContent = info ? `${info.icon} ${info.title}` : "SQL O'yin";
  renderGameStep();
}

function exitGame() {
  clearInterval(gameInterval);
  document.getElementById('activeGameArena').style.display = 'none';
  document.getElementById('gamesHub').style.display = 'block';
}

function getSpentSecondsForCurrentQ() {
  const diff = Math.round((Date.now() - questionStartTimeMs) / 1000);
  return Math.max(1, Math.min(gameTimePerQ, diff));
}

async function sendRoomProgress(isCorrect, qText, isFinished) {
  const spent = getSpentSecondsForCurrentQ();
  gameTotalSpentSec += spent;
  if (!joinedRoomCode || !joinedPlayerName) return;
  try {
    await fetch('/api/room/report', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        room_code: joinedRoomCode,
        player_name: joinedPlayerName,
        is_correct: isCorrect,
        spent_sec: spent,
        q_text: stripQuestionNumber(qText),
        current_q: gameIdx + 1,
        finished: isFinished
      })
    });
  } catch (e) {}
}

async function renderGameStep() {
  clearInterval(gameInterval);
  if (gameIdx >= gameQuestions.length) {
    const pct = gameQuestions.length ? Math.round((gameCorrect / gameQuestions.length) * 100) : 0;
    let rankBanner = '';
    if (joinedRoomCode) {
      try {
        const sRes = await fetch(`/api/room/stats/${joinedRoomCode}`);
        const sData = await sRes.json();
        if (sData.ok) {
          const me = sData.leaderboard.find(x => x.player_name === joinedPlayerName);
          if (me) {
            rankBanner = `<div style="margin:12px 0;">Sizning natijangiz: ${formatRankBadge(me.rank)}</div>`;
          }
        }
      } catch (e) {}
    }
    document.getElementById('gameDynamicBody').innerHTML = `
      <div style="text-align:center; padding:20px;">
        <h2 style="font-size:24px; color:#10b981; margin-bottom:10px;">🏆 O'yin Yakunlandi!</h2>
        ${rankBanner}
        <p style="font-size:16px; color:#e2e8f0; margin-bottom:18px;">
          To'g'ri: <b>${gameCorrect}</b> | Noto'g'ri: <b>${gameWrong}</b> | Sarflangan vaqt: <b>${formatDuration(gameTotalSpentSec)}</b> (${pct}%)
        </p>
        <button class="btn btn-primary" onclick="exitGame()">← Bosh Menyuga Qaytish</button>
      </div>
    `;
    document.getElementById('gameFeedback').innerHTML = '';
    return;
  }

  gameLocked = false;
  selectedBlocks = [];
  selectedFillBlock = null;
  questionStartTimeMs = Date.now();

  const q = gameQuestions[gameIdx];
  const cleanQ = stripQuestionNumber(q.question);
  document.getElementById('gameActiveProgress').textContent = `Jarayon: ${gameIdx + 1} / ${gameQuestions.length}`;
  document.getElementById('gameQTopic').textContent = q.topic;
  document.getElementById('gameFeedback').innerHTML = '';

  const body = document.getElementById('gameDynamicBody');
  const letters = ['A', 'B', 'C', 'D'];

  if (currentGameMode === 'blocks_9_2') {
    document.getElementById('gameQText').textContent = `${cleanQ} (9 blokdan 2 tasi olib tashlangan — 7 blokdan tering)`;
    body.innerHTML = `
      <div style="font-size:13px; color:#94a3b8;">Pastdagi 7 ta blokdan keraklisini ketma-ket bosing:</div>
      <div id="blockDropZone" class="drop-zone"></div>
      <div id="blockPoolZone" class="blocks-pool"></div>
      <div style="display:flex; gap:10px; flex-wrap:wrap; margin-top:12px;">
        <button class="btn btn-success" onclick="checkBlocksOrder()">✅ Tekshirish</button>
        <button class="btn btn-secondary" onclick="resetBlocksSelection()">🧹 Tozalash</button>
      </div>
    `;
    renderBlocksUI();
  } else if (currentGameMode === 'fill_blocks') {
    document.getElementById('gameQText').textContent = `${cleanQ} — Bo'sh joyga mos blokni tanlang:`;
    body.innerHTML = `
      <div class="code-box" style="font-size:17px; color:#fbbf24;">${q.blanked_sql}</div>
      <div id="fillBlocksPool" class="blocks-pool">
        ${q.blank_options.map(blk => `<div class="sql-chip" onclick="selectFillBlock('${blk.replace(/'/g, "\\'")}', this)">${blk}</div>`).join('')}
      </div>
      <button class="btn btn-success" style="margin-top:12px;" onclick="checkFillBlock()">✅ Tekshirish</button>
    `;
  } else if (currentGameMode === 'bug_hunter') {
    document.getElementById('gameQText').textContent = "Quyidagi SQL so'rovda qayerda sintaksis xatosi bor?";
    body.innerHTML = `
      <div class="code-box" style="font-size:16px; color:#fca5a5; border-color:#ef4444;">${q.buggy_sql}</div>
      <div class="options-grid" id="gameOptionsGrid">
        ${q.bug_options.map((opt, i) => `<button class="opt-btn" onclick="checkCustomTextOption('${opt.replace(/'/g, "\\'")}', '${q.bug_answer.replace(/'/g, "\\'")}', this)"><b>${letters[i]})</b> ${opt}</button>`).join('')}
      </div>
    `;
  } else if (currentGameMode === 'true_false') {
    document.getElementById('gameQText').textContent = `Ushbu topshiriq uchun quyidagi SQL kod TO'G'RIMI? — "${cleanQ}"`;
    body.innerHTML = `
      <div class="code-box" style="font-size:16px;">${q.tf_sql}</div>
      <div class="options-grid" id="gameOptionsGrid">
        <button class="opt-btn" onclick="checkTrueFalseOption(true, this)">✅ TO'G'RI</button>
        <button class="opt-btn" onclick="checkTrueFalseOption(false, this)">❌ NOTO'G'RI</button>
      </div>
    `;
  } else if (currentGameMode === 'write_sql') {
    document.getElementById('gameQText').textContent = cleanQ;
    body.innerHTML = `
      <textarea id="studentSqlInput" class="sql-editor" style="min-height:110px;" placeholder="SQL buyruqni bu yerga yozing..."></textarea>
      <button class="btn btn-success" style="margin-top:12px;" onclick="checkWrittenSql()">✅ Kodni Tekshirish</button>
    `;
  } else {
    document.getElementById('gameQText').textContent = cleanQ;
    body.innerHTML = `
      <div id="gameOptionsGrid" class="options-grid">
        ${q.options.map((opt, i) => `<button class="opt-btn" onclick="checkGameOption(${i}, this)"><b>${letters[i]})</b> ${opt}</button>`).join('')}
      </div>
    `;
  }

  gameRemaining = gameTimePerQ;
  updateTimerDisplay('gameTimer', gameRemaining);
  gameInterval = setInterval(() => {
    gameRemaining--;
    updateTimerDisplay('gameTimer', gameRemaining);
    if (gameRemaining <= 0) {
      clearInterval(gameInterval);
      handleGameTimeout();
    }
  }, 1000);
}

function renderBlocksUI() {
  const q = gameQuestions[gameIdx];
  const drop = document.getElementById('blockDropZone');
  const pool = document.getElementById('blockPoolZone');
  drop.innerHTML = selectedBlocks.length
    ? selectedBlocks.map((b, idx) => `<div class="sql-chip selected" onclick="removeBlockFromDrop(${idx})">${b.text}</div>`).join('')
    : `<span style="color:#64748b; font-size:13px;">Pastdagi 7 ta blokni bosing...</span>`;

  pool.innerHTML = q.blocks_seven.map((txt, origIdx) => {
    const used = selectedBlocks.some(s => s.origIdx === origIdx);
    return used ? '' : `<div class="sql-chip" onclick="addBlockToDrop(${origIdx}, '${txt.replace(/'/g, "\\'")}')">${txt}</div>`;
  }).join('');
}

function addBlockToDrop(origIdx, text) { if (!gameLocked) { selectedBlocks.push({ origIdx, text }); renderBlocksUI(); } }
function removeBlockFromDrop(dropIdx) { if (!gameLocked) { selectedBlocks.splice(dropIdx, 1); renderBlocksUI(); } }
function resetBlocksSelection() { if (!gameLocked) { selectedBlocks = []; renderBlocksUI(); } }

function checkBlocksOrder() {
  if (gameLocked) return;
  const q = gameQuestions[gameIdx];
  const userBuilt = selectedBlocks.map(b => b.text).join(' ').replace(/\s+/g, ' ').trim();
  const target = q.sql_answer.replace(/\s+/g, ' ').trim();
  if (userBuilt === target) {
    gameLocked = true;
    clearInterval(gameInterval);
    gameCorrect++;
    sendRoomProgress(true, q.question, (gameIdx + 1) >= gameQuestions.length);
    document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">✅ To'g'ri terildi!</div>`;
    setTimeout(() => { gameIdx++; renderGameStep(); }, 950);
  } else {
    document.getElementById('gameFeedback').innerHTML = `<div class="error-banner"><strong>❌ Tartib noto'g'ri!</strong>Qayta urinib ko'ring.</div>`;
  }
}

function selectFillBlock(val, el) {
  if (gameLocked) return;
  selectedFillBlock = val;
  document.querySelectorAll('#fillBlocksPool .sql-chip').forEach(c => c.classList.remove('selected'));
  el.classList.add('selected');
}

function checkFillBlock() {
  if (gameLocked || !selectedFillBlock) return;
  gameLocked = true;
  clearInterval(gameInterval);
  const q = gameQuestions[gameIdx];
  const isOk = selectedFillBlock.trim() === q.blank_answer.trim();
  if (isOk) {
    gameCorrect++;
    document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">✅ To'g'ri!</div>`;
  } else {
    gameWrong++;
    document.getElementById('gameFeedback').innerHTML = `<div class="error-banner"><strong>❌ Noto'g'ri!</strong>To'g'risi: <code>${q.blank_answer}</code></div>`;
  }
  sendRoomProgress(isOk, q.question, (gameIdx + 1) >= gameQuestions.length);
  setTimeout(() => { gameIdx++; renderGameStep(); }, 1100);
}

function checkGameOption(chosenIdx, btn) {
  if (gameLocked) return;
  gameLocked = true;
  clearInterval(gameInterval);
  const q = gameQuestions[gameIdx];
  const btns = document.querySelectorAll('#gameOptionsGrid .opt-btn');
  btns[q.correct].classList.add('correct');
  const isOk = chosenIdx === q.correct;
  if (isOk) {
    gameCorrect++;
    document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">✅ To'g'ri!</div>`;
  } else {
    gameWrong++;
    btn.classList.add('wrong');
    document.getElementById('gameFeedback').innerHTML = `<div class="error-banner"><strong>❌ Noto'g'ri!</strong>To'g'ri javob: <code>${q.options[q.correct]}</code></div>`;
  }
  sendRoomProgress(isOk, q.question, (gameIdx + 1) >= gameQuestions.length);
  setTimeout(() => { gameIdx++; renderGameStep(); }, 1100);
}

function checkCustomTextOption(chosen, answer, btn) {
  if (gameLocked) return;
  gameLocked = true;
  clearInterval(gameInterval);
  const q = gameQuestions[gameIdx];
  const isOk = chosen.trim() === answer.trim();
  if (isOk) {
    gameCorrect++;
    btn.classList.add('correct');
    document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">✅ Xatoni topdingiz!</div>`;
  } else {
    gameWrong++;
    btn.classList.add('wrong');
    document.getElementById('gameFeedback').innerHTML = `<div class="error-banner"><strong>❌ Noto'g'ri!</strong>Asl xato: <code>${answer}</code></div>`;
  }
  sendRoomProgress(isOk, q.question, (gameIdx + 1) >= gameQuestions.length);
  setTimeout(() => { gameIdx++; renderGameStep(); }, 1200);
}

function checkTrueFalseOption(userBool, btn) {
  if (gameLocked) return;
  gameLocked = true;
  clearInterval(gameInterval);
  const q = gameQuestions[gameIdx];
  const isOk = userBool === Boolean(q.tf_is_true);
  if (isOk) {
    gameCorrect++;
    btn.classList.add('correct');
    document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">✅ To'g'ri!</div>`;
  } else {
    gameWrong++;
    btn.classList.add('wrong');
    document.getElementById('gameFeedback').innerHTML = `<div class="error-banner"><strong>❌ Xato!</strong>To'g'ri SQL: <code>${q.sql_answer}</code></div>`;
  }
  sendRoomProgress(isOk, q.question, (gameIdx + 1) >= gameQuestions.length);
  setTimeout(() => { gameIdx++; renderGameStep(); }, 1200);
}

function checkWrittenSql() {
  if (gameLocked) return;
  gameLocked = true;
  clearInterval(gameInterval);
  const q = gameQuestions[gameIdx];
  const norm = s => s.replace(/;/g, '').replace(/\s+/g, ' ').trim().toUpperCase();
  const userVal = norm(document.getElementById('studentSqlInput').value || '');
  const targetVal = norm(q.sql_answer);
  const isOk = userVal === targetVal;
  if (isOk) {
    gameCorrect++;
    document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">✅ Ajoyib! SQL kod to'g'ri yozildi.</div>`;
  } else {
    gameWrong++;
    document.getElementById('gameFeedback').innerHTML = `<div class="error-banner"><strong>❌ Farq bor!</strong>Kutilgan kod: <code>${q.sql_answer}</code></div>`;
  }
  sendRoomProgress(isOk, q.question, (gameIdx + 1) >= gameQuestions.length);
  setTimeout(() => { gameIdx++; renderGameStep(); }, 1300);
}

function handleGameTimeout() {
  if (gameLocked) return;
  gameLocked = true;
  gameWrong++;
  const q = gameQuestions[gameIdx];
  sendRoomProgress(false, q.question, (gameIdx + 1) >= gameQuestions.length);
  document.getElementById('gameFeedback').innerHTML = `<div class="error-banner"><strong>⏰ Vaqt tugadi!</strong>To'g'ri javob: <code>${q.sql_answer}</code></div>`;
  setTimeout(() => { gameIdx++; renderGameStep(); }, 1500);
}

function updateTimerDisplay(elId, sec) {
  const el = document.getElementById(elId);
  const m = String(Math.floor(Math.max(0, sec) / 60)).padStart(2, '0');
  const s = String(Math.max(0, sec) % 60).padStart(2, '0');
  el.textContent = `${m}:${s}`;
  if (sec <= 5) el.classList.add('danger');
  else el.classList.remove('danger');
}

async function submitNewQuestion() {
  const payload = {
    topic: document.getElementById('addTopic').value,
    question: document.getElementById('addQText').value,
    opt_a: document.getElementById('addOptA').value,
    opt_b: document.getElementById('addOptB').value,
    opt_c: document.getElementById('addOptC').value,
    opt_d: document.getElementById('addOptD').value,
    correct: parseInt(document.getElementById('addCorrect').value)
  };
  const res = await fetch('/api/add_question', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  const data = await res.json();
  const msg = document.getElementById('addQMsg');
  if (!data.ok) {
    msg.innerHTML = `<div class="error-banner"><strong>❌ Xato:</strong>${data.error}</div>`;
  } else {
    msg.innerHTML = `<div class="success-banner">✅ Savol bazaga qo'shildi! Jami savollar: ${data.total}</div>`;
    document.getElementById('dbCounter').textContent = `${data.total} ta Savol | 12 Mavzu | 9 O'yin & Real-Time`;
    ['addQText', 'addOptA', 'addOptB', 'addOptC', 'addOptD'].forEach(id => document.getElementById(id).value = '');
  }
}

initMenus();
addColumnRow('id', 'INTEGER', true);
addColumnRow('ism', 'TEXT', false);
addColumnRow('ball', 'INTEGER', false);
loadUserTables();
</script>
</body>
</html>
'''

@app.route("/")
def index():
    return render_template_string(
        HTML_TEMPLATE,
        topics=TOPICS,
        lessons=LESSONS_DATA,
        game_modes=GAME_MODES,
        total_questions=f"{len(ALL_QUESTIONS):,}".replace(",", " ")
    )

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
