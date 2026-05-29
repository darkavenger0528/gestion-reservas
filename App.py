import os
import sqlite3
import hashlib
import secrets
import random
from datetime import datetime, timedelta
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

def enviar_correo_reserva(email_destino, nombre, vuelo_numero, aerolinea, origen, destino, fecha, hora_salida, pasajeros, total, codigo_reserva):
    message = Mail(
        from_email=SENDGRID_FROM,
        to_emails=email_destino,
    )
    message.template_id = SENDGRID_TEMPLATE_ID
    message.dynamic_template_data = {
        'nombre': nombre,
        'vuelo_numero': vuelo_numero,
        'aerolinea': aerolinea,
        'origen': origen,
        'destino': destino,
        'fecha': fecha,
        'hora_salida': hora_salida,
        'pasajeros': pasajeros,
        'total': total,
        'codigo_reserva': codigo_reserva
    }
    
    try:
        sg = SendGridAPIClient(SENDGRID_API_KEY)
        response = sg.send(message)
        print(f"Correo enviado exitosamente a {email_destino}")
        print(f"Status Code: {response.status_code}")
        return True
    except Exception as e:
        print(f"Error enviando correo: {e}")
        # Capturar más detalles del error
        if hasattr(e, 'body'):
            print(f"Error body: {e.body}")
        if hasattr(e, 'status_code'):
            print(f"Status code: {e.status_code}")
        if hasattr(e, 'headers'):
            print(f"Headers: {e.headers}")
        return False

# Configuración SendGrid
SENDGRID_API_KEY = os.environ.get("SENDGRID_API_KEY", "")
SENDGRID_FROM = os.environ.get("SENDGRID_FROM", "gestionreservas7@gmail.com")
SENDGRID_TEMPLATE_ID = os.environ.get("SENDGRID_TEMPLATE_ID", "d-bca1b628d69b4c1a9d59863c01e4046b")

app = Flask(__name__)
app.secret_key = 'TU_CLAVE_SECRETA_SUPERSEGURA'
app.permanent_session_lifetime = timedelta(minutes=15)
DATABASE = 'flights.db'

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def generate_reservation_code():
    return secrets.token_hex(3).upper()

def generate_confirmation_code():
    return secrets.token_hex(4).upper()

def format_price(price):
    return f"${price:,.0f} COP"

@app.template_filter('price_format')
def price_format_filter(price):
    return format_price(price)

@app.before_request
def before_request():
    session.permanent = True
    if 'user_id' in session:
        last = session.get('last_activity')
        now = datetime.now()
        if last:
            try:
                last_activity = datetime.strptime(last, '%Y-%m-%d %H:%M:%S.%f')
                if now - last_activity > app.permanent_session_lifetime:
                    session.clear()
                    flash('Sesión expirada por inactividad', 'warning')
                    return redirect(url_for('login'))
            except ValueError:
                pass
        session['last_activity'] = str(now)

def init_db():
    conn = get_db_connection()
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        phone TEXT,
        document_type TEXT,
        document_number TEXT
    );
    CREATE TABLE IF NOT EXISTS flights (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        flight_number TEXT UNIQUE,
        airline TEXT,
        origin TEXT,
        destination TEXT,
        departure_date TEXT,
        departure_time TEXT,
        arrival_date TEXT,
        arrival_time TEXT,
        price INTEGER,
        available_seats INTEGER,
        total_seats INTEGER,
        aircraft_type TEXT,
        status TEXT DEFAULT 'scheduled'
    );
    CREATE TABLE IF NOT EXISTS reservations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        flight_id INTEGER,
        reservation_code TEXT,
        passengers INTEGER,
        total_price INTEGER,
        expires_at TEXT,
        status TEXT DEFAULT 'reserved',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS purchases (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        reservation_id INTEGER,
        payment_method TEXT,
        card_number TEXT,
        confirmation_code TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)
    nacional_ciudades = [
        "Bogotá", "Medellín", "Cali", "Cartagena", "Barranquilla",
        "Bucaramanga", "Pereira", "Santa Marta", "Manizales", "Villavicencio"
    ]
    internacionales = [
        "Madrid", "Miami", "Cancún", "Santiago", "Panamá", "Buenos Aires",
        "Ciudad de México", "Lima", "Quito", "New York"
    ]
    aerolineas = ["GestiónAir", "GlobalFly", "LatinaJet", "SkyTours", "ColombusAir"]
    types = ["Airbus A320", "Boeing 737", "Boeing 787", "Embraer 190"]
    today = datetime.now().date()
    num_dias = 30

    print("Agregando vuelos fijos (mañana y tarde) para todas rutas y días.")

    for delta in range(num_dias):
        date = today + timedelta(days=delta)
        # Vuelos nacionales
        for origen in nacional_ciudades:
            for destino in nacional_ciudades:
                if origen == destino:
                    continue
                for hora, lleg in [("08:00", "10:00"), ("17:00", "19:00")]:
                    flight_number = f"{origen[:3].upper()}{destino[:3].upper()}{date.strftime('%Y%m%d')}{hora.replace(':','')}"
                    conn.execute('''INSERT OR IGNORE INTO flights
                    (flight_number, airline, origin, destination, departure_date, departure_time, arrival_date, arrival_time, price, available_seats, total_seats, aircraft_type, status)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                        (flight_number, random.choice(aerolineas), origen, destino,
                         date.strftime("%Y-%m-%d"), hora,
                         date.strftime("%Y-%m-%d"), lleg,
                         random.randint(100000, 300000),
                         160, 160, random.choice(types), "scheduled"))
        # Vuelos internacionales
        for origen in nacional_ciudades:
            for destino in internacionales:
                for hora, lleg in [("09:00", "16:00"), ("18:00", "01:00")]:
                    flight_number = f"{origen[:3].upper()}{destino[:3].upper()}{date.strftime('%Y%m%d')}{hora.replace(':','')}"
                    conn.execute('''INSERT OR IGNORE INTO flights
                    (flight_number, airline, origin, destination, departure_date, departure_time, arrival_date, arrival_time, price, available_seats, total_seats, aircraft_type, status)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                        (flight_number, random.choice(aerolineas), origen, destino,
                         date.strftime("%Y-%m-%d"), hora,
                         date.strftime("%Y-%m-%d"), lleg,
                         random.randint(450000, 2500000),
                         200, 200, random.choice(types), "scheduled"))
    print("Vuelos creados.")
    conn.commit()
    conn.close()

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        phone = request.form.get('phone', '')
        document_type = request.form.get('document_type', 'CC')
        document_number = request.form.get('document_number', '')
        if len(password) < 6:
            flash('La contraseña debe tener al menos 6 caracteres', 'error')
            return render_template('register.html')
        conn = get_db_connection()
        exists = conn.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
        if exists:
            conn.close()
            flash('El correo electrónico ya está registrado', 'error')
            return render_template('register.html')
        conn.execute('''INSERT INTO users (name, email, password, phone, document_type, document_number)
                        VALUES (?, ?, ?, ?, ?, ?)''',
                    (name, email, hash_password(password), phone, document_type, document_number))
        conn.commit()
        conn.close()
        flash('Registro exitoso. Ya puedes iniciar sesión', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
        conn.close()
        if user and user['password'] == hash_password(password):
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            session['user_email'] = user['email']
            flash(f'¡Bienvenido/a {user["name"]}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Correo o contraseña incorrectos', 'error')
            return render_template('login.html')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Has cerrado sesión correctamente', 'info')
    return redirect(url_for('index'))

@app.route('/')
def index():
    conn = get_db_connection()
    cities_origin = conn.execute('SELECT DISTINCT origin FROM flights ORDER BY origin').fetchall()
    cities_destination = conn.execute('SELECT DISTINCT destination FROM flights ORDER BY destination').fetchall()
    conn.close()
    return render_template('index.html',
                           cities_origin=cities_origin,
                           cities_destination=cities_destination)

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        flash('Debes iniciar sesión primero', 'warning')
        return redirect(url_for('login'))
    conn = get_db_connection()
    reservations_count = conn.execute('SELECT COUNT(*) as total FROM reservations WHERE user_id = ?', (session['user_id'],)).fetchone()['total']
    recent_reservations = conn.execute('''
        SELECT r.*, f.flight_number, f.airline, f.origin, f.destination,
               f.departure_date, f.departure_time
        FROM reservations r
        JOIN flights f ON r.flight_id = f.id
        WHERE r.user_id = ?
        ORDER BY r.created_at DESC
        LIMIT 3
    ''', (session['user_id'],)).fetchall()
    conn.close()
    return render_template('dashboard.html',
                           reservations_count=reservations_count,
                           recent_reservations=recent_reservations)

@app.route('/search', methods=['GET', 'POST'])
def search_flights():
    if 'user_id' not in session:
        flash('Debes iniciar sesión primero', 'warning')
        return redirect(url_for('login'))
    conn = get_db_connection()
    cities_origin = conn.execute('SELECT DISTINCT origin FROM flights ORDER BY origin').fetchall()
    cities_destination = conn.execute('SELECT DISTINCT destination FROM flights ORDER BY destination').fetchall()
    flights = []
    search_performed = False
    if request.method == 'POST':
        origin = request.form['origin']
        destination = request.form['destination']
        departure_date = request.form['departure_date']
        sort_by = request.form.get('sort_by', 'departure_time')
        search_performed = True
        query = '''
            SELECT * FROM flights
            WHERE origin = ? AND destination = ? AND departure_date = ?
            AND available_seats > 0 AND status = 'scheduled'
        '''
        if sort_by == 'price':
            query += ' ORDER BY price ASC'
        elif sort_by == 'departure_time':
            query += ' ORDER BY departure_time ASC'
        elif sort_by == 'airline':
            query += ' ORDER BY airline, departure_time ASC'
        flights = conn.execute(query, (origin, destination, departure_date)).fetchall()
        if not flights:
            flash('No se encontraron vuelos para los criterios seleccionados', 'info')
    conn.close()
    return render_template('search.html',
                           flights=flights,
                           cities_origin=cities_origin,
                           cities_destination=cities_destination,
                           search_performed=search_performed)

@app.route('/reserve/<int:flight_id>', methods=['GET', 'POST'])
def reserve_flight(flight_id):
    if 'user_id' not in session:
        flash('Debes iniciar sesión primero', 'warning')
        return redirect(url_for('login'))

    conn = get_db_connection()
    flight = conn.execute('SELECT * FROM flights WHERE id = ?', (flight_id,)).fetchone()
    if not flight or flight['available_seats'] <= 0:
        conn.close()
        flash('Vuelo no disponible para reserva', 'error')
        return redirect(url_for('search_flights'))

    if request.method == 'POST':
        passengers = int(request.form.get('passengers', 1))
        if passengers > flight['available_seats']:
            asientos = flight['available_seats']
            flash(f"Solo hay {asientos} asientos disponibles", 'error')
            conn.close()
            return render_template('reserve.html', flight=flight)

        reservation_code = generate_reservation_code()
        total_price = flight['price'] * passengers
        expires_at = datetime.now() + timedelta(hours=24)
        cursor = conn.execute('''
            INSERT INTO reservations (user_id, flight_id, reservation_code, passengers, total_price, expires_at)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (session['user_id'], flight_id, reservation_code, passengers, total_price, expires_at))
        reservation_id = cursor.lastrowid
        conn.execute('UPDATE flights SET available_seats = available_seats - ? WHERE id = ?', (passengers, flight_id))
        conn.commit()
        conn.close()

        # ENVÍO DE CORREO 
        data_to_send = {
            'nombre': session['user_name'],
            'vuelo_numero': flight['flight_number'],
            'aerolinea': flight['airline'],
            'origen': flight['origin'],
            'destino': flight['destination'],
            'fecha': flight['departure_date'],
            'hora_salida': flight['departure_time'],
            'pasajeros': str(passengers),
            'total': format_currency(total_price),
            'codigo_reserva': reservation_code
        }

        print(data_to_send)
        enviar_correo_reserva(
            email_destino=session['user_email'],
            nombre=data_to_send['nombre'],
            vuelo_numero=data_to_send['vuelo_numero'],
            aerolinea=data_to_send['aerolinea'],
            origen=data_to_send['origen'],
            destino=data_to_send['destino'],
            fecha=data_to_send['fecha'],
            hora_salida=data_to_send['hora_salida'],
            pasajeros=data_to_send['pasajeros'],
            total=data_to_send['total'],
            codigo_reserva=data_to_send['codigo_reserva']
        )


        return redirect(url_for('payment', reservation_id=reservation_id))

    # Si el método no es POST, simplemente muestra el formulario de reserva
    return render_template('reserve.html', flight=flight)

def format_currency(value):
    return f"${value:,.0f} COP" 

@app.route('/payment/<int:reservation_id>', methods=['GET', 'POST'])
def payment(reservation_id):
    session.pop('_flashes', None)
    if 'user_id' not in session:
        flash('Debes iniciar sesión primero', 'warning')
        return redirect(url_for('login'))

    conn = get_db_connection()
    reservation = conn.execute('''
        SELECT r.*, f.flight_number, f.airline, f.origin, f.destination,
            f.departure_date, f.departure_time, f.price
        FROM reservations r
        JOIN flights f ON r.flight_id = f.id
        WHERE r.id = ? AND r.user_id = ? AND r.status = 'reserved'
    ''', (reservation_id, session['user_id'])).fetchone()
    if not reservation:
        conn.close()
        flash('Reserva no válida o ya procesada', 'error')
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        card_number = request.form['card_number']
        card_holder = request.form['card_holder']
        expiry_date = request.form['expiry_date']
        cvv = request.form['cvv']
        confirmation_code = generate_confirmation_code()
        conn.execute('''
            INSERT INTO purchases (reservation_id, payment_method, card_number, confirmation_code)
            VALUES (?, ?, ?, ?)
        ''', (reservation_id, 'credit_card', card_number[-4:], confirmation_code))
        conn.execute('UPDATE reservations SET status = ? WHERE id = ?', ('purchased', reservation_id))
        conn.commit()
        conn.close()
        flash(f'¡Compra exitosa! Código de confirmación: {confirmation_code}', 'success')
        return redirect(url_for('purchase_success', confirmation_code=confirmation_code))
    conn.close()
    return render_template('payment.html', reservation=reservation)

@app.route('/purchase-success/<confirmation_code>')
def purchase_success(confirmation_code):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    conn = get_db_connection()
    purchase = conn.execute('''
        SELECT p.*, r.reservation_code, r.passengers, r.total_price,
               f.flight_number, f.airline, f.origin, f.destination,
               f.departure_date, f.departure_time
        FROM purchases p
        JOIN reservations r ON p.reservation_id = r.id
        JOIN flights f ON r.flight_id = f.id
        WHERE p.confirmation_code = ? AND r.user_id = ?
    ''', (confirmation_code, session['user_id'])).fetchone()
    conn.close()
    if not purchase:
        flash('Confirmación no encontrada', 'error')
        return redirect(url_for('dashboard'))
    flash('¡Pago procesado correctamente! Se realizó la compra y se generó tu código de confirmación.', 'success')
    return render_template('purchase_success.html', purchase=purchase)

@app.route('/reservations')
def my_reservations():
    if 'user_id' not in session:
        flash('Debes iniciar sesión primero', 'warning')
        return redirect(url_for('login'))
    conn = get_db_connection()
    reservations = conn.execute('''
        SELECT r.*, f.flight_number, f.airline, f.origin, f.destination,
               f.departure_date, f.departure_time, f.arrival_time, f.price
        FROM reservations r
        JOIN flights f ON r.flight_id = f.id
        WHERE r.user_id = ?
        ORDER BY r.created_at DESC
    ''', (session['user_id'],)).fetchall()
    conn.close()
    return render_template('reservations.html', reservations=reservations)

@app.route('/delete-reservation/<int:reservation_id>', methods=['POST'])
def delete_reservation(reservation_id):
    if 'user_id' not in session:
        flash('Debes iniciar sesión primero', 'warning')
        return redirect(url_for('login'))
    conn = get_db_connection()
    reserva = conn.execute(
        "SELECT flight_id, passengers FROM reservations WHERE id = ? AND user_id = ?",
        (reservation_id, session['user_id'])
    ).fetchone()
    if reserva:
        conn.execute("DELETE FROM reservations WHERE id = ? AND user_id = ?", (reservation_id, session["user_id"]))
        conn.execute("UPDATE flights SET available_seats = available_seats + ? WHERE id = ?",
                     (reserva["passengers"], reserva["flight_id"]))
        conn.commit()
        flash("Reserva eliminada correctamente", "success")
    else:
        flash("Reserva no encontrada o ya eliminada", "error")
    conn.close()
    return redirect(url_for("my_reservations"))

if __name__ == '__main__':
    print('Inicializando base de datos...')
    init_db()
    print('Servidor iniciando en http://localhost:5000')
    app.run(debug=True, host='0.0.0.0', port=5000)
