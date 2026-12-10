"""De-centralized Blood Bank Management System.

A small web app built with Python's standard library (http.server) and SQLite.
Donors register with their city and blood group, each city keeps its own blood
stock, and anyone can search a city for available blood and matching donors.
"""

import os
import sqlite3
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("BLOOD_BANK_DB", os.path.join(BASE_DIR, "bloodbank.db"))
SCHEMA_PATH = os.path.join(BASE_DIR, "schema.sql")
STATIC_DIR = os.path.join(BASE_DIR, "static")
BLOOD_GROUPS = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]


# ---------- database helpers ----------

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_connection()
    try:
        with open(SCHEMA_PATH, encoding="utf-8") as f:
            conn.executescript(f.read())
        conn.commit()
    finally:
        conn.close()


def run_query(sql, params=()):
    conn = get_connection()
    try:
        rows = conn.execute(sql, params).fetchall()
        return rows
    finally:
        conn.close()


def run_write(sql, params=()):
    conn = get_connection()
    try:
        conn.execute(sql, params)
        conn.commit()
    finally:
        conn.close()


# ---------- validation ----------

def validate_donor(form):
    """Return (cleaned_data, error_message)."""
    name = form.get("full_name", "").strip()
    age_text = form.get("age", "").strip()
    blood_group = form.get("blood_group", "").strip()
    phone = form.get("phone", "").strip()
    city = form.get("city", "").strip()

    if not name:
        return None, "Please enter your full name."
    if not age_text.isdigit() or not (18 <= int(age_text) <= 65):
        return None, "Age must be between 18 and 65."
    if blood_group not in BLOOD_GROUPS:
        return None, "Please choose a valid blood group."
    if not (phone.isdigit() and len(phone) == 10):
        return None, "Phone number must be exactly 10 digits."
    if not city:
        return None, "Please enter your city."

    return {
        "full_name": name,
        "age": int(age_text),
        "blood_group": blood_group,
        "phone": phone,
        "city": city,
    }, None


def validate_stock(form):
    """Return (cleaned_data, error_message)."""
    city = form.get("city", "").strip()
    blood_group = form.get("blood_group", "").strip()
    units_text = form.get("units", "").strip()

    if not city:
        return None, "Please enter a city."
    if blood_group not in BLOOD_GROUPS:
        return None, "Please choose a valid blood group."
    if not units_text.isdigit():
        return None, "Units must be a whole number, 0 or more."

    return {"city": city, "blood_group": blood_group, "units": int(units_text)}, None


# ---------- HTML helpers ----------

NAV_LINKS = [
    ("/", "Home"),
    ("/register", "Register donor"),
    ("/donors", "Donors"),
    ("/stock", "Blood stock"),
    ("/search", "Search"),
]


def group_options(selected=""):
    options = []
    for group in BLOOD_GROUPS:
        marker = " selected" if group == selected else ""
        options.append(f'<option value="{group}"{marker}>{group}</option>')
    return "".join(options)


def page(title, content, message=""):
    nav = "".join(f'<a href="{href}">{label}</a>' for href, label in NAV_LINKS)
    notice = f'<p class="notice">{escape(message)}</p>' if message else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)} - Blood Bank</title>
  <link rel="stylesheet" href="/static/style.css">
</head>
<body>
  <header>
    <h1>Blood Bank Management</h1>
    <nav>{nav}</nav>
  </header>
  <main>
    <h2>{escape(title)}</h2>
    {notice}
    {content}
  </main>
</body>
</html>"""


def error_box(message):
    return f'<p class="error">{escape(message)}</p>' if message else ""


# ---------- page builders ----------

def home_page():
    content = """
    <p>This app connects blood donors with people who need blood in their city.</p>
    <ul>
      <li><a href="/register">Register as a donor</a></li>
      <li><a href="/stock">Update blood stock for a city</a></li>
      <li><a href="/search">Search a city for blood and donors</a></li>
    </ul>
    """
    return page("Home", content)


def register_form(error="", values=None):
    values = values or {}
    content = f"""
    {error_box(error)}
    <form method="post" action="/register" class="form">
      <label>Full name
        <input type="text" name="full_name" value="{escape(values.get('full_name', ''))}" required>
      </label>
      <label>Age
        <input type="number" name="age" min="18" max="65" value="{escape(values.get('age', ''))}" required>
      </label>
      <label>Blood group
        <select name="blood_group" required>
          <option value="">Select</option>
          {group_options(values.get('blood_group', ''))}
        </select>
      </label>
      <label>Phone (10 digits)
        <input type="tel" name="phone" pattern="[0-9]{{10}}" value="{escape(values.get('phone', ''))}" required>
      </label>
      <label>City
        <input type="text" name="city" value="{escape(values.get('city', ''))}" required>
      </label>
      <button type="submit">Register</button>
    </form>
    """
    return page("Register as a donor", content)


def donors_page():
    rows = run_query(
        "SELECT full_name, age, blood_group, phone, city FROM donors ORDER BY id DESC"
    )
    if not rows:
        body = "<p>No donors registered yet.</p>"
    else:
        body = donor_table(rows)
    return page("Registered donors", body)


def donor_table(rows):
    lines = ['<table><thead><tr><th>Name</th><th>Age</th><th>Blood group</th>'
             '<th>City</th><th>Phone</th></tr></thead><tbody>']
    for r in rows:
        lines.append(
            f"<tr><td>{escape(r['full_name'])}</td><td>{r['age']}</td>"
            f"<td>{escape(r['blood_group'])}</td><td>{escape(r['city'])}</td>"
            f"<td>{escape(r['phone'])}</td></tr>"
        )
    lines.append("</tbody></table>")
    return "".join(lines)


def stock_page(error=""):
    rows = run_query(
        "SELECT city, blood_group, units FROM blood_stock ORDER BY city, blood_group"
    )
    if rows:
        table_lines = ['<table><thead><tr><th>City</th><th>Blood group</th>'
                       '<th>Units available</th></tr></thead><tbody>']
        for r in rows:
            table_lines.append(
                f"<tr><td>{escape(r['city'])}</td><td>{escape(r['blood_group'])}</td>"
                f"<td>{r['units']}</td></tr>"
            )
        table_lines.append("</tbody></table>")
        table = "".join(table_lines)
    else:
        table = "<p>No stock recorded yet.</p>"

    content = f"""
    {error_box(error)}
    <form method="post" action="/stock" class="form">
      <label>City
        <input type="text" name="city" required>
      </label>
      <label>Blood group
        <select name="blood_group" required>
          <option value="">Select</option>
          {group_options()}
        </select>
      </label>
      <label>Units available
        <input type="number" name="units" min="0" required>
      </label>
      <button type="submit">Save stock</button>
    </form>
    <h3>Current stock</h3>
    {table}
    """
    return page("Blood stock", content)


def search_page(city="", blood_group=""):
    form = f"""
    <form method="get" action="/search" class="form">
      <label>City
        <input type="text" name="city" value="{escape(city)}" required>
      </label>
      <label>Blood group
        <select name="blood_group" required>
          <option value="">Select</option>
          {group_options(blood_group)}
        </select>
      </label>
      <button type="submit">Search</button>
    </form>
    """

    results = ""
    if city and blood_group:
        stock = run_query(
            "SELECT units FROM blood_stock WHERE city = ? AND blood_group = ?",
            (city, blood_group),
        )
        units = stock[0]["units"] if stock else 0
        donors = run_query(
            "SELECT full_name, age, blood_group, phone, city FROM donors "
            "WHERE city = ? AND blood_group = ? ORDER BY id DESC",
            (city, blood_group),
        )
        availability = (
            f"<p><strong>{units}</strong> unit(s) of {escape(blood_group)} "
            f"available in {escape(city)}.</p>"
        )
        if donors:
            donor_section = "<h3>Matching donors</h3>" + donor_table(donors)
        else:
            donor_section = "<p>No matching donors registered in this city.</p>"
        results = availability + donor_section

    return page("Search for blood", form + results)


# ---------- HTTP handler ----------

class BloodBankHandler(BaseHTTPRequestHandler):
    def send_html(self, body, status=200):
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def redirect(self, location):
        self.send_response(303)
        self.send_header("Location", location)
        self.end_headers()

    def serve_static(self, path):
        relative = path[len("/static/"):]
        full_path = os.path.normpath(os.path.join(STATIC_DIR, relative))
        if not full_path.startswith(STATIC_DIR + os.sep) or not os.path.isfile(full_path):
            self.send_html(page("Not found", "<p>File not found.</p>"), status=404)
            return
        content_type = "text/css" if full_path.endswith(".css") else "application/octet-stream"
        with open(full_path, "rb") as f:
            data = f.read()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def read_form(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length).decode("utf-8")
        parsed = parse_qs(body, keep_blank_values=True)
        return {key: values[0] for key, values in parsed.items()}

    def do_GET(self):
        url = urlparse(self.path)
        path = url.path
        query = {key: values[0] for key, values in parse_qs(url.query).items()}

        if path.startswith("/static/"):
            self.serve_static(path)
        elif path == "/":
            self.send_html(home_page())
        elif path == "/register":
            self.send_html(register_form())
        elif path == "/donors":
            self.send_html(donors_page())
        elif path == "/stock":
            self.send_html(stock_page())
        elif path == "/search":
            self.send_html(search_page(query.get("city", "").strip(), query.get("blood_group", "")))
        else:
            self.send_html(page("Not found", "<p>Page not found.</p>"), status=404)

    def do_POST(self):
        path = urlparse(self.path).path
        form = self.read_form()

        if path == "/register":
            data, error = validate_donor(form)
            if error:
                self.send_html(register_form(error=error, values=form), status=400)
                return
            run_write(
                "INSERT INTO donors (full_name, age, blood_group, phone, city) VALUES (?, ?, ?, ?, ?)",
                (data["full_name"], data["age"], data["blood_group"], data["phone"], data["city"]),
            )
            self.redirect("/donors")

        elif path == "/stock":
            data, error = validate_stock(form)
            if error:
                self.send_html(stock_page(error=error), status=400)
                return
            run_write(
                "INSERT INTO blood_stock (city, blood_group, units) VALUES (?, ?, ?) "
                "ON CONFLICT(city, blood_group) DO UPDATE SET units = excluded.units, "
                "updated_at = CURRENT_TIMESTAMP",
                (data["city"], data["blood_group"], data["units"]),
            )
            self.redirect("/stock")

        else:
            self.send_html(page("Not found", "<p>Page not found.</p>"), status=404)

    def log_message(self, format, *args):
        # Keep the console quiet; uncomment the next line to see every request.
        # super().log_message(format, *args)
        pass


def main():
    init_db()
    port = int(os.environ.get("PORT", "8000"))
    server = HTTPServer(("127.0.0.1", port), BloodBankHandler)
    print(f"Blood Bank app running at http://127.0.0.1:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
