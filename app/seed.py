from sqlalchemy.orm import Session

from app.config import settings
from app.models import Author, Notification, Paper, Review, Status, User
from app.services.auth_service import hash_password


def seed_admin(db: Session) -> None:
    """Standart admin foydalanuvchisi (azizjon2005) mavjud bo‘lmasa yaratadi yoki yangilaydi."""
    existing = db.query(User).filter(User.username == settings.ADMIN_USERNAME).first()
    if not existing:
        # Eski 'admin' yozuvi bo'lsa o'sha email bilan to'qnashmaslik uchun tekshiramiz
        email_to_use = settings.ADMIN_EMAIL
        if db.query(User).filter(User.email == email_to_use).first():
            email_to_use = f"{settings.ADMIN_USERNAME}@sciconf.uz"
        admin = User(
            full_name="Tashkiliy Qo‘mita Admini",
            email=email_to_use,
            username=settings.ADMIN_USERNAME,
            password_hash=hash_password(settings.ADMIN_PASSWORD),
            role="admin",
            affiliation="SciConf Uzbekistan 2026 Tashkiliy Qo‘mitasi",
        )
        db.add(admin)
        db.commit()


def seed_database(db: Session) -> None:
    """Agar baza bo‘sh bo‘lsa, realistik ilmiy konferensiya ma’lumotlari bilan to‘ldiradi."""
    seed_admin(db)
    if db.query(Status).count() > 0:
        return

    statuses = [
        Status(
            code="submitted",
            name="Yuborilgan",
            color="#38bdf8",
            description="Maqola tizimga yuklandi va dastlabki texnik tekshiruvda",
            sort_order=1,
        ),
        Status(
            code="under_review",
            name="Taqrizda",
            color="#a78bfa",
            description="Mustaqil ekspertlar tomonidan ilmiy taqrizdan o‘tkazilmoqda",
            sort_order=2,
        ),
        Status(
            code="revision",
            name="Tuzatishda",
            color="#fbbf24",
            description="Taqrizchilar tavsiyalari asosida qayta ishlashga yuborilgan",
            sort_order=3,
        ),
        Status(
            code="accepted",
            name="Qabul qilingan",
            color="#34d399",
            description="Konferensiya dasturi va to‘plamiga kiritish uchun tasdiqlangan",
            sort_order=4,
        ),
        Status(
            code="rejected",
            name="Rad etilgan",
            color="#fb7185",
            description="Konferensiya talablariga mos kelmagani sababli rad etilgan",
            sort_order=5,
        ),
    ]
    db.add_all(statuses)
    db.flush()
    status_by_code = {s.code: s for s in statuses}

    authors = [
        Author(
            full_name="Prof. Dilshod Karimov",
            email="d.karimov@tuit.uz",
            affiliation="Toshkent axborot texnologiyalari universiteti (TATU)",
            academic_title="Texnika fanlari doktori, Professor",
            orcid="0000-0002-1825-0097",
            country="O‘zbekiston",
        ),
        Author(
            full_name="Dr. Malika Tursunova",
            email="m.tursunova@nuu.uz",
            affiliation="O‘zbekiston Milliy universiteti (O‘zMU)",
            academic_title="PhD, Dotsent",
            orcid="0000-0001-5109-3700",
            country="O‘zbekiston",
        ),
        Author(
            full_name="Jasur Raximov",
            email="j.raximov@inha.uz",
            affiliation="Toshkent shahridagi Inha universiteti",
            academic_title="Katta tadqiqotchi",
            orcid="0000-0003-2941-8821",
            country="O‘zbekiston",
        ),
        Author(
            full_name="Dr. Elena Petrova",
            email="e.petrova@ethz-collab.org",
            affiliation="Yevropa Kvant Tadqiqot Markazi",
            academic_title="PhD, Yetakchi ilmiy xodim",
            orcid="0000-0002-9079-593X",
            country="Shveytsariya",
        ),
        Author(
            full_name="Aziza Abdullayeva",
            email="a.abdullayeva@newuu.uz",
            affiliation="Yangi O‘zbekiston universiteti",
            academic_title="Doktorant (PhD nomzodi)",
            orcid="0000-0001-7492-3104",
            country="O‘zbekiston",
        ),
        Author(
            full_name="Sardorbek Islomov",
            email="s.islomov@samdu.uz",
            affiliation="Samarqand davlat universiteti",
            academic_title="Katta o‘qituvchi",
            orcid="0000-0002-6610-4452",
            country="O‘zbekiston",
        ),
    ]
    db.add_all(authors)
    db.flush()

    papers = [
        Paper(
            title="Bulutli muhitda gibrid mikroservis arxitekturasining elastik masshtablash modeli",
            abstract="Ushbu maqolada yuqori yuklamali ilmiy portallar uchun monolit tizimlarni bosqichma-bosqich mikroservislarga o‘tkazish hamda avtomatik masshtablash algoritmlari tadqiq qilinadi. Eksperimental natijalar javob vaqti 41% ga qisqarganini ko‘rsatdi.",
            keywords="bulutli texnologiyalar, mikroservislar, Kubernetes, elastik masshtablash",
            track="Bulutli texnologiyalar",
            page_count=10,
            doi="10.5281/sciconf.2026.001",
            author_id=authors[0].id,
            status_id=status_by_code["accepted"].id,
        ),
        Paper(
            title="O‘zbek tili ilmiy matnlari uchun neyron transformator asosida semantik qidiruv tizimi",
            abstract="Kam resursli tillar, xususan o‘zbek tilidagi ilmiy maqolalarni vektorli qidiruv va avtomatik tasniflash uchun moslashtirilgan transformer arxitekturasi taklif etiladi. F1-ko‘rsatkich 93.4% ga yetkazildi.",
            keywords="sun’iy intellekt, NLP, o‘zbek tili, transformer, semantik qidiruv",
            track="Sun’iy intellekt",
            page_count=12,
            doi="10.5281/sciconf.2026.002",
            author_id=authors[1].id,
            status_id=status_by_code["accepted"].id,
        ),
        Paper(
            title="Zero-Trust tamoyiliga asoslangan universitet bulut tarmoqlarini himoyalash mexanizmi",
            abstract="Zamonaviy ta’lim va tadqiqot infratuzilmalarida nol ishonch (Zero-Trust) arxitekturasini joriy etish, real vaqtda anomaliyalarni aniqlash va kriptografik autentifikatsiya usullari tahlil qilinadi.",
            keywords="kiberxavfsizlik, Zero-Trust, anomaliya aniqlash, bulut xavfsizligi",
            track="Kiberxavfsizlik",
            page_count=8,
            doi=None,
            author_id=authors[2].id,
            status_id=status_by_code["under_review"].id,
        ),
        Paper(
            title="Kvant mashinali o‘qitish yordamida oqsil buklanishini tezlashtirilgan bashoratlash",
            abstract="Variatsion kvant sxemalari (VQC) va klassik chuqur neyron tarmoqlar uyg‘unligida biomolekulyar strukturalarni modellashtirish samaradorligi baholanadi.",
            keywords="kvant hisoblash, bioinformatika, VQC, molekulyar modellashtirish",
            track="Kvant hisoblash",
            page_count=14,
            doi="10.5281/sciconf.2026.004",
            author_id=authors[3].id,
            status_id=status_by_code["accepted"].id,
        ),
        Paper(
            title="Qishloq xo‘jaligi ekinlarida suv sarfini optimallashtirish uchun IoT va sun’iy yo‘ldosh tahlili",
            abstract="Orolbo‘yi va Markaziy Osiyo hududlarida tuproq namligi datchiklari hamda Sentinel-2 multispektral tasvirlari asosida aqlli sug‘orish bashorat modeli ishlab chiqildi.",
            keywords="IoT, ma’lumotlar fani, aqlli qishloq xo‘jaligi, masofaviy zondlash",
            track="Ma’lumotlar fani",
            page_count=9,
            doi=None,
            author_id=authors[4].id,
            status_id=status_by_code["revision"].id,
        ),
        Paper(
            title="Genom tahlilida taqsimlangan grafik ma’lumotlar bazalaridan foydalanish",
            abstract="Katta hajmdagi genetik ketma-ketliklar o‘rtasidagi bog‘liqliklarni real vaqtda vizuallashtirish va qidirish uchun grafik indeksatsiya usuli taklif qilinadi.",
            keywords="biotexnologiya, genomika, grafik baza, katta ma’lumotlar",
            track="Biotexnologiya",
            page_count=7,
            doi=None,
            author_id=authors[5].id,
            status_id=status_by_code["submitted"].id,
        ),
        Paper(
            title="Serverless funksiyalar sovuq start (Cold Start) kechikishini kamaytirish strategiyalari",
            abstract="FaaS platformalarida konteyner obrazlarini optimallashtirish va bashoratli oldindan qizdirish orqali kechikishni 65% gacha pasaytirish natijalari keltiriladi.",
            keywords="serverless, FaaS, cold start, konteyner, optimallashtirish",
            track="Bulutli texnologiyalar",
            page_count=8,
            doi=None,
            author_id=authors[2].id,
            status_id=status_by_code["under_review"].id,
        ),
    ]
    db.add_all(papers)
    db.flush()

    reviews = [
        Review(
            paper_id=papers[0].id,
            reviewer_name="Prof. Akmaljon Yusupov",
            reviewer_affiliation="TATU Bulutli tizimlar laboratoriyasi",
            score=9,
            originality=9,
            clarity=10,
            recommendation="accept",
            comment="Tadqiqot metodologiyasi juda puxta, monolit va mikroservis taqqoslash grafiklari ishonchli. Nashrga to‘liq tavsiya etiladi.",
        ),
        Review(
            paper_id=papers[0].id,
            reviewer_name="Dr. Timur Xolmatov",
            reviewer_affiliation="IT Park Ilmiy Kengashi",
            score=9,
            originality=8,
            clarity=9,
            recommendation="accept",
            comment="Amaliy ahamiyati yuqori. Ishlash samaradorligi bo‘yicha ko‘rsatkichlar aniq dalillangan.",
        ),
        Review(
            paper_id=papers[1].id,
            reviewer_name="Prof. Nigora Saidova",
            reviewer_affiliation="O‘zMU Sun’iy intellekt markazi",
            score=10,
            originality=10,
            clarity=9,
            recommendation="accept",
            comment="O‘zbek tili NLP sohasi uchun muhim hissa. Eksperimentlar zamonaviy benchmarklarda sinovdan o‘tkazilgan.",
        ),
        Review(
            paper_id=papers[2].id,
            reviewer_name="Dr. Rustam Qodirov",
            reviewer_affiliation="Kiberxavfsizlik tadqiqot instituti",
            score=8,
            originality=8,
            clarity=8,
            recommendation="minor_revision",
            comment="Yondashuv dolzarb, lekin tarmoq kechikishiga ta’sirini ko‘rsatuvchi jadval qo‘shilsa yanada mukammal bo‘ladi.",
        ),
        Review(
            paper_id=papers[3].id,
            reviewer_name="Prof. Marcus Weber",
            reviewer_affiliation="TU Munich Quantum Lab",
            score=9,
            originality=10,
            clarity=9,
            recommendation="accept",
            comment="Ajoyib natijalar! Gibrid kvant-klassik modelning aniqligi va hisoblash tejamkorligi yuqori darajada asoslangan.",
        ),
        Review(
            paper_id=papers[4].id,
            reviewer_name="Dr. Gulnoza Olimova",
            reviewer_affiliation="TIQXMMI Geoinformatika kafedrasi",
            score=7,
            originality=8,
            clarity=7,
            recommendation="minor_revision",
            comment="Mavzu juda foydali. Datchiklar kalibrlash qismi va 3-rasm izohlarini aniqlashtirish tavsiya etiladi.",
        ),
    ]
    db.add_all(reviews)
    db.flush()

    notifications = [
        Notification(
            paper_id=papers[0].id,
            recipient_name=authors[0].full_name,
            recipient_email=authors[0].email,
            event_type="paper_accepted",
            subject=f"Tabriklaymiz! Maqolangiz qabul qilindi — «{papers[0].title}»",
            message=(
                f"Hurmatli {authors[0].full_name},\n\n"
                f"Sizning «{papers[0].title}» nomli ilmiy maqolangiz «Bulutli texnologiyalar» sho‘basiga "
                f"muvaffaqiyatli QABUL QILINDI (O‘rtacha ball: 9.0/10, DOI: {papers[0].doi}).\n\n"
                f"— SciConf Uzbekistan 2026 Tashkiliy Qo‘mitasi"
            ),
            channel="email",
            delivery_status="sent",
        ),
        Notification(
            paper_id=papers[1].id,
            recipient_name=authors[1].full_name,
            recipient_email=authors[1].email,
            event_type="paper_accepted",
            subject=f"Tabriklaymiz! Maqolangiz qabul qilindi — «{papers[1].title}»",
            message=(
                f"Hurmatli {authors[1].full_name},\n\n"
                f"Sizning «{papers[1].title}» nomli ilmiy maqolangiz «Sun’iy intellekt» sho‘basiga "
                f"muvaffaqiyatli QABUL QILINDI (O‘rtacha ball: 10.0/10, DOI: {papers[1].doi}).\n\n"
                f"— SciConf Uzbekistan 2026 Tashkiliy Qo‘mitasi"
            ),
            channel="email",
            delivery_status="sent",
        ),
        Notification(
            paper_id=papers[3].id,
            recipient_name=authors[3].full_name,
            recipient_email=authors[3].email,
            event_type="paper_accepted",
            subject=f"Tabriklaymiz! Maqolangiz qabul qilindi — «{papers[3].title}»",
            message=(
                f"Hurmatli {authors[3].full_name},\n\n"
                f"Sizning «{papers[3].title}» nomli ilmiy maqolangiz «Kvant hisoblash» sho‘basiga "
                f"muvaffaqiyatli QABUL QILINDI (O‘rtacha ball: 9.0/10, DOI: {papers[3].doi}).\n\n"
                f"— SciConf Uzbekistan 2026 Tashkiliy Qo‘mitasi"
            ),
            channel="email",
            delivery_status="sent",
        ),
    ]
    db.add_all(notifications)
    db.commit()
