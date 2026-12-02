import sys
import subprocess
import hashlib

# نصب خودکار کتابخانه اتصال به دیتابیس در صورت نیاز
try:
    import mysql.connector
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "mysql-connector-python"])
    import mysql.connector

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date
import random

# =====================================================================
# لایه اول معماری: کلاس ارتباط با پایگاه داده و کوئری‌ها (Database Layer)
# =====================================================================
class DatabaseLayer:
    def __init__(self):
        self.config = {
            'host': 'localhost',
            'user': 'root',
            'password': '',
            'database': 'divar_db'
        }
        self.upgrade_security_schema()

    def get_connection(self):
        return mysql.connector.connect(**self.config)

    # تابع رمزنگاری پسورد با الگوریتم استاندارد SHA-256
    @staticmethod
    def hash_password(plain_password):
        return hashlib.sha256(plain_password.encode('utf-8')).hexdigest()

    # بروزرسانی خودکار جدول مدیران برای ذخیره پسورد به صورت رمزنگاری شده (Hash)
    def upgrade_security_schema(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        # افزایش طول ستون پسورد برای جا شدن رشته ۶۴ کاراکتری SHA-256
        cursor.execute("ALTER TABLE Admins MODIFY password VARCHAR(100) NOT NULL")
        hashed_1234 = self.hash_password("1234")
        # تبدیل پسوردهای ساده 1234 به مقدار رمزنگاری شده در دیتابیس
        cursor.execute("UPDATE Admins SET password=%s WHERE password='1234'", (hashed_1234,))
        conn.commit()
        conn.close()

    # ۱. کوئری احراز هویت مدیر سیستم (Login Admin با پسورد رمزنگاری شده)
    def authenticate_admin(self, username, plain_password):
        conn = self.get_connection()
        cursor = conn.cursor()
        hashed_pw = self.hash_password(plain_password)
        query = "SELECT adminID, username, role FROM Admins WHERE username=%s AND password=%s"
        cursor.execute(query, (username, hashed_pw))
        admin_row = cursor.fetchone()
        conn.close()
        return admin_row  # برمی‌گرداند: (adminID, username, role) یا None

    # ۲. کوئری احراز هویت کاربر عادی با شماره موبایل (طبق صفحه ۷ مستندات)
    def authenticate_user_by_phone(self, phone):
        conn = self.get_connection()
        cursor = conn.cursor()
        query = "SELECT userID, name, phoneNumber FROM Users WHERE phoneNumber=%s"
        cursor.execute(query, (phone,))
        user_row = cursor.fetchone()
        conn.close()
        return user_row  # برمی‌گرداند: (userID, name, phoneNumber) یا None

    # ۳. کوئری خواندن دسته‌بندی‌ها و کاربران (SELECT)
    def fetch_users_and_categories(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT userID, name, phoneNumber FROM Users")
        users = cursor.fetchall()
        cursor.execute("SELECT categoryID, name FROM Categories")
        categories = cursor.fetchall()
        conn.close()
        return users, categories

    # ۴. کوئری خواندن لیست کل آگهی‌ها با ترکیب جداول (SELECT + JOIN)
    def fetch_all_ads(self, search_text=""):
        conn = self.get_connection()
        cursor = conn.cursor()
        query = """
            SELECT Ads.adID, Ads.title, Categories.name, Users.name, Ads.price, Ads.status, Ads.isUpgraded, Ads.userID
            FROM Ads
            JOIN Users ON Ads.userID = Users.userID
            JOIN Categories ON Ads.categoryID = Categories.categoryID
            WHERE Ads.title LIKE %s
            ORDER BY Ads.adID DESC
        """
        cursor.execute(query, ('%' + search_text + '%',))
        rows = cursor.fetchall()
        conn.close()
        return rows

    # ۵. کوئری ثبت آگهی جدید (INSERT) و ثبت پرداخت در صورت ارتقا (رابطه ۱ به ۱)
    def insert_ad(self, user_id, category_id, title, desc, price, is_upgraded):
        conn = self.get_connection()
        cursor = conn.cursor()
        status = 'در انتظار تایید'
        
        query_ad = """
            INSERT INTO Ads (userID, categoryID, title, description, price, status, isUpgraded)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        cursor.execute(query_ad, (user_id, category_id, title, desc, price, status, is_upgraded))
        ad_id = cursor.lastrowid

        if is_upgraded:
            trx_id = f"TRX-{random.randint(1000, 9999)}"
            ref_code = f"REF-{random.randint(100000, 999999)}"
            query_pay = """
                INSERT INTO Payments (transactionID, adID, amount, paymentDate, paymentStatus, referenceCode)
                VALUES (%s, %s, %s, %s, %s, %s)
            """
            cursor.execute(query_pay, (trx_id, ad_id, 50000, date.today(), 'Success', ref_code))

        conn.commit()
        conn.close()

    # ۶. کوئری ویرایش آگهی (UPDATE)
    def update_ad(self, ad_id, new_title, new_price):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE Ads SET title=%s, price=%s WHERE adID=%s", (new_title, new_price, ad_id))
        conn.commit()
        conn.close()

    # ۷. کوئری حذف آگهی (DELETE - فقط مخصوص مدیر سیستم)
    def delete_ad(self, ad_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM Ads WHERE adID=%s", (ad_id,))
        conn.commit()
        conn.close()

    # ۸. کوئری تایید یا رد آگهی توسط مدیر واقعی لاگین شده (رابطه چندبه‌چند N:N)
    def moderate_ad(self, real_admin_id, ad_id, new_status, reason):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE Ads SET status=%s WHERE adID=%s", (new_status, ad_id))
        cursor.execute("""
            INSERT INTO Ad_Moderation (adminID, adID, actionTaken, reason)
            VALUES (%s, %s, %s, %s)
        """, (real_admin_id, ad_id, new_status, reason))
        conn.commit()
        conn.close()

    # ۹. کوئری تاریخچه نظارت مدیران (نمایش رابطه چندبه‌چند)
    def fetch_moderation_history(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        query = """
            SELECT Ad_Moderation.moderationID, Admins.username, Admins.role, Ads.title, Ad_Moderation.actionTaken, Ad_Moderation.reason, Ad_Moderation.actionDate
            FROM Ad_Moderation
            JOIN Admins ON Ad_Moderation.adminID = Admins.adminID
            JOIN Ads ON Ad_Moderation.adID = Ads.adID
            ORDER BY Ad_Moderation.moderationID DESC
        """
        cursor.execute(query)
        rows = cursor.fetchall()
        conn.close()
        return rows

    # ۱۰. کوئری گزارش مالی و صدور فاکتور (JOIN سه جدول)
    def fetch_payments_report(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        query = """
            SELECT Payments.transactionID, Ads.title, Users.name, Payments.amount, Payments.paymentDate, Payments.referenceCode
            FROM Payments
            JOIN Ads ON Payments.adID = Ads.adID
            JOIN Users ON Ads.userID = Users.userID
        """
        cursor.execute(query)
        rows = cursor.fetchall()
        conn.close()
        return rows


# =====================================================================
# لایه دوم معماری: کنترلر پردازش منطق سیستم (AdPublishController)
# =====================================================================
class AdPublishController:
    def __init__(self):
        self.db = DatabaseLayer()
        # نگهداری اطلاعات حساب کاربری که در حال حاضر وارد سیستم شده است (Session)
        self.session = {
            "role_type": None,   # 'admin' یا 'user'
            "id": None,          # adminID یا userID واقعی از دیتابیس
            "name": None,        # نام کاربر یا نام کاربری مدیر
            "title": None        # سمت یا شماره تلفن
        }

    def login_as_admin(self, username, password):
        res = self.db.authenticate_admin(username.strip(), password.strip())
        if res:
            self.session = {"role_type": "admin", "id": res[0], "name": res[1], "title": res[2]}
            return True, f"خوش آمدید! ورود با موفقیت به عنوان «{res[2]}» (شناسه مدیر: {res[0]}) انجام شد."
        return False, "نام کاربری یا رمز عبور مدیر اشتباه است!"

    def login_as_user(self, phone):
        res = self.db.authenticate_user_by_phone(phone.strip())
        if res:
            self.session = {"role_type": "user", "id": res[0], "name": res[1], "title": res[2]}
            return True, f"خوش آمدید «{res[1]}» عزیز! شما با سطح دسترسی کاربر ثبت‌نام شده وارد شدید."
        return False, "کاربری با این شماره موبایل در دیتابیس یافت نشد!"

    def validateAndCreate(self, user_id, category_id, title, desc, price_str, is_upgraded):
        if not title.strip() or not price_str.strip():
            return False, "خطا: عنوان و قیمت آگهی نمی‌تواند خالی باشد!"
        try:
            price = float(price_str)
        except ValueError:
            return False, "خطا: قیمت باید به صورت عدد وارد شود!"

        self.db.insert_ad(user_id, category_id, title, desc, price, is_upgraded)
        if is_upgraded:
            return True, "آگهی با موفقیت ثبت شد، پرداخت ارتقا انجام گردید و فاکتور صادر شد!"
        return True, "آگهی رایگان شما ثبت شد و در انتظار بررسی ناظر است."


# =====================================================================
# لایه سوم معماری: پنجره ورود (LoginUI) و رابط کاربری اصلی (AdFormUI)
# =====================================================================
class LoginWindow:
    def __init__(self, root, controller, on_success_callback):
        self.root = root
        self.controller = controller
        self.on_success = on_success_callback
        
        self.win = tk.Toplevel(root)
        self.win.title("احراز هویت و ورود به سامانه دیوار (Login)")
        self.win.geometry("450x380")
        self.win.resizable(False, False)
        self.win.protocol("WM_DELETE_WINDOW", self.root.destroy)

        tk.Label(self.win, text="🔐 ورود به سامانه مدیریت آگهی دیوار", font=("Tahoma", 12, "bold"), bg="#a62626", fg="white", pady=12).pack(fill="x")

        # بخش اول: ورود کاربر عادی با شماره موبایل
        frm_user = tk.LabelFrame(self.win, text="👤 ورود کاربران ثبت‌نام شده (Registered User)", font=("Tahoma", 9, "bold"), padx=10, pady=10)
        frm_user.pack(fill="x", padx=15, pady=10)

        tk.Label(frm_user, text="شماره موبایل (تست: 09121112233):").grid(row=0, column=1, padx=5, pady=5, sticky="e")
        self.ent_phone = ttk.Combobox(frm_user, values=["09121112233", "09354445566", "09197778899"], width=20)
        self.ent_phone.current(0)
        self.ent_phone.grid(row=0, column=0, padx=5, pady=5)

        tk.Button(frm_user, text="ورود به عنوان کاربر عادی", bg="#28a745", fg="white", font=("Tahoma", 9, "bold"), width=35, command=self.do_user_login).grid(row=1, column=0, columnspan=2, pady=8)

        # بخش دوم: ورود مدیر سیستم با نام کاربری و رمز عبور رمزنگاری شده
        frm_admin = tk.LabelFrame(self.win, text="🛡️ ورود مدیران و ناظران سیستم (جدول Admins)", font=("Tahoma", 9, "bold"), padx=10, pady=10)
        frm_admin.pack(fill="x", padx=15, pady=5)

        tk.Label(frm_admin, text="نام کاربری (admin یا support):").grid(row=0, column=1, padx=5, pady=5, sticky="e")
        self.ent_user = ttk.Combobox(frm_admin, values=["admin", "support"], width=20)
        self.ent_user.current(0)
        self.ent_user.grid(row=0, column=0, padx=5, pady=5)

        tk.Label(frm_admin, text="رمز عبور (پیش‌فرض: 1234):").grid(row=1, column=1, padx=5, pady=5, sticky="e")
        self.ent_pass = tk.Entry(frm_admin, show="*", width=23)
        self.ent_pass.insert(0, "1234")
        self.ent_pass.grid(row=1, column=0, padx=5, pady=5)

        tk.Button(frm_admin, text="ورود به پنل مدیریت (احراز هویت SHA-256)", bg="#a62626", fg="white", font=("Tahoma", 9, "bold"), width=35, command=self.do_admin_login).grid(row=2, column=0, columnspan=2, pady=8)

    def do_user_login(self):
        ok, msg = self.controller.login_as_user(self.ent_phone.get())
        if ok:
            messagebox.showinfo("ورود موفق", msg)
            self.win.destroy()
            self.on_success()
        else:
            messagebox.showerror("خطای ورود", msg)

    def do_admin_login(self):
        ok, msg = self.controller.login_as_admin(self.ent_user.get(), self.ent_pass.get())
        if ok:
            messagebox.showinfo("ورود مدیر تایید شد", msg)
            self.win.destroy()
            self.on_success()
        else:
            messagebox.showerror("خطای امنیتی", msg)


class AdFormUI:
    def __init__(self, root):
        self.root = root
        self.root.title("سامانه مدیریت آگهی‌های دیوار (پروژه پایگاه داده - ایلیا فلاح)")
        self.root.geometry("980x640")
        self.controller = AdPublishController()

        # نوار وضعیت کاربر لاگین شده در بالای برنامه
        top_frame = tk.Frame(root, bg="#a62626", pady=8)
        top_frame.pack(fill="x")
        
        self.lbl_session = tk.Label(top_frame, text="در انتظار ورود به سیستم...", fg="white", bg="#a62626", font=("Tahoma", 10, "bold"))
        self.lbl_session.pack(side="right", padx=15)

        tk.Button(top_frame, text="🔄 خروج و تغییر حساب کاربری (Logout)", bg="#ffc107", fg="black", font=("Tahoma", 9, "bold"), command=self.open_login).pack(side="left", padx=15)

        # ساخت تب‌های برنامه
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)

        self.tab_ads = tk.Frame(self.notebook)
        self.tab_admin = tk.Frame(self.notebook)
        self.tab_reports = tk.Frame(self.notebook)

        self.notebook.add(self.tab_ads, text=" 📋 ثبت و مدیریت آگهی‌ها (CRUD) ")
        self.notebook.add(self.tab_admin, text=" 🛡️ پنل نظارت مدیر (تایید/رد آگهی) ")
        self.notebook.add(self.tab_reports, text=" 🧾 گزارش مالی و صدور فاکتور ")

        self.setup_ads_tab()
        self.setup_admin_tab()
        self.setup_reports_tab()

        # مخفی کردن پنجره اصلی تا زمانی که کاربر لاگین کند
        self.root.withdraw()
        self.open_login()

    def open_login(self):
        self.root.withdraw()
        LoginWindow(self.root, self.controller, self.apply_access_control)

    def setup_ads_tab(self):
        form_frame = tk.LabelFrame(self.tab_ads, text="فرم ثبت / ویرایش آگهی (Create & Update)", font=("Tahoma", 9, "bold"), padx=10, pady=10)
        form_frame.pack(side="right", fill="y", padx=10, pady=10)

        users, categories = self.controller.db.fetch_users_and_categories()
        self.user_map = {f"{u[1]} ({u[2]})": u[0] for u in users}
        self.id_to_user_str = {u[0]: f"{u[1]} ({u[2]})" for u in users}
        self.cat_map = {f"{c[1]} (ID:{c[0]})": c[0] for c in categories}

        tk.Label(form_frame, text="کاربر آگهی‌دهنده:").pack(anchor="e")
        self.cmb_user = ttk.Combobox(form_frame, values=list(self.user_map.keys()), state="readonly", width=28)
        self.cmb_user.current(0)
        self.cmb_user.pack(pady=4)

        tk.Label(form_frame, text="دسته‌بندی (Category):").pack(anchor="e")
        self.cmb_cat = ttk.Combobox(form_frame, values=list(self.cat_map.keys()), state="readonly", width=28)
        self.cmb_cat.current(0)
        self.cmb_cat.pack(pady=4)

        tk.Label(form_frame, text="عنوان آگهی (Title):").pack(anchor="e")
        self.ent_title = tk.Entry(form_frame, width=30, justify="right")
        self.ent_title.pack(pady=4)

        tk.Label(form_frame, text="قیمت به تومان (Price):").pack(anchor="e")
        self.ent_price = tk.Entry(form_frame, width=30, justify="right")
        self.ent_price.pack(pady=4)

        tk.Label(form_frame, text="توضیحات (Description):").pack(anchor="e")
        self.ent_desc = tk.Entry(form_frame, width=30, justify="right")
        self.ent_desc.pack(pady=4)

        self.var_upgrade = tk.BooleanVar()
        tk.Checkbutton(form_frame, text="ارتقای آگهی (نردبان/فوری - ۵۰,۰۰۰ تومان)", variable=self.var_upgrade, fg="#a62626", font=("Tahoma", 8, "bold")).pack(pady=8)

        tk.Button(form_frame, text="➕ ثبت آگهی جدید (INSERT)", bg="#28a745", fg="white", font=("Tahoma", 9, "bold"), width=28, command=self.add_ad).pack(pady=4)
        tk.Button(form_frame, text="✏️ ویرایش آگهی انتخابی (UPDATE)", bg="#ffc107", fg="black", font=("Tahoma", 9, "bold"), width=28, command=self.edit_ad).pack(pady=4)
        
        # دکمه حذف که بر اساس سطح دسترسی فعال یا قفل می‌شود
        self.btn_delete = tk.Button(form_frame, text="🗑️ حذف آگهی انتخابی (DELETE)", bg="#dc3545", fg="white", font=("Tahoma", 9, "bold"), width=28, command=self.remove_ad)
        self.btn_delete.pack(pady=4)

        list_frame = tk.Frame(self.tab_ads)
        list_frame.pack(side="left", fill="both", expand=True, padx=10, pady=10)

        search_frame = tk.Frame(list_frame)
        search_frame.pack(fill="x", pady=5)
        tk.Label(search_frame, text="جستجوی عنوان آگهی:").pack(side="right", padx=5)
        self.ent_search = tk.Entry(search_frame, width=30, justify="right")
        self.ent_search.pack(side="right", padx=5)
        tk.Button(search_frame, text="🔍 جستجو (SELECT)", command=self.load_ads).pack(side="right", padx=5)

        cols = ("ID", "عنوان آگهی", "دسته‌بندی", "کاربر", "قیمت (تومان)", "وضعیت", "ارتقا")
        self.tree_ads = ttk.Treeview(list_frame, columns=cols, show="headings", height=18)
        for col in cols:
            self.tree_ads.heading(col, text=col)
            self.tree_ads.column(col, width=90, anchor="center")
        self.tree_ads.column("عنوان آگهی", width=160)
        self.tree_ads.pack(fill="both", expand=True)
        self.tree_ads.bind("<<TreeviewSelect>>", self.on_ad_select)

    def setup_admin_tab(self):
        self.lbl_admin_lock = tk.Label(self.tab_admin, text="⛔ دسترسی مسدود است!\nشما به عنوان «کاربر عادی» وارد شده‌اید و اجازه دسترسی به پنل نظارت و حذف آگهی‌ها را ندارید.\nلطفاً از دکمه زرد بالای صفحه، با حساب مدیر (admin یا support) وارد شوید.", fg="red", font=("Tahoma", 11, "bold"), pady=40)
        
        self.admin_content = tk.Frame(self.tab_admin)
        
        top_mod = tk.LabelFrame(self.admin_content, text="ثبت نظر ناظر بر روی آگهی (ذخیره با شناسه واقعی مدیر لاگین‌شده در جدول Ad_Moderation)", font=("Tahoma", 9, "bold"), padx=10, pady=10)
        top_mod.pack(fill="x", padx=15, pady=10)

        tk.Label(top_mod, text="شناسه آگهی (ID):").grid(row=0, column=3, padx=5, pady=5)
        self.ent_mod_adid = tk.Entry(top_mod, width=10)
        self.ent_mod_adid.grid(row=0, column=2, padx=5, pady=5)

        tk.Label(top_mod, text="دلیل تایید یا رد:").grid(row=0, column=1, padx=5, pady=5)
        self.ent_mod_reason = tk.Entry(top_mod, width=35, justify="right")
        self.ent_mod_reason.grid(row=0, column=0, padx=5, pady=5)

        btn_frm = tk.Frame(top_mod)
        btn_frm.grid(row=1, column=0, columnspan=4, pady=8)
        tk.Button(btn_frm, text="✅ تایید انتشار آگهی (approveAd)", bg="#28a745", fg="white", font=("Tahoma", 9, "bold"), width=25, command=lambda: self.moderate("تایید شده")).pack(side="right", padx=10)
        tk.Button(btn_frm, text="❌ رد کردن آگهی (rejectAd)", bg="#dc3545", fg="white", font=("Tahoma", 9, "bold"), width=25, command=lambda: self.moderate("رد شده")).pack(side="left", padx=10)

        # جدول نمایش تاریخچه نظارت مدیران (اثبات ثبت شناسه واقعی مدیر)
        tk.Label(self.admin_content, text="📜 تاریخچه نظارت مدیران بر آگهی‌ها (جدول واسط Ad_Moderation - رابطه چندبه‌چند):", font=("Tahoma", 9, "bold")).pack(pady=5)
        cols = ("ID", "نام کاربری مدیر", "سمت مدیر", "عنوان آگهی", "عملیات انجام شده", "دلیل", "تاریخ ثبت")
        self.tree_mod = ttk.Treeview(self.admin_content, columns=cols, show="headings", height=10)
        for col in cols:
            self.tree_mod.heading(col, text=col)
            self.tree_mod.column(col, width=120, anchor="center")
        self.tree_mod.pack(fill="both", expand=True, padx=15, pady=5)

    def setup_reports_tab(self):
        tk.Label(self.tab_reports, text="لیست تراکنش‌های مالی ارتقای آگهی (جدول Payments - رابطه یک‌به‌یک با Ad):", font=("Tahoma", 10, "bold")).pack(pady=10)

        cols = ("شماره تراکنش", "عنوان آگهی", "نام پرداخت‌کننده", "مبلغ (تومان)", "تاریخ", "کد پیگیری بانک")
        self.tree_pay = ttk.Treeview(self.tab_reports, columns=cols, show="headings", height=12)
        for col in cols:
            self.tree_pay.heading(col, text=col)
            self.tree_pay.column(col, width=130, anchor="center")
        self.tree_pay.pack(fill="both", expand=True, padx=20, pady=5)

        tk.Button(self.tab_reports, text="🖨️ صدور و نمایش فاکتور رسمی برای ردیف انتخابی (generateReceipt)", bg="#007bff", fg="white", font=("Tahoma", 10, "bold"), pady=5, command=self.show_invoice).pack(pady=15)

    # اعمال سطح دسترسی واقعی پس از لاگین (Role-Based Access Control)
    def apply_access_control(self):
        self.root.deiconify()
        s = self.controller.session
        
        if s["role_type"] == "admin":
            self.lbl_session.config(text=f"🛡️ مدیر فعال: {s['name']} ({s['title']} - شناسه دیتابیس: {s['id']}) | دسترسی کامل (Full Access)")
            # فعال کردن دکمه حذف و پنل مدیر برای ادمین
            self.btn_delete.config(state="normal", text="🗑️ حذف آگهی انتخابی (DELETE)", bg="#dc3545")
            self.cmb_user.config(state="readonly")
            self.lbl_admin_lock.pack_forget()
            self.admin_content.pack(fill="both", expand=True)
        else:
            self.lbl_session.config(text=f"👤 کاربر فعال: {s['name']} (موبایل: {s['title']} - شناسه: {s['id']}) | دسترسی محدود (User Access)")
            # قفل کردن دکمه حذف و پنل مدیر برای کاربر عادی
            self.btn_delete.config(state="disabled", text="🔒 حذف آگهی (فقط مخصوص مدیر)", bg="#888888")
            self.cmb_user.set(self.id_to_user_str[s["id"]])
            self.cmb_user.config(state="disabled")  # کاربر عادی فقط به نام خودش می‌تواند آگهی ثبت کند
            self.admin_content.pack_forget()
            self.lbl_admin_lock.pack()

        self.load_ads()
        self.load_payments()
        self.load_moderation_history()

    def load_ads(self):
        for item in self.tree_ads.get_children():
            self.tree_ads.delete(item)
        rows = self.controller.db.fetch_all_ads(self.ent_search.get())
        for r in rows:
            upg = "فوری/نردبان ⭐" if r[6] else "عادی"
            self.tree_ads.insert("", "end", values=(r[0], r[1], r[2], r[3], f"{int(r[4]):,}", r[5], upg))

    def load_payments(self):
        for item in self.tree_pay.get_children():
            self.tree_pay.delete(item)
        for r in self.controller.db.fetch_payments_report():
            self.tree_pay.insert("", "end", values=(r[0], r[1], r[2], f"{int(r[3]):,}", r[4], r[5]))

    def load_moderation_history(self):
        for item in self.tree_mod.get_children():
            self.tree_mod.delete(item)
        for r in self.controller.db.fetch_moderation_history():
            self.tree_mod.insert("", "end", values=r)

    def on_ad_select(self, event):
        sel = self.tree_ads.selection()
        if sel:
            vals = self.tree_ads.item(sel[0])["values"]
            self.ent_title.delete(0, tk.END)
            self.ent_title.insert(0, vals[1])
            self.ent_price.delete(0, tk.END)
            self.ent_price.insert(0, str(vals[4]).replace(",", ""))
            self.ent_mod_adid.delete(0, tk.END)
            self.ent_mod_adid.insert(0, vals[0])

    def add_ad(self):
        u_id = self.user_map[self.cmb_user.get()]
        c_id = self.cat_map[self.cmb_cat.get()]
        ok, msg = self.controller.validateAndCreate(u_id, c_id, self.ent_title.get(), self.ent_desc.get(), self.ent_price.get(), self.var_upgrade.get())
        if ok:
            messagebox.showinfo("ثبت موفق", msg)
            self.load_ads()
            self.load_payments()
        else:
            messagebox.showerror("خطای اعتبارسنجی", msg)

    def edit_ad(self):
        sel = self.tree_ads.selection()
        if not sel:
            messagebox.showwarning("توجه", "لطفاً یک آگهی را از جدول انتخاب کنید.")
            return
        vals = self.tree_ads.item(sel[0])["values"]
        ad_id = vals[0]
        ad_owner_name = vals[3]

        # کاربر عادی فقط بتواند آگهی خودش را ویرایش کند
        if self.controller.session["role_type"] == "user" and ad_owner_name != self.controller.session["name"]:
            messagebox.showerror("خطای دسترسی", "شما فقط مجاز به ویرایش آگهی‌های ثبت‌شده توسط خودتان هستید!")
            return

        self.controller.db.update_ad(ad_id, self.ent_title.get(), float(self.ent_price.get()))
        messagebox.showinfo("ویرایش", "اطلاعات آگهی در دیتابیس بروزرسانی شد (UPDATE).")
        self.load_ads()

    def remove_ad(self):
        if self.controller.session["role_type"] != "admin":
            messagebox.showerror("عدم دسترسی", "فقط مدیر سیستم مجاز به حذف آگهی است!")
            return
        sel = self.tree_ads.selection()
        if not sel:
            messagebox.showwarning("توجه", "لطفاً یک آگهی را از جدول انتخاب کنید.")
            return
        ad_id = self.tree_ads.item(sel[0])["values"][0]
        self.controller.db.delete_ad(ad_id)
        messagebox.showinfo("حذف", "آگهی توسط مدیر از دیتابیس حذف شد (DELETE).")
        self.load_ads()
        self.load_payments()
        self.load_moderation_history()

    def moderate(self, status):
        ad_id = self.ent_mod_adid.get()
        if not ad_id:
            messagebox.showwarning("خطا", "شناسه آگهی را وارد کنید.")
            return
        # استفاده از شناسه واقعی مدیر لاگین شده (self.controller.session["id"])
        real_admin_id = self.controller.session["id"]
        self.controller.db.moderate_ad(real_admin_id, int(ad_id), status, self.ent_mod_reason.get())
        messagebox.showinfo("ثبت نظارت", f"وضعیت آگهی توسط مدیر «{self.controller.session['name']}» (ID={real_admin_id}) به «{status}» تغییر یافت.")
        self.load_ads()
        self.load_moderation_history()

    def show_invoice(self):
        sel = self.tree_pay.selection()
        if not sel:
            messagebox.showwarning("توجه", "لطفاً یک تراکنش را برای صدور فاکتور انتخاب کنید.")
            return
        v = self.tree_pay.item(sel[0])["values"]
        invoice_text = (
            f"================ فاکتور رسمی پلتفرم دیوار ================\n\n"
            f"شماره تراکنش (Transaction ID):   {v[0]}\n"
            f"نام مشتری (Registered User):      {v[2]}\n"
            f"بابت ارتقای آگهی:                  {v[1]}\n"
            f"تاریخ پرداخت:                      {v[4]}\n"
            f"کد پیگیری بانکی (Reference):      {v[5]}\n"
            f"--------------------------------------------------------\n"
            f"مبلغ کل پرداخت شده:               {v[3]} تومان\n"
            f"وضعیت تراکنش:                    موفق (تایید شده توسط بانک)\n\n"
            f"========================================================"
        )
        messagebox.showinfo("فاکتور رسمی (Receipt)", invoice_text)

if __name__ == "__main__":
    root = tk.Tk()
    app = AdFormUI(root)
    root.mainloop()
