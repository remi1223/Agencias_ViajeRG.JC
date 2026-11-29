from persistencia.connection import obtener_motor, sesion


def _schema(pk):
    return [
        f'''CREATE TABLE IF NOT EXISTS users (
            user_id {pk},
            first_name VARCHAR(80) NOT NULL,
            last_name VARCHAR(80) NOT NULL,
            email VARCHAR(150) NOT NULL UNIQUE,
            password_hash VARCHAR(255) NOT NULL,
            role VARCHAR(20) NOT NULL,
            CHECK (role IN ('admin', 'customer'))
        )''',
        f'''CREATE TABLE IF NOT EXISTS countries (
            country_id {pk},
            name VARCHAR(100) NOT NULL UNIQUE
        )''',
        f'''CREATE TABLE IF NOT EXISTS destinations (
            destination_id {pk},
            name VARCHAR(120) NOT NULL,
            country_id INTEGER NOT NULL,
            description VARCHAR(1000),
            base_cost DECIMAL(12,2) NOT NULL,
            is_active INTEGER NOT NULL DEFAULT 1,
            UNIQUE (country_id, name),
            CHECK (base_cost >= 0),
            CHECK (is_active IN (0,1)),
            FOREIGN KEY (country_id) REFERENCES countries(country_id)
        )''',
        f'''CREATE TABLE IF NOT EXISTS transport_type (
            transport_type_id {pk},
            name VARCHAR(50) NOT NULL UNIQUE,
            description VARCHAR(250)
        )''',
        f'''CREATE TABLE IF NOT EXISTS trip_status (
            trip_status_id {pk},
            name VARCHAR(50) NOT NULL UNIQUE,
            description VARCHAR(250)
        )''',
        f'''CREATE TABLE IF NOT EXISTS packages (
            package_id {pk},
            name VARCHAR(150) NOT NULL,
            base_price DECIMAL(12,2) NOT NULL,
            is_active INTEGER NOT NULL DEFAULT 1,
            CHECK (base_price >= 0),
            CHECK (is_active IN (0,1))
        )''',
        '''CREATE TABLE IF NOT EXISTS package_destinations (
            package_id INTEGER NOT NULL,
            destination_id INTEGER NOT NULL,
            transport_type_id INTEGER NOT NULL,
            visit_order INTEGER NOT NULL,
            PRIMARY KEY (package_id,destination_id),
            UNIQUE (package_id,visit_order),
            CHECK (visit_order > 0),
            FOREIGN KEY (package_id) REFERENCES packages(package_id),
            FOREIGN KEY (destination_id) REFERENCES destinations(destination_id),
            FOREIGN KEY (transport_type_id) REFERENCES transport_type(transport_type_id)
        )''',
        f'''CREATE TABLE IF NOT EXISTS package_departures (
            departure_id {pk},
            package_id INTEGER NOT NULL,
            trip_status_id INTEGER NOT NULL,
            start_date DATE NOT NULL,
            end_date DATE NOT NULL,
            available_slots INTEGER NOT NULL,
            price DECIMAL(12,2) NOT NULL,
            CHECK (available_slots >= 0),
            CHECK (price >= 0),
            CHECK (end_date >= start_date),
            FOREIGN KEY (package_id) REFERENCES packages(package_id),
            FOREIGN KEY (trip_status_id) REFERENCES trip_status(trip_status_id)
        )''',
        f'''CREATE TABLE IF NOT EXISTS reservations (
            reservation_id {pk},
            user_id INTEGER NOT NULL,
            departure_id INTEGER NOT NULL,
            reservation_date DATE NOT NULL,
            number_of_people INTEGER NOT NULL,
            total_amount DECIMAL(12,2) NOT NULL,
            status VARCHAR(20) NOT NULL,
            CHECK (number_of_people > 0),
            CHECK (total_amount >= 0),
            CHECK (status IN ('confirmed','cancelled')),
            FOREIGN KEY (user_id) REFERENCES users(user_id),
            FOREIGN KEY (departure_id) REFERENCES package_departures(departure_id)
        )''',
        f'''CREATE TABLE IF NOT EXISTS reservation_passengers (
            reservation_passenger_id {pk},
            reservation_id INTEGER NOT NULL,
            first_name VARCHAR(80) NOT NULL,
            last_name VARCHAR(80) NOT NULL,
            document_number VARCHAR(30) NOT NULL,
            UNIQUE (reservation_id,document_number),
            FOREIGN KEY (reservation_id) REFERENCES reservations(reservation_id)
        )''',
        f'''CREATE TABLE IF NOT EXISTS reservation_itinerary (
            itinerary_id {pk},
            reservation_id INTEGER NOT NULL,
            visit_order INTEGER NOT NULL,
            destination_name VARCHAR(120) NOT NULL,
            transport_name VARCHAR(50) NOT NULL,
            agreed_cost DECIMAL(12,2) NOT NULL,
            UNIQUE (reservation_id,visit_order),
            CHECK (visit_order > 0),
            CHECK (agreed_cost >= 0),
            FOREIGN KEY (reservation_id) REFERENCES reservations(reservation_id)
        )''',
        f'''CREATE TABLE IF NOT EXISTS passenger_progress (
            progress_id {pk},
            reservation_passenger_id INTEGER NOT NULL,
            itinerary_id INTEGER NOT NULL,
            trip_status_id INTEGER NOT NULL,
            started_at DATE,
            completed_at DATE,
            responsible_user_id INTEGER,
            UNIQUE (reservation_passenger_id,itinerary_id),
            FOREIGN KEY (reservation_passenger_id) REFERENCES reservation_passengers(reservation_passenger_id),
            FOREIGN KEY (itinerary_id) REFERENCES reservation_itinerary(itinerary_id),
            FOREIGN KEY (trip_status_id) REFERENCES trip_status(trip_status_id),
            FOREIGN KEY (responsible_user_id) REFERENCES users(user_id)
        )''',
    ]


def _verify_old_schema(db):
    if obtener_motor() == 'sqlite':
        has_packages = db.one("SELECT name FROM sqlite_master WHERE type='table' AND name='packages'")
        if has_packages:
            cols = {item['name'] for item in db.all('PRAGMA table_info(packages)')}
            if 'start_date' in cols or 'base_price' not in cols:
                raise RuntimeError('Se detectó una BD de la versión anterior. Respalde el archivo y configure una BD nueva en .env; no se eliminaron datos.')
    else:
        try:
            db.one('SELECT base_price FROM packages LIMIT 1')
        except Exception as error:
            try:
                db.one('SELECT package_id FROM packages LIMIT 1')
            except Exception:
                return
            raise RuntimeError('Se detectó una tabla packages incompatible. Realice un respaldo y configure una BD nueva.') from error


def initialize_database():
    motor = obtener_motor()
    pk = 'INTEGER PRIMARY KEY AUTOINCREMENT' if motor == 'sqlite' else 'INTEGER NOT NULL AUTO_INCREMENT PRIMARY KEY'
    with sesion(escritura=True) as db:
        _verify_old_schema(db)
        for ddl in _schema(pk):
            db.execute(ddl)
        for name in ('Chile', 'Perú', 'Brasil', 'Argentina', 'España'):
            if not db.one('SELECT 1 AS found FROM countries WHERE name=?', (name,)):
                db.execute('INSERT INTO countries (name) VALUES (?)', (name,))
        statuses = (
            ('Planned', 'Viaje o etapa por iniciar'),
            ('In Progress', 'Viaje o etapa en desarrollo'),
            ('Completed', 'Viaje o etapa terminada'),
            ('Cancelled', 'Viaje o etapa cancelada'),
        )
        transports = (
            ('Plane', 'Transporte aéreo'),
            ('Bus', 'Transporte terrestre interurbano'),
            ('Train', 'Transporte ferroviario'),
            ('Car', 'Transporte particular'),
            ('Boat', 'Transporte marítimo o lacustre'),
            ('Private Transfer', 'Traslado privado'),
        )
        for table, entries in [('trip_status', statuses), ('transport_type', transports)]:
            for name, description in entries:
                if not db.one(f'SELECT 1 AS found FROM {table} WHERE name=?', (name,)):
                    db.execute(f'INSERT INTO {table} (name,description) VALUES (?,?)', (name,description))


if __name__ == '__main__':
    initialize_database()
    print('Base de datos inicializada correctamente.')
