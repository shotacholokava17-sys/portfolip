import os, uuid, smtplib
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import Header
from email.utils import formataddr
from functools import wraps
from dotenv import load_dotenv
load_dotenv()
from huggingface_hub import HfApi
from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.utils import secure_filename
from models import db, Activity, GalleryImage, ActivityFile, Project, Certificate, Article, HeroSlide, ContactMessage, Category, UserProfile, AdminUser, SmtpConfig

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INSTANCE_DIR = os.path.join(BASE_DIR, 'instance')
os.makedirs(INSTANCE_DIR, exist_ok=True)

app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'shota_cholokava_secret_key_2026_portfolio')

database_url = os.getenv('DATABASE_URL', '').strip()
if database_url.startswith('postgres://'):
    database_url = database_url.replace('postgres://', 'postgresql://', 1)
app.config['SQLALCHEMY_DATABASE_URI'] = database_url or f"sqlite:///{os.path.join(INSTANCE_DIR, 'portfolio.db')}"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024

HF_REPO_ID = os.getenv('HF_REPO_ID', 'choloka/choloka-media')
HF_BASE_URL = f"https://huggingface.co/datasets/{HF_REPO_ID}/resolve/main/uploads/"

def get_hf_api():
    token = os.getenv('HF_TOKEN')
    if not token:
        raise ValueError("HF_TOKEN არ არის მითითებული .env ფაილში.")
    return HfApi(token=token)

def media_url(path):
    if not path:
        return ''
    if str(path).startswith('http://') or str(path).startswith('https://'):
        return str(path)
    clean_name = str(path).replace('\\', '/').split('/')[-1]
    return f"{HF_BASE_URL}{clean_name}"

def upload_to_hf(file_storage, target_filename):
    repo_id = os.getenv('HF_REPO_ID', 'choloka/choloka-media')
    api = get_hf_api()
    content = file_storage.read()
    file_storage.seek(0)
    api.upload_file(
        path_or_fileobj=content,
        path_in_repo=f"uploads/{target_filename}",
        repo_id=repo_id,
        repo_type="dataset",
        commit_message=f"Upload {target_filename}"
    )
    return target_filename

db.init_app(app)

# Ensure tables and default admin exist even when booted via gunicorn (Render)
with app.app_context():
    db.create_all()
    if not AdminUser.query.first():
        default_admin = AdminUser(username=os.getenv('ADMIN_USERNAME', 'admin'))
        default_admin.set_password(os.getenv('ADMIN_PASSWORD', 'shota2026'))
        db.session.add(default_admin)
        db.session.commit()

IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
ATTACHMENT_EXTENSIONS = {'pdf', 'doc', 'docx', 'ppt', 'pptx', 'xls', 'xlsx', 'txt', 'mp4', 'webm', 'mov', 'avi', 'zip', 'rar'}

def allowed_image(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in IMAGE_EXTENSIONS

def allowed_attachment(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ATTACHMENT_EXTENSIONS

def save_uploaded_file(file):
    if file and file.filename and allowed_image(file.filename):
        ext = file.filename.rsplit('.', 1)[1].lower()
        filename = f"upload_{uuid.uuid4().hex[:12]}.{ext}"
        try:
            upload_to_hf(file, filename)
            return filename
        except Exception as e:
            print(f"HF upload error: {e}")
            flash(f"ფაილის ატვირთვის შეცდომა Hugging Face-ზე: {e}", "error")
            return None
    return None

def save_uploaded_attachment(file):
    if file and file.filename and (allowed_attachment(file.filename) or allowed_image(file.filename)):
        orig_name = file.filename
        ext = orig_name.rsplit('.', 1)[1].lower()
        filename = f"file_{uuid.uuid4().hex[:12]}.{ext}"
        file_type = 'video' if ext in ['mp4', 'webm', 'mov', 'avi'] else 'document'
        try:
            upload_to_hf(file, filename)
            return filename, orig_name, file_type
        except Exception as e:
            print(f"HF attachment upload error: {e}")
            flash(f"ფაილის ატვირთვის შეცდომა Hugging Face-ზე: {e}", "error")
            return None, None, None
    return None, None, None

def get_smtp_config():
    config = SmtpConfig.query.first()
    if not config:
        config = SmtpConfig(
            smtp_server='smtp.gmail.com',
            smtp_port=587,
            sender_name='შოთა ჭოლოკავა',
            use_tls=True
        )
        db.session.add(config)
        db.session.commit()
    return config

def get_profile():
    profile = UserProfile.query.first()
    if not profile:
        profile = UserProfile()
        db.session.add(profile)
        db.session.commit()
    return profile

@app.template_filter('media_url')
def media_url_filter(path):
    return media_url(path)

@app.context_processor
def inject_global_data():
    prof = get_profile()
    return {
        'site_profile': prof,
        'contact_email': prof.contact_email or 'shota.cholokava17@gmail.com',
        'media_url': media_url,
        'HF_BASE_URL': HF_BASE_URL
    }

@app.route('/static/uploads/<path:filename>')
def serve_hf_media(filename):
    return redirect(media_url(filename))

def send_smtp_email(to_email, subject, body_text, body_html=None):
    """Universal SMTP mail sender using settings from admin database or fallback env."""
    cfg = get_smtp_config()
    smtp_server = cfg.smtp_server or 'smtp.gmail.com'
    smtp_port = cfg.smtp_port or 587
    smtp_user = cfg.smtp_user or os.environ.get('SMTP_USER', '')
    smtp_pass = cfg.smtp_password or os.environ.get('SMTP_PASS', '')
    sender_email = cfg.sender_email or smtp_user or 'noreply@portfolio.ge'
    sender_name = cfg.sender_name or 'შოთა ჭოლოკავა'

    if not smtp_user or not smtp_pass:
        return False, "SMTP პარამეტრები არ არის სრულად მითითებული (User/Password აკლია)."

    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = Header(subject, 'utf-8')
        msg['From'] = formataddr((str(Header(sender_name, 'utf-8')), sender_email))
        msg['To'] = to_email

        part_text = MIMEText(body_text, 'plain', 'utf-8')
        msg.attach(part_text)

        if body_html:
            part_html = MIMEText(body_html, 'html', 'utf-8')
            msg.attach(part_html)

        if cfg.use_ssl or smtp_port == 465:
            server = smtplib.SMTP_SSL(smtp_server, smtp_port, timeout=12)
        else:
            server = smtplib.SMTP(smtp_server, smtp_port, timeout=12)
            if cfg.use_tls:
                server.starttls()

        server.login(smtp_user, smtp_pass)
        server.sendmail(sender_email, [to_email], msg.as_string())
        server.quit()
        return True, "წარმატებით გაიგზავნა."
    except Exception as e:
        return False, str(e)

def notify_admin_new_message(msg):
    cfg = get_smtp_config()
    profile = get_profile()
    to_email = cfg.admin_notify_email or profile.contact_email
    if not to_email:
        return False, "ადმინის მეილი არ არის მითითებული."

    subject = f"📬 ახალი ჩატის შეტყობინება: {msg.sender_name}"
    body_text = f"""გამარჯობა შოთა,

პორტფოლიოს ჩატში შემოვიდა ახალი შეტყობინება:

👤 სახელი: {msg.sender_name}
📧 ელ-ფოსტა: {msg.sender_email}
🕒 თარიღი: {msg.created_at.strftime('%Y-%m-%d %H:%M')}

💬 შეტყობინება:
{msg.message}

ადმინ პანელიდან პირდაპირ შეგიძლიათ გასცეთ პასუხი მეილზე:
http://127.0.0.1:5000/admin/messages
"""
    return send_smtp_email(to_email, subject, body_text)

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('admin_logged_in'):
            flash('გთხოვთ გაიაროთ ავტორიზაცია.', 'error')
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function

# ─── PUBLIC ROUTES ─────────────────────────────────────────

def estimate_reading_time(text):
    words = len((text or '').split())
    mins = max(1, round(words / 170))
    return f"{mins} წთ"

@app.route('/')
def index():
    categories = Category.query.all()
    activities = Activity.query.order_by(Activity.year.desc(), Activity.id.desc()).all()
    hero_slides = HeroSlide.query.order_by(HeroSlide.sort_order, HeroSlide.id).all()
    latest_articles = Article.query.filter_by(is_published=True).order_by(Article.is_featured.desc(), Article.created_at.desc()).limit(3).all()
    profile = get_profile()
    return render_template('index.html', categories=categories, activities=activities, profile=profile, hero_slides=hero_slides, latest_articles=latest_articles)

@app.route('/articles')
def articles():
    all_articles = Article.query.filter_by(is_published=True).order_by(Article.is_featured.desc(), Article.created_at.desc()).all()
    featured_article = None
    other_articles = []
    if all_articles:
        featured_article = all_articles[0]
        other_articles = all_articles[1:]
    rubrics = []
    for art in all_articles:
        if art.category and art.category not in rubrics:
            rubrics.append(art.category)
    return render_template('articles.html',
        articles=all_articles,
        featured_article=featured_article,
        other_articles=other_articles,
        rubrics=rubrics)

@app.route('/article/<int:article_id>')
def article_detail(article_id):
    article = Article.query.get_or_404(article_id)
    if not article.is_published and not session.get('admin_logged_in'):
        return render_template('404.html'), 404
    article.views = (article.views or 0) + 1
    db.session.commit()
    related = Article.query.filter(Article.id != article.id, Article.is_published == True).order_by(Article.created_at.desc()).limit(3).all()
    return render_template('article_detail.html', article=article, related_articles=related)

@app.route('/projects')
def projects():
    return render_template('projects.html', projects=Project.query.order_by(Project.year.desc(), Project.id.desc()).all())

@app.route('/certificates')
def certificates():
    return render_template('certificates.html', certificates=Certificate.query.order_by(Certificate.year.desc(), Certificate.id.desc()).all())

@app.route('/activity/<int:activity_id>')
def activity_detail(activity_id):
    activity = Activity.query.get_or_404(activity_id)
    related = Activity.query.filter(Activity.id != activity.id, Activity.category == activity.category).limit(4).all()
    if len(related) < 4:
        extra = Activity.query.filter(Activity.id != activity.id, ~Activity.id.in_([r.id for r in related])).limit(4 - len(related)).all()
        related.extend(extra)
    return render_template('detail.html', activity=activity, related_activities=related)

# Contact / Chat endpoint
@app.route('/contact', methods=['POST'])
def contact():
    try:
        data = request.get_json(silent=True) or request.form
        name = (data.get('name') or '').strip()
        email = (data.get('email') or '').strip()
        message = (data.get('message') or '').strip()

        if not name or not email or not message:
            return jsonify({'ok': False, 'error': 'ყველა ველი შევსებული უნდა იყოს.'})

        msg = ContactMessage(sender_name=name, sender_email=email, message=message)
        db.session.add(msg)
        db.session.commit()

        sent, info = notify_admin_new_message(msg)
        return jsonify({'ok': True, 'email_sent': sent, 'info': info})
    except Exception as e:
        return jsonify({'ok': False, 'error': str(e)})

# ─── ADMIN ROUTES ────────────────────────────────────────────

@app.route('/login', methods=['GET', 'POST'])
def admin_login():
    if session.get('admin_logged_in'):
        return redirect(url_for('admin_dashboard'))
    if request.method == 'POST':
        user = AdminUser.query.filter_by(username=request.form.get('username')).first()
        if user and user.check_password(request.form.get('password')):
            session['admin_logged_in'] = True
            session['admin_user'] = user.username
            flash('წარმატებით გაიარეთ ავტორიზაცია!', 'success')
            return redirect(url_for('admin_dashboard'))
        flash('არასწორი მომხმარებლის სახელი ან პაროლი.', 'error')
    return render_template('admin/login.html')

@app.route('/logout')
def admin_logout():
    session.clear()
    flash('გამოხვედით სისტემიდან.', 'success')
    return redirect(url_for('index'))

@app.route('/admin')
@login_required
def admin_dashboard():
    unread = ContactMessage.query.filter_by(is_read=False).count()
    return render_template('admin/dashboard.html',
        activities=Activity.query.order_by(Activity.id.desc()).all(),
        projects=Project.query.order_by(Project.id.desc()).all(),
        certificates=Certificate.query.order_by(Certificate.id.desc()).all(),
        articles=Article.query.order_by(Article.created_at.desc()).all(),
        hero_slides=HeroSlide.query.order_by(HeroSlide.sort_order).all(),
        categories=Category.query.all(),
        total_gallery_count=GalleryImage.query.count(),
        total_attachments_count=ActivityFile.query.count(),
        profile=get_profile(),
        smtp_cfg=get_smtp_config(),
        unread_messages=unread)

# Admin Messages list
@app.route('/admin/messages')
@login_required
def admin_messages():
    msgs = ContactMessage.query.order_by(ContactMessage.created_at.desc()).all()
    ContactMessage.query.filter_by(is_read=False).update({'is_read': True})
    db.session.commit()
    return render_template('admin/messages.html', messages=msgs, smtp_cfg=get_smtp_config())

# Admin Reply via SMTP directly from dashboard
@app.route('/admin/messages/reply/<int:msg_id>', methods=['POST'])
@login_required
def admin_reply_message(msg_id):
    msg = ContactMessage.query.get_or_404(msg_id)
    reply_text = request.form.get('reply_text', '').strip()
    subject = request.form.get('subject', f'Re: შეტყობინება შოთა ჭოლოკავასგან').strip()

    if not reply_text:
        flash('პასუხის ტექსტი ცარიელია!', 'error')
        return redirect(url_for('admin_messages'))

    cfg = get_smtp_config()
    sender_name = cfg.sender_name or 'შოთა ჭოლოკავა'
    html_body = f"""
    <div style="font-family: Arial, sans-serif; line-height: 1.6; color: #1e293b; max-width: 600px; padding: 20px; border: 1px solid #e2e8f0; border-radius: 12px; background: #ffffff;">
        <h2 style="color: #4f46e5; margin-top: 0;">გამარჯობა, {msg.sender_name}!</h2>
        <p style="font-size: 15px; color: #334155; white-space: pre-line;">{reply_text}</p>
        <hr style="border: none; border-top: 1px solid #e2e8f0; margin: 24px 0;" />
        <div style="font-size: 12px; color: #64748b;">
            <p style="margin: 0 0 6px 0;"><strong>თქვენი შეტყობინება:</strong></p>
            <blockquote style="margin: 0; padding-left: 10px; border-left: 3px solid #cbd5e1; color: #64748b; font-style: italic;">
                {msg.message}
            </blockquote>
        </div>
        <p style="margin-top: 24px; font-size: 13px; font-weight: bold; color: #4f46e5;">
            პატივისცემით,<br/>{sender_name} | პორტფოლიო & STEM Lab
        </p>
    </div>
    """

    full_plain = f"""გამარჯობა {msg.sender_name},

{reply_text}

---
თქვენი შეტყობინება:
"{msg.message}"

პატივისცემით,
{sender_name}
"""

    ok, info = send_smtp_email(msg.sender_email, subject, full_plain, html_body)
    if ok:
        msg.admin_reply = reply_text
        msg.replied_at = datetime.utcnow()
        db.session.commit()
        flash(f'პასუხი წარმატებით გაეგზავნა {msg.sender_email}-ზე!', 'success')
    else:
        flash(f'მეილის გაგზავნა ვერ მოხერხდა: {info}', 'error')

    return redirect(url_for('admin_messages'))

@app.route('/admin/messages/delete/<int:msg_id>', methods=['POST'])
@login_required
def admin_delete_message(msg_id):
    msg = ContactMessage.query.get_or_404(msg_id)
    db.session.delete(msg)
    db.session.commit()
    flash('შეტყობინება წაიშალა.', 'success')
    return redirect(url_for('admin_messages'))

# ─── SMTP CONFIGURATION ROUTE ───────────────────────────────
@app.route('/admin/smtp', methods=['GET', 'POST'])
@login_required
def admin_smtp():
    cfg = get_smtp_config()
    if request.method == 'POST':
        cfg.smtp_server = request.form.get('smtp_server', 'smtp.gmail.com').strip()
        try:
            cfg.smtp_port = int(request.form.get('smtp_port', 587))
        except:
            cfg.smtp_port = 587
        cfg.smtp_user = request.form.get('smtp_user', '').strip()
        
        # Keep old password if blank
        new_pass = request.form.get('smtp_password', '').strip()
        if new_pass:
            cfg.smtp_password = new_pass

        cfg.sender_name = request.form.get('sender_name', 'შოთა ჭოლოკავა').strip()
        cfg.sender_email = request.form.get('sender_email', '').strip() or cfg.smtp_user
        cfg.use_tls = bool(request.form.get('use_tls'))
        cfg.use_ssl = bool(request.form.get('use_ssl'))
        cfg.admin_notify_email = request.form.get('admin_notify_email', '').strip()

        db.session.commit()
        flash('SMTP პარამეტრები წარმატებით შეინახა!', 'success')
        return redirect(url_for('admin_smtp'))

    return render_template('admin/smtp_form.html', cfg=cfg)

# SMTP Test email route
@app.route('/admin/smtp/test', methods=['POST'])
@login_required
def admin_smtp_test():
    test_to = request.form.get('test_email', '').strip()
    if not test_to:
        flash('გთხოვთ მიუთითოთ სატესტო ელ-ფოსტის მისამართი.', 'error')
        return redirect(url_for('admin_smtp'))

    ok, info = send_smtp_email(
        test_to,
        "✅ სატესტო მეილი — შოთა ჭოლოკავას პორტფოლიო",
        "გილოცავთ! თქვენი SMTP კონფიგურაცია მუშაობს გამართულად და მზად არის ჩატის პასუხების გასაგზავნად.",
        "<div style='font-family:sans-serif;padding:20px;background:#f8fafc;border-radius:10px;'><h2 style='color:#10b981;'>✅ SMTP ტესტი წარმატებულია!</h2><p>თქვენი პორტფოლიოს მეილინგის სისტემა გამართულია.</p></div>"
    )
    if ok:
        flash(f'სატესტო წერილი წარმატებით გაიგზავნა {test_to}-ზე!', 'success')
    else:
        flash(f'ტესტი ვერ შესრულდა: {info}', 'error')
    return redirect(url_for('admin_smtp'))

# Hero Carousel slides management
@app.route('/admin/hero-slides', methods=['POST'])
@login_required
def admin_add_hero_slide():
    files = request.files.getlist('slide_images')
    caption = request.form.get('caption', '')
    for f in files:
        fname = save_uploaded_file(f)
        if fname:
            db.session.add(HeroSlide(image_path=fname, caption=caption))
    db.session.commit()
    flash('კარუსელი განახლდა!', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/hero-slides/delete/<int:slide_id>', methods=['POST'])
@login_required
def admin_delete_hero_slide(slide_id):
    slide = HeroSlide.query.get_or_404(slide_id)
    db.session.delete(slide)
    db.session.commit()
    flash('სლაიდი წაიშალა.', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/profile', methods=['GET', 'POST'])
@login_required
def admin_profile():
    profile = get_profile()
    if request.method == 'POST':
        fields = [
            'full_name', 'title_badge', 'main_heading', 'hero_lead', 'hero_roles_rotator', 'hero_coords',
            'location_text', 'spotlight_badge', 'credentials_text', 'bio_text',
            'school_info', 'status_badge', 'contact_email',
            'stat_1_val', 'stat_1_lbl', 'stat_1_desc',
            'stat_2_val', 'stat_2_lbl', 'stat_2_desc',
            'stat_3_val', 'stat_3_lbl', 'stat_3_desc',
            'pillar_1_title', 'pillar_1_desc',
            'pillar_2_title', 'pillar_2_desc',
            'pillar_3_title', 'pillar_3_desc',
            'mission_quote',
            'timeline_1_year', 'timeline_1_text',
            'timeline_2_year', 'timeline_2_text',
            'timeline_3_year', 'timeline_3_text',
            'timeline_4_year', 'timeline_4_text',
            'cta_title', 'cta_subtitle',
            'role_1', 'role_2', 'role_3', 'role_4'
        ]
        for f in fields:
            if f in request.form:
                setattr(profile, f, request.form.get(f, '').strip())

        profile.show_chat_widget = bool(request.form.get('show_chat_widget'))

        # Hero Photo management: new upload > pick existing > clear
        avatar = save_uploaded_file(request.files.get('avatar_image'))
        if avatar:
            profile.avatar_image = avatar
        elif request.form.get('clear_avatar'):
            profile.avatar_image = None
        elif request.form.get('selected_existing_photo'):
            profile.avatar_image = request.form.get('selected_existing_photo').strip()

        db.session.commit()
        flash('მთავარი გვერდის ყველა ცვლილება წარმატებით შეინახა!', 'success')
        return redirect(url_for('admin_profile'))

    # Pass current fallback preview & recent activity images so admin can see/pick the Hero spotlight photo
    recent_activities = Activity.query.filter(Activity.cover_image.isnot(None)).order_by(Activity.year.desc(), Activity.id.desc()).limit(12).all()
    current_preview_img = profile.avatar_image
    if not current_preview_img:
        for act in recent_activities:
            if act.cover_image and act.cover_image.lower().endswith(('.jpg', '.jpeg', '.webp')):
                current_preview_img = act.cover_image
                break
    return render_template('admin/profile_form.html',
        profile=profile,
        recent_activities=recent_activities,
        current_preview_img=current_preview_img)

@app.route('/admin/toggle-chat', methods=['POST'])
@login_required
def admin_toggle_chat():
    profile = get_profile()
    profile.show_chat_widget = not bool(profile.show_chat_widget)
    db.session.commit()
    status_str = "გამოჩნდება საიტზე" if profile.show_chat_widget else "დაიმალა საიტიდან"
    flash(f'ჩატის ღილაკი {status_str}!', 'success')
    return redirect(request.referrer or url_for('admin_dashboard'))

# ─── PROJECT CRUD ────────────────────────────────────────────

@app.route('/admin/project/new', methods=['GET', 'POST'])
@login_required
def admin_new_project():
    if request.method == 'POST':
        proj = Project(
            title=request.form.get('title'),
            short_desc=request.form.get('short_desc'),
            content=request.form.get('content'),
            demo_link=request.form.get('demo_link'),
            github_link=request.form.get('github_link'),
            tech_stack=request.form.get('tech_stack', 'Python, Flask'),
            year=request.form.get('year', '2026'),
            cover_image=save_uploaded_file(request.files.get('cover_image'))
        )
        db.session.add(proj)
        db.session.commit()
        flash('პროექტი დაემატა!', 'success')
        return redirect(url_for('admin_dashboard'))
    return render_template('admin/project_form.html', project=None)

@app.route('/admin/project/edit/<int:project_id>', methods=['GET', 'POST'])
@login_required
def admin_edit_project(project_id):
    proj = Project.query.get_or_404(project_id)
    if request.method == 'POST':
        proj.title = request.form.get('title')
        proj.short_desc = request.form.get('short_desc')
        proj.content = request.form.get('content')
        proj.demo_link = request.form.get('demo_link')
        proj.github_link = request.form.get('github_link')
        proj.tech_stack = request.form.get('tech_stack')
        proj.year = request.form.get('year')
        new_cover = save_uploaded_file(request.files.get('cover_image'))
        if new_cover:
            proj.cover_image = new_cover
        db.session.commit()
        flash('პროექტი განახლდა!', 'success')
        return redirect(url_for('admin_dashboard'))
    return render_template('admin/project_form.html', project=proj)

@app.route('/admin/project/delete/<int:project_id>', methods=['POST'])
@login_required
def admin_delete_project(project_id):
    db.session.delete(Project.query.get_or_404(project_id))
    db.session.commit()
    flash('პროექტი წაიშალა!', 'success')
    return redirect(url_for('admin_dashboard'))

# ─── CERTIFICATE CRUD ────────────────────────────────────────

@app.route('/admin/certificate/new', methods=['GET', 'POST'])
@login_required
def admin_new_certificate():
    if request.method == 'POST':
        cert = Certificate(
            title=request.form.get('title'),
            issuer=request.form.get('issuer'),
            year=request.form.get('year', '2025'),
            short_desc=request.form.get('short_desc'),
            image_path=save_uploaded_file(request.files.get('image_path'))
        )
        db.session.add(cert)
        db.session.commit()
        flash('სერტიფიკატი დაემატა!', 'success')
        return redirect(url_for('admin_dashboard'))
    return render_template('admin/certificate_form.html', certificate=None)

@app.route('/admin/certificate/edit/<int:cert_id>', methods=['GET', 'POST'])
@login_required
def admin_edit_certificate(cert_id):
    cert = Certificate.query.get_or_404(cert_id)
    if request.method == 'POST':
        cert.title = request.form.get('title')
        cert.issuer = request.form.get('issuer')
        cert.year = request.form.get('year')
        cert.short_desc = request.form.get('short_desc')
        new_img = save_uploaded_file(request.files.get('image_path'))
        if new_img:
            cert.image_path = new_img
        db.session.commit()
        flash('სერტიფიკატი განახლდა!', 'success')
        return redirect(url_for('admin_dashboard'))
    return render_template('admin/certificate_form.html', certificate=cert)

@app.route('/admin/certificate/delete/<int:cert_id>', methods=['POST'])
@login_required
def admin_delete_certificate(cert_id):
    db.session.delete(Certificate.query.get_or_404(cert_id))
    db.session.commit()
    flash('სერტიფიკატი წაიშალა!', 'success')
    return redirect(url_for('admin_dashboard'))

# ─── ACTIVITY CRUD ───────────────────────────────────────────

@app.route('/admin/activity/new', methods=['GET', 'POST'])
@login_required
def admin_new_activity():
    categories = Category.query.all()
    if request.method == 'POST':
        act = Activity(
            title=request.form.get('title'),
            category=request.form.get('category'),
            year=request.form.get('year', '2025'),
            short_desc=request.form.get('short_desc'),
            content=request.form.get('content'),
            cover_image=save_uploaded_file(request.files.get('cover_image')),
            external_link=request.form.get('external_link')
        )
        db.session.add(act)
        db.session.flush()
        for g_file in request.files.getlist('gallery_images'):
            g_fn = save_uploaded_file(g_file)
            if g_fn:
                db.session.add(GalleryImage(activity_id=act.id, image_path=g_fn))
        for att_file in request.files.getlist('attachment_files'):
            att_fn, orig_name, f_type = save_uploaded_attachment(att_file)
            if att_fn:
                db.session.add(ActivityFile(activity_id=act.id, file_path=att_fn, original_name=orig_name, file_type=f_type))
        db.session.commit()
        flash('აქტივობა დაემატა!', 'success')
        return redirect(url_for('admin_dashboard'))
    return render_template('admin/activity_form.html', categories=categories, activity=None)

@app.route('/admin/activity/edit/<int:activity_id>', methods=['GET', 'POST'])
@login_required
def admin_edit_activity(activity_id):
    activity = Activity.query.get_or_404(activity_id)
    categories = Category.query.all()
    if request.method == 'POST':
        activity.title = request.form.get('title')
        activity.category = request.form.get('category')
        activity.year = request.form.get('year')
        activity.short_desc = request.form.get('short_desc')
        activity.content = request.form.get('content')
        activity.external_link = request.form.get('external_link')
        new_cover = save_uploaded_file(request.files.get('cover_image'))
        if new_cover:
            activity.cover_image = new_cover
        for g_file in request.files.getlist('gallery_images'):
            g_fn = save_uploaded_file(g_file)
            if g_fn:
                db.session.add(GalleryImage(activity_id=activity.id, image_path=g_fn))
        for att_file in request.files.getlist('attachment_files'):
            att_fn, orig_name, f_type = save_uploaded_attachment(att_file)
            if att_fn:
                db.session.add(ActivityFile(activity_id=activity.id, file_path=att_fn, original_name=orig_name, file_type=f_type))
        db.session.commit()
        flash('აქტივობა განახლდა!', 'success')
        return redirect(url_for('admin_dashboard'))
    return render_template('admin/activity_form.html', categories=categories, activity=activity)

@app.route('/admin/activity/delete/<int:activity_id>', methods=['POST'])
@login_required
def admin_delete_activity(activity_id):
    db.session.delete(Activity.query.get_or_404(activity_id))
    db.session.commit()
    flash('აქტივობა წაიშალა!', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/gallery/delete/<int:image_id>')
@login_required
def admin_delete_gallery_image(image_id):
    img = GalleryImage.query.get_or_404(image_id)
    act_id = img.activity_id
    db.session.delete(img)
    db.session.commit()
    flash('ფოტო წაიშალა.', 'success')
    return redirect(url_for('admin_edit_activity', activity_id=act_id))

@app.route('/admin/attachment/delete/<int:file_id>')
@login_required
def admin_delete_attachment(file_id):
    att = ActivityFile.query.get_or_404(file_id)
    act_id = att.activity_id
    db.session.delete(att)
    db.session.commit()
    flash('ფაილი წაიშალა.', 'success')
    return redirect(url_for('admin_edit_activity', activity_id=act_id))

@app.route('/admin/categories', methods=['GET', 'POST'])
@login_required
def admin_categories():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        if name and not Category.query.filter_by(name=name).first():
            slug = name.lower().replace(' ', '-').replace('&', 'and')
            db.session.add(Category(name=name, slug=slug))
            db.session.commit()
            flash('კატეგორია დაემატა!', 'success')
    return render_template('admin/categories.html', categories=Category.query.all())

# ─── ARTICLE / ONLINE NEWSPAPER CRUD ─────────────────────────

@app.route('/admin/article/new', methods=['GET', 'POST'])
@login_required
def admin_new_article():
    if request.method == 'POST':
        content = request.form.get('content', '').strip()
        reading_time = request.form.get('reading_time', '').strip() or estimate_reading_time(content)
        art = Article(
            title=request.form.get('title', '').strip(),
            subtitle=request.form.get('subtitle', '').strip(),
            category=request.form.get('category', 'ტექნოლოგიები').strip() or 'ტექნოლოგიები',
            author=request.form.get('author', 'შოთა ჭოლოკავა').strip() or 'შოთა ჭოლოკავა',
            content=content,
            reading_time=reading_time,
            is_featured=bool(request.form.get('is_featured')),
            is_published=bool(request.form.get('is_published')),
            cover_image=save_uploaded_file(request.files.get('cover_image'))
        )
        db.session.add(art)
        db.session.commit()
        flash('სტატია წარმატებით გამოქვეყნდა ონლაინ გაზეთში!', 'success')
        return redirect(url_for('admin_dashboard'))
    return render_template('admin/article_form.html', article=None)

@app.route('/admin/article/edit/<int:article_id>', methods=['GET', 'POST'])
@login_required
def admin_edit_article(article_id):
    art = Article.query.get_or_404(article_id)
    if request.method == 'POST':
        art.title = request.form.get('title', '').strip()
        art.subtitle = request.form.get('subtitle', '').strip()
        art.category = request.form.get('category', 'ტექნოლოგიები').strip() or 'ტექნოლოგიები'
        art.author = request.form.get('author', 'შოთა ჭოლოკავა').strip() or 'შოთა ჭოლოკავა'
        art.content = request.form.get('content', '').strip()
        art.reading_time = request.form.get('reading_time', '').strip() or estimate_reading_time(art.content)
        art.is_featured = bool(request.form.get('is_featured'))
        art.is_published = bool(request.form.get('is_published'))
        new_cover = save_uploaded_file(request.files.get('cover_image'))
        if new_cover:
            art.cover_image = new_cover
        db.session.commit()
        flash('სტატია განახლდა!', 'success')
        return redirect(url_for('admin_dashboard'))
    return render_template('admin/article_form.html', article=art)

@app.route('/admin/article/delete/<int:article_id>', methods=['POST'])
@login_required
def admin_delete_article(article_id):
    db.session.delete(Article.query.get_or_404(article_id))
    db.session.commit()
    flash('სტატია წაიშალა!', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/health')
def health_check():
    return jsonify({'status': 'ok'}), 200

@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_DEBUG', '1') == '1'
    host = '0.0.0.0' if os.getenv('RENDER') else '127.0.0.1'
    print(f"Starting Portfolio on http://{host}:{port}")
    app.run(host=host, debug=debug, port=port)
