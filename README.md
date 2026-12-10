# SciConf Uzbekistan 2026 — Konferensiyaga Maqola Qabul Qilish Tizimi (23-variant)

**1-bosqich: Monolit ilovani yaratish va bulutga joylashtirish**

## 1. Loyiha haqida
Ushbu loyiha **23-variant ("Konferensiyaga maqola qabul qilish")** talablari asosida yaratilgan zamonaviy monolit web-ilova bo‘lib, quyidagi o‘zaro bog‘langan 5 ta ma’lumotlar bazasi jadvalini o‘z ichiga oladi:
1. `authors` (**Mualliflar**) — mualliflar profili, tashkilot, ilmiy daraja, ORCID.
2. `statuses` (**Holatlar**) — maqola ko‘rib chiqish bosqichlari va rang kodlari.
3. `papers` (**Maqolalar**) — ilmiy maqolalar, annotatsiya, kalit so‘zlar, sho‘ba, DOI, muallif va holat bog‘lanishlari.
4. `reviews` (**Taqrizlar**) — ekspert baholari (umumiy, originallik, aniqlik) va tavsiyalar.
5. `notifications` (**Xabarnomalar**) — *"Maqola qabul qilinganligi haqida xabarnoma"* moduli (3-bosqichda alohida mikroservis/Serverless funksiyaga ajratish uchun alohida servis qatlami sifatida loyihalangan).

## 2. Texnologiyalar
- **Backend:** Python, FastAPI, SQLAlchemy ORM, Pydantic v2 validatsiya
- **Database:** SQLite (lokal), PostgreSQL (bulutda `DATABASE_URL` orqali)
- **Frontend:** Animatsiyali ilmiy aurora + molekulyar konstellyatsiya Canvas, Glassmorphism UI, Yorug‘/Tungi mavzu
- **Xavfsizlik:** `.env` orqali konfiguratsiya, Pydantic kirish validatsiyasi, ORM parametrli so‘rovlar

## 3. Lokal ishga tushirish
```bash
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload --port 8000
```
Brauzerda oching:
- Web-interfeys: `http://127.0.0.1:8000`
- Swagger API hujjatlari: `http://127.0.0.1:8000/docs`

Avtomatik testlarni ishga tushirish:
```bash
pytest -v
```

## 4. Bulutli platformaga joylashtirish (PaaS — Render.com / Railway)
1. Loyihani GitHub repozitoriyasiga yuklang.
2. [Render.com](https://render.com) da **New → Blueprint** (yoki **Web Service**) tanlab repozitoriyani ulang (`render.yaml` va `Procfile` tayyor).
3. `SECRET_KEY` va (ixtiyoriy) PostgreSQL `DATABASE_URL` muhit o‘zgaruvchilarini sozlang.
4. Deploy tugagach, ilova HTTPS manzil orqali ishga tushadi.

## 5. IaaS, PaaS va SaaS xizmat modellari taqqoslanishi

| Mezon | IaaS (Infrastructure as a Service) | PaaS (Platform as a Service) | SaaS (Software as a Service) |
|---|---|---|---|
| **Misollar** | AWS EC2, Google Compute Engine, Azure VM | Render, Railway, Heroku, Google App Engine | EasyChair, Microsoft CMT, Google Docs |
| **Foydalanuvchi boshqaruvi** | OS, runtime, kutubxonalar, ilova, ma’lumotlar | Faqat ilova kodi va ma’lumotlar | Faqat foydalanuvchi sozlamalari va ma’lumotlar |
| **Provayder boshqaruvi** | Server, tarmoq, xotira, virtualizatsiya | Infratuzilma + OS + Runtime + Avto-deploy | Butun dasturiy tizim to‘liq |
| **Afzalligi** | Maksimal moslashuvchanlik va to‘liq nazorat | Tezkor deploy, server boshqaruviga vaqt ketmaydi | Darhol foydalanishga tayyor, dasturlash shart emas |
| **Kamchiligi** | DevOps/tizim administratori bilimi talab etiladi | Platforma cheklovlari va narx o‘sishi | Moslashtirish (customization) imkoniyati cheklangan |
| **Loyihamizdagi o‘rni** | O‘z VPS serverimizda Docker bilan ishlatishda qulay | **1-bosqich uchun eng optimal tanlov** (tez deploy) | Tayyor konferensiya tizimlari (EasyChair) bilan solishtirish |
