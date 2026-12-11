import os
import sqlite3
import random
import re
import string
import json
from flask import Flask, request, jsonify, render_template_string, session

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "mysql_master_studio_secret_2026")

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
    "1. SQL Buyruqlar Tasnifi (DDL, DML, DQL, TCL)": {
        "badge": "Ma'lumotnoma • 1-bo'lim",
        "title": "SQL Buyruqlar Guruhlari va Vazifalari",
        "intro": "Barcha SQL buyruqlari bajaradigan vazifasiga ko'ra 4 ta asosiy toifaga bo'linadi.",
        "table_headers": ["Toifa", "Buyruqlar", "Asosiy Vazifasi"],
        "table_rows": [
            ["DQL (So'rovlar)", "SELECT", "Jadvallardan ma'lumotlarni qidirish, filtrlash va o'qish"],
            ["DDL (Tuzilma)", "CREATE, ALTER, DROP, TRUNCATE", "Jadval, indeks va ko'rinishlar tuzilmasini yaratish va o'zgartirish"],
            ["DML (Ma'lumot)", "INSERT, UPDATE, DELETE", "Jadval ichidagi qatorlarni qo'shish, yangilash va o'chirish"],
            ["TCL (Tranzaksiya)", "BEGIN, COMMIT, ROLLBACK, SAVEPOINT", "O'zgarishlarni tasdiqlash yoki boshlang'ich holatga qaytarish"]
        ],
        "code": "-- DQL:\nSELECT ism, maosh FROM xodimlar WHERE bolim = 'IT';\n-- DDL:\nALTER TABLE xodimlar ADD tajriba INTEGER DEFAULT 1;\n-- DML:\nUPDATE xodimlar SET tajriba = 2 WHERE id = 5;"
    },
    "2. SQL So'rovning Bajarilish Tartibi (Order of Execution)": {
        "badge": "Ma'lumotnoma • 2-bo'lim",
        "title": "SQL Engine So'rovni Qaysi Tartibda Bajaradi?",
        "intro": "Biz kodni SELECT dan boshlab yozamiz, lekin ma'lumotlar bazasi uni quyidagi qat'iy mantiqiy tartibda qayta ishlaydi:",
        "table_headers": ["Bosqich", "Operator", "Nima sodir bo'ladi?"],
        "table_rows": [
            ["1-bosqich", "FROM / JOIN", "Asosiy jadval tanlanadi va bog'langan jadvallar birlashtiriladi"],
            ["2-bosqich", "WHERE", "Guruhlashdan oldin dastlabki qatorlar filtrlanadi"],
            ["3-bosqich", "GROUP BY", "Qolgan qatorlar ko'rsatilgan ustun bo'yicha guruhlanadi"],
            ["4-bosqich", "HAVING", "Guruhlangan natijalarga agregat shartlar qo'llanadi"],
            ["5-bosqich", "SELECT", "Kerakli ustunlar hisoblanadi va taxalluslar (AS) beriladi"],
            ["6-bosqich", "DISTINCT", "Takroriy qatorlar olib tashlanadi"],
            ["7-bosqich", "ORDER BY", "Natijalar ASC yoki DESC tartibida saralanadi"],
            ["8-bosqich", "LIMIT / OFFSET", "Faqat belgilangan sondagi qatorlar kesib olinadi"]
        ],
        "code": "SELECT bolim, COUNT(*) AS soni\nFROM xodimlar\nWHERE holat = 'Faol'\nGROUP BY bolim\nHAVING COUNT(*) >= 3\nORDER BY soni DESC\nLIMIT 5;"
    },
    "3. Ma'lumot Turlari (Data Types)": {
        "badge": "Ma'lumotnoma • 3-bo'lim",
        "title": "Jadval Ustunlari Uchun Asosiy Ma'lumot Turlari",
        "intro": "Har bir ustun uchun to'g'ri ma'lumot turini tanlash xotirani tejaydi va hisob-kitob aniqligini ta'minlaydi.",
        "table_headers": ["Tur Nomi", "Tavsifi", "Misol Qiymatlar"],
        "table_rows": [
            ["INTEGER / INT", "Butun sonlar (ID, yosh, miqdor, ball)", "1, 25, -10, 2026"],
            ["TEXT / VARCHAR", "Matnli satrlar (ism, manzil, email)", "'Alisher', 'Toshkent'"],
            ["REAL / DECIMAL", "O'nlik kasr sonlar (narx, foiz, vazn)", "99.95, 12500.50"],
            ["DATE / DATETIME", "Sana va vaqt qiymatlari (ISO formatda)", "'2026-12-12', '2026-12-12 14:30:00'"],
            ["BLOB", "Ikkilik ma'lumotlar (fayl, rasm baytlari)", "X'53514C'"]
        ],
        "code": "CREATE TABLE buyurtmalar (\n  id INTEGER PRIMARY KEY AUTOINCREMENT,\n  mijoz TEXT NOT NULL,\n  summa REAL DEFAULT 0.0,\n  sana TEXT DEFAULT '2026-12-12'\n);"
    },
    "4. Taqqoslash va Mantiqiy Operatorlar": {
        "badge": "Ma'lumotnoma • 4-bo'lim",
        "title": "WHERE va HAVING Ichida Ishlatiladigan Operatorlar",
        "intro": "Ma'lumotlarni aniq filtrlash uchun taqqoslash va maxsus qidiruv operatorlari qo'llaniladi.",
        "table_headers": ["Operator", "Vazifasi", "Misol"],
        "table_rows": [
            ["= , != , <>", "Tenglik va teng emaslikni tekshirish", "WHERE lavozim != 'Stajyor'"],
            ["BETWEEN a AND b", "a dan b gacha (chegaralar kiradi)", "WHERE yosh BETWEEN 18 AND 30"],
            ["IN (v1, v2, ...)", "Ro'yxatdagi qiymatlardan biriga tenglik", "WHERE kurs IN (1, 2, 4)"],
            ["LIKE 'shablon'", "Matn ichidan shablon bo'yicha qidirish (% va _)", "WHERE email LIKE '%@gmail.com'"],
            ["IS NULL / IS NOT NULL", "Bo'sh (NULL) qiymatlarni tekshirish", "WHERE chegirma IS NOT NULL"]
        ],
        "code": "SELECT * FROM talabalar\nWHERE kurs IN (2, 3)\n  AND ball BETWEEN 75 AND 100\n  AND ism LIKE 'S%';"
    },
    "5. Agregat va Skalyar Funksiyalar Lug'ati": {
        "badge": "Ma'lumotnoma • 5-bo'lim",
        "title": "Eng Ko'p Ishlatiladigan SQL Funksiyalar Jadvali",
        "intro": "Hisob-kitoblar, matnni tahrirlash va NULL qiymatlar bilan ishlash funksiyalari.",
        "table_headers": ["Funksiya", "Turi", "Natijasi"],
        "table_rows": [
            ["COUNT(*) / COUNT(ustun)", "Agregat", "Qatorlar sonini (yoki NULL bo'lmaganlar sonini) qaytaradi"],
            ["SUM(ustun) / AVG(ustun)", "Agregat", "Yig'indi va o'rtacha arifmetik qiymatni hisoblaydi"],
            ["MIN(ustun) / MAX(ustun)", "Agregat", "Eng kichik va eng katta qiymatni topadi"],
            ["UPPER(s) / LOWER(s)", "Matn", "Matnni BOSH HARF yoki kichik harfga o'tkazadi"],
            ["LENGTH(s) / TRIM(s)", "Matn", "Belgilar sonini topadi va chetdagi bo'shliqlarni kesadi"],
            ["ROUND(x, n)", "Matematik", "Sonni verguldan keyin n xonagacha yaxlitlaydi"],
            ["COALESCE(a, b, ...)", "Yordamchi", "Birinchi NULL bo'lmagan qiymatni qaytaradi"]
        ],
        "code": "SELECT\n  COUNT(*) AS jami_xodim,\n  ROUND(AVG(maosh), 2) AS ortacha_maosh,\n  MIN(maosh) AS min_maosh,\n  MAX(maosh) AS max_maosh\nFROM xodimlar;"
    },
    "6. JOIN Turlari Qiyosiy Jadvali": {
        "badge": "Ma'lumotnoma • 6-bo'lim",
        "title": "Jadvallarni Bog'lash Turlari (INNER, LEFT, RIGHT, CROSS)",
        "intro": "Ikki jadval birlashtirilganda qaysi qatorlar natijada qolishini quyidagi jadval belgilaydi.",
        "table_headers": ["JOIN Turi", "Natijaga Qaysi Qatorlar Kiradi?"],
        "table_rows": [
            ["INNER JOIN", "Faqat har ikkala jadvalda ham mos keluvchi kaliti bor qatorlar"],
            ["LEFT JOIN", "Chap jadvaldagi BARCHA qatorlar + o'ng jadvaldan moslari (yo'q bo'lsa NULL)"],
            ["RIGHT JOIN", "O'ng jadvaldagi BARCHA qatorlar + chap jadvaldan moslari (yo'q bo'lsa NULL)"],
            ["CROSS JOIN", "Chap jadvalning har bir qatori o'ng jadvalning har bir qatori bilan juftlanadi"]
        ],
        "code": "SELECT t.ism, k.nomi AS kurs_nomi\nFROM talabalar t\nLEFT JOIN kurslar k ON t.kurs_id = k.id;"
    }
}

QUESTIONS_BY_TOPIC = {t: [] for t in TOPICS}
ALL_QUESTIONS = []

def clean_question_text(text: str) -> str:
    cleaned = (text or "").strip()
    while True:
        new_cleaned = re.sub(r"^(?:savol\s*)?#?\d+\s*[\.\)\:\-\]]+\s*", "", cleaned, flags=re.IGNORECASE).strip()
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
    # Agar eski jadvalda yangi ustunlar bo'lmasa qo'shib qo'yamiz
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
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT name FROM sqlite_master
        WHERE type='table'
          AND name NOT LIKE 'sqlite_%'
          AND name NOT IN ('game_rooms', 'room_players', 'admin_settings')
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
    if table_name.lower() in ("game_rooms", "room_players", "admin_settings"):
        return jsonify({"ok": False, "error": "Bu nom tizim uchun band qilingan, boshqa nom tanlang."})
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
    if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", t_name) or t_name.lower() in ("game_rooms", "room_players", "admin_settings"):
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
        return jsonify({"ok": False, "error": "SQL kod kiritilmadi!"})
    lowered = raw_sql.lower()
    if any(sys_tbl in lowered for sys_tbl in ("admin_settings", "game_rooms", "room_players")):
        return jsonify({"ok": False, "error": "Tizim jadvallariga murojaat qilish taqiqlangan."})

    conn = get_db()
    cur = conn.cursor()
    statements = [s.strip() for s in raw_sql.split(";") if s.strip()]
    last_headers = []
    last_rows = []
    affected = 0
    executed_count = 0
    try:
        for stmt in statements:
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
        return jsonify({
            "ok": False,
            "error": f"{executed_count + 1}-buyruqda xato: {str(e)}",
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
    host_name = (data.get("host_name") or "Xona Egasi").strip()[:30] or "Xona Egasi"
    mode = data.get("mode") or "fill_typing"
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
        "INSERT INTO game_rooms (room_code, host_name, mode, count, time_per_q, time_mode, time_sec, questions_json, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'waiting')",
        (code, host_name, mode, count, time_sec, time_mode, time_sec, json.dumps(questions_pack, ensure_ascii=False))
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
  .code-box { background: #050914; border: 1px solid #1e293b; border-radius: 12px; padding: 14px; font-family: 'Fira Code', Consolas, monospace; font-size: 13.5px; color: #38bdf8; overflow-x: auto; white-space: pre-wrap; margin: 10px 0; line-height: 1.55; }
  .bullet-list { padding-left: 20px; color: #cbd5e1; line-height: 1.7; font-size: 14px; margin: 8px 0; }
  .info-callout { background: rgba(59, 130, 246, 0.1); border-left: 3px solid #3b82f6; padding: 12px 14px; border-radius: 8px; margin: 10px 0; font-size: 14px; color: #e2e8f0; line-height: 1.6; }
  .warn-callout { background: rgba(245, 158, 11, 0.1); border-left: 3px solid #f59e0b; padding: 12px 14px; border-radius: 8px; margin: 10px 0; font-size: 13.5px; color: #fde68a; line-height: 1.6; }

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
  .opt-btn.selected-ans { background: rgba(59, 130, 246, 0.25) !important; border-color: #3b82f6 !important; color: #93c5fd !important; }

  .blocks-pool { display: flex; flex-wrap: wrap; gap: 10px; margin: 14px 0; }
  .sql-chip { background: linear-gradient(135deg, #1e293b, #0f172a); border: 1.5px solid #38bdf8; color: #e0f2fe; padding: 11px 16px; border-radius: 11px; font-family: 'Fira Code', Consolas, monospace; font-size: 14px; font-weight: 600; cursor: pointer; transition: 0.15s; user-select: none; }
  .sql-chip:hover { transform: translateY(-2px); box-shadow: 0 5px 15px rgba(56,189,248,0.25); }
  .sql-chip.selected { background: #2563eb; border-color: #60a5fa; color: #fff; }

  .typing-sentence-box { background: #050914; border: 1.5px solid #1e3a8a; border-radius: 14px; padding: 18px; font-family: 'Fira Code', Consolas, monospace; font-size: 16px; line-height: 2.2; color: #e2e8f0; margin: 12px 0; }
  .blank-keyboard-input { display: inline-block; width: 155px; background: #0f172a; border: 2px solid #38bdf8; color: #fde047; font-family: 'Fira Code', Consolas, monospace; font-size: 15px; font-weight: 700; padding: 4px 10px; border-radius: 8px; text-align: center; outline: none; margin: 0 4px; text-transform: uppercase; }
  .blank-keyboard-input:focus { border-color: #10b981; box-shadow: 0 0 0 3px rgba(16,185,129,0.25); }

  /* Juftliklarni moslashtirish */
  .match-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 12px; }
  .match-col { display: flex; flex-direction: column; gap: 10px; }
  .match-item { background: var(--bg-panel); border: 1.5px solid var(--border); padding: 13px 15px; border-radius: 12px; cursor: pointer; font-size: 14px; font-weight: 600; transition: 0.2s; }
  .match-item:hover { border-color: #38bdf8; }
  .match-item.active-pick { border-color: #fbbf24; background: rgba(245, 158, 11, 0.18); color: #fde047; }
  .match-item.matched-ok { border-color: #10b981; background: rgba(16, 185, 129, 0.16); color: #6ee7b7; cursor: default; }
  .match-item.matched-err { border-color: #ef4444; background: rgba(239, 68, 68, 0.2); }

  /* Umumiy vaqt navigatori */
  .q-nav-pills { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 14px; }
  .q-nav-dot { width: 34px; height: 34px; border-radius: 9px; border: 1px solid var(--border); background: var(--bg-panel); color: #cbd5e1; font-weight: 700; font-size: 13px; cursor: pointer; }
  .q-nav-dot.current { border-color: #38bdf8; background: #2563eb; color: #fff; }
  .q-nav-dot.answered { border-color: #10b981; background: rgba(16,185,129,0.2); color: #6ee7b7; }

  .games-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(310px, 1fr)); gap: 16px; }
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
    .config-grid, .options-grid, .match-grid { grid-template-columns: 1fr; }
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
        <span>SQL O'quv, Amaliyot va Jonli Musobaqa Platformasi</span>
      </div>
    </div>
    <nav class="nav-tabs">
      <button class="nav-btn active" onclick="switchTab('darslar', this)">📚 0 dan Pro gacha</button>
      <button class="nav-btn" onclick="switchTab('qollanma', this)">📖 To'liq Qo'llanma</button>
      <button class="nav-btn" onclick="switchTab('ide', this)">💻 SQL Maydoni</button>
      <button class="nav-btn" onclick="switchTab('testlar', this)">📝 Testlar</button>
      <button class="nav-btn" onclick="switchTab('oyinlar', this)">🎮 O'yinlar & Jonli Xona</button>
      <button class="nav-btn" onclick="switchTab('qoshish', this)">🔐 Kirish</button>
    </nav>
  </header>

  <!-- 0 DAN PRO GACHA (CHUQUR AMALIY DARSLIK) -->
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

  <!-- TO'LIQ QO'LLANMA (MA'LUMOTNOMA & JADVALLAR) -->
  <section id="sec-qollanma" class="section">
    <div class="split-layout">
      <div class="card">
        <div class="card-title">📖 To'liq Qo'llanma</div>
        <div class="card-sub">SQL operatorlar, turlar va funksiyalar lug'ati</div>
        <div class="topic-menu" id="qollanmaMenu"></div>
      </div>
      <div class="card" id="qollanmaContent"></div>
    </div>
  </section>

  <!-- SQL MAYDONI -->
  <section id="sec-ide" class="section">
    <div class="ide-grid">
      <div class="card">
        <div class="card-title">💻 SQL Kod Oynasi</div>
        <div class="card-sub">Jadvallaringiz ustida SQL so'rovlar yozib natijasini darhol ko'ring</div>
        <textarea id="sqlEditor" class="sql-editor" placeholder="Masalan:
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
          <select id="testTimePreset" class="select-field" onchange="onTestTimePresetChange()">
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

      <!-- Umumiy vaqt rejimi uchun savollar navigatori -->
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

  <!-- O'YINLAR & JONLI XONA (ASOSIY OYNADA XONA OCHISH VA KIRISH) -->
  <section id="sec-oyinlar" class="section">
    <div class="room-bar">
      <div>
        <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
          <strong style="font-size:16px; color:#38bdf8;">🌐 Jonli Musobaqa Xonasi</strong>
          <span class="live-badge"><span class="live-dot"></span> REAL-TIME</span>
        </div>
        <div style="font-size:13px; color:#cbd5e1; margin-top:4px;">
          Xona kodini kiritib ishtirokchi sifatida qo'shiling yoki pastdagi o'yinlardan birini tanlab <b>Yangi Xona Oching</b>.
        </div>
      </div>
      <div style="display:flex; flex-wrap:wrap; gap:8px; align-items:center;">
        <input type="text" id="roomPlayerName" class="input-field" style="width:185px;" placeholder="Ism-familiyangiz...">
        <input type="text" id="joinRoomCodeInput" class="input-field" style="width:130px; text-transform:uppercase;" placeholder="XONA KODI">
        <button class="btn btn-success" onclick="joinExistingRoom()">🚪 Xonaga Kirish</button>
        <button class="btn btn-secondary" onclick="openHistoryModal()">📜 Saqlangan Statistikalar</button>
      </div>
    </div>

    <!-- Xona ochgan odam uchun boshqaruv va jonli jadval paneli -->
    <div id="mainRoomMonitor" class="card" style="display:none; margin-bottom:18px; border-color:#2563eb;">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; margin-bottom:12px;">
        <div>
          <span style="font-size:12.5px; color:#94a3b8;">Xona kodi (ishtirokchilarga bering):</span>
          <div style="display:flex; align-items:center; gap:12px; margin-top:4px;">
            <span id="mainRoomCodeText" style="font-size:28px; font-weight:900; color:#fbbf24; letter-spacing:3px;">------</span>
            <span id="mainRoomStatusBadge" class="live-badge"><span class="live-dot"></span> KUTILMOQDA</span>
          </div>
          <div id="mainRoomMetaText" style="font-size:13px; color:#cbd5e1; margin-top:4px;"></div>
        </div>
        <div style="display:flex; gap:8px; flex-wrap:wrap;">
          <button id="startMainRoomBtn" class="btn btn-success" onclick="startMainRoom()">▶ O'yinni Boshlash</button>
          <button class="btn btn-primary" onclick="joinMyOwnMainRoom()">🎮 O'zim Ham Qo'shilish</button>
          <button class="btn btn-danger" onclick="closeMainRoom()">⛔ Yakunlash</button>
        </div>
      </div>
      <div id="mainRoomStatsTable"></div>
    </div>

    <!-- Talaba kutilayotgan xona (Lobby) ekrani -->
    <div id="waitingLobbyCard" class="card" style="display:none; text-align:center; padding:34px 20px; margin-bottom:18px; border-color:#3b82f6;">
      <div style="font-size:40px; margin-bottom:10px;">⏳</div>
      <h2 style="font-size:22px; color:#38bdf8; margin-bottom:8px;">Xonaga muvaffaqiyatli kirdingiz!</h2>
      <p style="color:#cbd5e1; font-size:15px; margin-bottom:14px;">
        Xona egasi <b>"O'yinni Boshlash"</b> tugmasini bosishi kutilmoqda. Boshlanganda o'yin avtomatik ochiladi.
      </p>
      <div id="lobbyPlayersList" style="max-width:520px; margin:0 auto 18px; color:#fde047; font-weight:600;"></div>
      <button class="btn btn-secondary" onclick="leaveWaitingLobby()">← Chiqish</button>
    </div>

    <div id="gamesHub">
      <div style="margin-bottom:14px;">
        <h2 style="font-size:18px; color:#fff;">🎮 Interaktiv SQL O'yinlar</h2>
      </div>
      <div class="games-grid" id="gamesCardsGrid"></div>
    </div>

    <div id="activeGameArena" class="card" style="display:none;">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:12px;">
        <button class="btn btn-secondary" onclick="exitGame()">← O'yinlarga Qaytish</button>
        <div style="text-align:center;">
          <h3 id="gameActiveTitle" style="font-size:18px; color:#38bdf8;">O'yin</h3>
          <span id="gameActiveProgress" style="font-size:13px; color:#fbbf24;"></span>
        </div>
        <div id="gameTimer" class="timer-pill">00:30</div>
      </div>

      <!-- Umumiy vaqt rejimi uchun navigator -->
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
  </section>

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

<!-- O'yin va Xona Sozlamalari Modali -->
<div id="gameSetupModal" class="modal-backdrop">
  <div class="modal-box">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:14px;">
      <h2 id="modalGameTitle" style="font-size:20px; color:#38bdf8;">⚙️ Sozlamalar</h2>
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
      <button class="btn btn-primary" onclick="launchGameFromModal(false)">▶ Yakka Boshlash</button>
      <button class="btn btn-success" onclick="launchGameFromModal(true)">🌐 Jonli Xona Ochish</button>
    </div>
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
    const nt = t.replace(/^(?:savol\s*)?#?\d+\s*[\.\)\:\-\]]+\s*/i, '').trim();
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
  const addSel = document.getElementById('addTopic');
  const gamesCardsGrid = document.getElementById('gamesCardsGrid');

  GAME_MODES.forEach((gm) => {
    gamesCardsGrid.innerHTML += `
      <div class="game-card">
        <div>
          <div class="game-icon">${gm.icon}</div>
          <div class="card-title">${gm.title}</div>
          <div class="card-sub">${gm.desc}</div>
        </div>
        <button class="btn btn-primary" onclick="openGameSetup('${gm.id}')">⚙️ Boshlash / Xona Ochish</button>
      </div>
    `;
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

/* ================= SQL MAYDONI & JADVAL YARATISH ================= */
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

/* ================= TESTLAR (HAR 1 SAVOL YOKI UMUMIY VAQT REJIMI) ================= */
let testQuestions = [];
let testIdx = 0;
let testCorrectCount = 0;
let testTimeMode = 'per_q';
let testTimeSec = 30;
let testRemaining = 30;
let testInterval = null;
let testLocked = false;
let testUserAnswers = {}; // Umumiy vaqt rejimi uchun { idx: chosenOption }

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
    // Umumiy vaqtda avtomatik keyingi savolga o'tib ketmaydi, belgilab qo'yadi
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
    return `<div style="color:#94a3b8; font-size:13px; padding:10px;">Ishtirokchilar <b>${roomCode}</b> kodi orqali kirishi kutilmoqda...</div>`;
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

function loadSavedRoomMonitor(code) {
  document.getElementById('historyModal').classList.remove('open');
  activeMainRoomCode = code;
  document.getElementById('mainRoomMonitor').style.display = 'block';
  document.getElementById('mainRoomCodeText').textContent = code;
  clearInterval(mainRoomStatsTimer);
  pollMainRoomStats();
  mainRoomStatsTimer = setInterval(pollMainRoomStats, 2000);
}

/* ================= ASOSIY OYNADA JONLI XONA & KUTISH ZALI ================= */
let activeMainRoomCode = null;
let mainRoomStatsTimer = null;
let lobbyPollTimer = null;
let pendingJoinData = null;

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

function joinMyOwnMainRoom() {
  if (!activeMainRoomCode) return;
  document.getElementById('joinRoomCodeInput').value = activeMainRoomCode;
  if (!document.getElementById('roomPlayerName').value.trim()) {
    document.getElementById('roomPlayerName').value = "Xona Egasi";
  }
  joinExistingRoom();
}

function leaveWaitingLobby() {
  clearInterval(lobbyPollTimer);
  pendingJoinData = null;
  document.getElementById('waitingLobbyCard').style.display = 'none';
  document.getElementById('gamesHub').style.display = 'block';
}

/* ================= 6 TA O'YIN MANTIQI ================= */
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
let totalGameAnswers = {}; // Umumiy vaqt rejimi uchun { idx: { isCorrect, userText } }

// Juftliklarni moslashtirish holati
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

async function launchGameFromModal(createLiveRoom) {
  const topics = Array.from(document.querySelectorAll('.gameTopicChk:checked')).map(c => c.value);
  let count = Math.max(1, Math.min(100, parseInt(document.getElementById('gameCountInput').value) || 10));
  const preset = document.getElementById('gameTimePreset').value.split(':');
  gameTimeMode = preset[0];
  gameTimeSec = parseInt(preset[1]) || 30;
  closeGameSetup();

  if (createLiveRoom) {
    const hostName = (document.getElementById('roomPlayerName').value || '').trim() || "Xona Egasi";
    const rRes = await fetch('/api/room/create', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        host_name: hostName,
        mode: currentGameMode,
        count,
        time_mode: gameTimeMode,
        time_sec: gameTimeSec,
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
    document.getElementById('mainRoomCodeText').textContent = activeMainRoomCode;
    clearInterval(mainRoomStatsTimer);
    pollMainRoomStats();
    mainRoomStatsTimer = setInterval(pollMainRoomStats, 1500);
    return;
  }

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
    document.getElementById('gamesHub').style.display = 'none';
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
  document.getElementById('gamesHub').style.display = 'none';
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
  document.getElementById('gamesHub').style.display = 'block';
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
        <h2 style="font-size:24px; color:#10b981; margin-bottom:10px;">🏆 O'yin Yakunlandi!</h2>
        ${rankBanner}
        <p style="font-size:16px; color:#e2e8f0; margin-bottom:18px;">
          To'g'ri: <b>${gameCorrect}</b> | Noto'g'ri: <b>${gameWrong}</b> | Sarflangan vaqt: <b>${formatDuration(gameTotalSpentSec)}</b> (${pct}%)
        </p>
        <button class="btn btn-primary" onclick="exitGame()">← O'yinlarga Qaytish</button>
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

  if (currentGameMode === 'fill_typing') {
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
    // blitz_tf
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

/* 1. Klaviaturadan bo'sh joyni to'ldirish */
function checkTypingBlanks() {
  const q = gameQuestions[gameIdx];
  const expected = q.typing_answers || [];
  let allCorrect = true;
  const inputs = [];
  for (let i = 0; i < expected.length; i++) {
    const inp = document.getElementById(`typingBlank_${i}`);
    const raw = inp ? inp.value : '';
    inputs.push(raw);
    const val = raw.replace(/\s+/g, ' ').trim().toUpperCase();
    const exp = expected[i].replace(/\s+/g, ' ').trim().toUpperCase();
    if (val !== exp) {
      allCorrect = false;
      if (inp) inp.style.borderColor = '#ef4444';
    } else {
      if (inp) inp.style.borderColor = '#10b981';
    }
  }

  if (gameTimeMode === 'total') {
    totalGameAnswers[gameIdx] = { isCorrect: allCorrect, inputs };
    renderGameTotalNav();
    document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">💾 Javobingiz saqlandi!</div>`;
    return;
  }

  if (gameLocked) return;
  gameLocked = true;
  clearInterval(gameInterval);
  if (allCorrect) {
    gameCorrect++;
    document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">✅ To'g'ri!</div>`;
  } else {
    gameWrong++;
    document.getElementById('gameFeedback').innerHTML = `<div class="error-banner"><strong>❌ Noto'g'ri!</strong>To'g'risi: <code>${expected.join('  |  ')}</code><br>To'liq kod: <code>${q.sql_answer}</code></div>`;
  }
  sendRoomProgress(allCorrect, q.question, (gameIdx + 1) >= gameQuestions.length);
  setTimeout(() => { gameIdx++; renderGameStep(); }, 1400);
}

/* 2. Blokli bo'sh joyni to'ldirish */
function selectFillBlock(val, el) {
  if (gameLocked && gameTimeMode === 'per_q') return;
  selectedFillBlock = val;
  document.querySelectorAll('#fillBlocksPool .sql-chip').forEach(c => c.classList.remove('selected'));
  el.classList.add('selected');
}

function checkFillBlock() {
  if (!selectedFillBlock) return;
  const q = gameQuestions[gameIdx];
  const isOk = selectedFillBlock.trim() === q.blank_answer.trim();

  if (gameTimeMode === 'total') {
    totalGameAnswers[gameIdx] = { isCorrect: isOk, choice: selectedFillBlock };
    renderGameTotalNav();
    document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">💾 Tanlovingiz saqlandi!</div>`;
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
    document.getElementById('gameFeedback').innerHTML = `<div class="error-banner"><strong>❌ Noto'g'ri!</strong>To'g'risi: <code>${q.blank_answer}</code></div>`;
  }
  sendRoomProgress(isOk, q.question, (gameIdx + 1) >= gameQuestions.length);
  setTimeout(() => { gameIdx++; renderGameStep(); }, 1100);
}

/* 3. Juftliklarni moslashtirish */
function pickMatchLeft(id) {
  if (gameLocked || matchMatchedIds.has(id)) return;
  matchLeftSelected = id;
  document.querySelectorAll('#matchLeftCol .match-item').forEach(el => el.classList.remove('active-pick'));
  document.getElementById(`mLeft_${id}`).classList.add('active-pick');
}

function pickMatchRight(id) {
  if (gameLocked || matchLeftSelected === null || matchMatchedIds.has(id)) return;
  const q = gameQuestions[gameIdx];
  const leftEl = document.getElementById(`mLeft_${matchLeftSelected}`);
  const rightEl = document.getElementById(`mRight_${id}`);

  if (matchLeftSelected === id) {
    matchMatchedIds.add(id);
    leftEl.classList.remove('active-pick');
    leftEl.classList.add('matched-ok');
    rightEl.classList.add('matched-ok');
    matchLeftSelected = null;

    if (matchMatchedIds.size === 4) {
      if (gameTimeMode === 'total') {
        totalGameAnswers[gameIdx] = { isCorrect: true };
        renderGameTotalNav();
        document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">✅ Barcha juftliklar to'g'ri ulandi!</div>`;
        return;
      }
      gameLocked = true;
      clearInterval(gameInterval);
      gameCorrect++;
      document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">✅ Barcha juftliklar topildi!</div>`;
      sendRoomProgress(true, "SQL Juftliklarini Moslashtirish", (gameIdx + 1) >= gameQuestions.length);
      setTimeout(() => { gameIdx++; renderGameStep(); }, 950);
    }
  } else {
    rightEl.classList.add('matched-err');
    setTimeout(() => rightEl.classList.remove('matched-err'), 450);
  }
}

/* 4. SQL Kodni Ta'mirlash (Bug Fixer) */
function checkBugFixer() {
  const q = gameQuestions[gameIdx];
  const norm = s => s.replace(/;/g, '').replace(/\s+/g, ' ').trim().toUpperCase();
  const rawInput = document.getElementById('bugFixInput').value || '';
  const isOk = norm(rawInput) === norm(q.sql_answer);

  if (gameTimeMode === 'total') {
    totalGameAnswers[gameIdx] = { isCorrect: isOk, written: rawInput };
    renderGameTotalNav();
    document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">💾 Yozilgan kod saqlandi!</div>`;
    return;
  }

  if (gameLocked) return;
  gameLocked = true;
  clearInterval(gameInterval);
  if (isOk) {
    gameCorrect++;
    document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">✅ Ajoyib! Kod muvaffaqiyatli ta'mirlandi.</div>`;
  } else {
    gameWrong++;
    document.getElementById('gameFeedback').innerHTML = `<div class="error-banner"><strong>❌ Hali xato bor!</strong>To'g'ri kod: <code>${q.sql_answer}</code></div>`;
  }
  sendRoomProgress(isOk, q.question, (gameIdx + 1) >= gameQuestions.length);
  setTimeout(() => { gameIdx++; renderGameStep(); }, 1400);
}

/* 5. Jadval Simulyatori */
function checkTableSimOption(chosen, answer, btn) {
  const q = gameQuestions[gameIdx];
  const isOk = chosen.trim() === answer.trim();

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
  if (isOk) {
    gameCorrect++;
    btn.classList.add('correct');
    document.getElementById('gameFeedback').innerHTML = `<div class="success-banner">✅ To'g'ri natija!</div>`;
  } else {
    gameWrong++;
    btn.classList.add('wrong');
    document.getElementById('gameFeedback').innerHTML = `<div class="error-banner"><strong>❌ Noto'g'ri!</strong>Kutilgan natija: <code>${answer}</code></div>`;
  }
  sendRoomProgress(isOk, q.sim.query, (gameIdx + 1) >= gameQuestions.length);
  setTimeout(() => { gameIdx++; renderGameStep(); }, 1100);
}

/* 6. Tezkor SQL Dueti (Blitz) */
function checkTrueFalseOption(userBool, btn) {
  const q = gameQuestions[gameIdx];
  const isOk = userBool === Boolean(q.tf_is_true);

  if (gameTimeMode === 'total') {
    totalGameAnswers[gameIdx] = { isCorrect: isOk, boolVal: userBool };
    document.querySelectorAll('#gameOptionsGrid .opt-btn').forEach(b => b.classList.remove('selected-ans'));
    btn.classList.add('selected-ans');
    renderGameTotalNav();
    return;
  }

  if (gameLocked) return;
  gameLocked = true;
  clearInterval(gameInterval);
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
  setTimeout(() => { gameIdx++; renderGameStep(); }, 1100);
}

function handleGameTimeout() {
  if (gameLocked || gameTimeMode === 'total') return;
  gameLocked = true;
  gameWrong++;
  const q = gameQuestions[gameIdx];
  sendRoomProgress(false, q.question, (gameIdx + 1) >= gameQuestions.length);
  document.getElementById('gameFeedback').innerHTML = `<div class="error-banner"><strong>⏰ Vaqt tugadi!</strong>To'g'ri javob: <code>${q.sql_answer}</code></div>`;
  setTimeout(() => { gameIdx++; renderGameStep(); }, 1400);
}

function updateTimerDisplay(elId, sec) {
  const el = document.getElementById(elId);
  const m = String(Math.floor(Math.max(0, sec) / 60)).padStart(2, '0');
  const s = String(Math.max(0, sec) % 60).padStart(2, '0');
  el.textContent = `${m}:${s}`;
  if (sec <= 5) el.classList.add('danger');
  else el.classList.remove('danger');
}

/* ================= KIRISH & SAVOL QO'SHISH ================= */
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
  checkTeacherAuth();
}

async function changeAdminCredentials() {
  const new_login = document.getElementById('newAdminLogin').value;
  const new_password = document.getElementById('newAdminPass').value;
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
    msg.innerHTML = `<div class="success-banner">✅ Login va parol yangilandi!</div>`;
    document.getElementById('newAdminLogin').value = '';
    document.getElementById('newAdminPass').value = '';
  }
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
        ref_guide=REFERENCE_GUIDE_DATA,
        game_modes=GAME_MODES
    )

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
