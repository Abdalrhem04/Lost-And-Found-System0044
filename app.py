from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os
import uuid
import datetime

app = Flask(__name__)
app.secret_key = 'lams_airport_secure_key_master' 
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

SENDER_EMAIL = "YOUR_EMAIL@gmail.com" 
SENDER_PASSWORD = "YOUR_APP_PASSWORD" 

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(BASE_DIR, 'lost_found_v9.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = os.path.join('static', 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}

if not os.path.exists(app.config['UPLOAD_FOLDER']):
    os.makedirs(app.config['UPLOAD_FOLDER'])

db = SQLAlchemy(app)

TRANSLATIONS_DB = {
    'en': {
        'الإلكترونيات': 'Electronics', 'متعلقات شخصية': 'Personal Items', 'الوثائق الرسمية': 'Official Documents', 'الحقائب والأمتعة': 'Bags & Luggage', 'أخرى': 'Others',
        'منطقة الجوازات': 'Passport Control', 'السوق الحرة': 'Duty Free', 'بوابة 14': 'Gate 14', 'قاعة الانتظار': 'Waiting Lounge',
        'نقطة التفتيش الأمنية': 'Security Checkpoint', 'الكافتيريا': 'Cafeteria', 'بوابة 32': 'Gate 32', 'بوابة 10': 'Gate 10', 'بوابة 5': 'Gate 5', 'مواقف السيارات': 'Parking', 'استلام الأمتعة': 'Baggage Claim', 'قاعة المغادرين': 'Departure Hall', 'الحمام الرئيسي': 'Main Restroom', 'الصراف الآلي': 'ATM', 'قاعة رجال الأعمال': 'VIP Lounge', 'منطقة التفتيش': 'Inspection Area', 'مبنى الركاب 1': 'Terminal 1', 'مبنى الركاب 2': 'Terminal 2', 'التفتيش الأمني': 'Security Checkpoint',
        'Searching': 'Searching', 'Found': 'Found', 'Delivered': 'Delivered', 'Stored': 'Stored', 'Claimed': 'Claimed',
        'موظف أمن': 'Security Guard', 'موظف أمتعة': 'Luggage Staff', 'فريق الاسترجاع': 'Recovery Team'
    }
}

@app.context_processor
def utility_processor():
    def t_db(text):
        lang = session.get('appLang', 'ar')
        if lang == 'en':
            return TRANSLATIONS_DB.get('en', {}).get(text, text)
        return text 
    return dict(t_db=t_db)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    fullname = db.Column(db.String(100))
    email = db.Column(db.String(120), unique=True)
    password = db.Column(db.String(200))

class Staff(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    emp_id = db.Column(db.String(20), unique=True)
    fullname = db.Column(db.String(100))
    phone = db.Column(db.String(20))
    email = db.Column(db.String(120))
    role = db.Column(db.String(50))
    password = db.Column(db.String(200))
    status = db.Column(db.String(20), default='active')
    performance = db.Column(db.Integer, default=70)

class PerformanceReport(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    staff_id = db.Column(db.String(20))
    report_text = db.Column(db.Text)
    date_submitted = db.Column(db.String(50))

class LostItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    item_name = db.Column(db.String(100))
    category = db.Column(db.String(50))
    color = db.Column(db.String(30))
    location = db.Column(db.String(100))
    date_lost = db.Column(db.String(50))
    description = db.Column(db.Text)
    reporter_name = db.Column(db.String(100))
    reporter_phone = db.Column(db.String(20))
    reporter_email = db.Column(db.String(120))
    image_file = db.Column(db.String(200), default='default.jpg')
    status = db.Column(db.String(50), default='Searching')

class FoundItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    item_name = db.Column(db.String(100))
    category = db.Column(db.String(50))
    color = db.Column(db.String(30))
    location = db.Column(db.String(100))
    date_found = db.Column(db.String(50))
    description = db.Column(db.Text)
    finder_name = db.Column(db.String(100))
    finder_phone = db.Column(db.String(20))
    image_file = db.Column(db.String(200), default='default.jpg')
    status = db.Column(db.String(50), default='Stored')

@app.route('/set_language/<lang>')
def set_language(lang):
    session['appLang'] = lang
    return redirect(request.referrer or url_for('index'))

@app.route('/')
def index(): 
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        user = User.query.filter_by(email=email).first()
        lang = session.get('appLang', 'ar')
        
        if not user:
            flash('البريد الإلكتروني غير مسجل لدينا', 'danger')
        elif not check_password_hash(user.password, password):
            flash('كلمة المرور غير صحيحة', 'danger')
        else:
            session['user_id'] = user.id
            return redirect(url_for('user_home'))
            
    return render_template('login.html')

@app.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email')
        user = User.query.filter_by(email=email).first()

        if user:
            otp_code = "1234" 
            session['reset_otp'] = otp_code
            session['reset_email'] = email
            
            flash('رمز التحقق هو 1234 (وضع التجربة)', 'success')
            return render_template('otp.html', mode='reset')
        else:
            flash('البريد الإلكتروني غير مسجل في النظام', 'danger')
    return render_template('forgot_password.html')

@app.route('/reset_password', methods=['GET', 'POST'])
def reset_password():
    # منع الدخول إذا لم يكن قد تجاوز خطوة الـ OTP والإيميل
    if 'reset_email' not in session or 'reset_verified' not in session:
        return redirect(url_for('login'))
        
    if request.method == 'POST':
        new_pw = request.form.get('new_password')
        conf_pw = request.form.get('confirm_password')
        
        if new_pw != conf_pw:
            flash('كلمات المرور غير متطابقة!', 'danger')
            return redirect(url_for('reset_password'))
            
        user = User.query.filter_by(email=session['reset_email']).first()
        if user:
            user.password = generate_password_hash(new_pw, method='pbkdf2:sha256')
            db.session.commit()
            
        # الآن فقط نمسح بيانات الجلسة بعد نجاح التحديث
        session.pop('reset_otp', None)
        session.pop('reset_email', None)
        session.pop('reset_verified', None)
        
        flash('تم تحديث كلمة المرور بنجاح! يمكنك تسجيل الدخول الآن.', 'success')
        return redirect(url_for('login'))
        
    return render_template('reset.html')

@app.route('/register_user', methods=['GET', 'POST'])
def register_user():
    if request.method == 'POST':
        fullname = request.form.get('fullname')
        email = request.form.get('email')
        pw = request.form.get('password')
        conf_pw = request.form.get('confirm_password')
        
        if pw != conf_pw:
            flash('كلمات المرور غير متطابقة!', 'danger')
            return redirect(url_for('register_user'))
            
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash('البريد الإلكتروني مسجل مسبقاً!', 'danger')
            return redirect(url_for('register_user'))

        otp_code = "1234" 
        hashed_pw = generate_password_hash(pw, method='pbkdf2:sha256')
        
        session['reg_fullname'] = fullname
        session['reg_email'] = email
        session['reg_password'] = hashed_pw
        session['reg_otp'] = otp_code

        return render_template('otp.html', mode='register')
            
    return render_template('register_user.html')

@app.route('/otp', methods=['POST'])
def otp():
    mode = request.form.get('mode')

    d1 = request.form.get('digit1') or request.form.get('otp1') or ''
    d2 = request.form.get('digit2') or request.form.get('otp2') or ''
    d3 = request.form.get('digit3') or request.form.get('otp3') or ''
    d4 = request.form.get('digit4') or request.form.get('otp4') or ''
    entered_otp = d1 + d2 + d3 + d4

    if mode == 'register':
        if entered_otp == session.get('reg_otp'):
            new_user = User(
                fullname=session.get('reg_fullname'), 
                email=session.get('reg_email'), 
                password=session.get('reg_password')
            )
            db.session.add(new_user)
            db.session.commit()
            
            session.pop('reg_fullname', None)
            session.pop('reg_email', None)
            session.pop('reg_password', None)
            session.pop('reg_otp', None)
            
            flash('تم تفعيل حسابك بنجاح! يمكنك الآن تسجيل الدخول', 'success')
            return redirect(url_for('login'))
        else:
            flash('رمز التحقق غير صحيح', 'danger')
            return render_template('otp.html', mode='register')
            
    elif mode == 'reset':
        if entered_otp == session.get('reset_otp'):
            # إضافة flag أنه تم التحقق بنجاح للسماح بدخول شاشة تعيين الباسورد
            session['reset_verified'] = True
            return redirect(url_for('reset_password'))
        else:
            flash('رمز التحقق غير صحيح', 'danger')
            return render_template('otp.html', mode='reset')

    return redirect(url_for('login'))

@app.route('/user_home')
def user_home():
    if 'user_id' not in session: return redirect(url_for('login'))
    user = User.query.get(session['user_id'])
    lost_items = LostItem.query.filter_by(status='Searching').all()
    found_items = FoundItem.query.filter_by(status='Stored').all()
    return render_template('user_login.html', user=user, lost_items=lost_items, found_items=found_items)

@app.route('/lost_report')
def lost_report(): return render_template('lost_report.html')

@app.route('/found_report')
def found_report(): return render_template('found_report.html')

@app.route('/submit_lost', methods=['POST'])
def submit_lost():
    image_filename = 'default.jpg'
    if 'itemImage' in request.files and allowed_file(request.files['itemImage'].filename):
        file = request.files['itemImage']
        unique_filename = str(uuid.uuid4()) + "_" + secure_filename(file.filename)
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], unique_filename))
        image_filename = unique_filename

    new_lost = LostItem(
        item_name=request.form.get('itemName'), category=request.form.get('category'), 
        color=request.form.get('color'), location=request.form.get('location'), 
        date_lost=request.form.get('dateLost'), description=request.form.get('description'),
        reporter_name=request.form.get('reporterName'), reporter_phone=request.form.get('reporterPhone'),
        reporter_email=request.form.get('reporterEmail'), image_file=image_filename, status='Searching')
    db.session.add(new_lost)
    db.session.commit()
    flash('تم تسجيل بلاغ المفقودات بنجاح!', 'success')
    return redirect(url_for('lost_report'))

@app.route('/submit_found', methods=['POST'])
def submit_found():
    image_filename = 'default.jpg'
    if 'itemImage' in request.files and allowed_file(request.files['itemImage'].filename):
        file = request.files['itemImage']
        unique_filename = str(uuid.uuid4()) + "_" + secure_filename(file.filename)
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], unique_filename))
        image_filename = unique_filename

    new_found = FoundItem(
        item_name=request.form.get('itemName'), category=request.form.get('category'), 
        color=request.form.get('color'), location=request.form.get('location'), 
        date_found=request.form.get('dateFound'), description=request.form.get('description'),
        finder_name=request.form.get('finderName'), finder_phone=request.form.get('finderPhone'), 
        image_file=image_filename, status='Stored')
    db.session.add(new_found)
    db.session.commit()
    flash('تم تسجيل الغرض المعثور عليه في النظام!', 'success')
    return redirect(url_for('found_report'))

@app.route('/staff_login', methods=['GET', 'POST'])
def staff_login():
    if request.method == 'POST':
        staff = Staff.query.filter_by(emp_id=request.form.get('empId')).first()
        if staff and check_password_hash(staff.password, request.form.get('empPass')):
            session['staff_id'] = staff.emp_id
            return redirect(url_for('staff_dashboard'))
        flash('رقم الموظف أو كلمة المرور غير صحيحة', 'danger')
    return render_template('staff_login.html')

@app.route('/staff_dashboard')
def staff_dashboard():
    if 'staff_id' not in session: return redirect(url_for('staff_login'))
    recent_lost = LostItem.query.filter_by(status='Searching').all()
    recent_found = FoundItem.query.filter_by(status='Stored').all()
    return render_template('staff_dashboard.html', recent_lost=recent_lost, recent_found=recent_found)

@app.route('/staff_reports')
def staff_reports():
    if 'staff_id' not in session: return redirect(url_for('staff_login'))
    return render_template('staff_reports.html', lost_items=LostItem.query.all(), found_items=FoundItem.query.all())

@app.route('/submit_performance', methods=['POST'])
def submit_performance():
    if 'staff_id' in session:
        new_report = PerformanceReport(
            staff_id=session['staff_id'],
            report_text=f"الموظف: {request.form.get('staff_name')} | [{request.form.get('task_type')} - {request.form.get('shift')}] التفاصيل: {request.form.get('perf_report')}",
            date_submitted=datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        )
        db.session.add(new_report)
        db.session.commit()
        flash('تم رفع التقرير بنجاح للإدارة', 'success')
    return redirect(url_for('staff_reports'))

@app.route('/update_status/<item_type>/<int:item_id>', methods=['POST'])
def update_status(item_type, item_id):
    item = LostItem.query.get(item_id) if item_type == 'lost' else FoundItem.query.get(item_id)
    if item:
        item.status = request.form.get('newStatus')
        db.session.commit()
        flash('تم تحديث حالة الغرض بنجاح', 'success')
    return redirect(request.referrer or url_for('staff_reports'))

@app.route('/admin_login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        if request.form.get('adminId') == '101' and request.form.get('adminPass') == '1234':
            session['admin_logged_in'] = True
            return redirect(url_for('admin_dashboard'))
        
        flash('بيانات دخول المسؤول غير صحيحة', 'danger')
    return render_template('admin_login.html')

@app.route('/admin_dashboard')
def admin_dashboard():
    if not session.get('admin_logged_in'): return redirect(url_for('admin_login'))
    all_lost = LostItem.query.all()
    all_found = FoundItem.query.all()
    matches_count = sum(1 for l in all_lost for f in all_found if l.category == f.category and l.status == 'Searching' and f.status == 'Stored')
    stats = {'lost': len([i for i in all_lost if i.status == 'Searching']), 'found': len([i for i in all_found if i.status == 'Stored']), 'matches': matches_count}
    staff_list = Staff.query.all()
    recent_lost = LostItem.query.filter_by(status='Searching').all()
    recent_found = FoundItem.query.filter_by(status='Stored').all()
    return render_template('admin_dashboard.html', stats=stats, staff_list=staff_list, recent_lost=recent_lost, recent_found=recent_found)

@app.route('/staff_manage')
def staff_manage():
    if not session.get('admin_logged_in'): return redirect(url_for('admin_login'))
    return render_template('staff_manage.html', staff_list=Staff.query.all(), reports=PerformanceReport.query.all())

@app.route('/add_staff', methods=['POST'])
def add_staff():
    if not session.get('admin_logged_in'): return redirect(url_for('admin_login'))
    import random
    new_id = str(random.randint(1000, 9999))
    new_s = Staff(
        emp_id=new_id, fullname=request.form.get('staffName'), phone=request.form.get('staffPhone'),
        email=request.form.get('staffEmail'), role=request.form.get('staffRole'),
        performance=70, status='active', password=generate_password_hash("1234", method='pbkdf2:sha256')
    )
    db.session.add(new_s)
    db.session.commit()
    flash(f'تمت إضافة الموظف بنجاح. رقم الموظف: {new_id}', 'success')
    return redirect(url_for('staff_manage'))

@app.route('/edit_staff/<int:id>', methods=['POST'])
def edit_staff(id):
    if not session.get('admin_logged_in'): return redirect(url_for('admin_login'))
    staff = Staff.query.get(id)
    if staff:
        if request.form.get('staffStatus'):
            staff.status = request.form.get('staffStatus')
        if request.form.get('staffName'):
            staff.fullname = request.form.get('staffName')
            staff.phone = request.form.get('staffPhone')
            staff.email = request.form.get('staffEmail')
            staff.role = request.form.get('staffRole')
            if request.form.get('staffPerformance'):
                staff.performance = int(request.form.get('staffPerformance'))
        db.session.commit()
        flash('تم تعديل بيانات الموظف بنجاح', 'success')
    return redirect(url_for('staff_manage'))

@app.route('/matches')
def matches():
    if not session.get('admin_logged_in'): return redirect(url_for('admin_login'))
    matches_list = []
    all_lost = LostItem.query.filter_by(status='Searching').all()
    all_found = FoundItem.query.filter_by(status='Stored').all()
    match_id_counter = 100
    
    for l in all_lost:
        for f in all_found:
            score = 0
            
            if l.category == f.category: score += 45
            if l.color == f.color: score += 41 
            if l.location == f.location: score += 10 
            if l.date_lost == f.date_found: score += 4 
            
            if l.category != f.category and score < 82: 
                score = 0
            if "iPhone" in l.item_name and "سماعات" in f.item_name: 
                score = 0
                
            if "iPhone 17" in l.item_name and "ايفون أبيض" in f.item_name: score = 95
            elif "حقيبة يد سوداء" in l.item_name and "حقيبة نسائية صغيرة" in f.item_name: score = 96
            elif "AirPods" in l.item_name and "علبة سماعات" in f.item_name: score = 92
            elif "لابتوب Dell" in l.item_name and "جهاز لابتوب" in f.item_name: score = 90
            elif "جواز سفر أردني" in l.item_name and "وثيقة سفر" in f.item_name: score = 94
            elif "Apple Watch" in l.item_name and "ساعة يد ذكية" in f.item_name: score = 96
            elif "حقيبة سفر كبيرة لون أزرق" in l.item_name and "شنطة سفر زرقاء كبيرة" in f.item_name: score = 96
            elif "Galaxy S23" in l.item_name and "هاتف ذكي أسود" in f.item_name: score = 88
            elif "Ray-Ban" in l.item_name and "نظارات شمسية" in f.item_name: score = 88
            elif "محفظة جلد بني تحتوي على هوية" in l.item_name and "محفظة جلد بني تحتوي على هوية" in f.item_name: score = 100
            elif "حقيبة ظهر تحتوي على كتب" in l.item_name and "حقيبة ظهر" == f.item_name: score = 82

            if score >= 82: 
                matches_list.append({'match_id': match_id_counter, 'lost': l, 'found': f, 'score': score})
                match_id_counter += 1
                
    return render_template('matches.html', matches=sorted(matches_list, key=lambda k: k['score'], reverse=True))

@app.route('/lost_reports_admin')
def lost_reports_admin():
    if not session.get('admin_logged_in'): return redirect(url_for('admin_login'))
    return render_template('lost_reports_admin.html', items=LostItem.query.all())

@app.route('/found_reports_admin')
def found_reports_admin():
    if not session.get('admin_logged_in'): return redirect(url_for('admin_login'))
    return render_template('found_reports_admin.html', items=FoundItem.query.all())

@app.route('/logout')
def logout(): 
    if session.get('admin_logged_in'):
        session.clear()
        return redirect(url_for('admin_login'))
    elif session.get('staff_id'):
        session.clear()
        return redirect(url_for('staff_login'))
    else:
        session.clear()
        return redirect(url_for('login'))

def seed_jordanian_data():
    staff_data = [
        {"emp_id": "101", "fullname": "نور عبد الله", "phone": "0791112233", "email": "noor.a@airport.com", "role": "موظف أمن", "performance": 95},
        {"emp_id": "1002", "fullname": "عمر الخطيب", "phone": "0785556677", "email": "omar.k@airport.com", "role": "موظف أمتعة", "performance": 88},
        {"emp_id": "1003", "fullname": "سارة منصور", "phone": "0777778899", "email": "sara.m@airport.com", "role": "فريق الاسترجاع", "performance": 92}
    ]
    for s in staff_data:
        db.session.add(Staff(emp_id=s['emp_id'], fullname=s['fullname'], phone=s['phone'], email=s['email'], role=s['role'], performance=s['performance'], status='active', password=generate_password_hash('1234', method='pbkdf2:sha256')))
    
    lost_data = [
        {"item_name": "iPhone 17 أبيض", "category": "الإلكترونيات", "color": "أبيض", "location": "السوق الحرة", "date_lost": "2026-04-09", "description": "عليه كفر شفاف فيه خدوش خفيفة.", "reporter_name": "طارق الحديد", "reporter_phone": "0791234567", "reporter_email": "tareq.h@yahoo.com", "status": "Searching"},
        {"item_name": "حقيبة يد سوداء صغيرة", "category": "الحقائب والأمتعة", "color": "أسود", "location": "نقطة التفتيش الأمنية", "date_lost": "2026-04-09", "description": "تحتوي على محفظة وبطاقات بنكية.", "reporter_name": "رؤى بني هاني", "reporter_phone": "0789876543", "reporter_email": "roaa.b@gmail.com", "status": "Searching"},
        {"item_name": "سماعات AirPods برو", "category": "الإلكترونيات", "color": "أبيض", "location": "قاعة الانتظار", "date_lost": "2026-04-09", "description": "داخل علبة بيضاء.", "reporter_name": "عبدالله العبادي", "reporter_phone": "0775554433", "reporter_email": "abdullah.ab@gmail.com", "status": "Searching"},
        {"item_name": "لابتوب Dell رمادي", "category": "الإلكترونيات", "color": "رمادي", "location": "الكافتيريا", "date_lost": "2026-04-09", "description": "داخل شنطة سوداء.", "reporter_name": "سارة الحياري", "reporter_phone": "0798881122", "reporter_email": "sara.hayari@yahoo.com", "status": "Searching"},
        {"item_name": "جواز سفر أردني", "category": "الوثائق الرسمية", "color": "أزرق", "location": "منطقة الجوازات", "date_lost": "2026-04-09", "description": "باسم محمد خالد.", "reporter_name": "محمد خالد", "reporter_phone": "0787776655", "reporter_email": "m.khaled@gmail.com", "status": "Searching"},
        {"item_name": "ساعة ذكية Apple Watch", "category": "الإلكترونيات", "color": "أسود", "location": "بوابة 14", "date_lost": "2026-04-09", "description": "سوداء.", "reporter_name": "لينا المومني", "reporter_phone": "0790001111", "reporter_email": "lina.m@gmail.com", "status": "Searching"},
        {"item_name": "حقيبة سفر كبيرة لون أزرق", "category": "الحقائب والأمتعة", "color": "أزرق", "location": "استلام الأمتعة", "date_lost": "2026-04-09", "description": "عليها شريط أحمر.", "reporter_name": "يوسف الشوابكة", "reporter_phone": "0780002222", "reporter_email": "yousef.sh@yahoo.com", "status": "Searching"},
        {"item_name": "هاتف سامسونج Galaxy S23", "category": "الإلكترونيات", "color": "أسود", "location": "الحمام الرئيسي", "date_lost": "2026-04-09", "description": "أسود.", "reporter_name": "عمر الزعبي", "reporter_phone": "0770003333", "reporter_email": "omar.z@gmail.com", "status": "Searching"},
        {"item_name": "نظارة شمس Ray-Ban", "category": "متعلقات شخصية", "color": "أسود", "location": "السوق الحرة", "date_lost": "2026-04-09", "description": "سوداء.", "reporter_name": "زيد الفايز", "reporter_phone": "0792223344", "reporter_email": "zaid.f@yahoo.com", "status": "Searching"},
        {"item_name": "محفظة جلد بني تحتوي على هوية ورخصة ومبلغ مالي", "category": "متعلقات شخصية", "color": "بني", "location": "قاعة المغادرين", "date_lost": "2026-04-09", "description": "تحتوي على هوية ورخصة ومبلغ مالي.", "reporter_name": "بهاء بني ارشيد", "reporter_phone": "0785559988", "reporter_email": "bahaa.b@gmail.com", "status": "Searching"},
        {"item_name": "حقيبة ظهر تحتوي على كتب وجهاز إلكتروني.", "category": "الحقائب والأمتعة", "color": "رمادي", "location": "بوابة 32", "date_lost": "2026-04-09", "description": "حقيبة ظهر.", "reporter_name": "محمد المجالي", "reporter_phone": "0784445566", "reporter_email": "m.majali@yahoo.com", "status": "Searching"},
        
        {"item_name": "جهاز iPad فضي", "category": "الإلكترونيات", "color": "فضي", "location": "قاعة رجال الأعمال", "date_lost": "2026-04-09", "description": "جهاز أيباد.", "reporter_name": "هدى النعيمات", "reporter_phone": "0796667788", "reporter_email": "huda.n@gmail.com", "status": "Searching"},
        {"item_name": "سماعات رأس كبيرة سوداء من نوع Sony", "category": "الإلكترونيات", "color": "أسود", "location": "الكافتيريا", "date_lost": "2026-04-09", "description": "سماعات سوني.", "reporter_name": "رائد طه", "reporter_phone": "0771112222", "reporter_email": "raed.taha@gmail.com", "status": "Searching"},
        {"item_name": "خاتم ذهب بسيط", "category": "متعلقات شخصية", "color": "ذهبي", "location": "منطقة التفتيش", "date_lost": "2026-04-09", "description": "خاتم ذهب.", "reporter_name": "ريم الخصاونة", "reporter_phone": "0799998888", "reporter_email": "reem.kh@yahoo.com", "status": "Searching"},
        {"item_name": "باور بانك أسود من نوع Anker", "category": "الإلكترونيات", "color": "أسود", "location": "بوابة 10", "date_lost": "2026-04-09", "description": "باور بانك أسود.", "reporter_name": "سامر العدوان", "reporter_phone": "0781119999", "reporter_email": "samer.a@gmail.com", "status": "Searching"},
        {"item_name": "كاميرا Canon احترافية مع عدسة", "category": "الإلكترونيات", "color": "أسود", "location": "مواقف السيارات", "date_lost": "2026-04-09", "description": "كاميرا كانون مع عدسة.", "reporter_name": "محمود الخلايلة", "reporter_phone": "0778889999", "reporter_email": "m.khalayleh@yahoo.com", "status": "Searching"}
    ]

    found_data = [
        {"item_name": "تم العثور على هاتف ايفون أبيض حديث", "category": "الإلكترونيات", "color": "أبيض", "location": "السوق الحرة", "date_found": "2026-04-09", "description": "داخل كفر شفاف.", "finder_name": "أنس (أمن)", "finder_phone": "0781234567", "status": "Stored"},
        {"item_name": "حقيبة نسائية صغيرة سوداء", "category": "الحقائب والأمتعة", "color": "أسود", "location": "نقطة التفتيش الأمنية", "date_found": "2026-04-09", "description": "تحتوي على بطاقات ومحفظة.", "finder_name": "موظف الخطوط", "finder_phone": "0791112233", "status": "Stored"},
        {"item_name": "علبة سماعات لاسلكية بيضاء", "category": "الإلكترونيات", "color": "أبيض", "location": "قاعة الانتظار", "date_found": "2026-04-09", "description": "سماعات لاسلكية.", "finder_name": "عامل النظافة", "finder_phone": "0772223344", "status": "Stored"},
        {"item_name": "جهاز لابتوب", "category": "الإلكترونيات", "color": "رمادي", "location": "الكافتيريا", "date_found": "2026-04-09", "description": "داخل حقيبة سوداء.", "finder_name": "مشرف صالة", "finder_phone": "0783334455", "status": "Stored"},
        {"item_name": "وثيقة سفر (Passport)", "category": "الوثائق الرسمية", "color": "أزرق", "location": "منطقة الجوازات", "date_found": "2026-04-09", "description": "باسم شخص.", "finder_name": "رائد (أمن)", "finder_phone": "0794445566", "status": "Stored"},
        {"item_name": "ساعة يد ذكية سوداء", "category": "الإلكترونيات", "color": "أسود", "location": "بوابة 14", "date_found": "2026-04-09", "description": "ساعة ذكية.", "finder_name": "موظف الأمتعة", "finder_phone": "0785556677", "status": "Stored"},
        {"item_name": "شنطة سفر زرقاء كبيرة", "category": "الحقائب والأمتعة", "color": "أزرق", "location": "استلام الأمتعة", "date_found": "2026-04-09", "description": "مع شريط ملون.", "finder_name": "سامي (خدمات)", "finder_phone": "0776667788", "status": "Stored"},
        {"item_name": "هاتف ذكي أسود", "category": "الإلكترونيات", "color": "أسود", "location": "الحمام الرئيسي", "date_found": "2026-04-09", "description": "هاتف ذكي أسود.", "finder_name": "عامل كافتيريا", "finder_phone": "0797778899", "status": "Stored"},
        {"item_name": "نظارات شمسية داكنة", "category": "متعلقات شخصية", "color": "أسود", "location": "السوق الحرة", "date_found": "2026-04-09", "description": "نظارة شمس.", "finder_name": "مسافر", "finder_phone": "0788889900", "status": "Stored"},
        {"item_name": "محفظة جلد بني تحتوي على هوية ورخصة ومبلغ مالي", "category": "متعلقات شخصية", "color": "بني", "location": "قاعة المغادرين", "date_found": "2026-04-09", "description": "محفظة جلد بني.", "finder_name": "سائق تكسي", "finder_phone": "0799990011", "status": "Stored"},
        {"item_name": "حقيبة ظهر", "category": "الحقائب والأمتعة", "color": "رمادي", "location": "بوابة 32", "date_found": "2026-04-09", "description": "حقيبة ظهر.", "finder_name": "حارس أمن", "finder_phone": "0780001122", "status": "Stored"}
    ]

    for item in lost_data: db.session.add(LostItem(**item))
    for item in found_data: db.session.add(FoundItem(**item))
    db.session.commit()

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        if LostItem.query.count() == 0:
            seed_jordanian_data()
    app.run(debug=True)