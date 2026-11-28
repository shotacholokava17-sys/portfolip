from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class Activity(db.Model):
    __tablename__ = 'activities'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    category = db.Column(db.String(100), nullable=False, default='ზოგადი')
    year = db.Column(db.String(20), nullable=False, default='2025')
    short_desc = db.Column(db.Text, nullable=True)
    content = db.Column(db.Text, nullable=True)
    cover_image = db.Column(db.String(255), nullable=True)
    external_link = db.Column(db.String(255), nullable=True)
    is_featured = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    gallery_images = db.relationship('GalleryImage', backref='activity', cascade='all, delete-orphan', lazy=True)
    attachments = db.relationship('ActivityFile', backref='activity', cascade='all, delete-orphan', lazy=True)

class GalleryImage(db.Model):
    __tablename__ = 'gallery_images'
    id = db.Column(db.Integer, primary_key=True)
    activity_id = db.Column(db.Integer, db.ForeignKey('activities.id'), nullable=False)
    image_path = db.Column(db.String(255), nullable=False)
    caption = db.Column(db.String(255), nullable=True)

class ActivityFile(db.Model):
    __tablename__ = 'activity_files'
    id = db.Column(db.Integer, primary_key=True)
    activity_id = db.Column(db.Integer, db.ForeignKey('activities.id'), nullable=False)
    file_path = db.Column(db.String(255), nullable=False)
    original_name = db.Column(db.String(255), nullable=False)
    file_type = db.Column(db.String(50), nullable=False, default='document')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Project(db.Model):
    __tablename__ = 'projects'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    short_desc = db.Column(db.Text, nullable=True)
    content = db.Column(db.Text, nullable=True)
    cover_image = db.Column(db.String(255), nullable=True)
    demo_link = db.Column(db.String(255), nullable=True)
    github_link = db.Column(db.String(255), nullable=True)
    tech_stack = db.Column(db.String(255), nullable=True, default='Python, Flask')
    year = db.Column(db.String(20), default='2026')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Certificate(db.Model):
    __tablename__ = 'certificates'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    issuer = db.Column(db.String(255), nullable=True)
    year = db.Column(db.String(20), default='2025')
    short_desc = db.Column(db.Text, nullable=True)
    image_path = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# Online Newspaper — Articles & Posts
class Article(db.Model):
    __tablename__ = 'articles'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    subtitle = db.Column(db.String(350), nullable=True)
    category = db.Column(db.String(100), nullable=False, default='ტექნოლოგიები')
    author = db.Column(db.String(120), nullable=False, default='შოთა ჭოლოკავა')
    cover_image = db.Column(db.String(255), nullable=True)
    content = db.Column(db.Text, nullable=False)
    reading_time = db.Column(db.String(40), nullable=True, default='3 წთ')
    is_featured = db.Column(db.Boolean, default=False)
    is_published = db.Column(db.Boolean, default=True)
    views = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# Hero carousel images (managed by admin)
class HeroSlide(db.Model):
    __tablename__ = 'hero_slides'
    id = db.Column(db.Integer, primary_key=True)
    image_path = db.Column(db.String(255), nullable=False)
    caption = db.Column(db.String(255), nullable=True)
    sort_order = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# Contact / Chat messages
class ContactMessage(db.Model):
    __tablename__ = 'contact_messages'
    id = db.Column(db.Integer, primary_key=True)
    sender_name = db.Column(db.String(120), nullable=False)
    sender_email = db.Column(db.String(255), nullable=False)
    message = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    admin_reply = db.Column(db.Text, nullable=True)
    replied_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# SMTP & Mail Configuration (managed via Admin Panel)
class SmtpConfig(db.Model):
    __tablename__ = 'smtp_config'
    id = db.Column(db.Integer, primary_key=True)
    smtp_server = db.Column(db.String(255), default='smtp.gmail.com')
    smtp_port = db.Column(db.Integer, default=587)
    smtp_user = db.Column(db.String(255), default='')
    smtp_password = db.Column(db.String(255), default='')
    sender_name = db.Column(db.String(255), default='შოთა ჭოლოკავა')
    sender_email = db.Column(db.String(255), default='')
    use_tls = db.Column(db.Boolean, default=True)
    use_ssl = db.Column(db.Boolean, default=False)
    admin_notify_email = db.Column(db.String(255), default='')

class Category(db.Model):
    __tablename__ = 'categories'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    slug = db.Column(db.String(100), unique=True, nullable=False)
    icon = db.Column(db.String(50), default='folder')

class UserProfile(db.Model):
    __tablename__ = 'user_profiles'
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(255), default='შოთა ჭოლოკავა')
    title_badge = db.Column(db.String(255), default='STEM LAB FOUNDER | ROBOTICS ATHLETE')
    main_heading = db.Column(db.String(255), default='გამარჯობა, მე ვარ შოთა')
    bio_text = db.Column(db.Text, default='STEM Lab-ის დამფუძნებელი, საქართველოს რობოტექნიკის ნაკრების წევრი და TBC Tech School-ის კურსდამთავრებული.')
    school_info = db.Column(db.String(255), default='ქუთაისის #33 საჯარო სკოლა')
    status_badge = db.Column(db.String(255), default='🟢 ხელმისაწვდომია თანამშრომლობაზე')
    avatar_image = db.Column(db.String(255), nullable=True)
    contact_email = db.Column(db.String(255), default='shota.cholokava17@gmail.com')
    show_chat_widget = db.Column(db.Boolean, default=True)

    # Full Homepage CMS Fields
    hero_lead = db.Column(db.Text, default='ახალგაზრდა STEM ინჟინერი, რობოტექნიკის მენტორი და ხელოვნური ინტელექტის დეველოპერი. ვქმნი საინჟინრო გამოგონებებს, ვხელმძღვანელობ ტექნოლოგიურ პროექტებს და საქართველოს წარვადგენ საერთაშორისო არენაზე.')
    hero_roles_rotator = db.Column(db.String(255), default='STEM ინჟინერი, რობოტექნიკის მენტორი, AI დეველოპერი, ინოვაციების ავტორი')
    hero_coords = db.Column(db.String(120), default='42.27° N · 42.72° E · KUTAISI')
    location_text = db.Column(db.String(120), default='ქუთაისი')
    spotlight_badge = db.Column(db.String(180), default='2026 · გამორჩეული მიღწევა')
    credentials_text = db.Column(db.Text, default='CERN Masterclass KIU, Millennium 2026 Finalist, MEB Robotics, TBC Tech School, ROCO Top 3')

    stat_1_val = db.Column(db.String(50), default='50+')
    stat_1_lbl = db.Column(db.String(100), default='აქტივობა')
    stat_1_desc = db.Column(db.Text, default='დოკუმენტირებული კონფერენციები, ჰაკათონები, STEM ვორკშოპები და საერთაშორისო ჩემპიონატები.')
    stat_2_val = db.Column(db.String(50), default='1-ლი')
    stat_2_lbl = db.Column(db.String(100), default='ეროვნული კონფ.')
    stat_2_desc = db.Column(db.Text, default='სამეცნიერო თემა: „ხელოვნური ინტელექტი მდგრადი განვითარებისთვის“ — საქართველოს ეროვნული სასახლის კონფერენცია.')
    stat_3_val = db.Column(db.String(50), default='2025')
    stat_3_lbl = db.Column(db.String(100), default='Panama FIRST Global')
    stat_3_desc = db.Column(db.Text, default='მილენიუმის ინოვაციის ფინალისტი და ბირთვული კვლევების მასტერკლასი.')

    pillar_1_title = db.Column(db.String(160), default='რობოტექნიკა და STEM')
    pillar_1_desc = db.Column(db.Text, default='საქართველოს ნაკრების წევრი საერთაშორისო რობოტიკის ჩემპიონატზე, ბიონიკისა და ინჟინერიის პროექტების მენტორი.')
    pillar_2_title = db.Column(db.String(160), default='AI და პროგრამული კოდი')
    pillar_2_desc = db.Column(db.Text, default='Python, Backend სისტემები და AI გადაწყვეტილებები. TBC Tech School-ის კურსდამთავრებული და ROCO Academy-ის ტოპ 3.')
    pillar_3_title = db.Column(db.String(160), default='ინოვაცია და ლიდერობა')
    pillar_3_desc = db.Column(db.Text, default='საკუთარი საინჟინრო გამოგონების ავტორი, AgTech ჰაკათონების, ვორკშოპებისა და რეგიონული ტურნირების ორგანიზატორი.')

    mission_quote = db.Column(db.Text, default='„ჩემი მთავარი მიზანია ისეთი ინოვაციური პროექტების შექმნა, რომლებიც რეალურ გავლენას მოახდენს სამყაროს უკეთესობისკენ შეცვლაზე.“')

    timeline_1_year = db.Column(db.String(60), default='5 წლიდან')
    timeline_1_text = db.Column(db.String(255), default='დამოუკიდებელი მუშაობა პროგრამულ გადაწყვეტილებებსა და ტექნოლოგიებზე')
    timeline_2_year = db.Column(db.String(60), default='12 წლის ასაკში')
    timeline_2_text = db.Column(db.String(255), default='შიდასასკოლო და რეგიონული ტურნირის დამოუკიდებელი ორგანიზება')
    timeline_3_year = db.Column(db.String(60), default='2024')
    timeline_3_text = db.Column(db.String(255), default='საქართველოს ნაკრები — საერთაშორისო რობოტიკის ჩემპიონატი (თურქეთი)')
    timeline_4_year = db.Column(db.String(60), default='2025 – 2026')
    timeline_4_text = db.Column(db.String(255), default='1-ლი ადგილი AI კვლევაში · მილენიუმის ფინალისტი · CERN Masterclass KIU')

    cta_title = db.Column(db.String(255), default='მზად ვარ ახალი ტექნოლოგიური გამოწვევებისთვის')
    cta_subtitle = db.Column(db.Text, default='STEM ინიციატივები, AI და პროგრამული პროექტები, კვლევითი პარტნიორობა ან ვორკშოპები — სიამოვნებით განვიხილავ ახალ შესაძლებლობებს.')

    role_1 = db.Column(db.String(255), default='FIRST Global 2025 Panama')
    role_2 = db.Column(db.String(255), default='Backend & AI — TBC Tech School')
    role_3 = db.Column(db.String(255), default='ტოპ 3 — ROCO Academy')
    role_4 = db.Column(db.String(255), default='ხელბურთელი (მეკარე)')

class AdminUser(db.Model):
    __tablename__ = 'admin_users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
