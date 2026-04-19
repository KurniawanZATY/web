from flask import Flask, request, redirect, url_for, render_template_string, session, flash
from functools import wraps
from werkzeug.middleware.proxy_fix import ProxyFix
import imaplib
import email
from email.header import decode_header
import random
import json
import os
import shutil
import logging
import html2text
from faker import Faker
import re

app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# ===== ENV CONFIG =====
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin")

USERS_FOLDER = "users"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler()
    ]
)

h = html2text.HTML2Text()
h.ignore_links = False
h.ignore_images = True
h.body_width = 0

try:
    fake = Faker("id_ID")
except Exception as e:
    logging.warning(f"Faker initialization failed: {e}. Falling back to default locale.")
    fake = Faker()

# =========================
# DECORATOR ADMIN
# =========================
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get("role") != "admin":
            flash("Akses ditolak. Silakan login sebagai Admin.", "error")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function


def page(title, content):
    return render_template_string(BASE_HTML, title=title, content=content)


# =========================
# BASE HTML
# =========================
BASE_HTML = """
<!doctype html>
<html lang="id">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=0">
  <title>{{ title }} - Wanbot Mail</title>
  <style>
    :root {
      --bg: #0f111a;
      --surface: #1a1d2d;
      --border: #2a2e45;
      --text: #f8fafc;
      --muted: #94a3b8;
      --primary: #3b82f6;
      --primary-hover: #2563eb;
      --danger: #ef4444;
      --success: #10b981;
      --radius: 16px;
    }

    * {
      box-sizing: border-box;
      margin: 0;
      padding: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    }

    body {
      background-color: var(--bg);
      color: var(--text);
      -webkit-font-smoothing: antialiased;
      line-height: 1.5;
      padding-bottom: 40px;
    }

    .container {
      max-width: 1000px;
      margin: 0 auto;
      padding: 16px;
    }

    .header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 20px 0;
      margin-bottom: 10px;
      gap: 12px;
      flex-wrap: wrap;
    }

    .header h1 {
      font-size: 24px;
      font-weight: 700;
      background: linear-gradient(to right, #60a5fa, #a78bfa);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
    }

    .badge {
      font-size: 12px;
      background: rgba(59, 130, 246, 0.2);
      color: #60a5fa;
      padding: 6px 10px;
      border-radius: 20px;
      font-weight: 600;
      text-decoration: none;
    }

    .badge.admin {
      background: #34d399;
      color: #064e3b;
    }

    .nav-wrapper {
      margin-bottom: 24px;
      overflow-x: auto;
      -webkit-overflow-scrolling: touch;
      scrollbar-width: none;
    }

    .nav-wrapper::-webkit-scrollbar {
      display: none;
    }

    .nav {
      display: inline-flex;
      gap: 10px;
      padding-bottom: 4px;
    }

    .nav a {
      white-space: nowrap;
      text-decoration: none;
      color: var(--muted);
      background: var(--surface);
      border: 1px solid var(--border);
      padding: 10px 16px;
      border-radius: 12px;
      font-size: 14px;
      font-weight: 600;
      transition: all 0.2s;
    }

    .nav a.active,
    .nav a:hover {
      background: var(--primary);
      color: #fff;
      border-color: var(--primary);
    }

    .nav a.danger {
      color: #fca5a5;
    }

    .nav a.danger:hover {
      background: var(--danger);
      color: #fff;
      border-color: var(--danger);
    }

    .grid {
      display: grid;
      grid-template-columns: 1fr;
      gap: 16px;
      margin-bottom: 16px;
    }

    @media(min-width: 700px) {
      .grid {
        grid-template-columns: 1fr 1fr;
      }
    }

    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 20px;
      box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
    }

    .card h3 {
      font-size: 16px;
      margin-bottom: 12px;
      color: #fff;
      border-bottom: 1px solid var(--border);
      padding-bottom: 8px;
    }

    .text-sm { font-size: 13px; }
    .muted { color: var(--muted); }
    .mono {
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      background: rgba(0,0,0,0.3);
      padding: 4px 8px;
      border-radius: 6px;
      font-size: 13px;
      color: #93c5fd;
      word-break: break-all;
    }

    .stat {
      font-size: 28px;
      font-weight: 800;
      margin: 8px 0;
      word-break: break-word;
    }

    .mt-3 { margin-top: 16px; }
    .mb-3 { margin-bottom: 16px; }

    label {
      display: block;
      font-size: 13px;
      color: var(--muted);
      margin-bottom: 6px;
      font-weight: 500;
    }

    input, select, textarea {
      width: 100%;
      padding: 14px;
      background: rgba(0,0,0,0.2);
      border: 1px solid var(--border);
      border-radius: 12px;
      color: #fff;
      font-size: 15px;
      margin-bottom: 16px;
      outline: none;
      transition: border 0.2s;
    }

    input:focus, select:focus, textarea:focus {
      border-color: var(--primary);
    }

    .btn, button {
      display: inline-block;
      width: 100%;
      text-align: center;
      background: var(--primary);
      color: #fff;
      border: none;
      padding: 14px;
      border-radius: 12px;
      font-size: 15px;
      font-weight: 600;
      cursor: pointer;
      transition: background 0.2s;
      text-decoration: none;
    }

    .btn:hover, button:hover {
      background: var(--primary-hover);
    }

    .btn-danger {
      background: var(--danger);
    }

    .btn-danger:hover {
      background: #b91c1c;
    }

    .btn-outline {
      background: transparent;
      border: 1px solid var(--border);
      color: var(--text);
    }

    .btn-outline:hover {
      background: var(--surface);
    }

    .actions {
      display: flex;
      gap: 10px;
      flex-wrap: wrap;
    }

    .actions button, .actions .btn {
      width: auto;
      flex: 1;
    }

    .alert {
      padding: 14px;
      border-radius: 12px;
      margin-bottom: 16px;
      font-size: 14px;
      font-weight: 500;
    }

    .alert.success {
      background: rgba(16, 185, 129, 0.15);
      color: #34d399;
      border: 1px solid rgba(16, 185, 129, 0.3);
    }

    .alert.error {
      background: rgba(239, 68, 68, 0.15);
      color: #f87171;
      border: 1px solid rgba(239, 68, 68, 0.3);
    }

    .alert.info {
      background: rgba(59,130,246,0.1);
      color: #60a5fa;
      border: 1px solid rgba(59,130,246,0.3);
    }

    .table-responsive {
      overflow-x: auto;
    }

    table {
      width: 100%;
      border-collapse: collapse;
      font-size: 14px;
    }

    th, td {
      text-align: left;
      padding: 12px 8px;
      border-bottom: 1px solid var(--border);
      vertical-align: top;
    }

    th {
      color: var(--muted);
      font-weight: 500;
    }

    pre {
      background: rgba(0,0,0,0.4);
      padding: 16px;
      border-radius: 12px;
      overflow-x: auto;
      font-size: 13px;
      border: 1px solid var(--border);
      white-space: pre-wrap;
      word-wrap: break-word;
    }

    .copy-btn-small {
      width: auto;
      padding: 8px 12px;
      font-size: 12px;
      border-radius: 10px;
      margin-top: 8px;
    }
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>Wanbot Mail</h1>
      {% if session.get('role') == 'admin' %}
        <span class="badge admin">Admin Mode</span>
      {% else %}
        <a href="{{ url_for('login') }}" class="badge">Login Admin</a>
      {% endif %}
    </div>

    {% if session.get('role') == 'admin' %}
    <div class="nav-wrapper">
      <div class="nav">
        <a href="{{ url_for('email_tools') }}">Email Tools</a>
        <a href="{{ url_for('settings') }}">⚙️ Settings</a>
        <a href="{{ url_for('accounts') }}">Akun Gmail</a>
        <a href="{{ url_for('domains') }}">Domain</a>
        <a href="{{ url_for('logout') }}" class="danger">Logout</a>
      </div>
    </div>
    {% endif %}

    {% with messages = get_flashed_messages(with_categories=true) %}
      {% if messages %}
        {% for category, message in messages %}
          <div class="alert {{ category if category in ['success','error'] else 'info' }}">{{ message }}</div>
        {% endfor %}
      {% endif %}
    {% endwith %}

    {{ content|safe }}
  </div>

  <script>
    function copyText(text) {
      if (!text || text === '-') return;
      navigator.clipboard.writeText(text).then(() => {
        alert('Disalin: ' + text);
      }).catch(() => {
        alert('Gagal menyalin');
      });
    }

    function autoRefreshInbox() {
      const form = document.getElementById("manual-check-form");
      const emailInput = document.getElementById("target_email_manual");
      if (!form || !emailInput) return;
      if (!emailInput.value.trim()) return;
      form.submit();
    }

    setInterval(() => {
      const isAdminPage = window.location.pathname === "/email-tools";
      const isUserPage = window.location.pathname === "/check-email";
      if (isAdminPage || isUserPage) {
        autoRefreshInbox();
      }
    }, 15000);
  </script>
</body>
</html>
"""

# =========================
# CORE FUNCTIONS
# =========================
def get_current_user():
    return "webuser", "webuser"


def get_user_folder(user_id, username=None):
    return os.path.join(USERS_FOLDER, "webuser_data")


def get_user_data_file(user_id, username=None):
    return os.path.join(get_user_folder(user_id, username), "data.json")


def load_user_data(user_id, username=None):
    file = get_user_data_file(user_id, username)
    if os.path.exists(file):
        try:
            with open(file, "r", encoding="utf-8") as f:
                data = json.load(f)
                data.setdefault("gmail_accounts", {})
                data.setdefault("last_checked_uids", {})
                return data
        except Exception as e:
            logging.warning(f"Gagal load user data: {e}")
    return {"gmail_accounts": {}, "last_checked_uids": {}}


def save_user_data(user_id, data, username=None):
    folder = get_user_folder(user_id, username)
    os.makedirs(folder, exist_ok=True)
    with open(get_user_data_file(user_id, username), "w", encoding="utf-8") as f:
      json.dump(data, f, indent=4)


def get_user_setting(user_id, key, default=None, username=None):
    return load_user_data(user_id, username).get(key, default)


def set_user_setting(user_id, key, value, username=None):
    data = load_user_data(user_id, username)
    data[key] = value
    save_user_data(user_id, data, username)


def get_active_account(user_id, username=None):
    return get_user_setting(user_id, "active_gmail_address", username=username)


def get_all_accounts(user_id, username=None):
    return load_user_data(user_id, username).get("gmail_accounts", {})


def set_account_data(user_id, gmail_address, new_data, username=None):
    data = load_user_data(user_id, username)
    acc = data["gmail_accounts"].get(
        gmail_address,
        {"address": gmail_address, "password": "", "domains": []}
    )
    acc.update(new_data)
    data["gmail_accounts"][gmail_address] = acc
    save_user_data(user_id, data, username)


def delete_account_data(user_id, gmail_address, username=None):
    data = load_user_data(user_id, username)
    if gmail_address in data.get("gmail_accounts", {}):
        del data["gmail_accounts"][gmail_address]
        if data.get("active_gmail_address") == gmail_address:
            data["active_gmail_address"] = None
        save_user_data(user_id, data, username)
        return True
    return False


def get_user_domains(user_id, active_address, username=None):
    if not active_address:
        return []
    acc = load_user_data(user_id, username).get("gmail_accounts", {}).get(active_address, {})
    return acc.get("domains", [])


# =========================
# IMAP & EMAIL LOGIC
# =========================
def connect_to_imap(user_id, username=None):
    active_address = get_active_account(user_id, username)
    if not active_address:
        return None, "Admin belum mengatur akun Gmail utama."

    acc_data = load_user_data(user_id, username).get("gmail_accounts", {}).get(active_address)
    if not acc_data or not acc_data.get("password"):
        return None, "Password Gmail belum diatur admin."

    try:
        imap = imaplib.IMAP4_SSL("imap.gmail.com")
        imap.login(acc_data["address"], acc_data["password"])
        imap.select("INBOX")
        return imap, None
    except Exception as e:
        return None, f"Gagal login IMAP: {e}"


def decode_mime_text(value, fallback=""):
    try:
        parts = decode_header(value or fallback)
        return "".join([
            p.decode(enc or "utf-8", errors="replace") if isinstance(p, bytes) else p
            for p, enc in parts
        ])
    except Exception:
        return fallback


def get_latest_email(user_id, username=None, target_email=None):
    if not target_email:
        return {"error": "Masukkan alamat email target."}

    imap, error = connect_to_imap(user_id, username)
    if error:
        return {"error": error}

    try:
        data = load_user_data(user_id, username)
        last_uid = int(data.get("last_checked_uids", {}).get(target_email, 0) or 0)

        res, msgs = imap.uid("SEARCH", None, "TO", target_email)
        if res != "OK" or not msgs[0]:
            return {"info": f"Belum ada email masuk untuk {target_email}"}

        uids = msgs[0].split()
        new_uids = [u for u in uids if int(u) > last_uid]
        picked_uid = new_uids[-1] if new_uids else uids[-1]

        res, email_data = imap.uid("FETCH", picked_uid, "(RFC822)")
        if res != "OK" or not email_data or not email_data[0]:
            return {"error": "Gagal mengambil email dari server."}

        msg = email.message_from_bytes(email_data[0][1])

        subject = decode_mime_text(msg.get("Subject"), "No Subject")
        from_email = decode_mime_text(msg.get("From"), "Unknown")

        body = ""
        html_body = ""

        for part in msg.walk():
            if part.get_content_maintype() == "multipart":
                continue

            payload = part.get_payload(decode=True)
            if not payload:
                continue

            charset = part.get_content_charset() or "utf-8"
            try:
                text_part = payload.decode(charset, errors="replace")
            except Exception:
                text_part = payload.decode("utf-8", errors="replace")

            if part.get_content_type() == "text/plain" and not body:
                body = text_part
            elif part.get_content_type() == "text/html" and not html_body:
                html_body = text_part

        content = h.handle(html_body) if html_body else body

        data["last_checked_uids"][target_email] = picked_uid.decode()
        save_user_data(user_id, data, username)

        return {
            "subject": subject,
            "from": from_email,
            "body": content,
            "is_new": bool(new_uids),
        }

    except Exception as e:
        return {"error": str(e)}
    finally:
        try:
            imap.logout()
        except Exception:
            pass


# =========================
# ROUTES
# =========================
@app.route("/")
def index():
    return redirect(url_for("check_email"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("role") == "admin":
        return redirect(url_for("settings"))

    if request.method == "POST":
        if request.form.get("password") == ADMIN_PASSWORD:
            session["role"] = "admin"
            flash("Berhasil login sebagai Admin", "success")
            return redirect(url_for("settings"))
        else:
            flash("Password salah!", "error")

    content = """
    <div class="card" style="max-width: 420px; margin: 40px auto;">
      <h3 style="text-align:center; border:none; font-size:20px;">Admin Login</h3>
      <p class="muted text-sm" style="text-align:center; margin-bottom:20px;">
        Masukkan password untuk mengelola sistem.
      </p>
      <form method="post">
        <label>Password</label>
        <input type="password" name="password" required autofocus placeholder="••••••••">
        <button type="submit">Login</button>
      </form>
    </div>
    """
    return page("Login Admin", content)


@app.route("/logout")
def logout():
    session.pop("role", None)
    flash("Berhasil logout.", "success")
    return redirect(url_for("check_email"))


@app.route("/check-email", methods=["GET", "POST"])
def check_email():
    user_id, username = get_current_user()
    target_email = request.form.get("target_email", "").strip()

    result_html = ""
    if request.method == "POST" and target_email:
        res = get_latest_email(user_id, username, target_email)
        if "error" in res:
            result_html = f'<div class="alert error">{res["error"]}</div>'
        elif "info" in res:
            result_html = f'<div class="alert info">{res["info"]}</div>'
        else:
            badge = (
                '<span class="badge" style="background:#10b981; color:#fff;">Email Baru!</span>'
                if res.get("is_new")
                else '<span class="badge">Email Lama</span>'
            )
            result_html = f'''
            <div class="card mt-3">
              <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px; gap:10px; flex-wrap:wrap;">
                <h3 style="margin:0; border:none; padding:0;">Inbox</h3>
                {badge}
              </div>
              <p class="text-sm muted">Target: <span class="mono">{target_email}</span></p>
              <button class="copy-btn-small btn-outline" onclick="copyText('{target_email}')">Copy Email</button>
              <hr style="border-color:var(--border); margin:12px 0;">
              <p><strong>Dari:</strong> {res.get("from")}</p>
              <p><strong>Subjek:</strong> {res.get("subject")}</p>
              <div class="mt-3">
                <p class="text-sm muted mb-3">Pesan:</p>
                <pre>{res.get("body")}</pre>
              </div>
            </div>
            '''

    content = f'''
    <div class="card">
        <h3>Cek Email Manual</h3>
        <p class="text-sm muted mb-3">Masukkan alamat email spesifik yang ingin dicek inboxnya.</p>
        <form method="post" id="manual-check-form">
          <input id="target_email_manual" name="target_email" placeholder="contoh: nama@domain.com" value="{target_email}" required>
          <button type="submit" class="btn-outline">Cek Email Manual</button>
        </form>
        <p class="text-sm muted">Auto refresh inbox setiap 15 detik jika email terisi.</p>
    </div>
    {result_html}
    '''
    return page("Cek Inbox", content)


@app.route("/settings")
@admin_required
def settings():
    user_id, username = get_current_user()
    active = get_active_account(user_id)
    total_acc = len(get_all_accounts(user_id))
    total_dom = len(get_user_domains(user_id, active)) if active else 0

    content = f'''
    <div class="grid">
      <div class="card">
        <p class="muted text-sm">Akun Utama Aktif</p>
        <div class="stat">{active or '-'}</div>
        <a href="{url_for('accounts')}" class="text-sm" style="color:var(--primary);">Kelola Akun &rarr;</a>
      </div>
      <div class="card">
        <p class="muted text-sm">Total Akun Disimpan</p>
        <div class="stat">{total_acc}</div>
      </div>
      <div class="card">
        <p class="muted text-sm">Domain Aktif</p>
        <div class="stat">{total_dom}</div>
        <a href="{url_for('domains')}" class="text-sm" style="color:var(--primary);">Kelola Domain &rarr;</a>
      </div>
      <div class="card" style="border-color: var(--danger);">
        <p class="muted text-sm">Danger Zone</p>
        <p class="text-sm mb-3">Hapus semua data (Akun, Domain, Riwayat).</p>
        <a href="{url_for('reset_data')}" onclick="return confirm('Yakin reset semua data?')" class="btn btn-danger" style="text-align:center;">Reset Data Sistem</a>
      </div>
    </div>
    '''
    return page("Settings Dashboard", content)


@app.route("/accounts", methods=["GET", "POST"])
@admin_required
def accounts():
    user_id, username = get_current_user()

    if request.method == "POST":
        action = request.form.get("action")
        addr = request.form.get("address", "").strip().lower()

        if action == "add":
            if "@gmail.com" not in addr:
                flash("Format Gmail salah.", "error")
            else:
                is_new = addr not in get_all_accounts(user_id)
                set_account_data(user_id, addr, {"password": request.form.get("password", "").strip()})
                if is_new and len(get_all_accounts(user_id)) == 1:
                    set_user_setting(user_id, "active_gmail_address", addr)
                flash("Akun disimpan.", "success")

        elif action == "set_active":
            set_user_setting(user_id, "active_gmail_address", addr)
            flash(f"{addr} diset sebagai utama.", "success")

        elif action == "delete":
            delete_account_data(user_id, addr)
            flash("Akun dihapus.", "success")

        return redirect(url_for("accounts"))

    accs = get_all_accounts(user_id)
    active = get_active_account(user_id)

    rows = ""
    for a, d in accs.items():
        is_act = "Ya" if a == active else "-"
        rows += f'''
        <tr>
          <td>
            <span class="mono">{a}</span><br>
            <span class="text-sm muted">Aktif: {is_act}</span>
          </td>
          <td style="text-align:right;">
            <form method="post" style="display:inline;">
              <input type="hidden" name="action" value="set_active">
              <input type="hidden" name="address" value="{a}">
              <button class="btn-outline" style="padding:6px; font-size:12px; width:auto;">Jadikan Utama</button>
            </form>
            <form method="post" style="display:inline;" onsubmit="return confirm('Hapus?')">
              <input type="hidden" name="action" value="delete">
              <input type="hidden" name="address" value="{a}">
              <button class="btn-danger" style="padding:6px; font-size:12px; width:auto;">Hapus</button>
            </form>
          </td>
        </tr>
        '''

    content = f'''
    <div class="card mb-3">
      <h3>Tambah Akun Gmail</h3>
      <form method="post">
        <input type="hidden" name="action" value="add">
        <label>Alamat Gmail</label>
        <input name="address" placeholder="email@gmail.com" required>
        <label>App Password</label>
        <input type="password" name="password" placeholder="16 digit app password" required>
        <button type="submit">Simpan Akun</button>
      </form>
    </div>

    <div class="card table-responsive">
      <h3>Daftar Akun</h3>
      <table>
        <tbody>{rows or '<tr><td class="muted text-sm">Belum ada akun.</td></tr>'}</tbody>
      </table>
    </div>
    '''
    return page("Kelola Akun", content)


@app.route("/domains", methods=["GET", "POST"])
@admin_required
def domains():
    user_id, username = get_current_user()
    active = get_active_account(user_id)

    if not active:
        flash("Set akun Gmail utama dulu di menu Akun.", "error")
        return redirect(url_for("accounts"))

    if request.method == "POST":
        action = request.form.get("action")
        dom = request.form.get("domain", "").strip().lower().replace("@", "")
        doms = get_user_domains(user_id, active)

        if action == "add":
            if not dom:
                flash("Domain tidak boleh kosong.", "error")
            elif dom in doms:
                flash("Domain sudah ada.", "error")
            else:
                doms.append(dom)
                set_account_data(user_id, active, {"domains": doms})
                flash("Domain ditambah.", "success")

        elif action == "delete":
            if dom in doms:
                doms.remove(dom)
                set_account_data(user_id, active, {"domains": doms})
                flash("Domain dihapus.", "success")

        return redirect(url_for("domains"))

    rows = ""
    for d in get_user_domains(user_id, active):
        rows += f'''
        <tr>
          <td><span class="mono">{d}</span></td>
          <td style="text-align:right;">
            <form method="post">
              <input type="hidden" name="action" value="delete">
              <input type="hidden" name="domain" value="{d}">
              <button class="btn-danger" style="padding:6px 12px; width:auto; font-size:12px;">Hapus</button>
            </form>
          </td>
        </tr>
        '''

    content = f'''
    <div class="alert info">Akun Utama: <strong>{active}</strong></div>

    <div class="grid">
      <div class="card">
        <h3>Tambah Domain</h3>
        <form method="post">
          <input type="hidden" name="action" value="add">
          <input name="domain" placeholder="domain.com" required>
          <button type="submit">Tambah</button>
        </form>
      </div>

      <div class="card table-responsive">
        <h3>List Domain</h3>
        <table>
          <tbody>{rows or '<tr><td class="muted">Kosong</td></tr>'}</tbody>
        </table>
      </div>
    </div>
    '''
    return page("Kelola Domain", content)


@app.route("/email-tools", methods=["GET", "POST"])
@admin_required
def email_tools():
    user_id, username = get_current_user()
    active = get_active_account(user_id)

    last_generated = get_user_setting(user_id, "last_generated_email") or "-"
    options_domains = ""

    if active:
        doms = get_user_domains(user_id, active)
        options_domains = "".join([f'<option value="{d}">{d}</option>' for d in doms])
    else:
        doms = []
        options_domains = '<option value="">Pilih akun Gmail aktif dulu</option>'

    target_email_to_check = session.pop("email_to_auto_check", "")
    result_html = ""

    if request.method == "POST":
        action = request.form.get("action")

        if action == "generate_email":
            if not active:
                flash("Set akun Gmail utama dulu.", "error")
                return redirect(url_for("email_tools"))

            if not doms:
                flash("Tambah domain dulu.", "error")
                return redirect(url_for("email_tools"))

            dom = request.form.get("domain_for_generation")
            if dom in doms:
                username_part = fake.user_name() + str(random.randint(10, 99))
                new_email = f"{re.sub(r'[^a-z0-9]', '', username_part.lower())}@{dom}"
                set_user_setting(user_id, "last_generated_email", new_email)
                flash(f"Email random berhasil dibuat: {new_email}. Otomatis cek inbox...", "success")
                session["email_to_auto_check"] = new_email
            else:
                flash("Domain tidak valid.", "error")

            return redirect(url_for("email_tools"))

        elif action == "check_manual":
            target_email_to_check = request.form.get("target_email", "").strip()
            session["last_checked_email_admin"] = target_email_to_check

    if target_email_to_check:
        res = get_latest_email(user_id, username, target_email_to_check)
        if "error" in res:
            result_html = f'<div class="alert error">{res["error"]}</div>'
        elif "info" in res:
            result_html = f'<div class="alert info">{res["info"]}</div>'
        else:
            badge = (
                '<span class="badge" style="background:#10b981; color:#fff;">Email Baru!</span>'
                if res.get("is_new")
                else '<span class="badge">Email Lama</span>'
            )
            result_html = f'''
            <div class="card mt-3">
              <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px; gap:10px; flex-wrap:wrap;">
                <h3 style="margin:0; border:none; padding:0;">Inbox</h3>
                {badge}
              </div>
              <p class="text-sm muted">Target: <span class="mono">{target_email_to_check}</span></p>
              <button class="copy-btn-small btn-outline" onclick="copyText('{target_email_to_check}')">Copy Email</button>
              <hr style="border-color:var(--border); margin:12px 0;">
              <p><strong>Dari:</strong> {res.get("from")}</p>
              <p><strong>Subjek:</strong> {res.get("subject")}</p>
              <div class="mt-3">
                <p class="text-sm muted mb-3">Pesan:</p>
                <pre>{res.get("body')}</pre>
              </div>
            </div>
            '''
        prefill_email = target_email_to_check
    else:
        prefill_email = session.get("last_checked_email_admin", "")

    content = f'''
    <div class="alert info">Akun Utama: <strong>{active or 'Belum diset'}</strong></div>

    <div class="grid">
      <div class="card">
        <h3>Buat Email Random</h3>
        <p class="text-sm muted mb-3">Email yang dibuat akan menjadi referensi untuk user umum.</p>
        <p class="text-sm muted">Domain yang tersedia:</p>
        <div style="background:rgba(0,0,0,0.2); padding:10px; border-radius:8px; margin-bottom:16px;">
          <span class="mono" style="background:transparent; padding:0;">{', '.join(doms) if doms else 'Belum ada domain'}</span>
        </div>

        <form method="post">
          <input type="hidden" name="action" value="generate_email">
          <label>Pilih Domain</label>
          <select name="domain_for_generation">
            {options_domains if doms else '<option value="">Belum ada domain</option>'}
          </select>
          <button type="submit" {"disabled" if not doms else ""}>Generate Email Baru</button>
        </form>

        <div class="card mt-3" style="border-color:var(--primary); background:rgba(59,130,246,0.1);">
          <p class="text-sm muted">Email Terakhir Dibuat:</p>
          <div class="stat mono" style="font-size:20px;">{last_generated}</div>
          <button class="mt-3" onclick="copyText('{last_generated}')">Copy Email</button>
        </div>
      </div>

      <div class="card">
        <h3>Cek Email Manual</h3>
        <p class="text-sm muted mb-3">Masukkan alamat email spesifik yang ingin dicek inboxnya.</p>
        <form method="post" id="manual-check-form">
          <input type="hidden" name="action" value="check_manual">
          <input id="target_email_manual" name="target_email" placeholder="contoh: nama@domain.com" value="{prefill_email}" required>
          <button type="submit" class="btn-outline">Cek Email Manual</button>
        </form>
        <p class="text-sm muted">Auto refresh inbox setiap 15 detik jika email terisi.</p>
      </div>
    </div>

    {result_html}
    '''
    return page("Email Tools", content)


@app.route("/reset-data")
@admin_required
def reset_data():
    try:
        folder = get_user_folder("webuser")
        if os.path.exists(folder):
            shutil.rmtree(folder)
        flash("Sistem berhasil direset bersih.", "success")
    except Exception as e:
        flash(f"Gagal: {e}", "error")
    return redirect(url_for("settings"))


# Ensure base folder exists
os.makedirs(USERS_FOLDER, exist_ok=True)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)