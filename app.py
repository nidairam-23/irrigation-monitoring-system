from flask import Flask, jsonify, render_template, request, send_file
import random, sqlite3, csv,io
from datetime import datetime
import webbrowser
import threading


app = Flask(__name__)
# GLOBAL VARIABLES
pump_status = "OFF"
mode = "AUTO"
logs = []

moisture = 50
temperature = 28
tank_level = 80

# DATABASE SETUP
def init_db():
    conn = sqlite3.connect("irrigation.db")
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT,
                    moisture INTEGER,
                    temperature INTEGER,
                    tank_level INTEGER,
                    weather TEXT,
                    pump_status TEXT,
                    mode TEXT
                )''')
    conn.commit()
    conn.close()

def save_to_db(moisture, temperature, tank_level, weather, pump_status, mode):
    conn = sqlite3.connect("irrigation.db")
    c = conn.cursor()
    c.execute("INSERT INTO logs (timestamp, moisture, temperature, tank_level, weather, pump_status, mode) VALUES (?, ?, ?, ?, ?, ?, ?)",
              (datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
               moisture, temperature, tank_level, weather, pump_status, mode))
    conn.commit()
    conn.close()

def add_log(msg):
    logs.append(msg)
    if len(logs) > 5:
        logs.pop(0)

# ROUTES
@app.route('/')
def home():
    return render_template('index.html')

@app.route('/data')
def get_data():
    global pump_status, mode, moisture, temperature, tank_level

    # Simulate sensor changes
    moisture += random.randint(-3, 3)
    temperature += random.randint(-1, 1)
    tank_level += random.randint(-1, 1)

    # Keep values in range
    moisture = max(10, min(90, moisture))
    temperature = max(15, min(40, temperature))
    tank_level = max(10, min(100, tank_level))
    weather = random.choice(["Sunny", "Rainy", "Cloudy", "Humid"])

    # Auto mode logic
    if mode == "AUTO":
        if moisture < 40 and tank_level > 30:
            pump_status = "ON"
            moisture += 5
            add_log("Auto: Moisture low — Pump ON")
        else:
            pump_status = "OFF"
            add_log("Auto: Moisture OK — Pump OFF")

    save_to_db(moisture, temperature, tank_level, weather, pump_status, mode)

    return jsonify({
        "moisture": moisture,
        "temperature": temperature,
        "tank_level": tank_level,
        "weather": weather,
        "pump_status": pump_status,
        "mode": mode,
        "logs": logs
    })

@app.route('/mode', methods=['POST'])
def change_mode():
    global mode
    mode = request.json.get('mode', 'AUTO')
    add_log(f"Mode changed to {mode}")
    return jsonify({"mode": mode})

@app.route('/control', methods=['POST'])
def manual_control():
    global pump_status, mode
    if mode == "MANUAL":
        status = request.json.get('status')
        pump_status = status
        add_log(f"Manual: Pump {status}")
    else:
        add_log("Ignored manual command (Auto mode)")
    return jsonify({"pump_status": pump_status})

# HISTORY PAGE
@app.route('/history')
def history():
    conn = sqlite3.connect("irrigation.db")
    c = conn.cursor()
    c.execute("SELECT * FROM logs ORDER BY id DESC LIMIT 100")
    rows = c.fetchall()
    conn.close()
    return render_template('history.html', logs=rows)
#DOWNLOAD CSV
@app.route('/download')
def download_csv():
    conn = sqlite3.connect("irrigation.db")
    c = conn.cursor()
    c.execute("SELECT * FROM logs ORDER BY id")
    rows = c.fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "Timestamp", "Moisture", "Temperature", "Tank Level", "Weather", "Pump Status", "Mode"])
    writer.writerows(rows)
    output.seek(0)

    return send_file(io.BytesIO(output.getvalue().encode('utf-8')),
                     mimetype='text/csv',
                     as_attachment=True,
                     download_name=f"irrigation_logs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")

# MAIN
if __name__ == '__main__':
    init_db()
    def open_browser():
     webbrowser.open("http://127.0.0.1:5000/")
     threading.Timer(1,open_browser).start()
    app.run(debug=True, use_reloader=False)
