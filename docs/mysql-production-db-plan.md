# خطة الانتقال إلى قاعدة بيانات MySQL حقيقية

## الهدف

إزالة قاعدة البيانات التجريبية (SQLite) وكل بقايا بيانات الديمو، وإنشاء قاعدة
بيانات MySQL حقيقية ونظيفة باسم `fpms` باستخدام `root` وكلمة السر
`MyPassword`، ثم تشغيل النظام والتحقق من كل شيء قبل الإيداع.

## القرارات المعتمدة

| البند | القرار |
| --- | --- |
| اسم القاعدة | `fpms` |
| الترميز | `utf8mb4` / `utf8mb4_0900_ai_ci` |
| المستخدم | `root` على `127.0.0.1:3306` |
| كلمة السر | `MyPassword` (في `.env` غير المتتبَّع فقط) |
| حساب المسؤول | `admin@fpms.local` بكلمة سر عشوائية تُعرض مرة واحدة |
| نطاق التنظيف | حذف كل ملفات الديمو المتتبَّعة في git أيضًا |
| تخزين الإعدادات | قارئ `.env` بسيط داخل `settings.py` + `.env.example` |

## الحقائق المكتشفة قبل التنفيذ

- MySQL 8.0.40 يعمل على المنفذ 3306، والدخول `root/MyPassword` ناجح، ولا توجد
  قاعدة `fpms` بعد.
- `FPMS/settings.py` يستخدم MySQL افتراضيًا (`FPMSdb`, `root/root`) وSQLite فقط
  عند `DB_ENGINE=sqlite`.
- `mysqlclient` مذكور في `requirements.txt` لكنه غير مثبَّت في `fpms-venv2`.
- لا توجد fixtures أو أوامر seed داخل المستودع؛ بيانات الديمو كلها في
  `%TEMP%\opencode\fpms-demo.sqlite3` وملفات وسائط/نسخ قديمة متتبَّعة في git.
- الصلاحيات تُفحص عبر `user.role.name` لا عبر Django Groups؛ لذلك يجب إنشاء
  صفوف `Role` وربط المسؤول بدور `admin`.
- النسخ الاحتياطي/الاستعادة يشير إلى مسار MariaDB غير موجود
  (`C:\Program Files\MariaDB 11.6\bin`) ويجب تصحيحه إلى MySQL 8.0.

## المراحل

### 1) إنشاء قاعدة البيانات

```powershell
$env:MYSQL_PWD='MyPassword'
& 'C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe' -u root -h 127.0.0.1 `
  -e "CREATE DATABASE fpms CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;"
```

التحقق: `VERSION()`، `@@sql_mode`، و`SHOW CREATE DATABASE fpms`.

### 2) السائق والتهيئة

- تثبيت `mysqlclient>=2.2` في `fpms-venv2` والتأكد من `import MySQLdb`.
- بديل عند فشل البناء: `PyMySQL` + `pymysql.install_as_MySQLdb()` في
  `FPMS/__init__.py`.
- إضافة قارئ `.env` (بدون مكتبات خارجية) في `settings.py` قبل كتلة `DATABASES`،
  مع `setdefault` حتى تبقى متغيرات البيئة الحقيقية لها الأولوية.
- `.env` (غير متتبَّع، مستثنى مسبقًا في `.gitignore`):

```dotenv
DB_NAME=fpms
DB_USER=root
DB_PASSWORD=MyPassword
DB_HOST=127.0.0.1
DB_PORT=3306
```

- `.env.example` متتبَّع بقيم توضيحية بدون أسرار.

### 3) المخطط والبيانات المرجعية

1. `python manage.py migrate` (يشمل `administration.0011_brandingsettings`).
2. `python manage.py makemigrations --check` و`manage.py check --database default`.
3. إنشاء صفوف `Role` السبعة من `Role.ROLE_CHOICES`.
4. إنشاء superuser واحد: `admin@fpms.local` / «مسؤول النظام» بكلمة سر عشوائية
   (20 حرفًا) تُعرض مرة واحدة، مع `role=admin`.
5. لا بيانات تشغيلية (أقسام/منتجات/أوامر فارغة)، والهوية تعود للافتراضي عبر
   `GET /api/branding/`.
6. لن يُشغَّل `assign_permissions`: يبحث عن `add_customuser` غير الموجودة،
   والمجموعات غير مستخدمة في الفحص أصلًا.

### 4) إصلاح النسخ الاحتياطي والاستعادة

- إضافة `administration/mysql_tools.py` يحتوي:
  - `mysql_binary(name)` → `MYSQL_BIN_PATH` ثم `shutil.which` ثم
    `C:\Program Files\MySQL\MySQL Server 8.0\bin`.
  - `dump_env()` يضيف `MYSQL_PWD` لتجنّب كلمة السر في سطر الأوامر.
- استبدال المسار الثابت في:
  - `administration/views.py` (إنشاء النسخة والاستعادة).
  - `administration/jobs.py` (مهمة `backup.create`).
- إضافة `--single-transaction --no-tablespaces --default-character-set=utf8mb4`
  إلى `mysqldump`.

### 5) حذف الديمو بالكامل

- إيقاف خادمي 5181 و8000 (تم).
- حذف `%TEMP%\opencode\fpms-demo.sqlite3` وملفات `-wal`/`-shm` إن وُجدت.
- حذف `db.sqlite3` الفارغ في جذر المشروع.
- حذف المتتبَّع في git:
  - `media/branding/logo-*.png`
  - `media/profile_pics/*` (3 ملفات)
  - `media/backups/*.sql` (14 ملفًا)
  - `backups/*.json` (9 ملفات)
  - `mydb.py` القديم
- حذف سكربتات الديمو المؤقتة: `seed_demo_arabic.py`, `seed_demo_people.py`,
  `check_db.py`.
- تحديث `README.md` ليكون MySQL أولًا ويشرح `.env`.

### 6) التحقق

- `python manage.py test` كاملًا على MySQL (قاعدة `test_fpms` تُنشأ وتُحذف).
- تشغيل الخادم على 8000 ثم:
  - تسجيل الدخول بالحساب الجديد.
  - فتح تبويب «الهوية والمظهر» وحفظ لون.
  - التأكد من كتابة `ActivityLog`.
  - قائمة المستخدمين تحتوي المسؤول فقط.
- إدخال قسم باسم عربي وقراءته للتأكد من `utf8mb4`.
- إنشاء نسخة احتياطية من الواجهة والتأكد من صلاحية ملف `.sql`.
- تأكيد عدم إنشاء أي `*.sqlite3` بعد التشغيل، وأن جداول `fpms` ظاهرة في
  `information_schema`.

### 7) الإيداع

كوميت واحد يضم: قارئ `.env`، `.env.example`، `mysql_tools.py`، إصلاح المسارات،
تحديث README، وحذف ملفات الديمو — بدون أي كلمة سر.

## المخاطر والحلول

| الخطر | الحل |
| --- | --- |
| فشل تثبيت `mysqlclient` | التحويل إلى `PyMySQL` مع shim في `FPMS/__init__.py` |
| رفض `caching_sha2_password` | عدم تغيير مصادقة root؛ استخدام PyMySQL مع `cryptography` |
| اختلاف سلوك MySQL عن SQLite في الاختبارات | إبلاغك بالفشل دون تعديل الاختبارات |
| جداول المناطق الزمنية غير محمّلة | لا يستخدم الكود `__date` حاليًا؛ التحقق ثم إبلاغك إن لزم |

## التراجع

- حذف قاعدة MySQL: `DROP DATABASE fpms;`
- إعادة إعدادات SQLite مؤقتًا عبر `DB_ENGINE=sqlite` و`DB_NAME` (المسار ما زال
  مدعومًا في الكود).
- استرجاع ملفات الديمو المحذوفة من تاريخ git عند الحاجة.
