from flask import Flask, render_template, request, jsonify, session, redirect, url_for, send_from_directory
import pandas as pd
import jdatetime
import os
from datetime import datetime, timedelta
from functools import wraps
import json
import numpy as np

# --- تنظیمات اولیه و فایل‌ها ---
USERS = {
    'ali': 'ali1234',
    'farzam': 'farzam1234',
    'nemat': 'nemat1234', # کاربر ویژه
    'arman': 'arman1234',
    'morteza': 'morteza1234'
}
# تعریف کاربر ویژه (بدون تغییر)
SPECIAL_USERS = ['nemat', 'arman']

# نام فایل‌های داده 
INVENTORY_FILE = 'data.xlsx'
INQUIRY_FILE = 'inquiries.xlsx'
CUSTOMER_FILE = 'customers.xlsx'
INVOICE_FILE = 'invoices.xlsx' 
SELLER_SETTINGS_FILE = 'seller_settings.json'

app = Flask(__name__)
app.secret_key = '41hOc702oEe)' 

# --- توابع کمکی (Helper Functions) ---

def login_required(f):
    """Decorator برای محافظت از مسیرها در برابر کاربران لاگین نکرده"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'username' not in session:
            if request.is_json:
                return jsonify({'error': 'Unauthorized'}), 401
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# توابع read_data, read_inventory, read_inquiries, read_customers, read_invoices
def read_data(file_path, default_columns):
    """تابع عمومی برای خواندن فایل‌های اکسل و تعریف ستون‌های پیش‌فرض"""
    if os.path.exists(file_path):
        try:
            df = pd.read_excel(file_path)
            df = df.rename(columns=lambda x: str(x).strip())
            for col in default_columns:
                if col not in df.columns:
                    df[col] = ''
            df = df.reindex(columns=default_columns, fill_value='')
            return df
        except Exception as e:
            print(f"Error reading {file_path}: {e}")
            pass
    return pd.DataFrame(columns=default_columns)

def read_inventory():
    """خواندن فایل موجودی"""
    columns = ['کد فنی قطعه', 'اصالت', 'تعداد', 'ارزش کالا', 'مالک', 'مکان', 'توضیحات']
    return read_data(INVENTORY_FILE, columns)

def read_inquiries():
    """خواندن فایل استعلام‌ها (فقط ۳۰ روز اخیر)"""
    columns = ['کد فنی', 'تاریخ', 'فروشنده', 'قیمت', 'برند', 'ثبت‌کننده']
    df = read_data(INQUIRY_FILE, columns)
    
    if not df.empty and 'تاریخ' in df.columns:
        try:
            df['تاریخ'] = pd.to_datetime(df['تاریخ'], errors='coerce')
            one_month_ago = datetime.now() - timedelta(days=30)
            df = df[df['تاریخ'].apply(lambda x: pd.notna(x) and x > one_month_ago)]
        except Exception:
            pass
            
    return df

def read_customers():
    """خواندن فایل مشتریان"""
    # اطمینان از وجود ستون‌های مورد نیاز برای ویرایش
    columns = ['نام مشتری', 'شماره تماس', 'مدل ماشین', 'قطعه درخواستی', 'کد فنی مرتبط', 'وضعیت معامله', 'تاریخ پیگیری', 'سایت مرجع', 'توضیحات تکمیلی', 'ثبت‌کننده', 'تاریخ ثبت']
    return read_data(CUSTOMER_FILE, columns)

def read_invoices():
    """خواندن فایل فاکتورها"""
    columns = ['شماره فاکتور', 'تاریخ', 'نام مشتری', 'شماره تماس', 'آدرس', 'اقلام فاکتور', 'قیمت کل', 'توضیحات', 'ثبت‌کننده', 'تاریخ ثبت سیستمی']
    return read_data(INVOICE_FILE, columns)

def get_seller_settings():
    """خواندن و مدیریت تنظیمات شرکت‌های فروشنده از فایل JSON"""
    BASE_LOGO_PATH = 'logos/' 
    
    if not os.path.exists(SELLER_SETTINGS_FILE):
        default_settings = {
            "current_seller": "اتوهیوندای", 
            "sellers": {
                "اتوهیوندای": {
                    "نام": "اتوهیوندای",
                    "لوگو": BASE_LOGO_PATH + "autohyundai_logo.png", 
                    "آدرس": "تهران، خیابان جمهوری، کوچه مراغه ای، پلاک 32، واحد 8",
                    "تلفن": "33020084"
                },
                "کره پارت": {
                    "نام": "کره پارت",
                    "لوگو": BASE_LOGO_PATH + "koreapart_logo.png", 
                    "آدرس": "تهران، خیابان امیرکبیر، پلاک 5",
                    "تلفن": ""
                },
                "کارینا یدک": {
                    "نام": "کارینا یدک",
                    "لوگو": BASE_LOGO_PATH + "karinayadak_logo.png", 
                    "آدرس": "تهران، خیابان امیرکبیر، پلاک 12",
                    "تلفن": ""
                },
                "ایرتویا": {
                    "نام": "ایرتویا",
                    "لوگو": BASE_LOGO_PATH + "irtoya_logo.png", 
                    "آدرس": "تهران، خیابان امیرکبیر، پلاک 25",
                    "تلفن": ""
                },
                "مای لنت": {
                    "نام": "مای لنت",
                    "لوگو": BASE_LOGO_PATH + "mylent_logo.png", 
                    "آدرس": "تهران، خیابان امیرکبیر، پلاک 31",
                    "تلفن": ""
                },
                "تیگو اتوپارت": {
                    "نام": "تیگو اتوپارت",
                    "لوگو": BASE_LOGO_PATH + "tigoautopart_logo.png", 
                    "آدرس": "تهران، خیابان امیرکبیر، پلاک 105",
                    "تلفن": ""
                }
            }
        }
        try:
            with open(SELLER_SETTINGS_FILE, 'w', encoding='utf-8') as f:
                json.dump(default_settings, f, ensure_ascii=False, indent=4)
        except Exception as e:
            print(f"Error creating {SELLER_SETTINGS_FILE}: {e}")
            pass
        return default_settings
        
    try:
        with open(SELLER_SETTINGS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"Error reading {SELLER_SETTINGS_FILE}: {e}")
        return {
            "current_seller": "اتوهیوندای",
            "sellers": {} 
        }

def save_seller_settings(settings):
    """ذخیره تنظیمات شرکت‌های فروشنده"""
    try:
        with open(SELLER_SETTINGS_FILE, 'w', encoding='utf-8') as f:
            json.dump(settings, f, ensure_ascii=False, indent=4)
    except Exception as e:
        print(f"Error saving {SELLER_SETTINGS_FILE}: {e}")


# --------------------------------------------------------------------------

# 🌟 تابع جدید برای نمایش PDF (راه‌حل اصلی) 🌟
@app.route('/view_pdf/<filename>')
def view_pdf(filename):
    """
    سرویس‌دهی فایل‌های PDF از پوشه static/files با تنظیم هدر 'inline' 
    تا در تب جدید نمایش داده شوند، نه اینکه دانلود گردند.
    """
    # اطمینان حاصل کنید که پوشه static/files در پروژه شما وجود دارد
    return send_from_directory('static/files', filename, as_attachment=False)


# --- مسیرهای احراز هویت و صفحات نمایش (GET Routes) ---

@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        if username in USERS and USERS[username] == password:
            session['username'] = username
            return redirect(url_for('index'))
        else:
            error = 'نام کاربری یا رمز عبور اشتباه است.'
    return render_template('login.html', error=error)

@app.route('/logout')
def logout():
    session.pop('username', None)
    return redirect(url_for('login'))

@app.route('/')
@login_required 
def index():
    user = session.get('username', 'کاربر ناشناس')
    is_special_user = user in SPECIAL_USERS
    return render_template('index.html', username=user, is_special_user=is_special_user) 

@app.route('/add-inventory', methods=['GET'])
@login_required 
def add_inventory_page():
    return render_template('add_inventory.html')

@app.route('/add-inquiry', methods=['GET'])
@login_required 
def add_inquiry_page():
    return render_template('add_inquiry.html')

@app.route('/add-customer', methods=['GET'])
@login_required 
def add_customer_page():
    # دیگر نیازی به ارسال داده‌های جستجو از اینجا نیست. جستجو در همان صفحه انجام می‌شود.
    return render_template('add_customer.html')

@app.route('/add-invoice', methods=['GET'])
@login_required 
def add_invoice_page():
    df = read_invoices()
    last_invoice_number = 0
    if not df.empty and 'شماره فاکتور' in df.columns:
        try:
            numeric_invoices = df['شماره فاکتور'].astype(str).str.replace(r'[^0-9]', '', regex=True)
            numeric_invoices = pd.to_numeric(numeric_invoices, errors='coerce').dropna()
            if not numeric_invoices.empty:
                last_invoice_number = numeric_invoices.max()
        except Exception:
            pass
            
    next_invoice_number = int(last_invoice_number) + 1
    
    settings = get_seller_settings() 

    return render_template(
        'add_invoice.html', 
        next_invoice_number=next_invoice_number, 
        settings=settings,
        jdatetime=jdatetime
    )

@app.route('/update_seller', methods=['POST'])
@login_required
def update_seller():
    """مسیر AJAX برای تغییر شرکت فروشنده و ذخیره در تنظیمات"""
    data = request.json
    seller_name = data.get('seller_name')
    
    settings = get_seller_settings()
    
    if seller_name in settings['sellers']:
        settings['current_seller'] = seller_name
        save_seller_settings(settings)
        
        logo_path_filename = settings['sellers'][seller_name].get('لوگو', '')
        # لوگو برای استفاده در صفحات فرانت‌اند
        logo_url = url_for('static', filename=logo_path_filename) if logo_path_filename else ''
        
        return jsonify({
            'success': True, 
            'details': settings['sellers'][seller_name],
            'logo_url': logo_url
        })
    
    return jsonify({'success': False, 'message': 'نام شرکت فروشنده نامعتبر است.'})


# --------------------------------------------------------------------------

# --- مسیرهای جستجو (Search Routes) ---

@app.route('/search-part', methods=['POST'])
@login_required 
def search_part():
    """جستجوی کد فنی در موجودی و استعلام‌ها"""
    data = request.json
    code = data.get('code', '').strip()

    inventory = read_inventory()
    inquiries = read_inquiries()
    
    # 1. جستجو در موجودی
    result_inventory = inventory[
        (inventory['کد فنی قطعه'].astype(str).str.contains(code, case=False, na=False)) &
        (pd.to_numeric(inventory['تعداد'], errors='coerce') > 0)
    ]

    # 2. جستجو در استعلام‌ها 
    result_inquiries = inquiries[inquiries['کد فنی'].astype(str).str.contains(code, case=False, na=False)].copy()

    result_inquiries['تاریخ'] = result_inquiries['تاریخ'].apply(
        lambda d: jdatetime.date.fromgregorian(date=d.date()).strftime('%Y/%m/%d') if pd.notna(d) and isinstance(d, datetime) else ''
    )

    inventory_list = []
    for _, row in result_inventory.fillna('نامشخص').iterrows():
        try:
            price = float(str(row.get('ارزش کالا', 0)).replace(',', '').replace('٬', ''))
        except ValueError:
            price = 0
            
        min_price = round(price * 1.25)
        
        inventory_list.append({
            'کد فنی': row['کد فنی قطعه'],
            'اصالت': row.get('اصالت', 'نامشخص'),
            'تعداد': row.get('تعداد', 'نامشخص'),
            'قیمت خرید': int(price) if price.is_integer() else price, 
            'حداقل قیمت فروش': min_price,
            'مکان': row.get('مکان', 'نامشخص'),
            'مالک': row.get('مالک', 'نامشخص'),
            'توضیحات': row.get('توضیحات', 'نامشخص')
        })

    inquiry_list = result_inquiries.fillna('نامشخص').to_dict('records')

    return jsonify({'inventory': inventory_list, 'inquiries': inquiry_list})

# ⭐️ مسیر به روز شده برای جستجوی مشتری (فقط با شماره تماس) ⭐️
@app.route('/search-customer', methods=['POST'])
@login_required 
def search_customer():
    """جستجوی مشتری بر اساس شماره تماس (برای استفاده در صفحه add-customer.html)"""
    data = request.json
    phone_number = data.get('شماره تماس', '').strip()
    
    df = read_customers()
    
    if not phone_number or df.empty:
        return jsonify({'found': False, 'message': 'شماره تماس وارد نشده است.'})

    # جستجوی دقیق بر اساس شماره تماس
    result_df = df[df['شماره تماس'].astype(str).str.strip() == phone_number]
    
    if result_df.empty:
        return jsonify({'found': False, 'message': 'مشتری پیدا نشد.'})

    # اگر چندین رکورد وجود داشت، آخرین رکورد را برمی‌گردانیم
    customer_data = result_df.iloc[-1].fillna('').to_dict()

    return jsonify({'found': True, 'customer': customer_data})

# 🌟 جستجوی فاکتور: فقط نام مشتری یا شماره فاکتور 🌟
@app.route('/search-invoice', methods=['POST'])
@login_required 
def search_invoice():
    """جستجوی فاکتور بر اساس نام مشتری یا شماره فاکتور"""
    data = request.json
    query = data.get('query', '').strip()
    
    df = read_invoices()
    
    if not query or df.empty:
        return jsonify({'invoices': []})

    df['شماره فاکتور'] = df['شماره فاکتور'].astype(str).fillna('')
    df['نام مشتری'] = df['نام مشتری'].astype(str).fillna('')
    # شماره تماس (شماره تماس) از جستجو حذف شده است

    result_df = df[
        df['نام مشتری'].str.contains(query, case=False, na=False) |
        df['شماره فاکتور'].str.contains(query, case=False, na=False)
    ]
    
    invoice_list = result_df.to_dict('records')

    return jsonify({'invoices': invoice_list})

# --------------------------------------------------------------------------

# --- مسیرهای ثبت (POST Routes) ---

@app.route('/add-part', methods=['POST'])
@login_required 
def add_part():
    """ثبت قطعه جدید در موجودی"""
    data = request.json
    df = read_inventory() 
    
    try:
        تعداد = int(data.get('تعداد', 0))
        ارزش_کالا_str = str(data.get('ارزش کالا', '0')).replace(',', '').replace('٬', '')
        ارزش_کالا = float(ارزش_کالا_str)
    except ValueError:
        return jsonify({'success': False, 'message': 'مقادیر عددی (تعداد یا ارزش کالا) نامعتبر هستند.'}), 400

    new_row = {
        'کد فنی قطعه': data.get('کد فنی قطعه', ''),
        'اصالت': data.get('اصالت', ''),
        'تعداد': تعداد,
        'ارزش کالا': ارزش_کالا,
        'مالک': data.get('مالک', ''),
        'مکان': data.get('مکان', ''),
        'توضیحات': data.get('توضیحات', ''),
    }

    df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
    df.to_excel(INVENTORY_FILE, index=False)

    return jsonify({'success': True})


@app.route('/add-inquiry', methods=['POST'])
@login_required 
def add_inquiry():
    """ثبت استعلام جدید"""
    data = request.json
    df = read_inquiries() 
    
    df_new = pd.DataFrame([{
        'کد فنی': data.get('کد فنی', ''),
        'تاریخ': datetime.now(),
        'فروشنده': data.get('فروشنده', ''),
        'قیمت': data.get('قیمت', ''),
        'برند': data.get('برند', ''),
        'ثبت‌کننده': session['username']
    }])
    
    df = pd.concat([df, df_new], ignore_index=True)
    df.to_excel(INQUIRY_FILE, index=False)
    
    return jsonify({'success': True})


@app.route('/add-customer', methods=['POST'])
@login_required
def add_customer():
    """ثبت مشتری جدید"""
    data = request.json
    df = read_customers()
    
    new_row = {
        'نام مشتری': data.get('نام مشتری', ''),
        'شماره تماس': data.get('شماره تماس', ''),
        'مدل ماشین': data.get('مدل ماشین', ''),
        'قطعه درخواستی': data.get('قطعه درخواستی', ''),
        'کد فنی مرتبط': data.get('کد فنی مرتبط', ''),
        'وضعیت معامله': data.get('وضعیت معامله', ''), 
        'تاریخ پیگیری': data.get('تاریخ پیگیری', ''),
        'سایت مرجع': data.get('سایت مرجع', ''), 
        'توضیحات تکمیلی': data.get('توضیحات تکمیلی', ''),
        'ثبت‌کننده': session['username'],
        'تاریخ ثبت': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }

    df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
    df.to_excel(CUSTOMER_FILE, index=False)
    
    return jsonify({'success': True})

# ⭐️ مسیر جدید برای ویرایش مشتری (اعمال تغییر) ⭐️
@app.route('/edit-customer', methods=['POST'])
@login_required
def edit_customer():
    """به‌روزرسانی اطلاعات مشتری موجود بر اساس شماره تماس اصلی"""
    data = request.json
    original_phone = data.get('شماره تماس اصلی', '').strip()
    
    df = read_customers()

    if df.empty or not original_phone:
        return jsonify({'success': False, 'message': 'شماره تماس اصلی مشتری نامعتبر است.'}), 400

    # پیدا کردن اندیس‌های ردیف‌هایی که شماره تماس اصلی با آن‌ها مطابقت دارد
    # ما فرض می‌کنیم که باید همه رکوردهای قبلی با این شماره تماس به روز شوند یا اینکه
    # فقط آخرین رکورد مهم است. منطق زیر آخرین رکورد را به روز می‌کند.
    
    # 1. پیدا کردن اندیس رکوردی که با شماره تماس اصلی مطابقت دارد
    # (اگر چندین رکورد با یک شماره تماس باشد، ما آخرین ردیف را به عنوان رکورد اصلی در نظر می‌گیریم)
    # این کار برای اطمینان از این است که ما رکوردی را که کاربر در فرانت‌اند دیده و ویرایش کرده، به روز کنیم.

    match_index = df[df['شماره تماس'].astype(str).str.strip() == original_phone].index

    if match_index.empty:
        return jsonify({'success': False, 'message': 'مشتری با این شماره تماس پیدا نشد.'}), 404

    # اندیس آخرین رکوردی که مطابقت دارد
    target_index = match_index[-1] 
    
    # به‌روزرسانی داده‌ها در DataFrame
    df.loc[target_index, 'نام مشتری'] = data.get('نام مشتری', '')
    df.loc[target_index, 'شماره تماس'] = data.get('شماره تماس', '')
    df.loc[target_index, 'مدل ماشین'] = data.get('مدل ماشین', '')
    df.loc[target_index, 'قطعه درخواستی'] = data.get('قطعه درخواستی', '')
    df.loc[target_index, 'کد فنی مرتبط'] = data.get('کد فنی مرتبط', '')
    df.loc[target_index, 'وضعیت معامله'] = data.get('وضعیت معامله', '')
    df.loc[target_index, 'تاریخ پیگیری'] = data.get('تاریخ پیگیری', '')
    df.loc[target_index, 'سایت مرجع'] = data.get('سایت مرجع', '')
    df.loc[target_index, 'توضیحات تکمیلی'] = data.get('توضیحات تکمیلی', '')
    # 'ثبت‌کننده' و 'تاریخ ثبت' را تغییر نمی‌دهیم چون مربوط به ثبت اولیه است.

    # در اینجا، ما فقط آخرین رکورد را به روز کردیم. اگر قصد دارید یک رکورد جدید با وضعیت جدید (مثل یک پیگیری جدید) اضافه کنید، 
    # باید از منطق add_customer استفاده کنید و این مسیر را به طور کامل تغییر دهید.
    # بر اساس درخواست شما مبنی بر "اعمال تغییر" و ویرایش اطلاعات، منطق به روزرسانی در جای خود درست است.

    df.to_excel(CUSTOMER_FILE, index=False)
    
    return jsonify({'success': True, 'message': f'مشتری با شماره تماس {original_phone} به‌روزرسانی شد.'})


@app.route('/save-invoice', methods=['POST'])
@login_required
def save_invoice():
    """ذخیره‌سازی فاکتور جدید در invoices.xlsx"""
    data = request.json
    df = read_invoices()
    
    invoice_number = data.get('شماره_فاکتور')

    try:
        قیمت_کل_str = str(data.get('قیمت_کل', 0)).replace(',', '').replace('٬', '')
        قیمت_کل = float(قیمت_کل_str)
    except ValueError:
        قیمت_کل = 0

    new_row = {
        'شماره فاکتور': invoice_number,
        'تاریخ': data.get('تاریخ', ''), 
        'نام مشتری': data.get('نام_مشتری', ''),
        'شماره تماس': data.get('شماره_تماس', ''),
        'آدرس': data.get('آدرس', ''), 
        'اقلام فاکتور': json.dumps(data.get('اقلام_فاکتور', []), ensure_ascii=False),
        'قیمت کل': قیمت_کل,
        'توضیحات': data.get('توضیحات', ''),
        'ثبت‌کننده': session['username'],
        'تاریخ ثبت سیستمی': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }

    df_new = pd.DataFrame([new_row])
    df = pd.concat([df, df_new], ignore_index=True)
    df.to_excel(INVOICE_FILE, index=False)
    
    return jsonify({'success': True, 'invoice_number': invoice_number})

# --------------------------------------------------------------------------

if __name__ == '__main__':
    get_seller_settings() 
    app.run(debug=True, host='0.0.0.0', port=5000)