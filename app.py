import os
import sqlite3
import random
import re
import string
import json
import uuid
from flask import Flask, request, jsonify, render_template_string, session

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "mysql_master_studio_secret_2026")

DB_PATH = "sql_studio_user.db"
SANDBOX_DIR = "sql_sandboxes"
QUESTIONS_FILE = "savollar.txt"

os.makedirs(SANDBOX_DIR, exist_ok=True)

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
    {
        "id": "classic_test",
        "icon": "📝",
        "title": "Klassik SQL Test (4 Variantli)",
        "desc": "Savolga mos to'g'ri SQL buyrug'ini 4 ta variant ichidan tanlang."
    },
    {
        "id": "fill_typing",
        "icon": "⌨️",
        "title": "Bo'sh Joyni To'ldirish (Klaviaturadan Yozish)",
        "desc": "SQL so'rovdagi tushirib qoldirilgan kalit so'zlarni klaviaturadan yozib to'ldiring."
    },
    {
        "id": "fill_blocks",
        "icon": "🧩",
        "title": "Bo'sh Joyni To'ldirish (Blokli)",
        "desc": "SQL so'rovdagi bo'sh o'rinlarga pastdagi mos bloklarni tanlab joylashtiring."
    },
    {
        "id": "sql_match",
        "icon": "🔗",
        "title": "SQL Juftliklarini Moslashtirish",
        "desc": "SQL operator va kod parchalarini ularning aniq vazifasiga moslashtiring."
    },
    {
        "id": "bug_fixer",
        "icon": "🐞",
        "title": "SQL Kodni Ta'mirlash",
        "desc": "Xato yozilgan tayyor SQL kodni topib, to'g'rilab yozing va tekshiring."
    },
    {
        "id": "table_sim",
        "icon": "📊",
        "title": "Natijani Aniqlash (Jadval Simulyatori)",
        "desc": "Berilgan namuna jadval va SQL so'rov asosida qanday natija chiqishini aniqlang."
    },
    {
        "id": "blitz_tf",
        "icon": "⚡",
        "title": "Tezkor SQL Dueti (Blitz)",
        "desc": "Berilgan vazifa va SQL kod mos kelishini tezkor To'g'ri yoki Noto'g'ri deb baholang."
    }
]

LESSONS_DATA = {
    "1. SQL Asoslari & SELECT": {
        "title": "1-Mavzu: SQL Asoslari va SELECT Operatori",
        "why": "Ma'lumotlar bazasida saqlanayotgan millionlab yozuvlar ichidan aynan bizga kerakli ustunlar va qatorlarni tez va aniq ajratib olish uchun SELECT operatori ishlatiladi.",
        "desc": "SQL (Structured Query Language) — relyatsion ma'lumotlar bazalari bilan muloqot qilish tili. SELECT buyrug'i bazadagi ma'lumotlarni o'zgartirmaydi, balki ularni o'qib, ekran yoki dasturga qaytaradi.",
        "steps": [
            "1-qadam: FROM kalit so'zi orqali qaysi jadvaldan ma'lumot olinishini ko'rsating.",
            "2-qadam: SELECT dan keyin kerakli ustun nomlarini vergul bilan ajratib yozing (yoki barchasi uchun * qo'ying).",
            "3-qadam: Takroriy qiymatlarni yo'qotish kerak bo'lsa DISTINCT qo'shing, ustun nomini chiroyli ko'rsatish uchun AS taxallusidan foydalaning."
        ],
        "syntax": "SELECT ustun1, ustun2 FROM jadval_nomi;\nSELECT * FROM jadval_nomi;\nSELECT DISTINCT shahar FROM mijozlar;\nSELECT ism AS xodim_ismi, maosh * 12 AS yillik_daromad FROM xodimlar;",
        "mistakes": [
            "Ustun nomlari orasiga vergul qo'yishni unutish (SELECT ism lavozim FROM xodimlar — xato!).",
            "Oxirgi ustundan keyin FROM oldidan ortiqcha vergul qoldirish (SELECT ism, FROM xodimlar — xato!)."
        ],
        "example": "SELECT ism AS xodim, lavozim FROM xodimlar;"
    },
    "2. Filtrlash: WHERE, LIKE, IN, BETWEEN": {
        "title": "2-Mavzu: Ma'lumotlarni Filtrlash (WHERE, LIKE, IN, BETWEEN)",
        "why": "Jadvaldagi barcha ma'lumotlarni emas, balki ma'lum bir shartga mos keladigan (masalan, faqat Toshkentlik yoki maoshi 5 milliondan yuqori) yozuvlarni topish uchun kerak.",
        "desc": "WHERE kalit so'zi FROM dan keyin yoziladi va har bir qatorni mantiqiy shart asosida tekshiradi. Faqat shart rost (TRUE) bo'lgan qatorlar natijaga kiritiladi.",
        "steps": [
            "1-qadam: WHERE dan keyin ustun nomi va taqqoslash operatorini (=, !=, >, <, >=, <=) yozing.",
            "2-qadam: Bir nechta shartlarni AND (ikkalasi ham bajarilishi shart) yoki OR (kamida bittasi bajarilishi shart) bilan birlashtiring.",
            "3-qadam: Oraliq qiymatlar uchun BETWEEN, ro'yxat uchun IN, matn qismini qidirish uchun LIKE ishlating."
        ],
        "syntax": "SELECT * FROM mahsulotlar WHERE narx BETWEEN 50000 AND 200000;\nSELECT * FROM talabalar WHERE shahar IN ('Toshkent', 'Samarqand', 'Namangan');\nSELECT * FROM xodimlar WHERE ism LIKE 'A%';\nSELECT * FROM mijozlar WHERE telefon IS NOT NULL;",
        "mistakes": [
            "NULL qiymatni '=' belgisi bilan tekshirish (WHERE telefon = NULL ishlamaydi, WHERE telefon IS NULL yozish kerak).",
            "Matnli qiymatlarni qo'shtirnoqsiz yozish (WHERE ism = Ali — xato, WHERE ism = 'Ali' — to'g'ri)."
        ],
        "example": "SELECT * FROM mahsulotlar WHERE narx >= 100000 AND nomi LIKE '%Pro%';"
    },
    "3. Tartiblash va Cheklash: ORDER BY, LIMIT": {
        "title": "3-Mavzu: Natijalarni Tartiblash (ORDER BY) va Cheklash (LIMIT)",
        "why": "Eng qimmat 5 ta mahsulotni, eng yuqori ball olgan 10 ta talabani yoki eng so'nggi buyurtmalarni birinchi o'rinda ko'rsatish uchun zarur.",
        "desc": "ORDER BY olingan natijalarni alifbo yoki son qiymati bo'yicha tartiblaydi. LIMIT esa ekranga chiqariladigan qatorlar sonini cheklaydi.",
        "steps": [
            "1-qadam: WHERE shartidan keyin ORDER BY ustun_nomi yozing.",
            "2-qadam: O'sish tartibi uchun ASC (sukut bo'yicha), kamayish tartibi uchun DESC qo'shing.",
            "3-qadam: Eng oxirida LIMIT N va kerak bo'lsa OFFSET M (sahifalash uchun) qo'ying."
        ],
        "syntax": "SELECT * FROM xodimlar ORDER BY maosh DESC LIMIT 5;\nSELECT * FROM mahsulotlar ORDER BY kategoriya ASC, narx DESC;\nSELECT * FROM kitoblar ORDER BY id ASC LIMIT 10 OFFSET 20;",
        "mistakes": [
            "ORDER BY ni WHERE dan oldin yozib qo'yish (har doim WHERE birinchi, ORDER BY keyin keladi).",
            "Bir nechta ustun bo'yicha tartiblashda har bir ustun uchun alohida ASC/DESC ko'rsatmaslik."
        ],
        "example": "SELECT ism, ball FROM talabalar ORDER BY ball DESC LIMIT 3;"
    },
    "4. Agregat Funksiyalar: COUNT, SUM, AVG, GROUP BY": {
        "title": "4-Mavzu: Agregat Funksiyalar va Guruhlash (GROUP BY, HAVING)",
        "why": "Har bir bo'limda nechta xodim borligini, o'rtacha maoshni yoki har bir kategoriya bo'yicha umumiy savdo summasini hisoblash uchun ishlatiladi.",
        "desc": "Agregat funksiyalar ko'plab qatorlarni bitta umumlashtirilgan natijaga aylantiradi. GROUP BY ma'lumotlarni guruhlarga ajratadi, HAVING esa guruhlangan natijalarga shart qo'yadi.",
        "steps": [
            "1-qadam: SELECT ichida guruhlanadigan ustunni va agregat funksiyani (COUNT, SUM, AVG, MIN, MAX) yozing.",
            "2-qadam: GROUP BY dan keyin SELECT dagi oddiy ustun nomini aynan takrorlang.",
            "3-qadam: Agregat natijaga shart qo'yish uchun WHERE emas, HAVING ishlating."
        ],
        "syntax": "SELECT bolim, COUNT(*) AS soni, AVG(maosh) AS ortacha FROM xodimlar GROUP BY bolim;\nSELECT mijoz_id, SUM(summa) AS jami FROM buyurtmalar GROUP BY mijoz_id HAVING SUM(summa) > 1000000;",
        "mistakes": [
            "WHERE ichida agregat funksiya ishlatish (WHERE COUNT(*) > 5 — sintaksis xato, HAVING COUNT(*) > 5 bo'lishi kerak).",
            "SELECT da yozilgan oddiy ustunni GROUP BY da ko'rsatmaslik."
        ],
        "example": "SELECT bolim, COUNT(*) AS xodimlar_soni, MAX(maosh) AS eng_yuqori FROM xodimlar GROUP BY bolim;"
    },
    "5. Jadvallarni Bog'lash: INNER, LEFT, RIGHT JOIN": {
        "title": "5-Mavzu: Jadvallarni O'zaro Bog'lash (JOIN Turlari)",
        "why": "Real loyihalarda ma'lumotlar takrorlanmasligi uchun alohida jadvallarga bo'linadi (masalan: mijozlar va buyurtmalar). Ularni birlashtirib yaxlit hisobot olish uchun JOIN kerak.",
        "desc": "JOIN ikki yoki undan ortiq jadvalni umumiy bog'lovchi ustun (Primary Key va Foreign Key) orqali birlashtiradi.",
        "steps": [
            "1-qadam: Asosiy jadvalni FROM dan keyin yozing va qisqa taxallus bering (masalan: m).",
            "2-qadam: Kerakli JOIN turini (INNER JOIN yoki LEFT JOIN) va ikkinchi jadvalni yozing.",
            "3-qadam: ON kalit so'zi orqali qaysi ustunlar teng bo'lishini ko'rsating (ON m.id = b.mijoz_id)."
        ],
        "syntax": "SELECT m.ism, b.sana, b.summa FROM mijozlar m INNER JOIN buyurtmalar b ON m.id = b.mijoz_id;\nSELECT m.ism, b.summa FROM mijozlar m LEFT JOIN buyurtmalar b ON m.id = b.mijoz_id;",
        "mistakes": [
            "ON shartini unutish (bu holda ikki jadvalning barcha qatorlari bir-biriga ko'payib ketadi).",
            "Ikkala jadvalda ham bir xil nomli ustun (masalan: id) bo'lganda jadval nomini ko'rsatmaslik (m.id deb yozish shart)."
        ],
        "example": "SELECT x.ism, b.nomi AS bolim_nomi FROM xodimlar x LEFT JOIN bolimlar b ON x.bolim_id = b.id;"
    },
    "6. Subquery & UNION": {
        "title": "6-Mavzu: Ichki So'rovlar (Subquery) va UNION",
        "why": "Oldindan aniq qiymati ma'lum bo'lmagan shartlarni (masalan, o'rtacha maoshdan ko'p oladigan xodimlarni) bitta so'rovda topish va turli jadvallar natijalarini birlashtirish uchun ishlatiladi.",
        "desc": "Subquery — asosiy SQL so'rov ichida qavs ichiga olingan yordamchi SELECT so'rov. UNION esa ikki SELECT natijasini ustma-ust birlashtiradi.",
        "steps": [
            "1-qadam: Ichki so'rovni albatta yumaloq qavslar ( ... ) ichiga yozing.",
            "2-qadam: Ichki so'rov bitta qiymat qaytarsa '=', ko'p qiymat qaytarsa 'IN' operatoridan foydalaning.",
            "3-qadam: UNION ishlatganda har ikkala SELECT dagi ustunlar soni bir xil bo'lishini tekshiring."
        ],
        "syntax": "SELECT ism, maosh FROM xodimlar WHERE maosh > (SELECT AVG(maosh) FROM xodimlar);\nSELECT ism FROM talabalar UNION SELECT ism FROM oqituvchilar;\nSELECT ism FROM talabalar UNION ALL SELECT ism FROM oqituvchilar;",
        "mistakes": [
            "Ko'p qator qaytaruvchi Subquery oldidan '=' ishlatish (IN ishlatish kerak).",
            "UNION da ikki SELECT ning ustunlar sonini har xil qilib qo'yish."
        ],
        "example": "SELECT nomi, narx FROM mahsulotlar WHERE narx = (SELECT MAX(narx) FROM mahsulotlar);"
    },
    "7. Jadval Yaratish va Tuzilma: CREATE, ALTER, DROP": {
        "title": "7-Mavzu: DDL Buyruqlari (CREATE, ALTER, DROP, TRUNCATE)",
        "why": "Ma'lumotlar bazasini noldan loyihalash, yangi jadvallar ochish, mavjud jadvalga yangi ustun qo'shish yoki keraksiz jadvalni o'chirish uchun ishlatiladi.",
        "desc": "DDL (Data Definition Language) — ma'lumotlar bazasi sxemasi va jadvallar strukturasini boshqaruvchi buyruqlar majmuasi.",
        "steps": [
            "1-qadam: CREATE TABLE jadval_nomi dan so'ng qavs ichida ustun nomi va ma'lumot turini (INTEGER, TEXT, REAL) yozing.",
            "2-qadam: Mavjud jadvalga ustun qo'shish uchun ALTER TABLE jadval ADD ustun turi buyrug'ini bering.",
            "3-qadam: Jadvalni butunlay o'chirish uchun DROP TABLE jadval_nomi ishlating."
        ],
        "syntax": "CREATE TABLE talabalar (id INTEGER PRIMARY KEY AUTOINCREMENT, ism TEXT NOT NULL, ball INTEGER);\nALTER TABLE talabalar ADD guruh TEXT;\nDROP TABLE IF EXISTS eski_jadval;",
        "mistakes": [
            "Allaqachon mavjud bo'lgan jadval nomi bilan qayta CREATE TABLE qilish (IF NOT EXISTS ishlatish xavfsiz).",
            "DROP TABLE va DELETE FROM ni adashtirish (DROP jadvalning o'zini ham yo'q qiladi)."
        ],
        "example": "CREATE TABLE kurslar (id INTEGER PRIMARY KEY AUTOINCREMENT, nomi TEXT NOT NULL, narx INTEGER);"
    },
    "8. Ma'lumotlarni Boshqarish: INSERT, UPDATE, DELETE": {
        "title": "8-Mavzu: DML Buyruqlari (INSERT, UPDATE, DELETE)",
        "why": "Jadvalga yangi foydalanuvchi qo'shish, telefon raqami yoki narxni yangilash hamda eskirgan yozuvlarni o'chirish uchun asosiy buyruqlar.",
        "desc": "DML (Data Manipulation Language) — jadval ichidagi qatorlar ustida amallar bajaradi.",
        "steps": [
            "1-qadam: INSERT INTO jadval (ustun1, ustun2) VALUES (qiymat1, qiymat2) orqali yangi yozuv kiriting.",
            "2-qadam: UPDATE jadval SET ustun = yangi_qiymat WHERE shart orqali ma'lumotni yangilang.",
            "3-qadam: DELETE FROM jadval WHERE shart orqali keraksiz qatorni o'chiring."
        ],
        "syntax": "INSERT INTO talabalar (ism, ball) VALUES ('Sardor', 92);\nUPDATE talabalar SET ball = 95 WHERE ism = 'Sardor';\nDELETE FROM talabalar WHERE ball < 50;",
        "mistakes": [
            "UPDATE yoki DELETE buyruqlarida WHERE shartini unutish — bu jadvaldagi BARCHA yozuvlarni o'zgartirib yoki o'chirib yuboradi!",
            "INSERT da ustunlar soni bilan VALUES ichidagi qiymatlar sonini mos kelmasligi."
        ],
        "example": "INSERT INTO kurslar (nomi, narx) VALUES ('MySQL Pro', 450000);"
    },
    "9. Cheklovlar (Constraints): PRIMARY KEY, FOREIGN KEY": {
        "title": "9-Mavzu: Ma'lumotlar Yaxlitligi Cheklovlari (Constraints)",
        "why": "Bazaga noto'g'ri, bo'sh yoki takroriy ma'lumotlar kirib qolishining oldini olish va jadvallar o'rtasidagi mantiqiy bog'liqlikni himoyalash uchun zarur.",
        "desc": "Constraints jadval yaratilayotganda ustunlarga qo'yiladigan qat'iy qoidalardir.",
        "steps": [
            "1-qadam: Har bir jadvalda yagona identifikator bo'lishi uchun PRIMARY KEY qo'ying.",
            "2-qadam: Takrorlanmasligi kerak bo'lgan email yoki login ustunlariga UNIQUE bering.",
            "3-qadam: Bo'sh qolmasligi shart bo'lgan maydonlarga NOT NULL, shartli tekshiruvga CHECK qo'shing."
        ],
        "syntax": "CREATE TABLE xodimlar (\n  id INTEGER PRIMARY KEY AUTOINCREMENT,\n  email TEXT UNIQUE NOT NULL,\n  yosh INTEGER CHECK(yosh >= 18),\n  holat TEXT DEFAULT 'Faol'\n);",
        "mistakes": [
            "Bitta jadvalda ikkita PRIMARY KEY e'lon qilish.",
            "FOREIGN KEY ulangan ota jadvalda mavjud bo'lmagan ID ni bola jadvalga kiritishga urinish."
        ],
        "example": "CREATE TABLE mijozlar (id INTEGER PRIMARY KEY AUTOINCREMENT, ism TEXT NOT NULL, telefon TEXT UNIQUE);"
    },
    "10. Indekslar (INDEX) va Ko'rinishlar (VIEW)": {
        "title": "10-Mavzu: Indekslar (INDEX) va Virtual Jadvallar (VIEW)",
        "why": "Jadvalda 100 000+ yozuv yig'ilganda qidiruv sekinlashadi — INDEX qidiruvni soniyaning mingdan bir ulushigacha tezlashtiradi. VIEW esa murakkab JOIN so'rovlarni soddalashtiradi.",
        "desc": "INDEX kitob mundarijasi kabi ishlaydi. VIEW esa xotirada alohida ma'lumot saqlamaydigan, saqlab qo'yilgan SELECT so'rovdir.",
        "steps": [
            "1-qadam: Tez-tez WHERE va JOIN da qatnashadigan ustunga CREATE INDEX yarating.",
            "2-qadam: Murakkab SELECT so'rovni CREATE VIEW nomi AS ... ko'rinishida saqlang.",
            "3-qadam: Keyinchalik bu VIEW ga oddiy jadval kabi SELECT * FROM view_nomi deb murojaat qiling."
        ],
        "syntax": "CREATE INDEX idx_xodim_ism ON xodimlar(ism);\nCREATE VIEW faol_talabalar AS SELECT ism, ball FROM talabalar WHERE ball >= 70;\nSELECT * FROM faol_talabalar;",
        "mistakes": [
            "Har bir ustunga keraksiz INDEX ochish (bu INSERT va UPDATE amallarini sekinlashtiradi).",
            "VIEW ichiga ma'lumot kiritishga urinish (murakkab VIEW lar faqat o'qish uchun)."
        ],
        "example": "CREATE INDEX idx_kurs_nomi ON kurslar(nomi);"
    },
    "11. Tranzaksiyalar (ACID): COMMIT, ROLLBACK": {
        "title": "11-Mavzu: Tranzaksiyalar va ACID Tamoyillari",
        "why": "Bank o'tkazmasida bir hisobdan pul yechilib, ikkinchisiga tushmay qolishi kabi moliyaviy va mantiqiy falokatlarning oldini olish uchun ishlatiladi.",
        "desc": "Tranzaksiya — bir nechta SQL buyruqlarning yagona bo'linmas bloki: yo hammasi muvaffaqiyatli bajariladi (COMMIT), yo hammasi bekor qilinadi (ROLLBACK).",
        "steps": [
            "1-qadam: BEGIN TRANSACTION; buyrug'i bilan tranzaksiyani oching.",
            "2-qadam: Ketma-ket UPDATE yoki INSERT amallarini bajaring.",
            "3-qadam: Hammasi to'g'ri bo'lsa COMMIT;, xatolik yuz bersa ROLLBACK; buyrug'ini bering."
        ],
        "syntax": "BEGIN TRANSACTION;\nUPDATE hisoblar SET balans = balans - 100000 WHERE id = 1;\nUPDATE hisoblar SET balans = balans + 100000 WHERE id = 2;\nCOMMIT;",
        "mistakes": [
            "Tranzaksiyani ochib, COMMIT yoki ROLLBACK bermasdan qoldirish (jadval bloklanib qolishi mumkin).",
            "DDL buyruqlarini (DROP TABLE) tranzaksiya bilan qaytarishga urinish."
        ],
        "example": "BEGIN TRANSACTION; UPDATE kurslar SET narx = 500000 WHERE id = 1; COMMIT;"
    },
    "12. Funksiyalar: Matn, Sana va CASE WHEN": {
        "title": "12-Mavzu: SQL Funksiyalari va Shartli Mantiq (CASE WHEN)",
        "why": "Matnlarni katta-kichik harfga o'tkazish, NULL qiymatlarni chiroyli matn bilan almashtirish va SQL ichida IF-ELSE shartlarini bajarish uchun ishlatiladi.",
        "desc": "SQL ichida o'rnatilgan skalyar funksiyalar va CASE WHEN konstruksiyasi natijalarni dastur kodisiz to'g'ridan-to'g'ri bazada qayta ishlash imkonini beradi.",
        "steps": [
            "1-qadam: Matnlar uchun UPPER(), LOWER(), LENGTH(), SUBSTR() funksiyalaridan foydalaning.",
            "2-qadam: Bo'sh qiymatlarni almashtirish uchun COALESCE(ustun, 'Standart') yozing.",
            "3-qadam: Shartli ustun yaratish uchun CASE WHEN shart THEN natija ELSE boshqa END tuzilmasini qo'llang."
        ],
        "syntax": "SELECT UPPER(ism), COALESCE(telefon, 'Kiritilmagan'),\nCASE\n  WHEN ball >= 86 THEN 'A''lo'\n  WHEN ball >= 71 THEN 'Yaxshi'\n  ELSE 'Qoniqarli'\nEND AS baho\nFROM talabalar;",
        "mistakes": [
            "CASE WHEN blokining oxirida END kalit so'zini yozishni unutish.",
            "COALESCE o'rniga oddiy + yoki taqqoslash bilan NULL ni almashtirishga urinish."
        ],
        "example": "SELECT UPPER(nomi) AS kurs, CASE WHEN narx > 400000 THEN 'Premium' ELSE 'Standart' END AS tarif FROM kurslar;"
    }
}

REFERENCE_GUIDE_DATA = {
    "1. SQL Buyruqlar Tasnifi (DDL, DML, DQL, TCL, DCL)": {
        "badge": "Ma'lumotnoma • 1-bo'lim",
        "title": "SQL Buyruqlar Guruhlari va To'liq Ro'yxati",
        "intro": "SQL tili bajaradigan vazifasiga ko'ra 5 ta asosiy kichik tilga bo'linadi. Quyida ularning barchasi jamlangan:",
        "table_headers": ["Toifa", "Buyruqlar", "Asosiy Vazifasi"],
        "table_rows": [
            ["DQL (Data Query)", "SELECT, DISTINCT, FROM, WHERE, GROUP BY, HAVING, ORDER BY, LIMIT", "Ma'lumotlarni qidirish, filtrlash, guruhlash va saralash"],
            ["DDL (Data Definition)", "CREATE, ALTER, DROP, TRUNCATE, RENAME", "Jadval, indeks, ko'rinish (VIEW) va sxema tuzilmasini boshqarish"],
            ["DML (Data Manipulation)", "INSERT, UPDATE, DELETE, REPLACE", "Jadval ichidagi qatorlarni qo'shish, yangilash va o'chirish"],
            ["TCL (Transaction Control)", "BEGIN, START TRANSACTION, COMMIT, ROLLBACK, SAVEPOINT", "Tranzaksiyalarni boshqarish va ma'lumotlar yaxlitligini saqlash"],
            ["DCL (Data Control)", "GRANT, REVOKE", "Foydalanuvchilarga jadval va bazaga kirish huquqlarini berish/olish"]
        ],
        "code": "-- DQL:\nSELECT ism, maosh FROM xodimlar WHERE bolim = 'IT';\n-- DDL:\nALTER TABLE xodimlar ADD tajriba INTEGER DEFAULT 1;\n-- DML:\nUPDATE xodimlar SET tajriba = 2 WHERE id = 5;\n-- TCL:\nBEGIN TRANSACTION; DELETE FROM temp_logs; ROLLBACK;"
    },
    "2. SQL So'rovning Bajarilish Tartibi (Order of Execution)": {
        "badge": "Ma'lumotnoma • 2-bo'lim",
        "title": "SQL Engine So'rovni Qaysi Tartibda Bajaradi?",
        "intro": "Dasturchi kodni SELECT dan boshlab yozadi, ammo ma'lumotlar bazasi dvigateli uni quyidagi qat'iy mantiqiy tartibda qayta ishlaydi:",
        "table_headers": ["Bosqich", "Operator", "Ichki Mexanizm"],
        "table_rows": [
            ["1-bosqich", "FROM / JOIN", "Asosiy jadval olinadi va bog'langan jadvallar ON sharti bilan birlashtiriladi"],
            ["2-bosqich", "WHERE", "Guruhlashdan oldin dastlabki satrlar filtrlanadi (agregat ishlamaydi)"],
            ["3-bosqich", "GROUP BY", "Filtrlangan satrlar ko'rsatilgan ustun qiymatlari bo'yicha guruhlanadi"],
            ["4-bosqich", "HAVING", "Har bir guruhga agregat shartlar (COUNT, SUM, AVG) qo'llanadi"],
            ["5-bosqich", "SELECT", "Kerakli ustunlar hisoblanadi va AS taxalluslari biriktiriladi"],
            ["6-bosqich", "DISTINCT", "Natijadagi takroriy qatorlar olib tashlanadi"],
            ["7-bosqich", "ORDER BY", "Natijalar ASC (o'sish) yoki DESC (kamayish) tartibida saralanadi"],
            ["8-bosqich", "LIMIT / OFFSET", "Faqat belgilangan miqdordagi satrlar foydalanuvchiga qaytariladi"]
        ],
        "code": "SELECT bolim, COUNT(*) AS xodim_soni, AVG(maosh) AS ortacha\nFROM xodimlar\nWHERE holat = 'Faol'\nGROUP BY bolim\nHAVING COUNT(*) >= 2\nORDER BY ortacha DESC\nLIMIT 5;"
    },
    "3. Ma'lumot Turlari (Data Types)": {
        "badge": "Ma'lumotnoma • 3-bo'lim",
        "title": "MySQL va SQLite Ma'lumot Turlari Jadvali",
        "intro": "Har bir ustun uchun to'g'ri ma'lumot turini tanlash disk hajmini tejaydi va qidiruv tezligini oshiradi.",
        "table_headers": ["Tur Nomi", "Toifasi", "Tavsifi va Misollar"],
        "table_rows": [
            ["INT / INTEGER / BIGINT", "Raqamli", "Butun sonlar (ID, yosh, miqdor, ball): 1, 250, -40"],
            ["DECIMAL(p,s) / REAL / FLOAT", "Raqamli", "O'nlik kasr sonlar (narx, balans, foiz): 12500.50, 99.95"],
            ["VARCHAR(n) / TEXT", "Matnli", "O'zgaruvchan uzunlikdagi matnlar (ism, email, izoh): 'Sardor'"],
            ["CHAR(n)", "Matnli", "Qat'iy belgilangan uzunlikdagi kodlar (ISO kod): 'UZB', 'USD'"],
            ["DATE / DATETIME / TIMESTAMP", "Sana va Vaqt", "Sana va vaqt qiymatlari: '2026-12-12', '2026-12-12 09:30:00'"],
            ["BOOLEAN / TINYINT(1)", "Mantiqiy", "Rost yoki yolg'on qiymatlar: 1 (TRUE), 0 (FALSE)"],
            ["BLOB", "Ikkilik", "Rasm, hujjat yoki shifrlangan baytlar oqimi"]
        ],
        "code": "CREATE TABLE mahsulotlar (\n  id INTEGER PRIMARY KEY AUTOINCREMENT,\n  nomi VARCHAR(120) NOT NULL,\n  narx DECIMAL(10, 2) DEFAULT 0.00,\n  mavjud BOOLEAN DEFAULT 1,\n  yaratilgan_sana DATETIME DEFAULT CURRENT_TIMESTAMP\n);"
    },
    "4. Taqqoslash, Mantiqiy va Qidiruv Operatorlari": {
        "badge": "Ma'lumotnoma • 4-bo'lim",
        "title": "WHERE va HAVING Shart Operatorlari To'plami",
        "intro": "Ma'lumotlarni aniq va murakkab mezonlar bo'yicha saralash operatorlari:",
        "table_headers": ["Operator", "Vazifasi", "Amaliy Misol"],
        "table_rows": [
            ["= , != , <> , > , < , >= , <=", "Standart taqqoslash operatorlari", "WHERE maosh >= 5000000 AND bolim != 'HR'"],
            ["AND / OR / NOT", "Mantiqiy bog'lovchilar", "WHERE (shahar = 'Toshkent' OR shahar = 'Buxoro') AND NOT yosh < 18"],
            ["BETWEEN a AND b", "Yopiq oraliqni tekshirish (a va b kiradi)", "WHERE sana BETWEEN '2026-01-01' AND '2026-12-31'"],
            ["IN (v1, v2, ...) / NOT IN", "Ro'yxat ichida bor-yo'qligini tekshirish", "WHERE kurs IN (1, 2, 3)"],
            ["LIKE 'shablon'", "Shablon bo'yicha qidirish (% — istalgan belgi, _ — 1 ta belgi)", "WHERE telefon LIKE '+99890%'"],
            ["IS NULL / IS NOT NULL", "Qiymat kiritilmagan (NULL) kataklarni tekshirish", "WHERE email IS NOT NULL"],
            ["EXISTS (SELECT ...)", "Ichki so'rov kamida 1 ta qator qaytarsa TRUE", "WHERE EXISTS (SELECT 1 FROM buyurtmalar b WHERE b.mijoz_id = m.id)"]
        ],
        "code": "SELECT * FROM talabalar\nWHERE kurs IN (2, 3)\n  AND ball BETWEEN 80 AND 100\n  AND ism LIKE 'A_i%';"
    },
    "5. Agregat Funksiyalar va Guruhlash": {
        "badge": "Ma'lumotnoma • 5-bo'lim",
        "title": "Agregat Funksiyalar (COUNT, SUM, AVG, MIN, MAX, GROUP_CONCAT)",
        "intro": "Ko'plab qatorlar ustida statistik hisob-kitoblar olib boruvchi funksiyalar:",
        "table_headers": ["Funksiya", "Vazifasi", "Misol"],
        "table_rows": [
            ["COUNT(*)", "Jadvaldagi barcha qatorlar sonini hisoblaydi (NULL ham kiradi)", "SELECT COUNT(*) FROM xodimlar;"],
            ["COUNT(ustun)", "Faqat NULL bo'lmagan qiymatlar sonini sanaydi", "SELECT COUNT(telefon) FROM mijozlar;"],
            ["COUNT(DISTINCT ustun)", "Takrorlanmas noyob qiymatlar sonini topadi", "SELECT COUNT(DISTINCT shahar) FROM mijozlar;"],
            ["SUM(ustun)", "Raqamli ustundagi barcha qiymatlar yig'indisini hisoblaydi", "SELECT SUM(summa) FROM savdolar;"],
            ["AVG(ustun)", "O'rtacha arifmetik qiymatni topadi (NULL ni hisobga olmaydi)", "SELECT AVG(ball) FROM talabalar;"],
            ["MIN(ustun) / MAX(ustun)", "Eng kichik va eng katta qiymatni qaytaradi", "SELECT MIN(narx), MAX(narx) FROM mahsulotlar;"],
            ["GROUP_CONCAT(ustun)", "Guruhdagi matnlarni bitta satrga vergul bilan birlashtiradi", "SELECT bolim, GROUP_CONCAT(ism) FROM xodimlar GROUP BY bolim;"]
        ],
        "code": "SELECT bolim,\n  COUNT(*) AS soni,\n  SUM(maosh) AS jami_fond,\n  ROUND(AVG(maosh), 2) AS ortacha_maosh\nFROM xodimlar\nGROUP BY bolim\nHAVING COUNT(*) > 1;"
    },
    "6. Matn (String) Funksiyalari": {
        "badge": "Ma'lumotnoma • 6-bo'lim",
        "title": "Matnlar Bilan Ishlash Funksiyalari",
        "intro": "Matnli ustunlarni formatlash, qirqish, birlashtirish va tozalash funksiyalari:",
        "table_headers": ["Funksiya", "Vazifasi", "Natija Misoli"],
        "table_rows": [
            ["UPPER(s) / LOWER(s)", "Matnni katta yoki kichik harflarga o'tkazadi", "UPPER('sql') -> 'SQL'"],
            ["LENGTH(s)", "Matndagi belgilar sonini qaytaradi", "LENGTH('Toshkent') -> 8"],
            ["TRIM(s) / LTRIM / RTRIM", "Matn boshi va oxiridagi ortiqcha bo'shliqlarni olib tashlaydi", "TRIM('  Ali  ') -> 'Ali'"],
            ["SUBSTR(s, pos, len)", "Matnning belgilangan joyidan qism kesib oladi", "SUBSTR('2026-12-12', 1, 4) -> '2026'"],
            ["REPLACE(s, a, b)", "Matn ichidagi a qismini b bilan almashtiradi", "REPLACE('Salom dunyo', 'dunyo', 'SQL') -> 'Salom SQL'"],
            ["CONCAT(a, b) / a || b", "Ikki yoki undan ortiq matnni birlashtiradi", "'Ism: ' || ism"]
        ],
        "code": "SELECT UPPER(TRIM(ism)) AS toza_ism,\n  LENGTH(ism) AS uzunlik,\n  REPLACE(telefon, '+998', '998') AS formatlangan_tel\nFROM mijozlar;"
    },
    "7. Matematik va Sana Funksiyalari": {
        "badge": "Ma'lumotnoma • 7-bo'lim",
        "title": "Matematik Hisob-Kitob va Sana/Vaqt Funksiyalari",
        "intro": "Sonlarni yaxlitlash, qoldiq topish va joriy sana/vaqt bilan ishlash funksiyalari:",
        "table_headers": ["Funksiya", "Vazifasi", "Misol"],
        "table_rows": [
            ["ROUND(x, n)", "x sonini verguldan keyin n xonagacha yaxlitlaydi", "ROUND(15.678, 2) -> 15.68"],
            ["ABS(x)", "Sonning modulini (musbat qiymatini) qaytaradi", "ABS(-45) -> 45"],
            ["MOD(a, b) / a % b", "a ni b ga bo'lgandagi qoldiqni qaytaradi", "17 % 5 -> 2"],
            ["DATE('now') / CURDATE()", "Joriy sanani YYYY-MM-DD formatda qaytaradi", "'2026-12-12'"],
            ["DATETIME('now') / NOW()", "Joriy sana va vaqtni qaytaradi", "'2026-12-12 00:20:00'"],
            ["STRFTIME('%Y', sana)", "Sanadan yil, oy yoki kunni ajratib oladi", "STRFTIME('%Y', '2026-12-12') -> '2026'"]
        ],
        "code": "SELECT ROUND(AVG(narx), 1) AS ortacha,\n  DATE('now') AS bugungi_sana,\n  DATETIME('now') AS hozirgi_vaqt;"
    },
    "8. Jadvallarni Bog'lash (JOIN va SET Operatorlari)": {
        "badge": "Ma'lumotnoma • 8-bo'lim",
        "title": "JOIN Turlari va UNION / INTERSECT / EXCEPT",
        "intro": "Bir nechta jadvallarni gorizontal (JOIN) yoki vertikal (UNION) birlashtirish usullari:",
        "table_headers": ["Operator", "Qanday Ishlaydi?"],
        "table_rows": [
            ["INNER JOIN", "Faqat ikkala jadvalda ham mos keluvchi kaliti bor qatorlarni chiqaradi"],
            ["LEFT JOIN", "Chap jadvaldagi BARCHA qatorlarni + o'ng jadvaldan moslarini (yo'q bo'lsa NULL) chiqaradi"],
            ["RIGHT JOIN", "O'ng jadvaldagi BARCHA qatorlarni + chap jadvaldan moslarini chiqaradi"],
            ["CROSS JOIN", "Har bir qatorni ikkinchi jadvalning har bir qatori bilan juftlaydi (Dekart ko'paytma)"],
            ["SELF JOIN", "Jadvalni o'ziga-o'zi taxallus (alias) orqali bog'lash (masalan: xodim va rahbar)"],
            ["UNION / UNION ALL", "Ikki SELECT natijasini ustma-ust qo'shadi (UNION dublikatlarni o'chiradi, UNION ALL qoldiradi)"],
            ["INTERSECT / EXCEPT", "Ikkala so'rovda umumiy qatorlarni (INTERSECT) yoki farqini (EXCEPT) topadi"]
        ],
        "code": "SELECT t.ism AS talaba, k.nomi AS kurs\nFROM talabalar t\nLEFT JOIN kurslar k ON t.kurs_id = k.id\nUNION\nSELECT 'Mehmon', 'Ochiq dars';"
    },
    "9. Jadval Cheklovlari (Constraints) va Kalitlar": {
        "badge": "Ma'lumotnoma • 9-bo'lim",
        "title": "Ma'lumotlar Bazasida Yaxlitlik Qoidalari",
        "intro": "Jadval ustunlariga qo'yiladigan himoya cheklovlari ro'yxati:",
        "table_headers": ["Cheklov (Constraint)", "Vazifasi"],
        "table_rows": [
            ["PRIMARY KEY", "Jadvaldagi har bir qatorni takrorlanmas yagona kalit bilan belgilaydi (NULL bo'lmaydi)"],
            ["AUTOINCREMENT / AUTO_INCREMENT", "Yangi qator qo'shilganda ID raqamini avtomatik 1 taga oshirib boradi"],
            ["FOREIGN KEY ... REFERENCES", "Ustunni boshqa jadvaldagi PRIMARY KEY ga bog'laydi (ON DELETE CASCADE)"],
            ["UNIQUE", "Ustundagi barcha qiymatlar turlicha bo'lishini talab qiladi (masalan: email, login)"],
            ["NOT NULL", "Ustunni bo'sh (NULL) qoldirishni taqiqlaydi"],
            ["CHECK (shart)", "Kiritilayotgan qiymat mantiqiy shartga mosligini tekshiradi (masalan: narx > 0)"],
            ["DEFAULT qiymat", "Qiymat berilmaganda avtomatik qo'yiladigan standart qiymat"]
        ],
        "code": "CREATE TABLE buyurtmalar (\n  id INTEGER PRIMARY KEY AUTOINCREMENT,\n  mijoz_id INTEGER NOT NULL,\n  summa REAL CHECK(summa > 0),\n  holat TEXT DEFAULT 'Yangi',\n  FOREIGN KEY (mijoz_id) REFERENCES mijozlar(id) ON DELETE CASCADE\n);"
    },
    "10. Shartli Mantiq (CASE WHEN, COALESCE, NULLIF)": {
        "badge": "Ma'lumotnoma • 10-bo'lim",
        "title": "SQL Ichida Shartli Tarmoqlanish va NULL Boshqaruvi",
        "intro": "So'rov natijasini shart asosida o'zgartirish va NULL xatolarini bartaraf etish vositalari:",
        "table_headers": ["Konstruksiya", "Vazifasi"],
        "table_rows": [
            ["CASE WHEN ... THEN ... ELSE ... END", "SQL ichida ko'p tarmoqli IF-ELSE mantiqini bajaradi"],
            ["COALESCE(v1, v2, ...)", "Chapdan o'ngga qarab birinchi NULL bo'lmagan qiymatni qaytaradi"],
            ["IFNULL(a, b)", "Agar a NULL bo'lsa b ni, aks holda a ni qaytaradi"],
            ["NULLIF(a, b)", "Agar a = b bo'lsa NULL qaytaradi (0 ga bo'lish xatosidan saqlaydi)"]
        ],
        "code": "SELECT ism,\n  COALESCE(telefon, 'Raqam yo''q') AS aloqa,\n  CASE\n    WHEN maosh >= 8000000 THEN 'Senior'\n    WHEN maosh >= 4000000 THEN 'Middle'\n    ELSE 'Junior'\n  END AS daraja\nFROM xodimlar;"
    },
    "11. Indekslar (INDEX), Ko'rinishlar (VIEW) va Triggerlar": {
        "badge": "Ma'lumotnoma • 11-bo'lim",
        "title": "Bazani Tezlashtirish va Avtomatlashtirish Obyektlari",
        "intro": "Katta hajmli ma'lumotlar bazalarida unumdorlikni oshiruvchi tuzilmalar:",
        "table_headers": ["Obyekt", "Buyruq", "Vazifasi"],
        "table_rows": [
            ["INDEX", "CREATE INDEX idx_nomi ON jadval(ustun);", "Qidiruv va saralash tezligini B-Tree orqali keskin oshiradi"],
            ["UNIQUE INDEX", "CREATE UNIQUE INDEX idx_email ON users(email);", "Tez qidiruv + takroriy qiymatni taqiqlash"],
            ["VIEW", "CREATE VIEW view_nomi AS SELECT ...;", "Murakkab so'rovni virtual jadval sifatida saqlash"],
            ["TRIGGER", "CREATE TRIGGER trg_nomi AFTER INSERT ON ...;", "Jadvalda INSERT/UPDATE/DELETE bo'lganda avtomatik ishga tushuvchi kod"]
        ],
        "code": "CREATE INDEX idx_talaba_ball ON talabalar(ball);\nCREATE VIEW alochilar AS SELECT ism, ball FROM talabalar WHERE ball >= 86;\nSELECT * FROM alochilar;"
    },
    "12. Tranzaksiyalar va ACID Tamoyillari": {
        "badge": "Ma'lumotnoma • 12-bo'lim",
        "title": "ACID Kafolatlari va Tranzaksiyalarni Boshqarish",
        "intro": "Ma'lumotlar bazasida ishonchlilikni ta'minlovchi 4 ta fundamental tamoyil:",
        "table_headers": ["Tamoyil", "Ma'nosi", "Izoh"],
        "table_rows": [
            ["A — Atomicity (Atomarlik)", "Hammasi yoki hech narsa", "Tranzaksiyadagi barcha amallar bajariladi yoki hammasi bekor qilinadi"],
            ["C — Consistency (Izchillik)", "Qoidalarga moslik", "Baza bir to'g'ri holatdan ikkinchi to'g'ri holatga o'tadi"],
            ["I — Isolation (Izolyatsiya)", "O'zaro mustaqillik", "Parallel tranzaksiyalar bir-biriga xalaqit bermaydi"],
            ["D — Durability (Barqarorlik)", "Doimiy saqlanish", "COMMIT qilingan ma'lumot elektr o'chsa ham yo'qolmaydi"]
        ],
        "code": "BEGIN TRANSACTION;\nUPDATE hisoblar SET balans = balans - 50000 WHERE id = 1;\nUPDATE hisoblar SET balans = balans + 50000 WHERE id = 2;\nCOMMIT;"
    }
}

QUESTIONS_BY_TOPIC = {t: [] for t in TOPICS}
ALL_QUESTIONS = []

def clean_question_text(text: str) -> str:
    cleaned = (text or "").strip()
    while True:
        new_cleaned = re.sub(
            r"^(?:savol\s*)?(?:\[\s*#?\d+\s*\]|\(\s*#?\d+\s*\)|#?\d+)\s*[\.\)\:\-\]]*\s*",
            "",
            cleaned,
            flags=re.IGNORECASE
        ).strip()
        if new_cleaned == cleaned:
            break
        cleaned = new_cleaned
    return cleaned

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

def get_sandbox_db():
    sid = session.get("sandbox_id")
    if not sid or not re.match(r"^[a-f0-9]{32}$", sid):
        sid = uuid.uuid4().hex
        session["sandbox_id"] = sid
    sb_path = os.path.join(SANDBOX_DIR, f"sb_{sid}.db")
    conn = sqlite3.connect(sb_path, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS admin_settings (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            login TEXT NOT NULL,
            password TEXT NOT NULL
        );
    """)
    row = cur.execute("SELECT * FROM admin_settings WHERE id = 1").fetchone()
    if not row:
        default_login = os.environ.get("TEACHER_LOGIN", "admin")
        default_pass = os.environ.get("TEACHER_PASSWORD", "12345")
        cur.execute("INSERT INTO admin_settings (id, login, password) VALUES (1, ?, ?)", (default_login, default_pass))

    cur.execute("""
        CREATE TABLE IF NOT EXISTS game_rooms (
            room_code TEXT PRIMARY KEY,
            host_name TEXT NOT NULL,
            mode TEXT NOT NULL,
            count INTEGER NOT NULL,
            time_mode TEXT NOT NULL DEFAULT 'per_q',
            time_sec INTEGER NOT NULL DEFAULT 30,
            questions_json TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'waiting',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    cols = [r["name"] for r in cur.execute("PRAGMA table_info(game_rooms)").fetchall()]
    if "time_mode" not in cols:
        cur.execute("ALTER TABLE game_rooms ADD COLUMN time_mode TEXT NOT NULL DEFAULT 'per_q'")
    if "time_sec" not in cols:
        cur.execute("ALTER TABLE game_rooms ADD COLUMN time_sec INTEGER NOT NULL DEFAULT 30")
    if "created_at" not in cols:
        cur.execute("ALTER TABLE game_rooms ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP")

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

init_db()

def get_user_tables():
    conn = get_sandbox_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT name FROM sqlite_master
        WHERE type='table' AND name NOT LIKE 'sqlite_%'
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

def translate_mysql_to_sqlite(stmt: str) -> str:
    s = stmt.strip()
    low = s.lower()

    if re.match(r"^show\s+tables\s*$", low):
        return "SELECT name AS Tables_in_mysql_studio FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"

    if re.match(r"^show\s+(databases|schemas)\s*$", low):
        return "SELECT 'mysql_master_studio' AS Database"

    m_desc = re.match(r"^(?:describe|desc|explain)\s+`?([A-Za-z_][A-Za-z0-9_]*)`?\s*$", s, flags=re.IGNORECASE)
    if m_desc:
        tbl = m_desc.group(1)
        return f'SELECT name AS Field, type AS Type, CASE WHEN "notnull"=1 THEN \'NO\' ELSE \'YES\' END AS "Null", CASE WHEN pk=1 THEN \'PRI\' ELSE \'\' END AS "Key", dflt_value AS "Default" FROM pragma_table_info(\'{tbl}\')'

    m_show_cols = re.match(r"^show\s+(?:full\s+)?columns\s+from\s+`?([A-Za-z_][A-Za-z0-9_]*)`?\s*$", s, flags=re.IGNORECASE)
    if m_show_cols:
        tbl = m_show_cols.group(1)
        return f'SELECT name AS Field, type AS Type, CASE WHEN "notnull"=1 THEN \'NO\' ELSE \'YES\' END AS "Null", CASE WHEN pk=1 THEN \'PRI\' ELSE \'\' END AS "Key", dflt_value AS "Default" FROM pragma_table_info(\'{tbl}\')'

    m_trunc = re.match(r"^truncate\s+(?:table\s+)?`?([A-Za-z_][A-Za-z0-9_]*)`?\s*$", s, flags=re.IGNORECASE)
    if m_trunc:
        tbl = m_trunc.group(1)
        return f'DELETE FROM "{tbl}"'

    s = re.sub(r"\bAUTO_INCREMENT\b", "AUTOINCREMENT", s, flags=re.IGNORECASE)
    s = re.sub(r"\bINT\s+PRIMARY\s+KEY\s+AUTOINCREMENT\b", "INTEGER PRIMARY KEY AUTOINCREMENT", s, flags=re.IGNORECASE)
    s = re.sub(r"\bNOW\s*\(\s*\)", "DATETIME('now')", s, flags=re.IGNORECASE)
    s = re.sub(r"\bCURDATE\s*\(\s*\)", "DATE('now')", s, flags=re.IGNORECASE)
    s = re.sub(r"\bDATABASE\s*\(\s*\)", "'mysql_master_studio'", s, flags=re.IGNORECASE)
    s = re.sub(r"\bVERSION\s*\(\s*\)", "'MySQL 8.0 Studio'", s, flags=re.IGNORECASE)
    s = re.sub(r"\bIF\s*\(", "IIF(", s, flags=re.IGNORECASE)
    s = re.sub(r"\bENGINE\s*=\s*\w+", "", s, flags=re.IGNORECASE)
    s = re.sub(r"\bDEFAULT\s+CHARSET\s*=\s*\w+", "", s, flags=re.IGNORECASE)
    return s.strip()

def format_sql_error(err_msg: str) -> str:
    low = err_msg.lower()
    if "unique constraint failed" in low:
        col = err_msg.split(":")[-1].strip()
        return f"Takroriy kalit xatosi ({col}): bu ustunga avval kiritilgan ID yoki noyob qiymatni qayta kirita olmaysiz!"
    if "not null constraint failed" in low:
        col = err_msg.split(":")[-1].strip()
        return f"Bo'sh qiymat xatosi ({col}): bu ustun NOT NULL qilib belgilangan, qiymat kiritish majburiy!"
    if "no such table" in low:
        tbl = err_msg.split(":")[-1].strip()
        return f"Bunday jadval topilmadi ({tbl}). Avval jadvalni yarating yoki SHOW TABLES; orqali mavjud jadvallarni ko'ring."
    if "no such column" in low:
        col = err_msg.split(":")[-1].strip()
        return f"Bunday ustun topilmadi ({col}). Matnli qiymatlarni qo'shtirnoq ichida ('Ali') yozganingizni tekshiring."
    if "table" in low and "already exists" in low:
        return "Bu nomdagi jadval allaqachon yaratilgan! Boshqa nom tanlang yoki CREATE TABLE IF NOT EXISTS yozing."
    return err_msg

@app.route("/api/teacher/status", methods=["GET"])
def api_teacher_status():
    return jsonify({"authenticated": bool(session.get("is_teacher"))})

@app.route("/api/teacher/login", methods=["POST"])
def api_teacher_login():
    data = request.get_json(force=True)
    login = (data.get("login") or "").strip()
    password = (data.get("password") or "").strip()
    conn = get_db()
    row = conn.execute("SELECT login, password FROM admin_settings WHERE id = 1").fetchone()
    conn.close()
    if row and login == row["login"] and password == row["password"]:
        session["is_teacher"] = True
        return jsonify({"ok": True})
    return jsonify({"ok": False, "error": "Login yoki parol noto'g'ri!"})

@app.route("/api/teacher/change_credentials", methods=["POST"])
def api_teacher_change_credentials():
    if not session.get("is_teacher"):
        return jsonify({"ok": False, "error": "Avval tizimga kiring!"}), 403
    data = request.get_json(force=True)
    new_login = (data.get("new_login") or "").strip()
    new_password = (data.get("new_password") or "").strip()
    if len(new_login) < 3 or len(new_password) < 4:
        return jsonify({"ok": False, "error": "Yangi login kamida 3 ta, parol kamida 4 ta belgidan iborat bo'lsin!"})
    conn = get_db()
    conn.execute("UPDATE admin_settings SET login = ?, password = ? WHERE id = 1", (new_login, new_password))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})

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
        return jsonify({"ok": False, "error": "Jadval nomi faqat lotin harflari, raqamlar va '_' belgisidan iborat bo'lsin (raqam bilan boshlanmasin)."})
    if not columns:
        return jsonify({"ok": False, "error": "Kamida 1 ta ustun qo'shing!"})
    col_defs = []
    seen_cols = set()
    for col in columns:
        cname = (col.get("name") or "").strip()
        ctype = (col.get("type") or "TEXT").strip().upper()
        pk = bool(col.get("pk"))
        ai = bool(col.get("ai"))
        if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", cname):
            return jsonify({"ok": False, "error": f"Ustun nomi noto'g'ri: '{cname}'"})
        if cname.lower() in seen_cols:
            return jsonify({"ok": False, "error": f"Takroriy ustun nomi: '{cname}'"})
        seen_cols.add(cname.lower())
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
        conn = get_sandbox_db()
        conn.execute(sql)
        conn.commit()
        conn.close()
        return jsonify({"ok": True, "sql": sql, "tables": get_user_tables()})
    except Exception as e:
        return jsonify({"ok": False, "error": format_sql_error(str(e))})

@app.route("/api/drop_table", methods=["POST"])
def api_drop_table():
    data = request.get_json(force=True)
    t_name = (data.get("table_name") or "").strip()
    if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", t_name):
        return jsonify({"ok": False, "error": "Noto'g'ri jadval nomi!"})
    try:
        conn = get_sandbox_db()
        conn.execute(f'DROP TABLE IF EXISTS "{t_name}";')
        conn.commit()
        conn.close()
        return jsonify({"ok": True, "tables": get_user_tables()})
    except Exception as e:
        return jsonify({"ok": False, "error": format_sql_error(str(e))})

@app.route("/api/run_sql", methods=["POST"])
def api_run_sql():
    data = request.get_json(force=True)
    raw_sql = (data.get("sql") or "").strip()
    if not raw_sql:
        return jsonify({"ok": False, "error": "SQL kod kiritilmadi!"})

    conn = get_sandbox_db()
    conn.create_function("CONCAT", -1, lambda *args: "".join("" if a is None else str(a) for a in args))
    cur = conn.cursor()
    statements = [s.strip() for s in raw_sql.split(";") if s.strip()]
    last_headers = []
    last_rows = []
    affected = 0
    executed_count = 0
    try:
        for stmt in statements:
            mapped_stmt = translate_mysql_to_sqlite(stmt)
            cur.execute(mapped_stmt)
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
        return jsonify({
            "ok": False,
            "error": f"{executed_count + 1}-buyruqda xato: {format_sql_error(str(e))}",
            "bad_statement": statements[executed_count] if executed_count < len(statements) else raw_sql
        })

def build_typing_blanks(sql_ans: str):
    keywords_priority = [
        "GROUP BY", "ORDER BY", "INNER JOIN", "LEFT JOIN", "RIGHT JOIN",
        "INSERT INTO", "SELECT", "FROM", "WHERE", "HAVING", "LIMIT",
        "OFFSET", "DISTINCT", "UPDATE", "SET", "DELETE", "VALUES",
        "BETWEEN", "LIKE", "IN", "ON"
    ]
    found_matches = []
    occupied_spans = []
    for kw in keywords_priority:
        for m in re.finditer(rf"\b{re.escape(kw)}\b", sql_ans, flags=re.IGNORECASE):
            s, e = m.start(), m.end()
            if not any(not (e <= os_ or s >= oe_) for os_, oe_ in occupied_spans):
                found_matches.append((s, e, m.group(0)))
                occupied_spans.append((s, e))
    found_matches.sort(key=lambda x: x[0])

    if len(found_matches) >= 2:
        chosen = sorted(random.sample(found_matches, 2), key=lambda x: x[0])
    elif len(found_matches) == 1:
        chosen = found_matches
    else:
        tokens = list(re.finditer(r"[A-Za-z_][A-Za-z0-9_]*", sql_ans))
        if len(tokens) >= 2:
            chosen = [(m.start(), m.end(), m.group(0)) for m in sorted(random.sample(tokens, 2), key=lambda x: x.start())]
        elif len(tokens) == 1:
            m = tokens[0]
            chosen = [(m.start(), m.end(), m.group(0))]
        else:
            return {"parts": [sql_ans], "answers": []}

    parts = []
    answers = []
    last_idx = 0
    for s, e, val in chosen:
        parts.append(sql_ans[last_idx:s])
        answers.append(val)
        last_idx = e
    parts.append(sql_ans[last_idx:])
    return {"parts": parts, "answers": answers}

def build_bug_fixer_item(sql_ans: str):
    bug_replacements = [
        ("SELECT", "SELEC"), ("FROM", "FORM"), ("WHERE", "WHER"),
        ("GROUP BY", "GROUP"), ("ORDER BY", "ORDER"), ("VALUES", "VALUE"),
        ("UPDATE", "UPDAT"), ("DELETE", "DELET"), ("JOIN", "JION"),
        ("HAVING", "HAVIN"), ("DISTINCT", "DISTINC")
    ]
    buggy = sql_ans
    changed = False
    for orig, broken in bug_replacements:
        if re.search(rf"\b{orig}\b", buggy, flags=re.IGNORECASE):
            buggy = re.sub(rf"\b{orig}\b", broken, buggy, count=1, flags=re.IGNORECASE)
            changed = True
            break
    if not changed:
        buggy = sql_ans.rstrip(";") + " WHER id = 1;"
    return buggy

def build_table_simulator():
    scenarios = [
        {
            "table_name": "xodimlar",
            "headers": ["id", "ism", "bolim", "maosh"],
            "rows": [
                [1, "Ali", "IT", 800],
                [2, "Vali", "HR", 500],
                [3, "Dilnoza", "IT", 950],
                [4, "Jasur", "Savdo", 600]
            ],
            "query": "SELECT COUNT(*) AS natija FROM xodimlar WHERE bolim = 'IT';",
            "answer": "2",
            "options": ["1", "2", "3", "4"]
        },
        {
            "table_name": "mahsulotlar",
            "headers": ["id", "nomi", "narx", "soni"],
            "rows": [
                [1, "Noutbuk", 700, 3],
                [2, "Sichqoncha", 20, 15],
                [3, "Monitor", 250, 4],
                [4, "Klaviatura", 45, 10]
            ],
            "query": "SELECT nomi FROM mahsulotlar ORDER BY narx DESC LIMIT 1;",
            "answer": "Noutbuk",
            "options": ["Noutbuk", "Monitor", "Klaviatura", "Sichqoncha"]
        },
        {
            "table_name": "talabalar",
            "headers": ["id", "ism", "ball"],
            "rows": [
                [1, "Aziza", 90],
                [2, "Bobur", 60],
                [3, "Malika", 80],
                [4, "Sardor", 50]
            ],
            "query": "SELECT AVG(ball) FROM talabalar;",
            "answer": "70",
            "options": ["65", "70", "75", "80"]
        },
        {
            "table_name": "buyurtmalar",
            "headers": ["id", "mijoz", "summa"],
            "rows": [
                [1, "Olim", 120],
                [2, "Olim", 180],
                [3, "Zarina", 200],
                [4, "Kamol", 90]
            ],
            "query": "SELECT SUM(summa) FROM buyurtmalar WHERE mijoz = 'Olim';",
            "answer": "300",
            "options": ["120", "180", "300", "590"]
        },
        {
            "table_name": "kurslar",
            "headers": ["id", "fan", "holat"],
            "rows": [
                [1, "SQL", "Faol"],
                [2, "Python", "Faol"],
                [3, "C++", "Yopiq"],
                [4, "Linux", "Faol"]
            ],
            "query": "SELECT COUNT(*) FROM kurslar WHERE holat != 'Faol';",
            "answer": "1",
            "options": ["0", "1", "3", "4"]
        }
    ]
    item = random.choice(scenarios)
    opts = list(item["options"])
    random.shuffle(opts)
    return {
        "table_name": item["table_name"],
        "headers": item["headers"],
        "rows": item["rows"],
        "query": item["query"],
        "answer": item["answer"],
        "options": opts
    }

def build_match_pairs():
    all_pairs = [
        ("SELECT DISTINCT", "Takrorlanuvchi qiymatlarni olib tashlaydi"),
        ("GROUP BY", "Qatorlarni umumiy qiymat bo'yicha guruhlaydi"),
        ("HAVING", "Guruhlangan natijalarga agregat shart qo'yadi"),
        ("ORDER BY ... DESC", "Natijalarni kamayish tartibida saralaydi"),
        ("LEFT JOIN", "Chap jadvaldagi barcha qatorlarni saqlab bog'laydi"),
        ("TRUNCATE TABLE", "Jadval tuzilmasini saqlab, ichini tozalaydi"),
        ("ROLLBACK", "Tranzaksiyadagi o'zgarishlarni bekor qiladi"),
        ("COALESCE(a, b)", "Birinchi NULL bo'lmagan qiymatni qaytaradi"),
        ("PRIMARY KEY", "Har bir qatorni yagona identifikatsiya qiladi"),
        ("BETWEEN a AND b", "Qiymatning berilgan oraliqda ekanini tekshiradi")
    ]
    chosen = random.sample(all_pairs, 4)
    left = [{"id": i, "code": p[0]} for i, p in enumerate(chosen)]
    right = [{"id": i, "desc": p[1]} for i, p in enumerate(chosen)]
    random.shuffle(right)
    return {"left": left, "right": right}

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
        typing_data = build_typing_blanks(sql_ans)

        raw_words = [w for w in sql_ans.rstrip(";").split() if len(w) >= 2]
        target_word = random.choice(raw_words) if raw_words else sql_ans
        blanked_sql = sql_ans.replace(target_word, "________", 1)
        blank_distractors = ["SELECT", "WHERE", "FROM", "GROUP BY", "ORDER BY", "HAVING", "DISTINCT", "LIMIT", "INNER JOIN", "UPDATE", "DELETE", "VALUES", "COUNT(*)", "AVG(narx)"]
        blank_opts = [target_word] + random.sample([d for d in blank_distractors if d.upper() != target_word.upper()], 3)
        random.shuffle(blank_opts)

        is_true_stmt = random.choice([True, False])
        shown_tf_sql = sql_ans if is_true_stmt else q["options"][(q["correct"] + 1) % 4]

        result.append({
            "topic": q["topic"],
            "question": clean_q,
            "options": q["options"],
            "correct": q["correct"],
            "sql_answer": sql_ans,
            "typing_parts": typing_data["parts"],
            "typing_answers": typing_data["answers"],
            "blanked_sql": blanked_sql,
            "blank_answer": target_word,
            "blank_options": blank_opts,
            "buggy_sql": build_bug_fixer_item(sql_ans),
            "sim": build_table_simulator(),
            "match": build_match_pairs(),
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
        return jsonify({"ok": False, "error": "Ruxsat yo'q! Avval Kirish bo'limidan login va parol bilan kiring."}), 403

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
    data = request.get_json(force=True)
    host_name = (data.get("host_name") or "Admin").strip()[:30] or "Admin"
    mode = data.get("mode") or "classic_test"
    selected_topics = data.get("topics") or TOPICS
    count = max(1, min(100, int(data.get("count", 10))))
    time_mode = data.get("time_mode") if data.get("time_mode") in ("per_q", "total") else "per_q"
    time_sec = max(5, min(7200, int(data.get("time_sec", 30))))

    questions_pack = generate_question_pack(selected_topics, count)
    if not questions_pack:
        return jsonify({"ok": False, "error": "Tanlangan mavzularda savollar topilmadi!"})

    conn = get_db()
    cur = conn.cursor()
    code = gen_room_code()
    while cur.execute("SELECT 1 FROM game_rooms WHERE room_code = ?", (code,)).fetchone():
        code = gen_room_code()

    cur.execute(
        "INSERT INTO game_rooms (room_code, host_name, mode, count, time_mode, time_sec, questions_json, status) VALUES (?, ?, ?, ?, ?, ?, ?, 'waiting')",
        (code, host_name, mode, count, time_mode, time_sec, json.dumps(questions_pack, ensure_ascii=False))
    )
    conn.commit()
    conn.close()
    return jsonify({
        "ok": True,
        "room_code": code,
        "host_name": host_name,
        "mode": mode,
        "count": count,
        "time_mode": time_mode,
        "time_sec": time_sec,
        "status": "waiting"
    })

@app.route("/api/room/start", methods=["POST"])
def api_room_start():
    data = request.get_json(force=True)
    code = (data.get("room_code") or "").strip().upper()
    conn = get_db()
    conn.execute("UPDATE game_rooms SET status = 'active' WHERE room_code = ?", (code,))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})

@app.route("/api/room/close", methods=["POST"])
def api_room_close():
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
    if room["status"] == "closed":
        conn.close()
        return jsonify({"ok": False, "error": "Bu xona yakunlangan!"})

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
        "status": room["status"],
        "mode": room["mode"],
        "count": room["count"],
        "time_mode": room["time_mode"],
        "time_sec": room["time_sec"],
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
        "time_mode": room["time_mode"],
        "time_sec": room["time_sec"],
        "total_questions": room["count"],
        "players_count": len(leaderboard),
        "leaderboard": leaderboard
    })

@app.route("/api/rooms/history", methods=["GET"])
def api_rooms_history():
    conn = get_db()
    rows = conn.execute("""
        SELECT r.room_code, r.mode, r.count, r.time_mode, r.time_sec, r.status, r.created_at,
               (SELECT COUNT(*) FROM room_players p WHERE p.room_code = r.room_code) AS players_count
        FROM game_rooms r
        ORDER BY r.created_at DESC
        LIMIT 30
    """).fetchall()
    conn.close()
    return jsonify({
        "ok": True,
        "rooms": [dict(r) for r in rows]
    })

HTML_TEMPLATE = '''<!DOCTYPE html>
<html lang="uz">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>MySQL Master Studio</title>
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

  .topbar { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px; background: rgba(13, 21, 42, 0.92); backdrop-filter: blur(12px); border: 1px solid var(--border); border-radius: 18px; padding: 14px 18px; margin-bottom: 20px; box-shadow: 0 10px 30px rgba(0,0,0,0.35); }
  .brand { display: flex; align-items: center; gap: 12px; }
  .logo-badge { width: 42px; height: 42px; border-radius: 12px; background: linear-gradient(135deg, #0ea5e9, #2563eb); display: flex; align-items: center; justify-content: center; font-weight: 800; font-size: 16px; color: #fff; box-shadow: 0 4px 15px rgba(14,165,233,0.4); }
  .brand h1 { font-size: 18px; font-weight: 700; letter-spacing: -0.3px; }
  .brand span { font-size: 11.5px; color: var(--text-muted); display: block; margin-top: 2px; }

  .nav-tabs { display: flex; flex-wrap: wrap; gap: 7px; }
  .nav-btn { background: var(--bg-panel); color: var(--text-muted); border: 1px solid var(--border); padding: 9px 13px; border-radius: 12px; font-size: 13px; font-weight: 600; cursor: pointer; transition: all 0.2s ease; display: flex; align-items: center; gap: 6px; }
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
  .topic-item { text-align: left; background: var(--bg-panel); border: 1px solid var(--border); color: var(--text-main); padding: 11px 13px; border-radius: 12px; font-size: 13px; font-weight: 600; cursor: pointer; transition: 0.2s; }
  .topic-item:hover { border-color: var(--primary); }
  .topic-item.active { background: linear-gradient(135deg, rgba(37,99,235,0.25), rgba(14,165,233,0.15)); border-color: #38bdf8; color: #38bdf8; }
  .code-box { background: #050914; border: 1px solid #1e293b; border-radius: 12px; padding: 14px; font-family: 'Fira Code', Consolas, monospace; font-size: 13.5px; color: #38bdf8; overflow-x: auto; white-space: pre-wrap; margin: 10px 0; line-height: 1.55; }
  .bullet-list { padding-left: 20px; color: #cbd5e1; line-height: 1.7; font-size: 14px; margin: 8px 0; }
  .info-callout { background: rgba(59, 130, 246, 0.1); border-left: 3px solid #3b82f6; padding: 12px 14px; border-radius: 8px; margin: 10px 0; font-size: 14px; color: #e2e8f0; line-height: 1.6; }
  .warn-callout { background: rgba(245, 158, 11, 0.1); border-left: 3px solid #f59e0b; padding: 12px 14px; border-radius: 8px; margin: 10px 0; font-size: 13.5px; color: #fde68a; line-height: 1.6; }

  .ide-grid { display: grid; grid-template-columns: 1.35fr 1fr; gap: 18px; }
  textarea.sql-editor { width: 100%; min-height: 200px; background: #050914; color: #38bdf8; border: 1px solid var(--border); border-radius: 14px; padding: 16px; font-family: 'Fira Code', Consolas, monospace; font-size: 14.5px; line-height: 1.6; resize: vertical; outline: none; }
  textarea.sql-editor:focus { border-color: var(--primary); box-shadow: 0 0 0 3px rgba(59,130,246,0.15); }
  .btn { border: none; border-radius: 11px; padding: 10px 16px; font-size: 13.5px; font-weight: 600; cursor: pointer; transition: 0.2s; display: inline-flex; align-items: center; justify-content: center; gap: 7px; }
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

  .quick-sql-chips { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 10px; }
  .quick-chip { background: #0f1c3a; border: 1px solid #263c6e; color: #7dd3fc; padding: 5px 10px; border-radius: 8px; font-family: monospace; font-size: 12px; cursor: pointer; }
  .quick-chip:hover { border-color: #38bdf8; color: #fff; }

  .error-banner { background: rgba(239, 68, 68, 0.14); border: 1.5px solid #ef4444; color: #fca5a5; padding: 14px 16px; border-radius: 12px; margin-top: 14px; font-size: 13.5px; line-height: 1.5; }
  .error-banner strong { color: #f87171; display: block; margin-bottom: 4px; font-size: 14px; }
  .success-banner { background: rgba(16, 185, 129, 0.12); border: 1px solid rgba(16, 185, 129, 0.4); color: #6ee7b7; padding: 10px 14px; border-radius: 10px; margin-top: 14px; font-size: 13px; }

  .table-wrap { overflow-x: auto; margin-top: 12px; border: 1px solid var(--border); border-radius: 12px; }
  table.res-table { width: 100%; border-collapse: collapse; font-size: 13.5px; }
  table.res-table th { background: #131f3d; color: #38bdf8; text-align: left; padding: 11px 14px; border-bottom: 1px solid var(--border); font-weight: 600; }
  table.res-table td { padding: 10px 14px; border-bottom: 1px solid rgba(30,45,82,0.6); color: #e2e8f0; }
  table.res-table tr:hover td { background: rgba(59,130,246,0.06); }

  .rank-pill { display: inline-flex; align-items: center; gap: 6px; padding: 5px 12px; border-radius: 999px; font-weight: 800; font-size: 13px; letter-spacing: 0.2px; }
  .rank-gold { background: linear-gradient(135deg, rgba(250, 204, 21, 0.24), rgba(234, 179, 8, 0.12)); border: 1.5px solid #facc15; color: #fde047; }
  .rank-silver { background: linear-gradient(135deg, rgba(226, 232, 240, 0.22), rgba(148, 163, 184, 0.12)); border: 1.5px solid #cbd5e1; color: #f1f5f9; }
  .rank-bronze { background: linear-gradient(135deg, rgba(251, 146, 60, 0.22), rgba(194, 65, 12, 0.12)); border: 1.5px solid #fb923c; color: #fdba74; }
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
  .opt-btn.selected-ans { background: rgba(59, 130, 246, 0.25) !important; border-color: #3b82f6 !important; color: #93c5fd !important; }

  .blocks-pool { display: flex; flex-wrap: wrap; gap: 10px; margin: 14px 0; }
  .sql-chip { background: linear-gradient(135deg, #1e293b, #0f172a); border: 1.5px solid #38bdf8; color: #e0f2fe; padding: 11px 16px; border-radius: 11px; font-family: 'Fira Code', Consolas, monospace; font-size: 14px; font-weight: 600; cursor: pointer; transition: 0.15s; user-select: none; }
  .sql-chip:hover { transform: translateY(-2px); box-shadow: 0 5px 15px rgba(56,189,248,0.25); }
  .sql-chip.selected { background: #2563eb; border-color: #60a5fa; color: #fff; }

  .typing-sentence-box { background: #050914; border: 1.5px solid #1e3a8a; border-radius: 14px; padding: 18px; font-family: 'Fira Code', Consolas, monospace; font-size: 16px; line-height: 2.2; color: #e2e8f0; margin: 12px 0; }
  .blank-keyboard-input { display: inline-block; width: 155px; background: #0f172a; border: 2px solid #38bdf8; color: #fde047; font-family: 'Fira Code', Consolas, monospace; font-size: 15px; font-weight: 700; padding: 4px 10px; border-radius: 8px; text-align: center; outline: none; margin: 0 4px; text-transform: uppercase; }
  .blank-keyboard-input:focus { border-color: #10b981; box-shadow: 0 0 0 3px rgba(16,185,129,0.25); }

  .match-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 12px; }
  .match-col { display: flex; flex-direction: column; gap: 10px; }
  .match-item { background: var(--bg-panel); border: 1.5px solid var(--border); padding: 13px 15px; border-radius: 12px; cursor: pointer; font-size: 14px; font-weight: 600; transition: 0.2s; }
  .match-item:hover { border-color: #38bdf8; }
  .match-item.active-pick { border-color: #fbbf24; background: rgba(245, 158, 11, 0.18); color: #fde047; }
  .match-item.matched-ok { border-color: #10b981; background: rgba(16, 185, 129, 0.16); color: #6ee7b7; cursor: default; }
  .match-item.matched-err { border-color: #ef4444; background: rgba(239, 68, 68, 0.2); }

  .q-nav-pills { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 14px; }
  .q-nav-dot { width: 34px; height: 34px; border-radius: 9px; border: 1px solid var(--border); background: var(--bg-panel); color: #cbd5e1; font-weight: 700; font-size: 13px; cursor: pointer; }
  .q-nav-dot.current { border-color: #38bdf8; background: #2563eb; color: #fff; }
  .q-nav-dot.answered { border-color: #10b981; background: rgba(16,185,129,0.2); color: #6ee7b7; }

  .games-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(310px, 1fr)); gap: 16px; }
  .game-card { background: linear-gradient(160deg, #101b36, #0b1224); border: 1px solid var(--border); border-radius: 16px; padding: 20px; transition: 0.25s; display: flex; flex-direction: column; justify-content: space-between; }
  .game-card:hover { border-color: #38bdf8; transform: translateY(-3px); box-shadow: 0 12px 28px rgba(0,0,0,0.4); }
  .game-icon { font-size: 30px; margin-bottom: 10px; }

  .live-badge { display: inline-flex; align-items: center; gap: 6px; background: rgba(16,185,129,0.18); color: #6ee7b7; border: 1px solid rgba(16,185,129,0.45); padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 700; }
  .live-dot { width: 8px; height: 8px; border-radius: 50%; background: #10b981; animation: pulse 1s infinite; }

  .qr-box { background: #fff; padding: 10px; border-radius: 14px; display: inline-flex; flex-direction: column; align-items: center; justify-content: center; box-shadow: 0 8px 25px rgba(0,0,0,0.4); }
  .qr-box img { width: 156px; height: 156px; display: block; }

  .modal-backdrop { position: fixed; inset: 0; background: rgba(2, 6, 23, 0.82); backdrop-filter: blur(6px); display: none; align-items: center; justify-content: center; z-index: 999; padding: 16px; }
  .modal-backdrop.open { display: flex; }
  .modal-box { background: var(--bg-card); border: 1px solid #2e4375; border-radius: 20px; max-width: 780px; width: 100%; max-height: 90vh; overflow-y: auto; padding: 24px; box-shadow: 0 25px 60px rgba(0,0,0,0.65); }

  @media (max-width: 960px) {
    .split-layout, .ide-grid { grid-template-columns: 1fr; }
    .topic-menu { max-height: 240px; }
  }
  @media (max-width: 640px) {
    .config-grid, .options-grid, .match-grid { grid-template-columns: 1fr; }
    .topbar { padding: 12px; }
    .nav-btn { padding: 8px 11px; font-size: 12px; }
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
        <span>SQL O'quv, Amaliyot va Jonli Musobaqa Platformasi</span>
      </div>
    </div>
    <nav class="nav-tabs">
      <button class="nav-btn active" onclick="switchTab('darslar', this)">📚 0 dan Pro gacha</button>
      <button class="nav-btn" onclick="switchTab('qollanma', this)">📖 To'liq Qo'llanma</button>
      <button class="nav-btn" onclick="switchTab('ide', this)">💻 SQL Maydoni</button>
      <button class="nav-btn" onclick="switchTab('testlar', this)">📝 Testlar</button>
      <button class="nav-btn" onclick="switchTab('oyinlar', this)">🎮 O'yinlar</button>
      <button class="nav-btn" onclick="switchTab('jonli', this)">🌐 Jonli Xona</button>
      <button class="nav-btn" onclick="switchTab('qoshish', this)">🔐 Kirish</button>
    </nav>
  </header>

  <!-- 0 DAN PRO GACHA -->
  <section id="sec-darslar" class="section active">
    <div class="split-layout">
      <div class="card">
        <div class="card-title">📚 0 dan Pro gacha</div>
        <div class="card-sub">Bosqichma-bosqich amaliy SQL kursi</div>
        <div class="topic-menu" id="darslarMenu"></div>
      </div>
      <div class="card" id="darslarContent"></div>
    </div>
  </section>

  <!-- TO'LIQ QO'LLANMA -->
  <section id="sec-qollanma" class="section">
    <div class="split-layout">
      <div class="card">
        <div class="card-title">📖 To'liq Qo'llanma</div>
        <div class="card-sub">12 bo'limli mukammal SQL ma'lumotnoma</div>
        <div class="topic-menu" id="qollanmaMenu"></div>
      </div>
      <div class="card" id="qollanmaContent"></div>
    </div>
  </section>

  <!-- SQL MAYDONI -->
  <section id="sec-ide" class="section">
    <div class="ide-grid">
      <div class="card">
        <div class="card-title">💻 SQL Konsol</div>
        <div class="card-sub">SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, DROP, SHOW TABLES, DESCRIBE va boshqa barcha so'rovlarni bajaring</div>
        <div class="quick-sql-chips">
          <button class="quick-chip" onclick="insertQuickSql('SHOW TABLES;')">SHOW TABLES;</button>
          <button class="quick-chip" onclick="insertQuickSql('SELECT * FROM ')">SELECT * FROM ...</button>
          <button class="quick-chip" onclick="insertQuickSql('DESCRIBE ')">DESCRIBE ...</button>
          <button class="quick-chip" onclick="insertQuickSql('INSERT INTO ')">INSERT INTO ...</button>
          <button class="quick-chip" onclick="insertQuickSql('UPDATE ')">UPDATE ...</button>
          <button class="quick-chip" onclick="insertQuickSql('DELETE FROM ')">DELETE FROM ...</button>
        </div>
        <textarea id="sqlEditor" class="sql-editor" placeholder="Masalan:
SHOW TABLES;
INSERT INTO talabalar (ism, ball) VALUES ('Ali', 90);
SELECT * FROM talabalar;"></textarea>
        <div style="display:flex; gap:10px; flex-wrap:wrap; margin-top:12px;">
          <button class="btn btn-success" onclick="runSQL()">▶ Kodni Bajarish</button>
          <button class="btn btn-secondary" onclick="document.getElementById('sqlEditor').value=''; document.getElementById('sqlOutput').innerHTML='';">🧹 Tozalash</button>
        </div>
        <div id="sqlOutput"></div>
      </div>

      <div class="card">
        <div class="card-title">🛠️ Jadval Yaratish</div>
        <div class="card-sub">Jadval nomi va ustunlarini belgilab yangi jadval oching</div>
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
        <div class="card-title" style="font-size:16px;">🗂️ Mavjud Jadvallar</div>
        <div id="userTablesList" style="margin-top:10px; max-height:340px; overflow-y:auto;"></div>
      </div>
    </div>
  </section>

  <!-- TESTLAR -->
  <section id="sec-testlar" class="section">
    <div id="testSetupCard" class="card">
      <div class="card-title">📝 Test Tuzish</div>
      <div class="card-sub">Mavzular, savollar soni va vaqt rejimini tanlang</div>
      <div class="config-grid">
        <div>
          <label style="font-size:13px; color:var(--text-muted); display:block; margin-bottom:6px;">Savollar soni (1 dan 100 gacha):</label>
          <input type="number" id="testCount" class="input-field" min="1" max="100" value="15">
        </div>
        <div>
          <label style="font-size:13px; color:var(--text-muted); display:block; margin-bottom:6px;">Vaqt rejimi:</label>
          <select id="testTimePreset" class="select-field">
            <option value="per_q:30" selected>Har 1 ta savol uchun — 30 soniya</option>
            <option value="per_q:15">Har 1 ta savol uchun — 15 soniya</option>
            <option value="per_q:60">Har 1 ta savol uchun — 60 soniya</option>
            <option value="total:300">Umumiy vaqt — 5 daqiqa (barcha savollar uchun)</option>
            <option value="total:600">Umumiy vaqt — 10 daqiqa (barcha savollar uchun)</option>
            <option value="total:900">Umumiy vaqt — 15 daqiqa (barcha savollar uchun)</option>
          </select>
        </div>
      </div>
      <div style="display:flex; justify-content:space-between; align-items:center; margin-top:10px;">
        <span style="font-size:13.5px; font-weight:600;">Mavzularni tanlang:</span>
        <div style="display:flex; gap:8px;">
          <button class="btn btn-secondary" style="padding:6px 10px; font-size:12px;" onclick="toggleAllCheckboxes('testTopicChk', true)">Barchasi</button>
          <button class="btn btn-secondary" style="padding:6px 10px; font-size:12px;" onclick="toggleAllCheckboxes('testTopicChk', false)">Tozalash</button>
        </div>
      </div>
      <div class="topics-checkbox-grid" id="testTopicsGrid"></div>
      <button class="btn btn-primary" style="width:100%; margin-top:18px; padding:14px; font-size:15px;" onclick="startBlockTest()">🚀 Testni Boshlash</button>
    </div>

    <div id="testActiveCard" class="card" style="display:none;">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:12px;">
        <div>
          <span id="testProgressText" style="font-weight:700; color:#38bdf8; font-size:15px;">Savol</span>
          <div style="height:6px; width:220px; background:#1e293b; border-radius:6px; margin-top:6px; overflow:hidden;">
            <div id="testProgressBar" style="height:100%; width:10%; background:#3b82f6; transition:0.3s;"></div>
          </div>
        </div>
        <div style="display:flex; align-items:center; gap:12px;">
          <div id="testTimer" class="timer-pill">00:30</div>
          <button class="btn btn-danger" onclick="finishBlockTest()">Yakunlash</button>
        </div>
      </div>

      <div id="testTotalNav" class="q-nav-pills" style="display:none;"></div>

      <div class="question-box">
        <div id="testQTopic" class="q-topic-tag">Mavzu</div>
        <div id="testQText" class="q-text">Savol</div>
        <div id="testOptions" class="options-grid"></div>
        <div id="testFeedback" style="margin-top:14px;"></div>
        <div id="testTotalControls" style="display:none; justify-content:space-between; margin-top:16px;">
          <button class="btn btn-secondary" onclick="navigateTotalTest(-1)">← Oldingi</button>
          <button class="btn btn-primary" onclick="navigateTotalTest(1)">Keyingi →</button>
        </div>
      </div>
    </div>

    <div id="testResultCard" class="card" style="display:none; text-align:center;">
      <h2 style="font-size:24px; margin-bottom:10px;">📊 Test Yakunlandi!</h2>
      <p id="testSummaryText" style="font-size:16px; color:#cbd5e1; margin-bottom:20px;"></p>
      <button class="btn btn-primary" onclick="resetBlockTest()">🔄 Yangi Test Tuzish</button>
    </div>
  </section>

  <!-- O'YINLAR (FAQAT YAKKA MASHQ UCHUN) -->
  <section id="sec-oyinlar" class="section">
    <div id="gamesHub">
      <div class="card" style="margin-bottom:18px;">
        <div class="card-title">🎮 Interaktiv SQL O'yinlar</div>
        <div class="card-sub">O'zingiz yoqtirgan o'yin turini tanlab yakka tartibda mashq qiling. Jamoaviy musobaqa uchun yuqoridagi <b>"🌐 Jonli Xona"</b> bo'limiga o'ting.</div>
        <div class="games-grid" id="gamesCardsGrid"></div>
      </div>
    </div>
  </section>

  <!-- JONLI XONA (ALOHIDA BO'LIM: XONA OCHISH, QR KOD, KOD ORQALI KIRISH, BOSHLASH VA REAL-TIME REYTING) -->
  <section id="sec-jonli" class="section">
    <div id="jonliTopPanels" class="split-layout" style="grid-template-columns: 1fr 1.25fr; margin-bottom: 18px;">
      <!-- 1. Xonaga kirish (Kod yoki QR orqali) -->
      <div class="card">
        <div class="card-title">🚪 Xonaga Qo'shilish</div>
        <div class="card-sub">Xona kodini kiriting yoki QR-kodni telefon kamerasi bilan skaner qiling</div>
        <div style="display:flex; flex-direction:column; gap:11px;">
          <input type="text" id="roomPlayerName" class="input-field" placeholder="Ism-familiyangiz...">
          <input type="text" id="joinRoomCodeInput" class="input-field" style="text-transform:uppercase; font-weight:700; letter-spacing:2px;" placeholder="XONA KODI (masalan: A7K9P2)">
          <div style="display:flex; gap:8px; flex-wrap:wrap;">
            <button class="btn btn-success" style="flex:1;" onclick="joinExistingRoom()">🚀 Xonaga Kirish</button>
            <button class="btn btn-secondary" onclick="openQrScannerModal()">📷 QR Skaner</button>
          </div>
          <button class="btn btn-secondary" onclick="openHistoryModal()">📜 Oldingi Xonalar Statistikasi</button>
        </div>
      </div>

      <!-- 2. Yangi Jonli Xona Ochish -->
      <div class="card">
        <div class="card-title">🌐 Yangi Jonli Xona Ochish</div>
        <div class="card-sub">O'yin yoki test turini tanlab xona oching, QR-kod va kodni talabalarga ulashing</div>
        <div class="config-grid" style="margin-bottom:10px;">
          <div>
            <label style="font-size:12.5px; color:var(--text-muted); display:block; margin-bottom:5px;">O'yin / Test turi:</label>
            <select id="liveRoomModeSelect" class="select-field"></select>
          </div>
          <div>
            <label style="font-size:12.5px; color:var(--text-muted); display:block; margin-bottom:5px;">Vaqt rejimi:</label>
            <select id="liveRoomTimePreset" class="select-field">
              <option value="per_q:30" selected>Har 1 ta savol — 30 soniya</option>
              <option value="per_q:15">Har 1 ta savol — 15 soniya</option>
              <option value="per_q:60">Har 1 ta savol — 60 soniya</option>
              <option value="total:300">Umumiy vaqt — 5 daqiqa</option>
              <option value="total:600">Umumiy vaqt — 10 daqiqa</option>
              <option value="total:900">Umumiy vaqt — 15 daqiqa</option>
            </select>
          </div>
        </div>
        <div style="display:grid; grid-template-columns: 140px 1fr; gap:10px; align-items:end; margin-bottom:12px;">
          <div>
            <label style="font-size:12.5px; color:var(--text-muted); display:block; margin-bottom:5px;">Savollar soni:</label>
            <input type="number" id="liveRoomCount" class="input-field" min="1" max="100" value="10">
          </div>
          <div style="display:flex; gap:8px; justify-content:flex-end;">
            <button class="btn btn-secondary" style="font-size:12px;" onclick="toggleAllCheckboxes('liveTopicChk', true)">Barcha mavzular</button>
            <button class="btn btn-secondary" style="font-size:12px;" onclick="toggleAllCheckboxes('liveTopicChk', false)">Tozalash</button>
          </div>
        </div>
        <div class="topics-checkbox-grid" id="liveTopicsGrid" style="max-height:145px; overflow-y:auto; margin-bottom:14px;"></div>
        <button class="btn btn-primary" style="width:100%; padding:13px;" onclick="createLiveRoomDirectly()">✨ Jonli Xona Yaratish (Kod & QR)</button>
      </div>
    </div>

    <!-- Xona egasi (Admin) boshqaruv paneli + QR + Real-Time statistika -->
    <div id="mainRoomMonitor" class="card" style="display:none; margin-bottom:18px; border-color:#2563eb;">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:18px; margin-bottom:16px;">
        <div style="display:flex; align-items:center; gap:18px; flex-wrap:wrap;">
          <div class="qr-box">
            <img id="roomQrImg" src="" alt="QR Kod">
            <span style="color:#0f172a; font-size:11px; font-weight:700; margin-top:4px;">Skaner qiling</span>
          </div>
          <div>
            <span style="font-size:12.5px; color:#94a3b8;">Xona kodi:</span>
            <div style="display:flex; align-items:center; gap:10px; margin-top:2px;">
              <span id="mainRoomCodeText" style="font-size:32px; font-weight:900; color:#fbbf24; letter-spacing:3px;">------</span>
              <button class="btn btn-secondary" style="padding:6px 11px; font-size:12px;" onclick="copyRoomLink()">📋 Havolani Nusxalash</button>
            </div>
            <div style="margin-top:6px;">
              <span id="mainRoomStatusBadge" class="live-badge"><span class="live-dot"></span> KUTILMOQDA</span>
            </div>
            <div id="mainRoomMetaText" style="font-size:13px; color:#cbd5e1; margin-top:6px;"></div>
          </div>
        </div>

        <div style="display:flex; gap:10px; flex-wrap:wrap;">
          <button id="startMainRoomBtn" class="btn btn-success" style="padding:13px 20px; font-size:15px;" onclick="startMainRoom()">▶ Boshlash</button>
          <button class="btn btn-danger" onclick="closeMainRoom()">⛔ Xonani Yakunlash</button>
        </div>
      </div>

      <div id="mainRoomStatsTable"></div>
    </div>

    <!-- Ishtirokchi kutish zali (Lobby) -->
    <div id="waitingLobbyCard" class="card" style="display:none; text-align:center; padding:34px 20px; margin-bottom:18px; border-color:#3b82f6;">
      <div style="font-size:42px; margin-bottom:10px;">⏳</div>
      <h2 style="font-size:22px; color:#38bdf8; margin-bottom:8px;">Xonaga muvaffaqiyatli qo'shildingiz!</h2>
      <p style="color:#cbd5e1; font-size:15px; margin-bottom:14px;">
        Admin <b>"▶ Boshlash"</b> tugmasini bosishi kutilmoqda. Boshlangan zahoti savollar avtomatik ochiladi.
      </p>
      <div id="lobbyPlayersList" style="max-width:540px; margin:0 auto 18px; color:#fde047; font-weight:600;"></div>
      <button class="btn btn-secondary" onclick="leaveWaitingLobby()">← Xonadan Chiqish</button>
    </div>
  </section>

  <!-- UMUMIY O'YIN ARENASI (HAM YAKKA O'YIN, HAM JONLI XONA UCHUN) -->
  <div id="activeGameArena" class="card" style="display:none; margin-top:10px;">
    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:12px;">
      <button class="btn btn-secondary" onclick="exitGame()">← Chiqish</button>
      <div style="text-align:center;">
        <h3 id="gameActiveTitle" style="font-size:18px; color:#38bdf8;">O'yin</h3>
        <span id="gameActiveProgress" style="font-size:13px; color:#fbbf24;"></span>
      </div>
      <div id="gameTimer" class="timer-pill">00:30</div>
    </div>

    <div id="gameTotalNav" class="q-nav-pills" style="display:none;"></div>

    <div class="question-box">
      <div id="gameQTopic" class="q-topic-tag">Mavzu</div>
      <div id="gameQText" class="q-text">Topshiriq</div>
      <div id="gameDynamicBody" style="margin-top:16px;"></div>
      <div id="gameFeedback" style="margin-top:14px;"></div>
      <div id="gameTotalControls" style="display:none; justify-content:space-between; margin-top:16px;">
        <button class="btn btn-secondary" onclick="navigateTotalGame(-1)">← Oldingi</button>
        <button class="btn btn-success" onclick="finishTotalGameEarly()">✅ Barchasini Yakunlash</button>
        <button class="btn btn-primary" onclick="navigateTotalGame(1)">Keyingi →</button>
      </div>
    </div>
  </div>

  <!-- KIRISH (FAQAT TEST/SAVOL QO'SHISH VA LOGIN-PAROL O'ZGARTIRISH) -->
  <section id="sec-qoshish" class="section">
    <div id="teacherLoginCard" class="card" style="max-width:440px; margin:20px auto;">
      <div class="card-title">🔐 Tizimga Kirish</div>
      <div class="card-sub">Bazaga yangi savollar qo'shish uchun login va parolni kiriting</div>
      <div style="display:flex; flex-direction:column; gap:12px;">
        <input type="text" id="teacherLoginInput" class="input-field" placeholder="Login">
        <input type="password" id="teacherPassInput" class="input-field" placeholder="Parol">
        <button class="btn btn-primary" onclick="teacherLogin()">🔓 Kirish</button>
        <div id="teacherLoginMsg"></div>
      </div>
    </div>

    <div id="teacherDashboard" style="display:none; max-width:920px; margin:0 auto;">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:16px;">
        <h2 style="font-size:19px; color:#38bdf8;">➕ Bazaga Savol Qo'shish</h2>
        <button class="btn btn-danger" onclick="teacherLogout()">🚪 Chiqish</button>
      </div>

      <div class="split-layout" style="grid-template-columns: 1.35fr 1fr;">
        <div class="card">
          <div class="card-title">📝 Yangi Savol Kiritish</div>
          <div class="card-sub">Qo'shilgan savol darhol test va o'yinlar bazasiga tushadi</div>
          <div style="display:flex; flex-direction:column; gap:11px;">
            <select id="addTopic" class="select-field"></select>
            <input type="text" id="addQText" class="input-field" placeholder="Savol matnini kiriting...">
            <input type="text" id="addOptA" class="input-field" placeholder="A variant">
            <input type="text" id="addOptB" class="input-field" placeholder="B variant">
            <input type="text" id="addOptC" class="input-field" placeholder="C variant">
            <input type="text" id="addOptD" class="input-field" placeholder="D variant">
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
          <div class="card-title">🔑 Login va Parolni O'zgartirish</div>
          <div class="card-sub">Yangi login va parol bazada doimiy saqlanadi</div>
          <div style="display:flex; flex-direction:column; gap:11px;">
            <input type="text" id="newAdminLogin" class="input-field" placeholder="Yangi login">
            <input type="password" id="newAdminPass" class="input-field" placeholder="Yangi parol">
            <button class="btn btn-warning" onclick="changeAdminCredentials()">🔄 Yangilash</button>
            <div id="credChangeMsg"></div>
          </div>
        </div>
      </div>
    </div>
  </section>
</div>

<!-- Yakka O'yin Sozlamalari Modali -->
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
        <label style="font-size:13px; color:var(--text-muted); display:block; margin-bottom:6px;">Vaqt rejimi:</label>
        <select id="gameTimePreset" class="select-field">
          <option value="per_q:30" selected>Har 1 ta savol uchun — 30 soniya</option>
          <option value="per_q:15">Har 1 ta savol uchun — 15 soniya</option>
          <option value="per_q:60">Har 1 ta savol uchun — 60 soniya</option>
          <option value="total:300">Umumiy vaqt — 5 daqiqa</option>
          <option value="total:600">Umumiy vaqt — 10 daqiqa</option>
          <option value="total:900">Umumiy vaqt — 15 daqiqa</option>
        </select>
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
    <div style="display:flex; gap:10px; flex-wrap:wrap; justify-content:flex-end; margin-top:20px;">
      <button class="btn btn-secondary" onclick="closeGameSetup()">Bekor qilish</button>
      <button class="btn btn-primary" onclick="launchSoloGame()">▶ Boshlash</button>
    </div>
  </div>
</div>

<!-- QR Skaner Modali (Kamera orqali) -->
<div id="qrScannerModal" class="modal-backdrop">
  <div class="modal-box" style="max-width:480px; text-align:center;">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
      <h3 style="font-size:18px; color:#38bdf8;">📷 QR Kodni Skaner Qiling</h3>
      <button class="btn btn-secondary" style="padding:5px 11px;" onclick="closeQrScannerModal()">✕</button>
    </div>
    <p style="font-size:13px; color:#cbd5e1; margin-bottom:12px;">Kamerani xona QR-kodiga qarating yoki telefon kamerasi orqali skaner qiling.</p>
    <video id="qrVideo" autoplay playsinline style="width:100%; border-radius:14px; background:#000; border:1px solid var(--border);"></video>
    <div id="qrScanStatus" style="margin-top:10px; font-size:13px; color:#fbbf24;">Kamera ishga tushirilmoqda...</div>
  </div>
</div>

<!-- Batafsil tahlil modali -->
<div id="playerDetailModal" class="modal-backdrop">
  <div class="modal-box">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
      <h3 id="detailModalTitle" style="font-size:18px; color:#38bdf8;">Natijalar tahlili</h3>
      <button class="btn btn-secondary" style="padding:5px 11px;" onclick="document.getElementById('playerDetailModal').classList.remove('open')">✕</button>
    </div>
    <div id="detailModalBody"></div>
  </div>
</div>

<!-- Saqlangan statistikalar modali -->
<div id="historyModal" class="modal-backdrop">
  <div class="modal-box">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
      <h3 style="font-size:18px; color:#38bdf8;">📜 Saqlangan Xonalar va Statistikalar</h3>
      <button class="btn btn-secondary" style="padding:5px 11px;" onclick="document.getElementById('historyModal').classList.remove('open')">✕</button>
    </div>
    <div id="historyModalBody"></div>
  </div>
</div>

<script>
const TOPICS = {{ topics | tojson }};
const LESSONS = {{ lessons | tojson }};
const REF_GUIDE = {{ ref_guide | tojson }};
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
  let t = (qText || '').trim();
  while (true) {
    const nt = t.replace(/^(?:savol\s*)?(?:\[\s*#?\d+\s*\]|\(\s*#?\d+\s*\)|#?\d+)\s*[\.\)\:\-\]]*\s*/i, '').trim();
    if (nt === t) break;
    t = nt;
  }
  return t;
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
  const liveGrid = document.getElementById('liveTopicsGrid');
  const addSel = document.getElementById('addTopic');
  const gamesCardsGrid = document.getElementById('gamesCardsGrid');
  const liveModeSel = document.getElementById('liveRoomModeSelect');

  GAME_MODES.forEach((gm) => {
    liveModeSel.innerHTML += `<option value="${gm.id}">${gm.icon} ${gm.title}</option>`;
    if (gm.id !== 'classic_test') {
      gamesCardsGrid.innerHTML += `
        <div class="game-card">
          <div>
            <div class="game-icon">${gm.icon}</div>
            <div class="card-title">${gm.title}</div>
            <div class="card-sub">${gm.desc}</div>
          </div>
          <button class="btn btn-primary" onclick="openGameSetup('${gm.id}')">▶ O'yinni Boshlash</button>
        </div>
      `;
    }
  });

  TOPICS.forEach((t, idx) => {
    const b1 = document.createElement('button');
    b1.className = 'topic-item' + (idx === 0 ? ' active' : '');
    b1.textContent = t;
    b1.onclick = () => {
      document.querySelectorAll('#darslarMenu .topic-item').forEach(el => el.classList.remove('active'));
      b1.classList.add('active');
      renderZeroToProLesson(t);
    };
    dMenu.appendChild(b1);

    testGrid.innerHTML += `<label class="topic-chk"><input type="checkbox" class="testTopicChk" value="${t}" checked><span>${t}</span></label>`;
    gameGrid.innerHTML += `<label class="topic-chk"><input type="checkbox" class="gameTopicChk" value="${t}" checked><span>${t}</span></label>`;
    liveGrid.innerHTML += `<label class="topic-chk"><input type="checkbox" class="liveTopicChk" value="${t}" checked><span>${t}</span></label>`;
    addSel.innerHTML += `<option value="${t}">${t}</option>`;
  });

  const refKeys = Object.keys(REF_GUIDE);
  refKeys.forEach((rk, idx) => {
    const b2 = document.createElement('button');
    b2.className = 'topic-item' + (idx === 0 ? ' active' : '');
    b2.textContent = rk;
    b2.onclick = () => {
      document.querySelectorAll('#qollanmaMenu .topic-item').forEach(el => el.classList.remove('active'));
      b2.classList.add('active');
      renderReferenceSection(rk);
    };
    qMenu.appendChild(b2);
  });

  renderZeroToProLesson(TOPICS[0]);
  renderReferenceSection(refKeys[0]);
}

function renderZeroToProLesson(topic) {
  const data = LESSONS[topic];
  if (!data) return;
  const stepsHtml = data.steps.map(s => `<li>${s}</li>`).join('');
  const mistakesHtml = data.mistakes.map(m => `<li>${m}</li>`).join('');
  document.getElementById('darslarContent').innerHTML = `
    <div class="q-topic-tag">0 dan Pro gacha • Amaliy Dars</div>
    <h2 style="font-size:22px; margin-bottom:10px; color:#fff;">${data.title}</h2>
    <div class="info-callout"><strong>🎯 Nima uchun kerak?</strong><br>${data.why}</div>
    <p style="color:#cbd5e1; line-height:1.7; font-size:14.5px; margin:12px 0;">${data.desc}</p>
    <h4 style="color:#38bdf8; margin-top:14px;">🪜 Qadam-baqadam qo'llash tartibi:</h4>
    <ul class="bullet-list">${stepsHtml}</ul>
    <h4 style="color:#38bdf8; margin-top:14px;">📌 Sintaksis va Namunalar:</h4>
    <div class="code-box">${data.syntax}</div>
    <div class="warn-callout"><strong>⚠️ Ko'p uchraydigan xatolar:</strong><ul class="bullet-list" style="margin-top:4px;">${mistakesHtml}</ul></div>
    <h4 style="color:#10b981; margin-top:14px;">✅ Amaliy Mashq:</h4>
    <div class="code-box" style="color:#6ee7b7;">${data.example}</div>
    <button class="btn btn-primary" style="margin-top:10px;" onclick="tryInIDE(\`${data.example.replace(/`/g, '')}\`)">💻 SQL Maydonida Sinash</button>
  `;
}

function renderReferenceSection(key) {
  const item = REF_GUIDE[key];
  if (!item) return;
  const ths = item.table_headers.map(h => `<th>${h}</th>`).join('');
  const trs = item.table_rows.map(r => `<tr>${r.map(c => `<td>${c}</td>`).join('')}</tr>`).join('');
  document.getElementById('qollanmaContent').innerHTML = `
    <div class="q-topic-tag">${item.badge}</div>
    <h2 style="font-size:22px; margin-bottom:10px; color:#fff;">${item.title}</h2>
    <p style="color:#cbd5e1; line-height:1.65; font-size:14.5px; margin-bottom:14px;">${item.intro}</p>
    <div class="table-wrap">
      <table class="res-table">
        <thead><tr>${ths}</tr></thead>
        <tbody>${trs}</tbody>
      </table>
    </div>
    <h4 style="color:#38bdf8; margin-top:16px;">💻 Qo'llanilish namunasi:</h4>
    <div class="code-box">${item.code}</div>
  `;
}

function tryInIDE(sql) {
  document.getElementById('sqlEditor').value = sql;
  const ideBtn = document.querySelectorAll('.nav-btn')[2];
  switchTab('ide', ideBtn);
}

/* ================= SQL KONSOL & JADVAL YARATISH ================= */
function insertQuickSql(snippet) {
  const ed = document.getElementById('sqlEditor');
  ed.value = snippet;
  ed.focus();
}

function addColumnRow(defaultName = '', defaultType = 'TEXT', isPk = false) {
  const container = document.getElementById('columnsContainer');
  const row = document.createElement('div');
  row.className = 'col-builder-row';
  row.innerHTML = `
    <input type="text" class="input-field col-name" placeholder="Ustun nomi" value="${defaultName}">
    <select class="select-field col-type">
      <option value="INTEGER" ${defaultType === 'INTEGER' ? 'selected' : ''}>INTEGER</option>
      <option value="TEXT" ${defaultType === 'TEXT' ? 'selected' : ''}>TEXT</option>
      <option value="REAL" ${defaultType === 'REAL' ? 'selected' : ''}>REAL</option>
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
    msg.innerHTML = `<div class="success-banner">✅ <b>${tableName}</b> jadvali yaratildi!</div>`;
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
        <strong>❌ Xatolik:</strong>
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
      : `<tr><td colspan="${data.headers.length}" style="text-align:center; color:#94a3b8;">0 ta qator topildi</td></tr>`;
    out.innerHTML = `
      <div class="success-banner">✅ Natija: <b>${data.rows.length} ta qator</b> chiqarildi</div>
      <div class="table-wrap"><table class="res-table"><thead><tr>${ths}</tr></thead><tbody>${trs}</tbody></table></div>
    `;
  } else {
    out.innerHTML = `<div class="success-banner">✅ Bajarildi! (${data.executed} ta buyruq, ${data.affected} ta qatorga ta'sir qildi)</div>`;
  }
}

function toggleAllCheckboxes(cls, state) {
  document.querySelectorAll('.' + cls).forEach(cb => cb.checked = state);
}

/* ================= TESTLAR ================= */
let testQuestions = [];
let testIdx = 0;
let testCorrectCount = 0;
let testTimeMode = 'per_q';
let testTimeSec = 30;
let testRemaining = 30;
let testInterval = null;
let testLocked = false;
let testUserAnswers = {};

async function startBlockTest() {
  const topics = Array.from(document.querySelectorAll('.testTopicChk:checked')).map(c => c.value);
  let count = Math.max(1, Math.min(100, parseInt(document.getElementById('testCount').value) || 15));
  document.getElementById('testCount').value = count;

  const preset = document.getElementById('testTimePreset').value.split(':');
  testTimeMode = preset[0];
  testTimeSec = parseInt(preset[1]) || 30;

  const res = await fetch('/api/questions', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ topics, count })
  });
  const data = await res.json();
  testQuestions = data.questions;
  testIdx = 0;
  testCorrectCount = 0;
  testUserAnswers = {};

  document.getElementById('testSetupCard').style.display = 'none';
  document.getElementById('testResultCard').style.display = 'none';
  document.getElementById('testActiveCard').style.display = 'block';

  clearInterval(testInterval);
  if (testTimeMode === 'total') {
    document.getElementById('testTotalNav').style.display = 'flex';
    document.getElementById('testTotalControls').style.display = 'flex';
    testRemaining = testTimeSec;
    updateTimerDisplay('testTimer', testRemaining);
    testInterval = setInterval(() => {
      testRemaining--;
      updateTimerDisplay('testTimer', testRemaining);
      if (testRemaining <= 0) {
        clearInterval(testInterval);
        finishBlockTest();
      }
    }, 1000);
  } else {
    document.getElementById('testTotalNav').style.display = 'none';
    document.getElementById('testTotalControls').style.display = 'none';
  }
  renderTestQuestion();
}

function renderTestTotalNav() {
  const nav = document.getElementById('testTotalNav');
  nav.innerHTML = testQuestions.map((_, i) => {
    const isCurr = i === testIdx ? 'current' : '';
    const isAns = testUserAnswers[i] !== undefined ? 'answered' : '';
    return `<button class="q-nav-dot ${isCurr} ${isAns}" onclick="jumpToTotalTest(${i})">${i + 1}</button>`;
  }).join('');
}

function jumpToTotalTest(i) {
  testIdx = i;
  renderTestQuestion();
}

function navigateTotalTest(delta) {
  const next = testIdx + delta;
  if (next >= 0 && next < testQuestions.length) {
    testIdx = next;
    renderTestQuestion();
  }
}

function renderTestQuestion() {
  if (testTimeMode === 'per_q') {
    clearInterval(testInterval);
  }
  if (testIdx >= testQuestions.length) {
    finishBlockTest();
    return;
  }
  testLocked = false;
  const q = testQuestions[testIdx];
  document.getElementById('testProgressText').textContent = `Savol: ${testIdx + 1} / ${testQuestions.length}`;
  document.getElementById('testProgressBar').style.width = `${((testIdx + 1) / testQuestions.length) * 100}%`;
  document.getElementById('testQTopic').textContent = q.topic;
  document.getElementById('testQText').textContent = stripQuestionNumber(q.question);
  document.getElementById('testFeedback').innerHTML = '';

  const letters = ['A', 'B', 'C', 'D'];
  document.getElementById('testOptions').innerHTML = q.options.map((opt, i) => {
    const selClass = (testTimeMode === 'total' && testUserAnswers[testIdx] === i) ? 'selected-ans' : '';
    return `<button class="opt-btn ${selClass}" onclick="answerTestOption(${i}, this)"><b>${letters[i]})</b> ${opt}</button>`;
  }).join('');

  if (testTimeMode === 'total') {
    renderTestTotalNav();
  } else {
    testRemaining = testTimeSec;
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
}

function answerTestOption(chosenIdx, btn) {
  if (testTimeMode === 'total') {
    testUserAnswers[testIdx] = chosenIdx;
    document.querySelectorAll('#testOptions .opt-btn').forEach(b => b.classList.remove('selected-ans'));
    btn.classList.add('selected-ans');
    renderTestTotalNav();
    return;
  }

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
  setTimeout(() => { testIdx++; renderTestQuestion(); }, 1000);
}

function handleTestTimeout() {
  if (testLocked || testTimeMode === 'total') return;
  testLocked = true;
  const q = testQuestions[testIdx];
  const btns = document.querySelectorAll('#testOptions .opt-btn');
  if (btns[q.correct]) btns[q.correct].classList.add('correct');
  document.getElementById('testFeedback').innerHTML = `<div class="error-banner"><strong>⏰ Vaqt tugadi!</strong>To'g'ri javob: <code>${q.options[q.correct]}</code></div>`;
  setTimeout(() => { testIdx++; renderTestQuestion(); }, 1300);
}

function finishBlockTest() {
  clearInterval(testInterval);
  if (testTimeMode === 'total') {
    testCorrectCount = 0;
    testQuestions.forEach((q, idx) => {
      if (testUserAnswers[idx] === q.correct) testCorrectCount++;
    });
  }
  document.getElementById('testActiveCard').style.display = 'none';
  document.getElementById('testResultCard').style.display = 'block';
  const pct = testQuestions.length ? Math.round((testCorrectCount / testQuestions.length) * 100) : 0;
  document.getElementById('testSummaryText').innerHTML = `Jami <b>${testQuestions.length}</b> ta savoldan <b>${testCorrectCount}</b> tasiga to'g'ri javob berdingiz (<b>${pct}%</b>).`;
}

function resetBlockTest() {
  document.getElementById('testResultCard').style.display = 'none';
  document.getElementById('testSetupCard').style.display = 'block';
}

/* ================= REYTING JADVALI VA TARIX ================= */
let latestLeaderboardCache = [];

function renderLeaderboardHTML(data, roomCode) {
  latestLeaderboardCache = data.leaderboard || [];
  if (!latestLeaderboardCache.length) {
    return `<div style="color:#94a3b8; font-size:13px; padding:10px;">Ishtirokchilar <b>${roomCode}</b> kodi yoki QR-kod orqali qo'shilishi kutilmoqda...</div>`;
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
        ${p.finished ? '<span style="color:#10b981; font-weight:600;">Yakunladi</span>' : '<span style="color:#38bdf8;">Jarayonda...</span>'}
        <button class="btn btn-secondary" style="padding:4px 8px; font-size:11.5px; margin-left:6px;" onclick="showPlayerDetails(${idx})">Tahlil</button>
      </td>
    </tr>
  `).join('');

  return `
    <div class="table-wrap" style="margin-top:0;">
      <table class="res-table">
        <thead>
          <tr>
            <th>O'rin</th>
            <th>Ishtirokchi</th>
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
          <span style="color:#fbbf24;">⏱️ ${d.spent_sec} soniya</span>
        </div>
        <div style="font-size:13.5px; color:#f1f5f9;">${stripQuestionNumber(d.question)}</div>
      </div>
    `).join('');
  }
  document.getElementById('playerDetailModal').classList.add('open');
}

async function openHistoryModal() {
  const res = await fetch('/api/rooms/history');
  const data = await res.json();
  const body = document.getElementById('historyModalBody');
  if (!data.rooms || !data.rooms.length) {
    body.innerHTML = `<p style="color:#94a3b8;">Hali xonalar yaratilmagan.</p>`;
  } else {
    body.innerHTML = data.rooms.map(r => {
      const mInfo = GAME_MODES.find(m => m.id === r.mode);
      return `
        <div style="background:#091022; border:1px solid var(--border); border-radius:12px; padding:12px 14px; margin-bottom:10px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
          <div>
            <strong style="color:#fbbf24; font-size:16px; letter-spacing:1.5px;">${r.room_code}</strong>
            <span style="margin-left:8px; color:#38bdf8; font-weight:600;">${mInfo ? mInfo.title : r.mode}</span>
            <div style="font-size:12.5px; color:#94a3b8; margin-top:4px;">
              Savollar: ${r.count} ta | Ishtirokchilar: ${r.players_count} ta | Holat: ${r.status === 'active' ? 'Faol' : r.status === 'waiting' ? 'Kutilmoqda' : 'Yakunlangan'}
            </div>
          </div>
          <button class="btn btn-primary" style="padding:7px 12px; font-size:12.5px;" onclick="loadSavedRoomMonitor('${r.room_code}')">📊 Statistikani Ko'rish</button>
        </div>
      `;
    }).join('');
  }
  document.getElementById('historyModal').classList.add('open');
}

function showRoomQrAndHeader(code) {
  const joinUrl = `${window.location.origin}/?room=${encodeURIComponent(code)}`;
  const qrApi = `https://api.qrserver.com/v1/create-qr-code/?size=220x220&data=${encodeURIComponent(joinUrl)}`;
  document.getElementById('roomQrImg').src = qrApi;
  document.getElementById('mainRoomCodeText').textContent = code;
}

function copyRoomLink() {
  if (!activeMainRoomCode) return;
  const joinUrl = `${window.location.origin}/?room=${encodeURIComponent(activeMainRoomCode)}`;
  navigator.clipboard.writeText(joinUrl).then(() => {
    alert(`Xona havolasi va kodi (${activeMainRoomCode}) nusxalandi!`);
  });
}

function loadSavedRoomMonitor(code) {
  document.getElementById('historyModal').classList.remove('open');
  activeMainRoomCode = code;
  document.getElementById('mainRoomMonitor').style.display = 'block';
  showRoomQrAndHeader(code);
  clearInterval(mainRoomStatsTimer);
  pollMainRoomStats();
  mainRoomStatsTimer = setInterval(pollMainRoomStats, 2000);
}

/* ================= JONLI XONA (ADMIN & ISHTIROKCHI) ================= */
let activeMainRoomCode = null;
let mainRoomStatsTimer = null;
let lobbyPollTimer = null;
let pendingJoinData = null;

async function createLiveRoomDirectly() {
  const mode = document.getElementById('liveRoomModeSelect').value;
  const count = Math.max(1, Math.min(100, parseInt(document.getElementById('liveRoomCount').value) || 10));
  const preset = document.getElementById('liveRoomTimePreset').value.split(':');
  const time_mode = preset[0];
  const time_sec = parseInt(preset[1]) || 30;
  const topics = Array.from(document.querySelectorAll('.liveTopicChk:checked')).map(c => c.value);

  const rRes = await fetch('/api/room/create', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      host_name: "Admin",
      mode,
      count,
      time_mode,
      time_sec,
      topics
    })
  });
  const rData = await rRes.json();
  if (!rData.ok) {
    alert(rData.error || "Xona ochishda xatolik");
    return;
  }
  activeMainRoomCode = rData.room_code;
  document.getElementById('mainRoomMonitor').style.display = 'block';
  showRoomQrAndHeader(activeMainRoomCode);
  clearInterval(mainRoomStatsTimer);
  pollMainRoomStats();
  mainRoomStatsTimer = setInterval(pollMainRoomStats, 1500);
}

async function startMainRoom() {
  if (!activeMainRoomCode) return;
  await fetch('/api/room/start', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ room_code: activeMainRoomCode })
  });
  document.getElementById('startMainRoomBtn').style.display = 'none';
  pollMainRoomStats();
}

async function pollMainRoomStats() {
  if (!activeMainRoomCode) return;
  try {
    const res = await fetch(`/api/room/stats/${activeMainRoomCode}`);
    const data = await res.json();
    if (!data.ok) return;
    const modeInfo = GAME_MODES.find(m => m.id === data.mode);
    const badge = document.getElementById('mainRoomStatusBadge');
    const startBtn = document.getElementById('startMainRoomBtn');
    if (data.status === 'waiting') {
      badge.innerHTML = `<span class="live-dot"></span> KUTILMOQDA (BOSHLANMAGAN)`;
      startBtn.style.display = 'inline-flex';
    } else if (data.status === 'active') {
      badge.innerHTML = `<span class="live-dot"></span> O'YIN DAVOM ETMOQDA`;
      startBtn.style.display = 'none';
    } else {
      badge.innerHTML = `YOPILGAN`;
      startBtn.style.display = 'none';
    }
    const timeLabel = data.time_mode === 'total' ? `Umumiy ${formatDuration(data.time_sec)}` : `Har savolga ${data.time_sec}s`;
    document.getElementById('mainRoomMetaText').innerHTML =
      `O'yin: <b>${modeInfo ? modeInfo.title : data.mode}</b> | Vaqt: <b>${timeLabel}</b> | Qatnashchilar: <b>${data.players_count} ta</b>`;
    document.getElementById('mainRoomStatsTable').innerHTML = renderLeaderboardHTML(data, activeMainRoomCode);
  } catch (e) {}
}

async function closeMainRoom() {
  if (!activeMainRoomCode) return;
  await fetch('/api/room/close', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ room_code: activeMainRoomCode })
  });
  clearInterval(mainRoomStatsTimer);
  pollMainRoomStats();
}

/* ================= QR SKANER ================= */
let qrVideoStream = null;
let qrScanLoopTimer = null;

async function openQrScannerModal() {
  const modal = document.getElementById('qrScannerModal');
  const video = document.getElementById('qrVideo');
  const statusEl = document.getElementById('qrScanStatus');
  modal.classList.add('open');

  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    statusEl.textContent = "Brauzer kameraga ruxsat bermadi. Xona kodini qo'lda kiriting.";
    return;
  }
  try {
    qrVideoStream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
    video.srcObject = qrVideoStream;
    statusEl.textContent = "QR kod qidirilmoqda...";

    if ('BarcodeDetector' in window) {
      const detector = new BarcodeDetector({ formats: ['qr_code'] });
      qrScanLoopTimer = setInterval(async () => {
        try {
          const barcodes = await detector.detect(video);
          if (barcodes && barcodes.length > 0) {
            const raw = barcodes[0].rawValue || '';
            let extracted = raw.trim().toUpperCase();
            if (raw.includes('room=')) {
              const u = new URL(raw);
              extracted = (u.searchParams.get('room') || '').toUpperCase();
            }
            if (extracted) {
              document.getElementById('joinRoomCodeInput').value = extracted;
              closeQrScannerModal();
              document.getElementById('roomPlayerName').focus();
            }
          }
        } catch (e) {}
      }, 400);
    } else {
      statusEl.textContent = "Telefon kamerasi orqali QR kodni skaner qiling yoki 6 xonali kodni kiriting.";
    }
  } catch (err) {
    statusEl.textContent = "Kamerani ochib bo'lmadi. Xona kodini qo'lda kiriting.";
  }
}

function closeQrScannerModal() {
  clearInterval(qrScanLoopTimer);
  if (qrVideoStream) {
    qrVideoStream.getTracks().forEach(t => t.stop());
    qrVideoStream = null;
  }
  document.getElementById('qrScannerModal').classList.remove('open');
}

function leaveWaitingLobby() {
  clearInterval(lobbyPollTimer);
  pendingJoinData = null;
  document.getElementById('waitingLobbyCard').style.display = 'none';
  document.getElementById('jonliTopPanels').style.display = 'grid';
}

/* ================= 6 TA O'YIN + JONLI XONA O'YIN ARENASI ================= */
let currentGameMode = 'fill_typing';
let gameQuestions = [];
let gameIdx = 0;
let gameCorrect = 0;
let gameWrong = 0;
let gameTotalSpentSec = 0;
let questionStartTimeMs = 0;
let gameTimeMode = 'per_q';
let gameTimeSec = 30;
let gameRemaining = 30;
let gameInterval = null;
let gameLocked = false;
let selectedFillBlock = null;
let totalGameAnswers = {};

let matchLeftSelected = null;
let matchMatchedIds = new Set();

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
  const preset = document.getElementById('gameTimePreset').value.split(':');
  gameTimeMode = preset[0];
  gameTimeSec = parseInt(preset[1]) || 30;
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
  gameTimeMode = data.time_mode || 'per_q';
  gameTimeSec = data.time_sec || 30;

  if (data.status === 'waiting') {
    pendingJoinData = data;
    document.getElementById('jonliTopPanels').style.display = 'none';
    document.getElementById('activeGameArena').style.display = 'none';
    document.getElementById('waitingLobbyCard').style.display = 'block';
    clearInterval(lobbyPollTimer);
    checkLobbyStatus();
    lobbyPollTimer = setInterval(checkLobbyStatus, 1500);
  } else {
    startArenaWithQuestions(data.questions);
  }
}

async function checkLobbyStatus() {
  if (!pendingJoinData) return;
  try {
    const res = await fetch(`/api/room/stats/${pendingJoinData.room_code}`);
    const st = await res.json();
    if (!st.ok) return;
    const names = (st.leaderboard || []).map(p => p.player_name).join(', ');
    document.getElementById('lobbyPlayersList').textContent = `Xonadagi ishtirokchilar (${st.players_count} ta): ${names}`;
    if (st.status === 'active') {
      clearInterval(lobbyPollTimer);
      document.getElementById('waitingLobbyCard').style.display = 'none';
      const qs = pendingJoinData.questions;
      pendingJoinData = null;
      startArenaWithQuestions(qs);
    } else if (st.status === 'closed') {
      clearInterval(lobbyPollTimer);
      alert("Xona yakunlandi.");
      leaveWaitingLobby();
    }
  } catch (e) {}
}

function startArenaWithQuestions(qs) {
  gameQuestions = qs || [];
  gameIdx = 0;
  gameCorrect = 0;
  gameWrong = 0;
  gameTotalSpentSec = 0;
  totalGameAnswers = {};

  const info = GAME_MODES.find(m => m.id === currentGameMode);
  document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));
  document.getElementById('waitingLobbyCard').style.display = 'none';
  document.getElementById('activeGameArena').style.display = 'block';
  document.getElementById('gameActiveTitle').textContent = info ? `${info.icon} ${info.title}` : "SQL O'yin";

  clearInterval(gameInterval);
  if (gameTimeMode === 'total') {
    document.getElementById('gameTotalNav').style.display = 'flex';
    document.getElementById('gameTotalControls').style.display = 'flex';
    gameRemaining = gameTimeSec;
    updateTimerDisplay('gameTimer', gameRemaining);
    gameInterval = setInterval(() => {
      gameRemaining--;
      updateTimerDisplay('gameTimer', gameRemaining);
      if (gameRemaining <= 0) {
        clearInterval(gameInterval);
        finishTotalGameEarly();
      }
    }, 1000);
  } else {
    document.getElementById('gameTotalNav').style.display = 'none';
    document.getElementById('gameTotalControls').style.display = 'none';
  }

  renderGameStep();
}

function exitGame() {
  clearInterval(gameInterval);
  document.getElementById('activeGameArena').style.display = 'none';
  if (joinedRoomCode) {
    document.getElementById('jonliTopPanels').style.display = 'grid';
    switchTab('jonli', document.querySelectorAll('.nav-btn')[5]);
  } else {
    switchTab('oyinlar', document.querySelectorAll('.nav-btn')[4]);
  }
}

function renderGameTotalNav() {
  const nav = document.getElementById('gameTotalNav');
  nav.innerHTML = gameQuestions.map((_, i) => {
    const isCurr = i === gameIdx ? 'current' : '';
    const isAns = totalGameAnswers[i] !== undefined ? 'answered' : '';
    return `<button class="q-nav-dot ${isCurr} ${isAns}" onclick="jumpToTotalGame(${i})">${i + 1}</button>`;
  }).join('');
}

function jumpToTotalGame(i) {
  gameIdx = i;
  renderGameStep();
}

function navigateTotalGame(delta) {
  const next = gameIdx + delta;
  if (next >= 0 && next < gameQuestions.length) {
    gameIdx = next;
    renderGameStep();
  }
}

async function finishTotalGameEarly() {
  clearInterval(gameInterval);
  gameCorrect = 0;
  gameWrong = 0;
  for (let i = 0; i < gameQuestions.length; i++) {
    const ans = totalGameAnswers[i];
    const isOk = Boolean(ans && ans.isCorrect);
    if (isOk) gameCorrect++;
    else gameWrong++;
    if (joinedRoomCode && joinedPlayerName) {
      await fetch('/api/room/report', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          room_code: joinedRoomCode,
          player_name: joinedPlayerName,
          is_correct: isOk,
          spent_sec: Math.max(1, Math.round((gameTimeSec - gameRemaining) / Math.max(1, gameQuestions.length))),
          q_text: stripQuestionNumber(gameQuestions[i].question),
          current_q: i + 1,
          finished: (i === gameQuestions.length - 1)
        })
      });
    }
  }
  gameTotalSpentSec = Math.max(1, gameTimeSec - gameRemaining);
  gameIdx = gameQuestions.length;
  renderGameStep();
}

function getSpentSecondsForCurrentQ() {
  const diff = Math.round((Date.now() - questionStartTimeMs) / 1000);
  return Math.max(1, Math.min(gameTimeSec, diff));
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
  if (gameTimeMode === 'per_q') {
    clearInterval(gameInterval);
  }
  if (gameIdx >= gameQuestions.length) {
    clearInterval(gameInterval);
    document.getElementById('gameTotalNav').style.display = 'none';
    document.getElementById('gameTotalControls').style.display = 'none';
    const pct = gameQuestions.length ? Math.round((gameCorrect / gameQuestions.length) * 100) : 0;
    let rankBanner = '';
    if (joinedRoomCode) {
      try {
        const sRes = await fetch(`/api/room/stats/${joinedRoomCode}`);
        const sData = await sRes.json();
        if (sData.ok) {
          const me = sData.leaderboard.find(x => x.player_name === joinedPlayerName);
          if (me) {
            rankBanner = `<div style="margin:12px 0;">Natijangiz: ${formatRankBadge(me.rank)}</div>`;
          }
        }
      } catch (e) {}
    }
    document.getElementById('gameDynamicBody').innerHTML = `
      <div style="text-align:center; padding:20px;">
        <h2 style="font-size:24px; color:#10b981; margin-bottom:10px;">🏆 Yakunlandi!</h2>
        ${rankBanner}
        <p style="font-size:16px; color:#e2e8f0; margin-bottom:18px;">
          To'g'ri: <b>${gameCorrect}</b> | Noto'g'ri: <b>${gameWrong}</b> | Sarflangan vaqt: <b>${formatDuration(gameTotalSpentSec)}</b> (${pct}%)
        </p>
        <button class="btn btn-primary" onclick="exitGame()">← Orqaga Qaytish</button>
      </div>
    `;
    document.getElementById('gameFeedback').innerHTML = '';
    return;
  }

  gameLocked = false;
  selectedFillBlock = null;
  matchLeftSelected = null;
  matchMatchedIds = new Set();
  questionStartTimeMs = Date.now();

  const q = gameQuestions[gameIdx];
  const cleanQ = stripQuestionNumber(q.question);
  document.getElementById('gameActiveProgress').textContent = `Topshiriq: ${gameIdx + 1} / ${gameQuestions.length}`;
  document.getElementById('gameQTopic').textContent = q.topic;
  document.getElementById('gameFeedback').innerHTML = '';

  if (gameTimeMode === 'total') {
    renderGameTotalNav();
  }

  const body = document.getElementById('gameDynamicBody');
  const letters = ['A', 'B', 'C', 'D'];

  if (currentGameMode === 'classic_test') {
    const prevChoice = totalGameAnswers[gameIdx] ? totalGameAnswers[gameIdx].choiceIdx : null;
    document.getElementById('gameQText').textContent = cleanQ;
    body.innerHTML = `
      <div class="options-grid" id="gameOptionsGrid">
        ${q.options.map((opt, i) => `<button class="opt-btn ${prevChoice === i ? 'selected-ans' : ''}" onclick="checkClassicArenaOption(${i}, this)"><b>${letters[i]})</b> ${opt}</button>`).join('')}
      </div>
    `;
  } else if (currentGameMode === 'fill_typing') {
    document.getElementById('gameQText').textContent = cleanQ;
    const parts = q.typing_parts || [q.sql_answer];
    const ansCount = (q.typing_answers || []).length;
    const prevVals = (totalGameAnswers[gameIdx] && totalGameAnswers[gameIdx].inputs) || [];
    let sentenceHtml = '';
    for (let i = 0; i < parts.length; i++) {
      sentenceHtml += `<span>${parts[i]}</span>`;
      if (i < ansCount) {
        sentenceHtml += `<input type="text" class="blank-keyboard-input" id="typingBlank_${i}" value="${prevVals[i] || ''}" autocomplete="off" spellcheck="false" placeholder="...">`;
      }
    }
    body.innerHTML = `
      <div class="typing-sentence-box">${sentenceHtml}</div>
      <button class="btn btn-success" style="margin-top:10px;" onclick="checkTypingBlanks()">✅ Saqlash / Tekshirish</button>
    `;
    setTimeout(() => {
      const firstInp = document.getElementById('typingBlank_0');
      if (firstInp) firstInp.focus();
    }, 40);
  } else if (currentGameMode === 'fill_blocks') {
    document.getElementById('gameQText').textContent = cleanQ;
    const prevChoice = totalGameAnswers[gameIdx] ? totalGameAnswers[gameIdx].choice : null;
    if (prevChoice) selectedFillBlock = prevChoice;
    body.innerHTML = `
      <div class="code-box" style="font-size:17px; color:#fbbf24;">${q.blanked_sql}</div>
      <div id="fillBlocksPool" class="blocks-pool">
        ${q.blank_options.map(blk => `<div class="sql-chip ${prevChoice === blk ? 'selected' : ''}" onclick="selectFillBlock('${blk.replace(/'/g, "\\'")}', this)">${blk}</div>`).join('')}
      </div>
      <button class="btn btn-success" style="margin-top:12px;" onclick="checkFillBlock()">✅ Saqlash / Tekshirish</button>
    `;
  } else if (currentGameMode === 'sql_match') {
    document.getElementById('gameQText').textContent = "Chap tomondagi SQL operatorni bosing va o'ng tomondagi mos vazifasiga ulang:";
    body.innerHTML = `
      <div class="match-grid">
        <div class="match-col" id="matchLeftCol">
          ${q.match.left.map(item => `<div class="match-item" id="mLeft_${item.id}" onclick="pickMatchLeft(${item.id})"><code>${item.code}</code></div>`).join('')}
        </div>
        <div class="match-col" id="matchRightCol">
          ${q.match.right.map(item => `<div class="match-item" id="mRight_${item.id}" onclick="pickMatchRight(${item.id})">${item.desc}</div>`).join('')}
        </div>
      </div>
    `;
  } else if (currentGameMode === 'bug_fixer') {
    document.getElementById('gameQText').textContent = "Quyidagi SQL koddagi sintaksis xatosini topib, to'g'rilab yozing:";
    const prevSql = (totalGameAnswers[gameIdx] && totalGameAnswers[gameIdx].written) || q.buggy_sql;
    body.innerHTML = `
      <div style="font-size:13px; color:#fca5a5; margin-bottom:6px;">Xato kod: <code>${q.buggy_sql}</code></div>
      <textarea id="bugFixInput" class="sql-editor" style="min-height:110px;">${prevSql}</textarea>
      <button class="btn btn-success" style="margin-top:12px;" onclick="checkBugFixer()">✅ Kodni Tekshirish</button>
    `;
  } else if (currentGameMode === 'table_sim') {
    const sim = q.sim;
    const ths = sim.headers.map(h => `<th>${h}</th>`).join('');
    const trs = sim.rows.map(r => `<tr>${r.map(v => `<td>${v}</td>`).join('')}</tr>`).join('');
    const prevOpt = totalGameAnswers[gameIdx] ? totalGameAnswers[gameIdx].choice : null;
    document.getElementById('gameQText').textContent = `Jadval: "${sim.table_name}" — Quyidagi so'rov qanday natija qaytaradi?`;
    body.innerHTML = `
      <div class="table-wrap" style="margin-bottom:12px;">
        <table class="res-table"><thead><tr>${ths}</tr></thead><tbody>${trs}</tbody></table>
      </div>
      <div class="code-box" style="font-size:15px; color:#6ee7b7;">${sim.query}</div>
      <div class="options-grid" id="gameOptionsGrid">
        ${sim.options.map((opt, i) => `<button class="opt-btn ${prevOpt === opt ? 'selected-ans' : ''}" onclick="checkTableSimOption('${opt.replace(/'/g, "\\'")}', '${sim.answer.replace(/'/g, "\\'")}', this)"><b>${letters[i]})</b> ${opt}</button>`).join('')}
      </div>
    `;
  } else {
    const prevBool = totalGameAnswers[gameIdx] ? totalGameAnswers[gameIdx].boolVal : null;
    document.getElementById('gameQText').textContent = `Vazifa: "${cleanQ}" — Quyidagi SQL kod to'g'ri yozilganmi?`;
    body.innerHTML = `
      <div class="code-box" style="font-size:16px;">${q.tf_sql}</div>
      <div class="options-grid" id="gameOptionsGrid">
        <button class="opt-btn ${prevBool === true ? 'selected-ans' : ''}" onclick="checkTrueFalseOption(true, this)">✅ TO'G'RI</button>
        <button class="opt-btn ${prevBool === false ? 'selected-ans' : ''}" onclick="checkTrueFalseOption(false, this)">❌ NOTO'G'RI</button>
      </div>
    `;
  }

  if (gameTimeMode === 'per_q') {
    gameRemaining = gameTimeSec;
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
}

function checkClassicArenaOption(chosenIdx, btn) {
  const q = gameQuestions[gameIdx];
  const isOk = chosenIdx === q.correct;
  if (gameTimeMode === 'total') {
    totalGameAnswers[gameIdx] = { isCorrect: isOk, choiceIdx: chosenIdx };
    document.querySelectorAll('#gameOptionsGrid .opt-btn').forEach(b => b.classList.remove('selected-ans'));
    btn.classList.add('selected-ans');
    renderGameTotalNav();
    return;
  }
  if (gameLocked) return;
  gameLocked = true;
  clearInterval(gameInterval);
  const btns = document.querySelectorAll('#gameOptionsGrid .opt-btn');
  btns[q.correct].classList.add('correct');
  if (isOk) {
    gameCorrect++;
    document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">✅ To'g'ri!</div>`;
  } else {
    gameWrong++;
    btn.classList.add('wrong');
    document.getElementById('gameFeedback').innerHTML = `<div class="error-banner"><strong>❌ Noto'g'ri!</strong>To'g'ri javob: <code>${q.options[q.correct]}</code></div>`;
  }
  sendRoomProgress(isOk, q.question, gameIdx + 1 >= gameQuestions.length);
  setTimeout(() => { gameIdx++; renderGameStep(); }, 1000);
}

function checkTypingBlanks() {
  const q = gameQuestions[gameIdx];
  const expected = q.typing_answers || [];
  let allMatch = true;
  const userInputs = [];
  for (let i = 0; i < expected.length; i++) {
    const inp = document.getElementById(`typingBlank_${i}`);
    const val = (inp ? inp.value : '').trim().replace(/\s+/g, ' ').toUpperCase();
    userInputs.push(inp ? inp.value : '');
    const exp = expected[i].trim().replace(/\s+/g, ' ').toUpperCase();
    if (val !== exp) allMatch = false;
  }

  if (gameTimeMode === 'total') {
    totalGameAnswers[gameIdx] = { isCorrect: allMatch, inputs: userInputs };
    document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">💾 Javobingiz saqlandi!</div>`;
    renderGameTotalNav();
    return;
  }

  if (gameLocked) return;
  gameLocked = true;
  clearInterval(gameInterval);

  if (allMatch) {
    gameCorrect++;
    document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">✅ Mukammal! To'liq so'rov: <code>${q.sql_answer}</code></div>`;
  } else {
    gameWrong++;
    document.getElementById('gameFeedback').innerHTML = `<div class="error-banner"><strong>❌ Noto'g'ri!</strong>To'g'ri javob: <code>${expected.join(' ... ')}</code><br>To'liq kod: <code>${q.sql_answer}</code></div>`;
  }
  sendRoomProgress(allMatch, q.question, gameIdx + 1 >= gameQuestions.length);
  setTimeout(() => { gameIdx++; renderGameStep(); }, 1400);
}

function selectFillBlock(val, el) {
  selectedFillBlock = val;
  document.querySelectorAll('#fillBlocksPool .sql-chip').forEach(c => c.classList.remove('selected'));
  el.classList.add('selected');
}

function checkFillBlock() {
  if (!selectedFillBlock) return;
  const q = gameQuestions[gameIdx];
  const isOk = selectedFillBlock.toUpperCase() === q.blank_answer.toUpperCase();

  if (gameTimeMode === 'total') {
    totalGameAnswers[gameIdx] = { isCorrect: isOk, choice: selectedFillBlock };
    document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">💾 Tanlovingiz saqlandi!</div>`;
    renderGameTotalNav();
    return;
  }

  if (gameLocked) return;
  gameLocked = true;
  clearInterval(gameInterval);

  if (isOk) {
    gameCorrect++;
    document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">✅ To'g'ri!</div>`;
  } else {
    gameWrong++;
    document.getElementById('gameFeedback').innerHTML = `<div class="error-banner"><strong>❌ Noto'g'ri!</strong>To'g'ri so'z: <code>${q.blank_answer}</code></div>`;
  }
  sendRoomProgress(isOk, q.question, gameIdx + 1 >= gameQuestions.length);
  setTimeout(() => { gameIdx++; renderGameStep(); }, 1200);
}

function pickMatchLeft(id) {
  if (gameLocked || matchMatchedIds.has(id)) return;
  matchLeftSelected = id;
  document.querySelectorAll('#matchLeftCol .match-item').forEach(el => el.classList.remove('active-pick'));
  document.getElementById(`mLeft_${id}`).classList.add('active-pick');
}

function pickMatchRight(rightId) {
  if (gameLocked || matchLeftSelected === null || matchMatchedIds.has(rightId)) return;
  const leftId = matchLeftSelected;
  const leftEl = document.getElementById(`mLeft_${leftId}`);
  const rightEl = document.getElementById(`mRight_${rightId}`);

  if (leftId === rightId) {
    matchMatchedIds.add(leftId);
    leftEl.classList.remove('active-pick');
    leftEl.classList.add('matched-ok');
    rightEl.classList.add('matched-ok');
    matchLeftSelected = null;

    if (matchMatchedIds.size === 4) {
      if (gameTimeMode === 'total') {
        totalGameAnswers[gameIdx] = { isCorrect: true };
        document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">✅ Barcha juftliklar to'g'ri moslashtirildi!</div>`;
        renderGameTotalNav();
        return;
      }
      gameLocked = true;
      clearInterval(gameInterval);
      gameCorrect++;
      document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">✅ Barcha juftliklar to'g'ri moslashtirildi!</div>`;
      sendRoomProgress(true, "SQL Juftliklarini Moslashtirish", gameIdx + 1 >= gameQuestions.length);
      setTimeout(() => { gameIdx++; renderGameStep(); }, 1000);
    }
  } else {
    rightEl.classList.add('matched-err');
    setTimeout(() => rightEl.classList.remove('matched-err'), 450);
  }
}

function checkBugFixer() {
  const q = gameQuestions[gameIdx];
  const rawUser = document.getElementById('bugFixInput').value;
  const userSql = rawUser.trim().replace(/;+$/, '').replace(/\s+/g, ' ').toUpperCase();
  const targetSql = q.sql_answer.trim().replace(/;+$/, '').replace(/\s+/g, ' ').toUpperCase();
  const isOk = userSql === targetSql;

  if (gameTimeMode === 'total') {
    totalGameAnswers[gameIdx] = { isCorrect: isOk, written: rawUser };
    document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">💾 Kod saqlandi!</div>`;
    renderGameTotalNav();
    return;
  }

  if (gameLocked) return;
  gameLocked = true;
  clearInterval(gameInterval);

  if (isOk) {
    gameCorrect++;
    document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">✅ Ajoyib! Xato muvaffaqiyatli tuzatildi.</div>`;
  } else {
    gameWrong++;
    document.getElementById('gameFeedback').innerHTML = `<div class="error-banner"><strong>❌ Hali xatolik bor!</strong>To'g'ri ko'rinishi: <code>${q.sql_answer}</code></div>`;
  }
  sendRoomProgress(isOk, q.question, gameIdx + 1 >= gameQuestions.length);
  setTimeout(() => { gameIdx++; renderGameStep(); }, 1400);
}

function checkTableSimOption(chosen, expected, btn) {
  const isOk = chosen === expected;
  if (gameTimeMode === 'total') {
    totalGameAnswers[gameIdx] = { isCorrect: isOk, choice: chosen };
    document.querySelectorAll('#gameOptionsGrid .opt-btn').forEach(b => b.classList.remove('selected-ans'));
    btn.classList.add('selected-ans');
    renderGameTotalNav();
    return;
  }

  if (gameLocked) return;
  gameLocked = true;
  clearInterval(gameInterval);
  const q = gameQuestions[gameIdx];
  if (isOk) {
    btn.classList.add('correct');
    gameCorrect++;
    document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">✅ To'g'ri natija!</div>`;
  } else {
    btn.classList.add('wrong');
    gameWrong++;
    document.getElementById('gameFeedback').innerHTML = `<div class="error-banner"><strong>❌ Noto'g'ri!</strong>To'g'ri natija: <code>${expected}</code></div>`;
  }
  sendRoomProgress(isOk, q.sim.query, gameIdx + 1 >= gameQuestions.length);
  setTimeout(() => { gameIdx++; renderGameStep(); }, 1200);
}

function checkTrueFalseOption(userChoice, btn) {
  const q = gameQuestions[gameIdx];
  const isOk = userChoice === q.tf_is_true;
  if (gameTimeMode === 'total') {
    totalGameAnswers[gameIdx] = { isCorrect: isOk, boolVal: userChoice };
    document.querySelectorAll('#gameOptionsGrid .opt-btn').forEach(b => b.classList.remove('selected-ans'));
    btn.classList.add('selected-ans');
    renderGameTotalNav();
    return;
  }

  if (gameLocked) return;
  gameLocked = true;
  clearInterval(gameInterval);
  if (isOk) {
    btn.classList.add('correct');
    gameCorrect++;
    document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">✅ To'g'ri topdingiz!</div>`;
  } else {
    btn.classList.add('wrong');
    gameWrong++;
    document.getElementById('gameFeedback').innerHTML = `<div class="error-banner"><strong>❌ Noto'g'ri!</strong>To'g'ri SQL: <code>${q.sql_answer}</code></div>`;
  }
  sendRoomProgress(isOk, q.question, gameIdx + 1 >= gameQuestions.length);
  setTimeout(() => { gameIdx++; renderGameStep(); }, 1200);
}

function handleGameTimeout() {
  if (gameLocked || gameTimeMode === 'total') return;
  gameLocked = true;
  gameWrong++;
  const q = gameQuestions[gameIdx];
  document.getElementById('gameFeedback').innerHTML = `<div class="error-banner"><strong>⏰ Vaqt tugadi!</strong>To'g'ri javob: <code>${q.sql_answer}</code></div>`;
  sendRoomProgress(false, q.question, gameIdx + 1 >= gameQuestions.length);
  setTimeout(() => { gameIdx++; renderGameStep(); }, 1300);
}

function updateTimerDisplay(elId, sec) {
  const el = document.getElementById(elId);
  const m = String(Math.floor(sec / 60)).padStart(2, '0');
  const s = String(sec % 60).padStart(2, '0');
  el.textContent = `${m}:${s}`;
  if (sec <= 7) el.classList.add('danger');
  else el.classList.remove('danger');
}

/* ================= KIRISH (FAQAT TEST/SAVOL QO'SHISH) ================= */
async function checkTeacherAuth() {
  const res = await fetch('/api/teacher/status');
  const data = await res.json();
  document.getElementById('teacherLoginCard').style.display = data.authenticated ? 'none' : 'block';
  document.getElementById('teacherDashboard').style.display = data.authenticated ? 'block' : 'none';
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
  checkTeacherAuth();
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
    msg.innerHTML = `<div class="error-banner">${data.error}</div>`;
  } else {
    msg.innerHTML = `<div class="success-banner">✅ Savol bazaga qo'shildi!</div>`;
    ['addQText', 'addOptA', 'addOptB', 'addOptC', 'addOptD'].forEach(id => document.getElementById(id).value = '');
  }
}

async function changeAdminCredentials() {
  const new_login = document.getElementById('newAdminLogin').value.trim();
  const new_password = document.getElementById('newAdminPass').value.trim();
  const res = await fetch('/api/teacher/change_credentials', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ new_login, new_password })
  });
  const data = await res.json();
  const msg = document.getElementById('credChangeMsg');
  if (!data.ok) {
    msg.innerHTML = `<div class="error-banner">${data.error}</div>`;
  } else {
    msg.innerHTML = `<div class="success-banner">✅ Yangi login va parol muvaffaqiyatli saqlandi!</div>`;
    document.getElementById('newAdminLogin').value = '';
    document.getElementById('newAdminPass').value = '';
  }
}

window.addEventListener('DOMContentLoaded', () => {
  initMenus();
  addColumnRow('id', 'INTEGER', true);
  addColumnRow('ism', 'TEXT', false);
  addColumnRow('ball', 'INTEGER', false);
  loadUserTables();

  const urlParams = new URLSearchParams(window.location.search);
  const roomParam = urlParams.get('room');
  if (roomParam) {
    document.getElementById('joinRoomCodeInput').value = roomParam.trim().toUpperCase();
    const jonliBtn = document.querySelectorAll('.nav-btn')[5];
    switchTab('jonli', jonliBtn);
    setTimeout(() => {
      document.getElementById('roomPlayerName').focus();
    }, 150);
  }
});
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
        ref_guide=REFERENCE_GUIDE_DATA,
        game_modes=GAME_MODES
    )

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
