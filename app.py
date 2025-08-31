from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from datetime import datetime, timedelta
import os


app = Flask(__name__)
app.secret_key = 'PURS_SECRET'

EQUIPMENT_DICT = {
    'F92EEB2B': 'Skije1',
    'E713CC26': 'Skije2',
    '1AF132F':  'Skije3',
    'C44D7D1E': 'Pancerice1',
    'B41C391E': 'Pancerice2',
    'DCC67452': 'Pancerice3',
    'F6FC7611': 'Štapovi1',
    'A4E9911E': 'Štapovi2',
    'FA22FB2E': 'Štapovi3'
}

DATA_FOLDER = 'data'
EQUIPMENT_FILE = os.path.join(DATA_FOLDER, 'equipment.txt')
RESERVATION_FILE = os.path.join(DATA_FOLDER, 'reservations.txt')

def load_equipment():
    equipment = []
    with open(EQUIPMENT_FILE, 'r', encoding='utf-8') as f:
        for line in f:
            rfid, name = line.strip().split(',')

            reservations = []
            if os.path.exists(RESERVATION_FILE):
                with open(RESERVATION_FILE, 'r', encoding='utf-8') as res_file:
                    for res_line in res_file:
                        parts = res_line.strip().split(',')
                        
                        #format: rfid,start,end,res_id
                        if len(parts) == 4:
                            r, start, end, res_id = parts
                            if r == rfid:
                                reservations.append({
                                    'id': int(res_id),
                                    'start': start,
                                    'end': end
                                })
                        
                        
                        

            equipment.append({
                'rfid': rfid,
                'name': name,
                'reservations': reservations
            })
    return equipment


def get_next_reservation_id(rfid):
    max_id = 0
    if os.path.exists(RESERVATION_FILE):
        with open(RESERVATION_FILE, 'r', encoding='utf-8') as f:
            for line in f:
                parts = line.strip().split(',')
                if len(parts) == 4:
                    existing_rfid, _, _, res_id = parts
                    if existing_rfid == rfid:
                        max_id = max(max_id, int(res_id))
    return max_id + 1

def add_reservation(rfid, date):
    with open(RESERVATION_FILE, 'a', encoding='utf-8') as f:
        f.write(f"{rfid},{date}\n")

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        if request.form['username'] == 'PURS' and request.form['password'] == 'PURS1234':
            session['user'] = 'admin'
            return redirect(url_for('index'))
        else:
            return render_template('login.html', error="Invalid credentials")
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

def login_required(f):
    def wrapper(*args, **kwargs):
        if 'user' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    wrapper.__name__ = f.__name__
    return wrapper

@app.route('/')
@login_required
def index():
    return render_template('equipment.html', equipment=load_equipment())

@app.route('/rfid', methods=['POST'])
def rfid_post():
    data = request.json
    with open('latest_rfid.txt', 'w') as f:
        f.write(data['rfid'])
    return jsonify({"status": "received"})

@app.route('/rfid-check')
@login_required
def rfid_check():
    try:
        with open('latest_rfid.txt', 'r') as f:
            rfid = f.read().strip()
        open('latest_rfid.txt', 'w').close()
        return jsonify({'rfid': rfid})
    except FileNotFoundError:
        return jsonify({'rfid': ''})

@app.route('/reserve/<rfid>', methods=['GET', 'POST'])
@login_required
def reserve(rfid):
    equipment_name = EQUIPMENT_DICT.get(rfid, "Unknown")

    if request.method == 'POST':
        start_date = datetime.strptime(request.form['start'], '%Y-%m-%d')
        end_date = datetime.strptime(request.form['end'], '%Y-%m-%d')
        # Provjeri ispravnost datuma
        if start_date > end_date:
         return render_template(
            'wrongdate.html',
            name=equipment_name,
            start=start_date.date(),
            end=end_date.date()
         )
        # Provjera konflikta
        if os.path.exists(RESERVATION_FILE):
            with open(RESERVATION_FILE, 'r', encoding='utf-8') as f:
                for line in f:
                    existing_rfid, existing_start, existing_end, _ = line.strip().split(',')
                    if existing_rfid == rfid:
                        existing_start = datetime.strptime(existing_start, '%Y-%m-%d')
                        existing_end = datetime.strptime(existing_end, '%Y-%m-%d')
                        
                        if not (end_date < existing_start or start_date > existing_end):
                            return render_template(
                                'notavailable.html',
                                name=equipment_name,
                                start=start_date.date(),
                                end=end_date.date()
                            )

        new_res_id = get_next_reservation_id(rfid)

        with open(RESERVATION_FILE, 'a', encoding='utf-8') as f:
            f.write(f'{rfid},{start_date.date()},{end_date.date()},{new_res_id}\n')

        return render_template(
            'success.html',
            name=equipment_name,
            start=start_date.date(),
            end=end_date.date(),
            res_id=new_res_id
        )

    return render_template('reserve.html', name=equipment_name, rfid=rfid)

@app.route('/delete_reservation/<rfid>/<int:res_id>', methods=['POST'])
@login_required
def delete_reservation(rfid, res_id):
    reservations = []

    if os.path.exists(RESERVATION_FILE):
        with open(RESERVATION_FILE, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                parts = line.split(',')
                r, s, e, i = parts
                reservations.append((r, s, e, int(i)))

    reservations = [res for res in reservations if not (res[0] == rfid and res[3] == res_id)]

    with open(RESERVATION_FILE, 'w', encoding='utf-8') as f:
        for r, s, e, i in reservations:
            f.write(f"{r},{s},{e},{i}\n")

    
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)