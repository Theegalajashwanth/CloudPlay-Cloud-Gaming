import os, sqlite3, threading, time, random
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from werkzeug.security import generate_password_hash, check_password_hash

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, "cloudplay.db")
app = Flask(__name__)
app.secret_key = os.environ.get("CLOUDPLAY_SECRET", "change-this-secret-for-real-deployment")

# This student prototype simulates a fleet of local game-server instances.
lock = threading.RLock()
servers = {}
player_sessions = {}
events = []
next_server = 1
MAX_PLAYERS_PER_SERVER = 10
MIN_SERVERS, MAX_SERVERS = 2, 8
last_scale = 0

def db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL)""")

def log(message):
    events.insert(0, {"time": datetime.now().strftime("%H:%M:%S"), "message": message})
    del events[30:]

def add_server():
    global next_server
    sid = f"server-{next_server}"
    next_server += 1
    servers[sid] = {"id": sid, "status": "Online", "players": 0,
                    "cpu": round(random.uniform(8, 20), 1),
                    "ram": round(random.uniform(20, 40), 1),
                    "latency": random.randint(20, 65), "created": time.time()}
    log(f"{sid} started and is ready")
    return sid

def ensure_servers():
    while len(servers) < MIN_SERVERS:
        add_server()

def healthy_servers():
    return [s for s in servers.values() if s["status"] == "Online"]

def monitor_loop():
    while True:
        with lock:
            for s in servers.values():
                if s["status"] == "Online":
                    load = s["players"] / MAX_PLAYERS_PER_SERVER
                    s["cpu"] = round(min(98, max(5, 12 + load*72 + random.uniform(-5, 5))), 1)
                    s["ram"] = round(min(95, max(15, 25 + load*55 + random.uniform(-3, 3))), 1)
                    s["latency"] = max(15, int(25 + load*90 + random.uniform(-8, 12)))
            ensure_servers()
            online = healthy_servers()
            total_players = sum(s["players"] for s in online)
            if online and (total_players / (len(online)*MAX_PLAYERS_PER_SERVER)) > 0.70 and len(servers) < MAX_SERVERS:
                if time.time() - last_scale > 5:
                    add_server()
                    globals()["last_scale"] = time.time()
            elif len(servers) > MIN_SERVERS and online:
                idle = [s for s in online if s["players"] == 0]
                if idle and total_players / (len(online)*MAX_PLAYERS_PER_SERVER) < 0.30:
                    sid = idle[-1]["id"]
                    del servers[sid]
                    log(f"{sid} stopped because demand is low")
        time.sleep(2)

def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapped

@app.route("/")
def home():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return render_template("landing.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if len(username) < 3 or len(password) < 6:
            flash("Username must be 3+ characters and password 6+ characters.", "error")
        else:
            try:
                with db() as con:
                    cur = con.execute("INSERT INTO users(username,password_hash,created_at) VALUES(?,?,?)",
                        (username, generate_password_hash(password), datetime.now().isoformat(timespec="seconds")))
                    session["user_id"], session["username"] = cur.lastrowid, username
                return redirect(url_for("dashboard"))
            except sqlite3.IntegrityError:
                flash("That username is already registered.", "error")
    return render_template("auth.html", mode="Register")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username, password = request.form.get("username", "").strip(), request.form.get("password", "")
        with db() as con:
            user = con.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session["user_id"], session["username"] = user["id"], user["username"]
            return redirect(url_for("dashboard"))
        flash("Incorrect username or password.", "error")
    return render_template("auth.html", mode="Login")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

@app.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html", username=session["username"])

@app.route("/api/status")
@login_required
def api_status():
    with lock:
        online = healthy_servers()
        return jsonify({
            "servers": list(servers.values()),
            "active_players": sum(s["players"] for s in online),
            "online_servers": len(online),
            "total_servers": len(servers),
            "capacity": len(online)*MAX_PLAYERS_PER_SERVER,
            "events": events[:10]
        })

@app.route("/api/join", methods=["POST"])
@login_required
def join_game():
    username = session["username"]
    with lock:
        if username in player_sessions:
            return jsonify({"ok": True, "message": "You already have an active session.", "server": player_sessions[username]})
        candidates = [s for s in healthy_servers() if s["players"] < MAX_PLAYERS_PER_SERVER]
        if not candidates:
            if len(servers) < MAX_SERVERS:
                add_server()
                candidates = healthy_servers()
            else:
                return jsonify({"ok": False, "message": "All game servers are full. Please try again."}), 503
        # Lower weighted score is better: CPU, RAM, player count and latency.
        chosen = min(candidates, key=lambda s: .4*s["cpu"] + .1*s["ram"] +
                     .4*(s["players"]/MAX_PLAYERS_PER_SERVER*100) + .1*s["latency"])
        chosen["players"] += 1
        player_sessions[username] = chosen["id"]
        log(f"{username} assigned to {chosen['id']} by load balancer")
        return jsonify({"ok": True, "server": chosen["id"], "message": f"Connected to {chosen['id']}."})

@app.route("/api/leave", methods=["POST"])
@login_required
def leave_game():
    username = session["username"]
    with lock:
        sid = player_sessions.pop(username, None)
        if sid and sid in servers:
            servers[sid]["players"] = max(0, servers[sid]["players"] - 1)
            log(f"{username} left {sid}")
    return jsonify({"ok": True, "message": "Game session ended."})

@app.route("/api/simulate", methods=["POST"])
@login_required
def simulate():
    if session["username"] != "admin":
        return jsonify({"ok": False, "message": "Admin account required."}), 403
    count = min(30, max(1, int(request.json.get("count", 5))))
    with lock:
        for i in range(count):
            candidates = [s for s in healthy_servers() if s["players"] < MAX_PLAYERS_PER_SERVER]
            if not candidates and len(servers) < MAX_SERVERS:
                add_server()
                candidates = healthy_servers()
            if not candidates:
                break
            chosen = min(candidates, key=lambda s: s["players"])
            chosen["players"] += 1
        log(f"Traffic simulator added up to {count} demo players")
    return jsonify({"ok": True, "message": f"Traffic simulation added up to {count} players."})

@app.route("/api/crash", methods=["POST"])
@login_required
def crash_server():
    if session["username"] != "admin":
        return jsonify({"ok": False, "message": "Admin account required."}), 403
    sid = request.json.get("server_id")
    with lock:
        if sid not in servers:
            return jsonify({"ok": False, "message": "Server not found."}), 404
        affected = [name for name, server_id in player_sessions.items() if server_id == sid]
        del servers[sid]
        for name in affected:
            player_sessions.pop(name, None)
        log(f"{sid} failed; {len(affected)} session(s) were disconnected and can reconnect")
        ensure_servers()
    return jsonify({"ok": True, "message": f"{sid} stopped. Affected users can reconnect to another server."})

@app.route("/api/reset", methods=["POST"])
@login_required
def reset_demo():
    if session["username"] != "admin":
        return jsonify({"ok": False, "message": "Admin account required."}), 403
    with lock:
        servers.clear()
        player_sessions.clear()
        ensure_servers()
        log("Demo environment reset")
    return jsonify({"ok": True, "message": "Demo reset completed."})

if __name__ == "__main__":
    init_db()
    ensure_servers()
    threading.Thread(target=monitor_loop, daemon=True).start()
    app.run(host="127.0.0.1", port=5000, debug=True, use_reloader=False)
