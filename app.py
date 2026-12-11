import os
import sqlite3
import random
import re
from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get("DATA_DIR", BASE_DIR)
os.makedirs(DATA_DIR, exist_ok=True)

DB_PATH = os.path.join(DATA_DIR, "sql_studio_user.db")
QUESTIONS_FILE = os.path.join(DATA_DIR, "savollar.txt")
if not os.path.exists(QUESTIONS_FILE) and os.path.exists(os.path.join(BASE_DIR, "savollar.txt")):
    QUESTIONS_FILE = os.path.join(BASE_DIR, "savollar.txt")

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
                        "question": parts[1],
                        "options": [parts[2], parts[3], parts[4], parts[5]],
                        "correct": int(parts[6]),
                        "sql_answer": parts[7]
                    }
                    if parts[0] in QUESTIONS_BY_TOPIC:
                        QUESTIONS_BY_TOPIC[parts[0]].append(q_obj)
                    ALL_QUESTIONS.append(q_obj)

load_questions()

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def get_user_tables():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name;")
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

@app.route("/api/questions", methods=["POST"])
def api_questions():
    data = request.get_json(force=True)
    selected_topics = data.get("topics") or TOPICS
    try:
        count = int(data.get("count", 10))
    except Exception:
        count = 10
    count = max(1, min(100, count))

    pool = []
    for t in selected_topics:
        pool.extend(QUESTIONS_BY_TOPIC.get(t, []))
    if not pool:
        pool = ALL_QUESTIONS

    if not pool:
        return jsonify({"questions": [], "total_in_db": 0})

    if len(pool) >= count:
        chosen = random.sample(pool, count)
    else:
        chosen = [random.choice(pool) for _ in range(count)]

    result = []
    for q in chosen:
        sql_ans = q["sql_answer"]
        tokens = sql_ans.replace(";", " ;").split()
        if len(tokens) >= 4:
            k, m = divmod(len(tokens), 4)
            blocks = []
            start = 0
            for i in range(4):
                end = start + k + (1 if i < m else 0)
                chunk = " ".join(tokens[start:end]).replace(" ;", ";")
                blocks.append(chunk)
                start = end
        else:
            distractors = ["SELECT *", "WHERE id = 1", "ORDER BY id DESC", "GROUP BY id", "LIMIT 10;", "FROM jadval"]
            blocks = [sql_ans] + random.sample([d for d in distractors if d != sql_ans], 3)

        raw_words = [w for w in sql_ans.rstrip(";").split() if len(w) >= 2]
        target_word = random.choice(raw_words) if raw_words else sql_ans
        blanked_sql = sql_ans.replace(target_word, "________", 1)
        blank_distractors = ["SELECT", "WHERE", "FROM", "GROUP BY", "ORDER BY", "HAVING", "DISTINCT", "LIMIT", "INNER JOIN", "UPDATE", "DELETE", "VALUES", "COUNT(*)", "AVG(narx)"]
        blank_opts = [target_word] + random.sample([d for d in blank_distractors if d.upper() != target_word.upper()], 3)
        random.shuffle(blank_opts)

        result.append({
            "topic": q["topic"],
            "question": q["question"],
            "options": q["options"],
            "correct": q["correct"],
            "sql_answer": sql_ans,
            "blocks_correct": blocks,
            "blocks_shuffled": random.sample(blocks, len(blocks)),
            "blanked_sql": blanked_sql,
            "blank_answer": target_word,
            "blank_options": blank_opts
        })

    return jsonify({"questions": result, "total_in_db": len(ALL_QUESTIONS)})

@app.route("/api/add_question", methods=["POST"])
def api_add_question():
    data = request.get_json(force=True)
    topic = data.get("topic") if data.get("topic") in TOPICS else TOPICS[0]
    question = (data.get("question") or "").strip()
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

HTML_TEMPLATE = '''<!DOCTYPE html>
<html lang="uz">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>MySQL Master Studio - Professional SQL Platforma</title>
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
  .container { max-width: 1320px; margin: 0 auto; padding: 16px; }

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

  .games-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(290px, 1fr)); gap: 16px; }
  .game-card { background: linear-gradient(160deg, #101b36, #0b1224); border: 1px solid var(--border); border-radius: 16px; padding: 20px; transition: 0.25s; display: flex; flex-direction: column; justify-content: space-between; }
  .game-card:hover { border-color: #38bdf8; transform: translateY(-3px); box-shadow: 0 12px 28px rgba(0,0,0,0.4); }
  .game-icon { font-size: 30px; margin-bottom: 10px; }

  .modal-backdrop { position: fixed; inset: 0; background: rgba(2, 6, 23, 0.82); backdrop-filter: blur(6px); display: none; align-items: center; justify-content: center; z-index: 999; padding: 16px; }
  .modal-backdrop.open { display: flex; }
  .modal-box { background: var(--bg-card); border: 1px solid #2e4375; border-radius: 20px; max-width: 760px; width: 100%; max-height: 90vh; overflow-y: auto; padding: 24px; box-shadow: 0 25px 60px rgba(0,0,0,0.65); }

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
        <span id="dbCounter">{{ total_questions }} ta Savol | 12 Mavzu | Interaktiv IDE</span>
      </div>
    </div>
    <nav class="nav-tabs">
      <button class="nav-btn active" onclick="switchTab('darslar', this)">📚 Darslar (0-Pro)</button>
      <button class="nav-btn" onclick="switchTab('qollanma', this)">📖 To'liq Qo'llanma</button>
      <button class="nav-btn" onclick="switchTab('ide', this)">💻 SQL IDE</button>
      <button class="nav-btn" onclick="switchTab('testlar', this)">📝 Blokli Testlar</button>
      <button class="nav-btn" onclick="switchTab('oyinlar', this)">🎮 O'yinlar</button>
      <button class="nav-btn" onclick="switchTab('qoshish', this)">➕ Savol Qo'shish</button>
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
          <span id="testProgressText" style="font-weight:700; color:#38bdf8; font-size:15px;">Savol 1 / 15</span>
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
    <div id="gamesHub" class="games-grid">
      <div class="game-card">
        <div>
          <div class="game-icon">🧱</div>
          <div class="card-title">1-O'yin: SQL Bloklarni Terish</div>
          <div class="card-sub">4 ta SQL kod blokini to'g'ri ketma-ketlikda tering. To'g'ri terilsa avtomatik keyingi savolga o'tadi!</div>
        </div>
        <button class="btn btn-primary" onclick="openGameSetup('blocks')">⚙️ Sozlash va Boshlash</button>
      </div>

      <div class="game-card">
        <div>
          <div class="game-icon">🧩</div>
          <div class="card-title">2-O'yin: Bo'sh Joyni To'ldirish (4 Blok)</div>
          <div class="card-sub">SQL so'rovdagi tushirib qoldirilgan joyga 4 ta blokdan mosini tanlab qo'ying va tekshiring.</div>
        </div>
        <button class="btn btn-primary" onclick="openGameSetup('fill_blocks')">⚙️ Sozlash va Boshlash</button>
      </div>

      <div class="game-card">
        <div>
          <div class="game-icon">⚡</div>
          <div class="card-title">3-O'yin: Tezkor SQL Sprint</div>
          <div class="card-sub">Har bir savol uchun belgilangan soniyalar ichida to'g'ri SQL so'rovni toping.</div>
        </div>
        <button class="btn btn-primary" onclick="openGameSetup('sprint')">⚙️ Sozlash va Boshlash</button>
      </div>

      <div class="game-card">
        <div>
          <div class="game-icon">🎯</div>
          <div class="card-title">4-O'yin: To'g'ri Sintaksisni Topish</div>
          <div class="card-sub">Variantlar orasidan sintaktik jihatdan to'g'ri tuzilgan SQL buyruqni ajratib oling.</div>
        </div>
        <button class="btn btn-primary" onclick="openGameSetup('syntax_hunter')">⚙️ Sozlash va Boshlash</button>
      </div>
    </div>

    <div id="activeGameArena" class="card" style="display:none;">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
        <button class="btn btn-secondary" onclick="exitGame()">← O'yinlarga Qaytish</button>
        <div style="text-align:center;">
          <h3 id="gameActiveTitle" style="font-size:18px; color:#38bdf8;">O'yin</h3>
          <span id="gameActiveProgress" style="font-size:13px; color:#fbbf24;">Savol 1 / 10</span>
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
    <div class="card" style="max-width:720px; margin:0 auto;">
      <div class="card-title">➕ Bazaga Yangi SQL Savol Qo'shish</div>
      <div class="card-sub">Qo'shilgan savol darhol savollar.txt bazasiga yoziladi</div>
      <div style="display:flex; flex-direction:column; gap:12px;">
        <select id="addTopic" class="select-field"></select>
        <input type="text" id="addQText" class="input-field" placeholder="Savol matnini kiriting...">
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
  </section>
</div>

<div id="gameSetupModal" class="modal-backdrop">
  <div class="modal-box">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:14px;">
      <h2 id="modalGameTitle" style="font-size:20px; color:#38bdf8;">⚙️ O'yin Sozlamalari</h2>
      <button class="btn btn-secondary" style="padding:6px 12px;" onclick="closeGameSetup()">✕</button>
    </div>
    <p style="font-size:13.5px; color:var(--text-muted); margin-bottom:16px;">
      Qaysi mavzulardan savol tushishi, nechta savol/blok bo'lishi (1-100) va har 1 ta savol/blok uchun necha soniya ketishini belgilang:
    </p>

    <div class="config-grid">
      <div>
        <label style="font-size:13px; color:var(--text-muted); display:block; margin-bottom:6px;">Savollar / Bloklar soni (1 dan 100 gacha):</label>
        <input type="number" id="gameCountInput" class="input-field" min="1" max="100" value="10">
      </div>
      <div>
        <label style="font-size:13px; color:var(--text-muted); display:block; margin-bottom:6px;">1 ta savol/blok uchun vaqt (soniya):</label>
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
      <button class="btn btn-success" onclick="launchGame()">▶ O'yinni Boshlash</button>
    </div>
  </div>
</div>

<script>
const TOPICS = {{ topics | tojson }};
const LESSONS = {{ lessons | tojson }};

function switchTab(tabId, btn) {
  document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));
  document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
  document.getElementById('sec-' + tabId).classList.add('active');
  if (btn) btn.classList.add('active');
  if (tabId === 'ide') loadUserTables();
}

function initMenus() {
  const dMenu = document.getElementById('darslarMenu');
  const qMenu = document.getElementById('qollanmaMenu');
  const testGrid = document.getElementById('testTopicsGrid');
  const gameGrid = document.getElementById('gameTopicsGrid');
  const addSel = document.getElementById('addTopic');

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
    box.innerHTML = `<div style="color:var(--text-muted); font-size:13px;">Hali jadval yaratilmagan. Yuqoridagi forma orqali o'z jadvalingizni yarating!</div>`;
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
        <strong>❌ Xatolik aniqlandi - mana shu joyi xato:</strong>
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
  testQuestions = data.questions || [];
  if (!testQuestions.length) {
    alert("Savollar topilmadi! savollar.txt faylini tekshiring.");
    return;
  }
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
  document.getElementById('testProgressText').textContent = `Savol ${testIdx + 1} / ${testQuestions.length}`;
  document.getElementById('testProgressBar').style.width = `${((testIdx + 1) / testQuestions.length) * 100}%`;
  document.getElementById('testQTopic').textContent = q.topic;
  document.getElementById('testQText').textContent = q.question;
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
    document.getElementById('testFeedback').innerHTML = `<div class="success-banner">✅ To'g'ri! Keyingi savolga o'tilmoqda...</div>`;
  } else {
    btn.classList.add('wrong');
    document.getElementById('testFeedback').innerHTML = `<div class="error-banner"><strong>❌ Noto'g'ri!</strong>To'g'ri javob: <code>${q.options[q.correct]}</code></div>`;
  }
  setTimeout(() => {
    testIdx++;
    renderTestQuestion();
  }, 1100);
}

function handleTestTimeout() {
  if (testLocked) return;
  testLocked = true;
  const q = testQuestions[testIdx];
  const btns = document.querySelectorAll('#testOptions .opt-btn');
  if (btns[q.correct]) btns[q.correct].classList.add('correct');
  document.getElementById('testFeedback').innerHTML = `<div class="error-banner"><strong>⏰ Vaqt tugadi!</strong>To'g'ri javob: <code>${q.options[q.correct]}</code></div>`;
  setTimeout(() => {
    testIdx++;
    renderTestQuestion();
  }, 1500);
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

let currentGameMode = 'blocks';
let gameQuestions = [];
let gameIdx = 0;
let gameCorrect = 0;
let gameTimePerQ = 20;
let gameRemaining = 20;
let gameInterval = null;
let gameLocked = false;
let selectedBlocks = [];
let selectedFillBlock = null;

const GAME_TITLES = {
  blocks: "🧱 1-O'yin: SQL Bloklarni Terish",
  fill_blocks: "🧩 2-O'yin: Bo'sh Joyni To'ldirish (4 Blok)",
  sprint: "⚡ 3-O'yin: Tezkor SQL Sprint",
  syntax_hunter: "🎯 4-O'yin: To'g'ri Sintaksisni Topish"
};

function openGameSetup(mode) {
  currentGameMode = mode;
  document.getElementById('modalGameTitle').textContent = "⚙️ " + GAME_TITLES[mode];
  document.getElementById('gameSetupModal').classList.add('open');
}

function closeGameSetup() {
  document.getElementById('gameSetupModal').classList.remove('open');
}

async function launchGame() {
  const topics = Array.from(document.querySelectorAll('.gameTopicChk:checked')).map(c => c.value);
  let count = parseInt(document.getElementById('gameCountInput').value) || 10;
  count = Math.max(1, Math.min(100, count));
  document.getElementById('gameCountInput').value = count;

  let timeSec = parseInt(document.getElementById('gameTimeInput').value) || 20;
  timeSec = Math.max(5, Math.min(300, timeSec));
  gameTimePerQ = timeSec;

  closeGameSetup();
  const res = await fetch('/api/questions', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ topics, count })
  });
  const data = await res.json();
  gameQuestions = data.questions || [];
  if (!gameQuestions.length) {
    alert("Savollar topilmadi! savollar.txt faylini tekshiring.");
    return;
  }
  gameIdx = 0;
  gameCorrect = 0;

  document.getElementById('gamesHub').style.display = 'none';
  document.getElementById('activeGameArena').style.display = 'block';
  document.getElementById('gameActiveTitle').textContent = GAME_TITLES[currentGameMode];
  renderGameStep();
}

function exitGame() {
  clearInterval(gameInterval);
  document.getElementById('activeGameArena').style.display = 'none';
  document.getElementById('gamesHub').style.display = 'grid';
}

function renderGameStep() {
  clearInterval(gameInterval);
  if (gameIdx >= gameQuestions.length) {
    const pct = gameQuestions.length ? Math.round((gameCorrect / gameQuestions.length) * 100) : 0;
    document.getElementById('gameDynamicBody').innerHTML = `
      <div style="text-align:center; padding:20px;">
        <h2 style="font-size:24px; color:#10b981; margin-bottom:10px;">🏆 O'yin Yakunlandi!</h2>
        <p style="font-size:16px; color:#e2e8f0; margin-bottom:18px;">${gameQuestions.length} ta topshiriqdan <b>${gameCorrect}</b> tasi to'g'ri bajarildi (${pct}%).</p>
        <button class="btn btn-primary" onclick="openGameSetup('${currentGameMode}')">🔄 Qayta O'ynash</button>
      </div>
    `;
    document.getElementById('gameFeedback').innerHTML = '';
    return;
  }

  gameLocked = false;
  selectedBlocks = [];
  selectedFillBlock = null;
  const q = gameQuestions[gameIdx];
  document.getElementById('gameActiveProgress').textContent = `Topshiriq ${gameIdx + 1} / ${gameQuestions.length}`;
  document.getElementById('gameQTopic').textContent = q.topic;
  document.getElementById('gameFeedback').innerHTML = '';

  const body = document.getElementById('gameDynamicBody');

  if (currentGameMode === 'blocks') {
    document.getElementById('gameQText').textContent = q.question;
    body.innerHTML = `
      <div style="font-size:13px; color:#94a3b8;">Pastdagi bloklarni ketma-ket bosing (olib tashlash uchun tepadagi blokni bosing):</div>
      <div id="blockDropZone" class="drop-zone"></div>
      <div id="blockPoolZone" class="blocks-pool"></div>
      <div style="display:flex; gap:10px; flex-wrap:wrap; margin-top:12px;">
        <button class="btn btn-success" onclick="checkBlocksOrder()">✅ Tekshirish</button>
        <button class="btn btn-secondary" onclick="resetBlocksSelection()">🧹 Tozalash</button>
      </div>
    `;
    renderBlocksUI();
  } else if (currentGameMode === 'fill_blocks') {
    document.getElementById('gameQText').textContent = "Bo'sh qoldirilgan joyga mos blokni tanlang:";
    body.innerHTML = `
      <div class="code-box" style="font-size:17px; color:#fbbf24;">${q.blanked_sql}</div>
      <div style="font-size:13px; color:#94a3b8; margin-bottom:8px;">4 ta blokdan birini tanlang va tekshiring:</div>
      <div id="fillBlocksPool" class="blocks-pool">
        ${q.blank_options.map((blk, i) => `<div class="sql-chip" onclick="selectFillBlock('${blk.replace(/'/g, "\\'")}', this)">${blk}</div>`).join('')}
      </div>
      <div style="display:flex; gap:10px; margin-top:14px;">
        <button class="btn btn-success" onclick="checkFillBlock()">✅ Tekshirish</button>
      </div>
    `;
  } else {
    document.getElementById('gameQText').textContent = q.question;
    const letters = ['A', 'B', 'C', 'D'];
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
    : `<span style="color:#64748b; font-size:13px;">Pastdagi 4 ta blokni bosing - shu yerga ketma-ket teriladi...</span>`;

  pool.innerHTML = q.blocks_shuffled.map((txt, origIdx) => {
    const used = selectedBlocks.some(s => s.origIdx === origIdx);
    return used ? '' : `<div class="sql-chip" onclick="addBlockToDrop(${origIdx}, '${txt.replace(/'/g, "\\'")}')">${txt}</div>`;
  }).join('');
}

function addBlockToDrop(origIdx, text) {
  if (gameLocked) return;
  selectedBlocks.push({ origIdx, text });
  renderBlocksUI();
}

function removeBlockFromDrop(dropIdx) {
  if (gameLocked) return;
  selectedBlocks.splice(dropIdx, 1);
  renderBlocksUI();
}

function resetBlocksSelection() {
  if (gameLocked) return;
  selectedBlocks = [];
  renderBlocksUI();
}

function checkBlocksOrder() {
  if (gameLocked) return;
  const q = gameQuestions[gameIdx];
  const userBuilt = selectedBlocks.map(b => b.text).join(' ').replace(/\s+/g, ' ').trim();
  const target = q.sql_answer.replace(/\s+/g, ' ').trim();
  if (userBuilt === target) {
    gameLocked = true;
    clearInterval(gameInterval);
    gameCorrect++;
    document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">✅ Ajoyib! To'g'ri terildi. Keyingi savolga o'tilmoqda...</div>`;
    setTimeout(() => { gameIdx++; renderGameStep(); }, 950);
  } else {
    document.getElementById('gameFeedback').innerHTML = `<div class="error-banner"><strong>❌ Tartib noto'g'ri!</strong>Qayta urinib ko'ring yoki bloklarni o'zgartiring.</div>`;
  }
}

function selectFillBlock(val, el) {
  if (gameLocked) return;
  selectedFillBlock = val;
  document.querySelectorAll('#fillBlocksPool .sql-chip').forEach(c => c.classList.remove('selected'));
  el.classList.add('selected');
}

function checkFillBlock() {
  if (gameLocked) return;
  if (!selectedFillBlock) {
    document.getElementById('gameFeedback').innerHTML = `<div class="error-banner"><strong>⚠️ Blok tanlanmadi!</strong>Avval 4 ta blokdan birini tanlang.</div>`;
    return;
  }
  const q = gameQuestions[gameIdx];
  if (selectedFillBlock.trim() === q.blank_answer.trim()) {
    gameLocked = true;
    clearInterval(gameInterval);
    gameCorrect++;
    document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">✅ To'g'ri! To'liq so'rov: <code>${q.sql_answer}</code> - Keyingisiga o'tilmoqda...</div>`;
    setTimeout(() => { gameIdx++; renderGameStep(); }, 1000);
  } else {
    document.getElementById('gameFeedback').innerHTML = `<div class="error-banner"><strong>❌ Noto'g'ri blok!</strong>Boshqa blokni tanlab tekshiring.</div>`;
  }
}

function checkGameOption(chosenIdx, btn) {
  if (gameLocked) return;
  gameLocked = true;
  clearInterval(gameInterval);
  const q = gameQuestions[gameIdx];
  const btns = document.querySelectorAll('#gameOptionsGrid .opt-btn');
  btns[q.correct].classList.add('correct');
  if (chosenIdx === q.correct) {
    gameCorrect++;
    document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">✅ To'g'ri! Keyingi savolga o'tilmoqda...</div>`;
  } else {
    btn.classList.add('wrong');
    document.getElementById('gameFeedback').innerHTML = `<div class="error-banner"><strong>❌ Xato!</strong>To'g'ri javob: <code>${q.options[q.correct]}</code></div>`;
  }
  setTimeout(() => { gameIdx++; renderGameStep(); }, 1100);
}

function handleGameTimeout() {
  if (gameLocked) return;
  gameLocked = true;
  const q = gameQuestions[gameIdx];
  document.getElementById('gameFeedback').innerHTML = `
    <div class="error-banner">
      <strong>⏰ Vaqt tugadi!</strong>
      To'g'ri javob: <code>${q.sql_answer}</code> - Keyingi savolga o'tilmoqda...
    </div>
  `;
  setTimeout(() => { gameIdx++; renderGameStep(); }, 1600);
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
    document.getElementById('dbCounter').textContent = `${data.total} ta Savol | 12 Mavzu | Interaktiv IDE`;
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
        total_questions=f"{len(ALL_QUESTIONS):,}".replace(",", " ")
    )

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
