from datetime import date, timedelta
from decimal import Decimal

from persistencia.connection import session
from persistencia.progress_history_dao import ProgressHistoryDAO
from servicios.authentication import hash_password


COUNTRIES = ('Chile', 'Perú', 'Argentina', 'Brasil', 'España', 'México', 'Colombia', 'Uruguay', 'Bolivia', 'Ecuador')
DESTINATIONS = (
    ('Santiago', 'Chile', '120000'),
    ('Cusco', 'Perú', '180000'),
    ('Buenos Aires', 'Argentina', '150000'),
    ('Río de Janeiro', 'Brasil', '210000'),
    ('Barcelona', 'España', '340000'),
    ('Ciudad de México', 'México', '240000'),
    ('Cartagena', 'Colombia', '190000'),
    ('Montevideo', 'Uruguay', '140000'),
    ('La Paz', 'Bolivia', '130000'),
    ('Quito', 'Ecuador', '170000'),
)
TRANSPORTS = (
    ('Plane', 'Avión'),
    ('Bus', 'Autobús'),
    ('Train', 'Tren'),
    ('Car', 'Automóvil'),
    ('Boat', 'Barco'),
    ('Private Transfer', 'Traslado privado'),
    ('Ferry', 'Transporte marítimo'),
    ('Minibus', 'Minibús'),
    ('Metro', 'Metro'),
    ('Bicycle', 'Bicicleta'),
)
STATUSES = (
    ('Planned', 'Viaje o etapa por iniciar'),
    ('In Progress', 'Viaje o etapa en desarrollo'),
    ('Completed', 'Viaje o etapa terminada'),
    ('Cancelled', 'Viaje o etapa cancelada'),
)
DEMO_PASSWORD = 'DemoCliente2026!'


def _ensure_named_record(db, table, name, description=None):
    record = db.one(f'SELECT * FROM {table} WHERE name=?', (name,))
    if record:
        return
    if description is None:
        db.execute(f'INSERT INTO {table} (name) VALUES (?)', (name,))
    else:
        db.execute(f'INSERT INTO {table} (name,description) VALUES (?,?)', (name, description))


def seed_reference_data():
    with session(write=True) as db:
        for name in COUNTRIES:
            _ensure_named_record(db, 'countries', name)
        for name, description in TRANSPORTS:
            _ensure_named_record(db, 'transport_type', name, description)
        for name, description in STATUSES:
            _ensure_named_record(db, 'trip_status', name, description)


def _has_reporting_case(db, customer_id, document):
    return db.one('''SELECT rp.reservation_passenger_id
        FROM reservation_passengers rp
        JOIN reservations r ON r.reservation_id=rp.reservation_id
        WHERE r.user_id=? AND rp.document_number=?''', (customer_id, document)) is not None


def _add_reporting_departure(db, package_id, status_name, start, end, price):
    status_id = db.value('SELECT trip_status_id FROM trip_status WHERE name=?', (status_name,))
    _, departure_id = db.execute('''INSERT INTO package_departures
        (package_id,trip_status_id,start_date,end_date,available_slots,price)
        VALUES (?,?,?,?,?,?)''',
        (package_id, status_id, start.isoformat(), end.isoformat(), 30, str(price)))
    return departure_id


def _seed_reporting_case(db, customer_id, departure_id, passengers, stages, booked_on, reservation_status, admin_id):
    if _has_reporting_case(db, customer_id, passengers[0][2]):
        return
    departure = db.one('''SELECT d.price,d.package_id
        FROM package_departures d WHERE d.departure_id=?''', (departure_id,))
    if departure is None:
        raise RuntimeError('No se encontró la salida del ejemplo de consultas.')
    itinerary = db.all('''SELECT pd.visit_order, de.name AS destination_name,
        t.name AS transport_name, de.base_cost
        FROM package_destinations pd
        JOIN destinations de ON de.destination_id=pd.destination_id
        JOIN transport_type t ON t.transport_type_id=pd.transport_type_id
        WHERE pd.package_id=? ORDER BY pd.visit_order''', (departure['package_id'],))
    if len(itinerary) != len(stages):
        raise RuntimeError('El itinerario del ejemplo no coincide con sus etapas.')
    quantity = len(passengers)
    if reservation_status == 'confirmed':
        affected, _ = db.execute('''UPDATE package_departures
            SET available_slots=available_slots-? WHERE departure_id=? AND available_slots>=?''',
            (quantity, departure_id, quantity))
        if affected != 1:
            raise RuntimeError('No hay cupos para los pasajeros de ejemplo.')
    total = Decimal(str(departure['price'])) * quantity
    _, reservation_id = db.execute('''INSERT INTO reservations
        (user_id,departure_id,reservation_date,number_of_people,total_amount,status)
        VALUES (?,?,?,?,?,?)''',
        (customer_id, departure_id, booked_on.isoformat(), quantity, str(total), reservation_status))
    passenger_ids = []
    for first, last, document in passengers:
        _, passenger_id = db.execute('''INSERT INTO reservation_passengers
            (reservation_id,first_name,last_name,document_number) VALUES (?,?,?,?)''',
            (reservation_id, first, last, document))
        passenger_ids.append(passenger_id)
    for stop, progress in zip(itinerary, stages):
        _, itinerary_id = db.execute('''INSERT INTO reservation_itinerary
            (reservation_id,visit_order,destination_name,transport_name,agreed_cost)
            VALUES (?,?,?,?,?)''',
            (reservation_id, stop['visit_order'], stop['destination_name'], stop['transport_name'], str(stop['base_cost'])))
        state, started, completed = progress
        status_id = db.value('SELECT trip_status_id FROM trip_status WHERE name=?', (state,))
        for passenger_id in passenger_ids:
            _, progress_id = db.execute('''INSERT INTO passenger_progress
                (reservation_passenger_id,itinerary_id,trip_status_id,started_at,completed_at,responsible_user_id)
                VALUES (?,?,?,?,?,?)''',
                (passenger_id, itinerary_id, status_id,
                 started.isoformat() if started else None,
                 completed.isoformat() if completed else None,
                 admin_id if started or completed else None))
            planned_id = db.value("SELECT trip_status_id FROM trip_status WHERE name='Planned'")
            ProgressHistoryDAO.record(
                db, progress_id, None, planned_id,
                notes='Inicio del seguimiento de demostración',
                changed_at=booked_on.isoformat() + ' 12:00:00.000000'
            )
            if state in ('In Progress', 'Completed'):
                active_id = db.value("SELECT trip_status_id FROM trip_status WHERE name='In Progress'")
                ProgressHistoryDAO.record(
                    db, progress_id, planned_id, active_id, admin_id,
                    'Inicio de etapa de demostración',
                    started.isoformat() + ' 09:00:00.000000'
                )
            if state == 'Completed':
                ProgressHistoryDAO.record(
                    db, progress_id, active_id, status_id, admin_id,
                    'Finalización de etapa de demostración',
                    completed.isoformat() + ' 18:00:00.000000'
                )


def _seed_reporting_examples(db, customer_ids):
    package_id = db.value("SELECT package_id FROM packages WHERE name='Tour Demostración 01'")
    future = db.one('''SELECT departure_id,price FROM package_departures
        WHERE package_id=? ORDER BY departure_id LIMIT 1''', (package_id,))
    admin_id = db.value("SELECT user_id FROM users WHERE role='admin' ORDER BY user_id LIMIT 1")
    today = date.today()
    finished_start = today - timedelta(days=60)
    finished_end = finished_start + timedelta(days=5)
    completed_passengers = [
        ('Ana', 'Reporte', 'DEMO-REPORT-COMP-01'),
        ('Luis', 'Reporte', 'DEMO-REPORT-COMP-02'),
    ]
    if not _has_reporting_case(db, customer_ids[1], completed_passengers[0][2]):
        departure_id = _add_reporting_departure(
            db, package_id, 'Completed', finished_start, finished_end, future['price'])
        _seed_reporting_case(
            db, customer_ids[1], departure_id, completed_passengers,
            [('Completed', finished_start, finished_start + timedelta(days=2)),
             ('Completed', finished_start + timedelta(days=2), finished_end)],
            finished_start - timedelta(days=14), 'confirmed', admin_id)
    active_start = today - timedelta(days=2)
    active_end = today + timedelta(days=3)
    active_passengers = [('Sofía', 'Reporte', 'DEMO-REPORT-RUN-01')]
    if not _has_reporting_case(db, customer_ids[2], active_passengers[0][2]):
        departure_id = _add_reporting_departure(
            db, package_id, 'In Progress', active_start, active_end, future['price'])
        _seed_reporting_case(
            db, customer_ids[2], departure_id, active_passengers,
            [('Completed', active_start, active_start + timedelta(days=1)),
             ('In Progress', active_start + timedelta(days=1), None)],
            active_start - timedelta(days=14), 'confirmed', admin_id)
    cancelled_passengers = [('Pedro', 'Reporte', 'DEMO-REPORT-CAN-01')]
    if not _has_reporting_case(db, customer_ids[3], cancelled_passengers[0][2]):
        _seed_reporting_case(
            db, customer_ids[3], future['departure_id'], cancelled_passengers,
            [('Planned', None, None), ('Planned', None, None)],
            today, 'cancelled', admin_id)


def seed_demo_data():
    with session() as db:
        admin_count = db.value("SELECT COUNT(*) FROM users WHERE role='admin'")
    if not admin_count:
        raise RuntimeError('Primero debe crearse el administrador inicial.')
    first_day = max(date.today() + timedelta(days=40), date(2027, 1, 15))
    with session(write=True) as db:
        demo_tables = (
            'users', 'destinations', 'packages', 'package_destinations',
            'package_departures', 'reservations', 'reservation_passengers',
            'reservation_itinerary', 'passenger_progress', 'passenger_progress_history'
        )
        before = tuple(db.value(f'SELECT COUNT(*) FROM {table}') for table in demo_tables)
        legacy_emails = db.value("SELECT COUNT(*) FROM users WHERE email LIKE 'cliente%@viajes-aventura.example'")
        for name, country, cost in DESTINATIONS:
            country_id = db.value('SELECT country_id FROM countries WHERE name=?', (country,))
            exists = db.one('SELECT destination_id FROM destinations WHERE name=? AND country_id=?', (name, country_id))
            if not exists:
                db.execute('''INSERT INTO destinations
                    (name,country_id,description,base_cost,is_active) VALUES (?,?,?,?,1)''',
                    (name, country_id, f'Destino de demostración: {name}', cost))
        customer_ids = []
        for number in range(1, 11):
            email = f'cliente{number:02d}@viajes.cl'
            previous_email = f'cliente{number:02d}@viajes-aventura.example'
            user = db.one('SELECT user_id,first_name,last_name,role FROM users WHERE email=?', (email,))
            if user:
                if (user['role'] != 'customer' or user['first_name'] != f'Cliente{number:02d}'
                        or user['last_name'] != 'Demostración'):
                    raise ValueError(f'El correo {email} ya pertenece a otra cuenta. No se modificaron sus datos.')
                customer_ids.append(user['user_id'])
                continue
            previous = db.one('SELECT user_id,first_name,last_name,role FROM users WHERE email=?', (previous_email,))
            if (previous and previous['role'] == 'customer'
                    and previous['first_name'] == f'Cliente{number:02d}'
                    and previous['last_name'] == 'Demostración'):
                db.execute('UPDATE users SET email=? WHERE user_id=?', (email, previous['user_id']))
                customer_ids.append(previous['user_id'])
                continue
            _, customer_id = db.execute('''INSERT INTO users
                (first_name,last_name,email,password_hash,role) VALUES (?,?,?,?,?)''',
                (f'Cliente{number:02d}', 'Demostración', email, hash_password(DEMO_PASSWORD), 'customer'))
            customer_ids.append(customer_id)
        status_id = db.value("SELECT trip_status_id FROM trip_status WHERE name='Planned'")
        destinations = [db.one('''SELECT destination_id,base_cost FROM destinations
            WHERE name=? AND country_id=(SELECT country_id FROM countries WHERE name=?)''',
            (name, country)) for name, country, _ in DESTINATIONS]
        transports = [db.value('SELECT transport_type_id FROM transport_type WHERE name=?', (name,))
                      for name, _ in TRANSPORTS]
        for index in range(10):
            package_name = f'Tour Demostración {index + 1:02d}'
            package = db.one('SELECT package_id FROM packages WHERE name=?', (package_name,))
            if package:
                package_id = package['package_id']
            else:
                _, package_id = db.execute('''INSERT INTO packages (name,base_price,is_active)
                    VALUES (?,?,1)''', (package_name, '15000'))
            for order, position in ((1, index), (2, (index + 1) % 10)):
                destination_id = destinations[position]['destination_id']
                if not db.one('''SELECT 1 AS found FROM package_destinations
                    WHERE package_id=? AND destination_id=?''', (package_id, destination_id)):
                    db.execute('''INSERT INTO package_destinations
                        (package_id,destination_id,transport_type_id,visit_order)
                        VALUES (?,?,?,?)''', (package_id, destination_id, transports[position], order))
            start_day = first_day + timedelta(days=index * 10)
            end_day = start_day + timedelta(days=5)
            departure = db.one('''SELECT departure_id,available_slots FROM package_departures
                WHERE package_id=? ORDER BY departure_id LIMIT 1''', (package_id,))
            if departure:
                departure_id = departure['departure_id']
            else:
                total_cost = Decimal('15000') + sum(
                    Decimal(str(destinations[position]['base_cost']))
                    for position in (index, (index + 1) % 10))
                _, departure_id = db.execute('''INSERT INTO package_departures
                    (package_id,trip_status_id,start_date,end_date,available_slots,price)
                    VALUES (?,?,?,?,?,?)''',
                    (package_id, status_id, start_day.isoformat(), end_day.isoformat(), 30, str(total_cost)))
            customer_id = customer_ids[index]
            reservation = db.one('''SELECT reservation_id FROM reservations
                WHERE user_id=? AND departure_id=?''', (customer_id, departure_id))
            if reservation:
                reservation_id = reservation['reservation_id']
            else:
                price = db.value('SELECT price FROM package_departures WHERE departure_id=?', (departure_id,))
                _, reservation_id = db.execute('''INSERT INTO reservations
                    (user_id,departure_id,reservation_date,number_of_people,total_amount,status)
                    VALUES (?,?,?,?,?,?)''',
                    (customer_id, departure_id, date.today().isoformat(), 1, str(price), 'confirmed'))
                affected, _ = db.execute('''UPDATE package_departures
                    SET available_slots=available_slots-1 WHERE departure_id=? AND available_slots>=1''',
                    (departure_id,))
                if affected != 1:
                    raise RuntimeError('Cupos insuficientes al cargar las reservas de ejemplo.')
            document = f'DEMO-{index + 1:04d}'
            passenger = db.one('''SELECT reservation_passenger_id FROM reservation_passengers
                WHERE reservation_id=? AND document_number=?''', (reservation_id, document))
            if passenger:
                passenger_id = passenger['reservation_passenger_id']
            else:
                _, passenger_id = db.execute('''INSERT INTO reservation_passengers
                    (reservation_id,first_name,last_name,document_number) VALUES (?,?,?,?)''',
                    (reservation_id, f'Pasajero{index + 1:02d}', 'Ejemplo', document))
            for order, position in ((1, index), (2, (index + 1) % 10)):
                itinerary = db.one('''SELECT itinerary_id FROM reservation_itinerary
                    WHERE reservation_id=? AND visit_order=?''', (reservation_id, order))
                if itinerary:
                    itinerary_id = itinerary['itinerary_id']
                else:
                    _, itinerary_id = db.execute('''INSERT INTO reservation_itinerary
                        (reservation_id,visit_order,destination_name,transport_name,agreed_cost)
                        VALUES (?,?,?,?,?)''',
                        (reservation_id, order, DESTINATIONS[position][0], TRANSPORTS[position][0],
                         DESTINATIONS[position][2]))
                if not db.one('''SELECT progress_id FROM passenger_progress
                    WHERE reservation_passenger_id=? AND itinerary_id=?''', (passenger_id, itinerary_id)):
                    _, progress_id = db.execute('''INSERT INTO passenger_progress
                        (reservation_passenger_id,itinerary_id,trip_status_id)
                        VALUES (?,?,?)''', (passenger_id, itinerary_id, status_id))
                    ProgressHistoryDAO.record(db, progress_id, None, status_id, notes='Seguimiento inicial de demostración')
        _seed_reporting_examples(db, customer_ids)
        after = tuple(db.value(f'SELECT COUNT(*) FROM {table}') for table in demo_tables)
        updated = before != after or legacy_emails != db.value(
            "SELECT COUNT(*) FROM users WHERE email LIKE 'cliente%@viajes-aventura.example'"
        )
    if updated:
        print('Semilla de demostración cargada o completada correctamente.')
    else:
        print('La semilla de demostración ya estaba cargada. No se agregaron registros.')
