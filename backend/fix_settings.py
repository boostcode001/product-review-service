import re, shutil, glob
from pathlib import Path

# 1) settings.py 경로 찾기 (manage.py 기준)
manage = Path("manage.py").read_text(encoding="utf-8")
module = re.search(r"DJANGO_SETTINGS_MODULE['\"]\s*,\s*['\"]([\w.]+)['\"]", manage).group(1)
path = Path(module.replace(".", "/") + ".py")
shutil.copy(path, str(path) + ".bak")
text = path.read_text(encoding="utf-8")
print(f"[settings] {path}")

def block(name, items):
    return f"{name} = [\n" + "\n".join(f'    "{i}",' for i in items) + "\n]"

def put(name, new, text):
    m = re.search(rf"^{name}\s*=\s*\[(.*?)\]", text, re.S | re.M)
    return text[:m.start()] + new + text[m.end():] if m else text + "\n\n" + new + "\n"

# 2) INSTALLED_APPS: 기본 앱 + DRF + 프로젝트 앱
project_apps = []
for f in sorted(glob.glob("apps/*/apps.py")):
    c = re.search(r"class\s+(\w+)\(\s*AppConfig\s*\)", Path(f).read_text(encoding="utf-8"))
    if c:
        project_apps.append(f"apps.{Path(f).parent.name}.apps.{c.group(1)}")

django_apps = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]
text = put("INSTALLED_APPS", block("INSTALLED_APPS", django_apps + ["rest_framework"] + project_apps), text)

# 3) MIDDLEWARE: 기본 7개
text = put("MIDDLEWARE", block("MIDDLEWARE", [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]), text)

# 4) 1일차 설정: Custom User / MEDIA / STATIC
if "AUTH_USER_MODEL" not in text:
    text += '\n\nAUTH_USER_MODEL = "accounts.User"\n'
if "MEDIA_ROOT" not in text:
    text += '\nMEDIA_URL = "/media/"\nMEDIA_ROOT = BASE_DIR / "media"\n'
if "STATICFILES_DIRS" not in text:
    text += '\nSTATICFILES_DIRS = [BASE_DIR / "static"]\n'

# 5) 7일차 설정: DRF 기본 인증 = JWT
if "REST_FRAMEWORK" not in text:
    text = "from datetime import timedelta\n" + text
    text += '''
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.AllowAny",
    ),
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=30),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": False,
    "BLACKLIST_AFTER_ROTATION": False,
    "UPDATE_LAST_LOGIN": False,
    "AUTH_HEADER_TYPES": ("Bearer",),
}
'''

path.write_text(text, encoding="utf-8")
print("[완료] 백업:", str(path) + ".bak")
