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

CUSTOMERS = (
    ('Camila', 'Rojas', 'camila.rojas@viajes.cl'),
    ('Matías', 'Fuentes', 'matias.fuentes@viajes.cl'),
    ('Valeria', 'Torres', 'valeria.torres@viajes.cl'),
    ('Diego', 'Herrera', 'diego.herrera@viajes.cl'),
    ('Antonia', 'Salazar', 'antonia.salazar@viajes.cl'),
    ('Gabriel', 'Navarro', 'gabriel.navarro@viajes.cl'),
    ('Isidora', 'Molina', 'isidora.molina@viajes.cl'),
    ('Joaquín', 'Paredes', 'joaquin.paredes@viajes.cl'),
    ('Fernanda', 'Cáceres', 'fernanda.caceres@viajes.cl'),
    ('Tomás', 'Araya', 'tomas.araya@viajes.cl'),
)

CUSTOMER_RUTS = (
    '23.764.101-9',
    '23.764.102-7',
    '23.764.103-5',
    '23.764.104-3',
    '23.764.105-1',
    '23.764.106-K',
    '23.764.107-8',
    '23.764.108-6',
    '23.764.109-4',
    '23.764.110-8',
)

PACKAGE_NAMES = (
    'Santiago y Cusco: Patrimonio Andino',
    'Cusco y Buenos Aires: Cultura Sudamericana',
    'Buenos Aires y Río de Janeiro',
    'Río de Janeiro y Barcelona: Grandes Ciudades',
    'Barcelona y Ciudad de México: Arte y Cultura',
    'Ciudad de México y Cartagena: Historia y Mar',
    'Cartagena y Montevideo: Costa y Tradición',
    'Montevideo y La Paz: Encuentro de Culturas',
    'La Paz y Quito: Capitales Andinas',
    'Quito y Santiago: Ciudades de los Andes',
)

DESTINATION_DESCRIPTIONS = (
    'Capital chilena, con barrios históricos, museos y vistas a la cordillera.',
    'Ciudad andina conocida por su patrimonio inca y su cercanía al Valle Sagrado.',
    'Capital argentina destacada por su arquitectura, gastronomía y vida cultural.',
    'Ciudad costera brasileña reconocida por sus playas y paisajes.',
    'Ciudad mediterránea con arquitectura modernista y barrios históricos.',
    'Capital mexicana con centros culturales, museos y gastronomía tradicional.',
    'Ciudad amurallada del Caribe colombiano con plazas y arquitectura colonial.',
    'Capital uruguaya con rambla costera, mercados y patrimonio histórico.',
    'Ciudad boliviana situada en el altiplano, con mercados y miradores.',
    'Capital ecuatoriana conocida por su centro histórico y paisajes andinos.',
)

REPORT_PASSENGERS = (
    ('Valentina', 'Sepúlveda', '24.112.201-8', 'DEMO-REPORT-COMP-01', 'Ana'),
    ('Joaquín', 'Morales', '24.112.202-6', 'DEMO-REPORT-COMP-02', 'Luis'),
    ('Isidora', 'Carrasco', '24.112.203-4', 'DEMO-REPORT-RUN-01', 'Sofía'),
    ('Tomás', 'Molina', '24.112.204-2', 'DEMO-REPORT-CAN-01', 'Pedro'),
)


REPORT_COMPANIONS = (
    ('Daniela', 'Sepúlveda', '23.764.233-3'),
    ('Felipe', 'Sepúlveda', '23.764.234-1'),
)
ACTIVE_COMPANIONS = (
    ('Amanda', 'Carrasco', '23.764.235-K'),
)

ADDITIONAL_COMPANIONS = {
    0: (
        ('Martina', 'Rojas', '23.764.221-K'),
        ('Benjamín', 'Rojas', '23.764.222-8'),
    ),
    1: (
        ('Catalina', 'Fuentes', '23.764.223-6'),
        ('Francisco', 'Fuentes', '23.764.224-4'),
    ),
    3: (
        ('Josefa', 'Herrera', '23.764.225-2'),
    ),
    5: (
        ('Vicente', 'Navarro', '23.764.226-0'),
        ('Florencia', 'Navarro', '23.764.227-9'),
    ),
    7: (
        ('Emilia', 'Paredes', '23.764.228-7'),
        ('Agustín', 'Paredes', '23.764.229-5'),
    ),
    9: (
        ('Sofía', 'Araya', '23.764.230-9'),
        ('Nicolás', 'Araya', '23.764.231-7'),
        ('Constanza', 'Araya', '23.764.232-5'),
    ),
}


def _seed_reservation_companions(db, reservation_id, customer_document, companions, inherit_history=False):
    reservation = db.one('''SELECT r.reservation_id,r.status,r.number_of_people,r.total_amount,
        r.departure_id,d.price,d.available_slots FROM reservations r
        JOIN package_departures d ON d.departure_id=r.departure_id
        WHERE r.reservation_id=?''', (reservation_id,))
    if reservation is None or reservation['status'] != 'confirmed':
        return False
    owner = db.one('''SELECT reservation_passenger_id FROM reservation_passengers
        WHERE reservation_id=? AND document_number=?''', (reservation_id, customer_document))
    if owner is None:
        return False
    itinerary = db.all('''SELECT itinerary_id FROM reservation_itinerary
        WHERE reservation_id=? ORDER BY visit_order''', (reservation_id,))
    if not itinerary:
        return False
    planned_id = db.value("SELECT trip_status_id FROM trip_status WHERE name='Planned'")
    added = False
    for first, last, document in companions:
        previous = db.one('''SELECT reservation_passenger_id FROM reservation_passengers
            WHERE reservation_id=? AND document_number=?''', (reservation_id, document))
        if previous is not None:
            continue
        affected, _ = db.execute('''UPDATE package_departures
            SET available_slots=available_slots-1
            WHERE departure_id=? AND available_slots>=1''', (reservation['departure_id'],))
        if affected != 1:
            raise RuntimeError('No hay cupos para completar la semilla de acompañantes.')
        _, passenger_id = db.execute('''INSERT INTO reservation_passengers
            (reservation_id,first_name,last_name,document_number) VALUES (?,?,?,?)''',
            (reservation_id, first, last, document))
        for stage in itinerary:
            reference = None
            if inherit_history:
                reference = db.one('''SELECT p.progress_id,p.trip_status_id,p.started_at,
                    p.completed_at,p.responsible_user_id
                    FROM passenger_progress p
                    JOIN reservation_passengers rp ON rp.reservation_passenger_id=p.reservation_passenger_id
                    WHERE rp.reservation_id=? AND rp.document_number=? AND p.itinerary_id=?''',
                    (reservation_id, customer_document, stage['itinerary_id']))
                if reference is None:
                    raise RuntimeError('Falta el seguimiento de referencia del ejemplo histórico.')
            if reference:
                _, progress_id = db.execute('''INSERT INTO passenger_progress
                    (reservation_passenger_id,itinerary_id,trip_status_id,started_at,completed_at,responsible_user_id)
                    VALUES (?,?,?,?,?,?)''',
                    (passenger_id, stage['itinerary_id'], reference['trip_status_id'],
                     reference['started_at'], reference['completed_at'], reference['responsible_user_id']))
                events = db.all('''SELECT previous_status_id,new_status_id,changed_at,
                    responsible_user_id,notes FROM passenger_progress_history
                    WHERE progress_id=? ORDER BY changed_at,history_id''', (reference['progress_id'],))
                if not events:
                    raise RuntimeError('Falta el historial de referencia del ejemplo histórico.')
                for event in events:
                    ProgressHistoryDAO.record(db, progress_id, event['previous_status_id'],
                                              event['new_status_id'], event['responsible_user_id'],
                                              event['notes'], event['changed_at'])
            else:
                _, progress_id = db.execute('''INSERT INTO passenger_progress
                    (reservation_passenger_id,itinerary_id,trip_status_id) VALUES (?,?,?)''',
                    (passenger_id, stage['itinerary_id'], planned_id))
                ProgressHistoryDAO.record(db, progress_id, None, planned_id,
                                          notes='Seguimiento registrado al confirmar la reserva')
        db.execute('''UPDATE reservations
            SET number_of_people=number_of_people+1,total_amount=total_amount+?
            WHERE reservation_id=?''', (str(reservation['price']), reservation_id))
        added = True
    return added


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
                notes='Seguimiento registrado al confirmar la reserva',
                changed_at=booked_on.isoformat() + ' 12:00:00.000000'
            )
            if state in ('In Progress', 'Completed'):
                active_id = db.value("SELECT trip_status_id FROM trip_status WHERE name='In Progress'")
                ProgressHistoryDAO.record(
                    db, progress_id, planned_id, active_id, admin_id,
                    'Inicio de la etapa del recorrido',
                    started.isoformat() + ' 09:00:00.000000'
                )
            if state == 'Completed':
                ProgressHistoryDAO.record(
                    db, progress_id, active_id, status_id, admin_id,
                    'Etapa del recorrido completada',
                    completed.isoformat() + ' 18:00:00.000000'
                )


def _seed_reporting_examples(db, customer_ids):
    package_id = db.value('SELECT package_id FROM packages WHERE name=?', (PACKAGE_NAMES[0],))
    future = db.one('''SELECT departure_id,price FROM package_departures
        WHERE package_id=? ORDER BY departure_id LIMIT 1''', (package_id,))
    admin_id = db.value("SELECT user_id FROM users WHERE role='admin' ORDER BY user_id LIMIT 1")
    today = date.today()
    finished_start = today - timedelta(days=60)
    finished_end = finished_start + timedelta(days=5)
    completed_passengers = [tuple(item[:3]) for item in REPORT_PASSENGERS[:2]]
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
    active_passengers = [tuple(REPORT_PASSENGERS[2][:3])]
    if not _has_reporting_case(db, customer_ids[2], active_passengers[0][2]):
        departure_id = _add_reporting_departure(
            db, package_id, 'In Progress', active_start, active_end, future['price'])
        _seed_reporting_case(
            db, customer_ids[2], departure_id, active_passengers,
            [('Completed', active_start, active_start + timedelta(days=1)),
             ('In Progress', active_start + timedelta(days=1), None)],
            active_start - timedelta(days=14), 'confirmed', admin_id)
    cancelled_passengers = [tuple(REPORT_PASSENGERS[3][:3])]
    if not _has_reporting_case(db, customer_ids[3], cancelled_passengers[0][2]):
        _seed_reporting_case(
            db, customer_ids[3], future['departure_id'], cancelled_passengers,
            [('Planned', None, None), ('Planned', None, None)],
            today, 'cancelled', admin_id)
    _seed_additional_status_cases(db, customer_ids, admin_id, today)



ADDITIONAL_STATUS_CASES = (
    (3, 'Completed', -120, (
        ('Paula', 'Herrera', '23.765.301-7'),
        ('Sebastián', 'Herrera', '23.765.302-5'),
    )),
    (4, 'In Progress', -3, (
        ('Emilia', 'Salazar', '23.765.303-3'),
        ('Camilo', 'Salazar', '23.765.304-1'),
    )),
    (5, 'Completed', -85, (
        ('Rosario', 'Navarro', '23.765.305-K'),
        ('Esteban', 'Navarro', '23.765.306-8'),
    )),
    (6, 'In Progress', -2, (
        ('Francisca', 'Molina', '23.765.307-6'),
        ('Alonso', 'Molina', '23.765.308-4'),
    )),
    (7, 'Completed', -38, (
        ('María', 'Paredes', '23.765.309-2'),
        ('Felipe', 'Paredes', '23.765.310-6'),
    )),
    (8, 'In Progress', -4, (
        ('Lorena', 'Cáceres', '23.765.311-4'),
        ('Ignacio', 'Cáceres', '23.765.312-2'),
    )),
)


def _seed_additional_status_cases(db, customer_ids, admin_id, today):
    for index, state, offset, passengers in ADDITIONAL_STATUS_CASES:
        customer_id = customer_ids[index]
        if _has_reporting_case(db, customer_id, passengers[0][2]):
            continue
        package_id = db.value('SELECT package_id FROM packages WHERE name=?', (PACKAGE_NAMES[index],))
        departure = db.one('''SELECT price FROM package_departures
            WHERE package_id=? ORDER BY departure_id LIMIT 1''', (package_id,))
        if departure is None:
            raise RuntimeError('Falta la salida asociada a un ejemplo de seguimiento.')
        start = today + timedelta(days=offset)
        end = start + timedelta(days=5)
        if state == 'Completed':
            stages = [
                ('Completed', start, start + timedelta(days=2)),
                ('Completed', start + timedelta(days=2), end),
            ]
        else:
            stages = [
                ('Completed', start, start + timedelta(days=1)),
                ('In Progress', start + timedelta(days=1), None),
            ]
        departure_id = _add_reporting_departure(db, package_id, state, start, end, departure['price'])
        _seed_reporting_case(
            db, customer_id, departure_id, passengers, stages,
            start - timedelta(days=14), 'confirmed', admin_id
        )

def _migrate_report_passengers(db):
    updated = False
    for index, (first, last, document, old_document, old_first) in enumerate(REPORT_PASSENGERS):
        previous_documents = (
            (f'PA-8100{index + 201:03d}', first, last),
            (old_document, old_first, 'Reporte'),
        )
        for previous, original_first, original_last in previous_documents:
            old = db.one('''SELECT reservation_passenger_id FROM reservation_passengers
                WHERE document_number=? AND first_name=? AND last_name=?''',
                (previous, original_first, original_last))
            if old:
                existing = db.one('''SELECT reservation_passenger_id FROM reservation_passengers
                    WHERE document_number=?''', (document,))
                if existing and existing['reservation_passenger_id'] != old['reservation_passenger_id']:
                    raise ValueError('Existe un documento que impide actualizar la semilla de pasajeros.')
                db.execute('''UPDATE reservation_passengers
                    SET first_name=?,last_name=?,document_number=?
                    WHERE reservation_passenger_id=?''',
                    (first, last, document, old['reservation_passenger_id']))
                updated = True
                break
    for original, replacement in (
        ('Seguimiento inicial de demostración', 'Seguimiento registrado al confirmar la reserva'),
        ('Inicio del seguimiento de demostración', 'Seguimiento registrado al confirmar la reserva'),
        ('Inicio de etapa de demostración', 'Inicio de la etapa del recorrido'),
        ('Finalización de etapa de demostración', 'Etapa del recorrido completada'),
    ):
        affected, _ = db.execute('''UPDATE passenger_progress_history SET notes=?
            WHERE notes=?''', (replacement, original))
        if affected:
            updated = True
    return updated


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
        modified = False
        for index, (name, country, cost) in enumerate(DESTINATIONS):
            country_id = db.value('SELECT country_id FROM countries WHERE name=?', (country,))
            destination = db.one('''SELECT destination_id,description FROM destinations
                WHERE name=? AND country_id=?''', (name, country_id))
            if not destination:
                db.execute('''INSERT INTO destinations
                    (name,country_id,description,base_cost,is_active) VALUES (?,?,?,?,1)''',
                    (name, country_id, DESTINATION_DESCRIPTIONS[index], cost))
                modified = True
            elif destination['description'] == f'Destino de demostración: {name}':
                db.execute('''UPDATE destinations SET description=? WHERE destination_id=?''',
                           (DESTINATION_DESCRIPTIONS[index], destination['destination_id']))
                modified = True
        customer_ids = []
        for index, (first, last, email) in enumerate(CUSTOMERS):
            number = index + 1
            user = db.one('SELECT user_id,first_name,last_name,role FROM users WHERE email=?', (email,))
            if user:
                if user['role'] != 'customer' or user['first_name'] != first or user['last_name'] != last:
                    raise ValueError(f'El correo {email} ya pertenece a otra cuenta. No se modificaron sus datos.')
                customer_ids.append(user['user_id'])
                continue
            old_names = (f'cliente{number:02d}@viajes.cl', f'cliente{number:02d}@viajes-aventura.example')
            old = None
            for old_email in old_names:
                candidate = db.one('''SELECT user_id,first_name,last_name,role
                    FROM users WHERE email=?''', (old_email,))
                if candidate:
                    if candidate['role'] != 'customer' or candidate['first_name'] != f'Cliente{number:02d}' or candidate['last_name'] != 'Demostración':
                        raise ValueError(f'La cuenta {old_email} no coincide con la semilla original y no se modificó.')
                    old = candidate
                    break
            if old:
                db.execute('''UPDATE users SET first_name=?,last_name=?,email=? WHERE user_id=?''',
                           (first, last, email, old['user_id']))
                customer_ids.append(old['user_id'])
                modified = True
            else:
                _, customer_id = db.execute('''INSERT INTO users
                    (first_name,last_name,email,password_hash,role) VALUES (?,?,?,?,?)''',
                    (first, last, email, hash_password(DEMO_PASSWORD), 'customer'))
                customer_ids.append(customer_id)
                modified = True
        status_id = db.value("SELECT trip_status_id FROM trip_status WHERE name='Planned'")
        destinations = [db.one('''SELECT destination_id,base_cost FROM destinations
            WHERE name=? AND country_id=(SELECT country_id FROM countries WHERE name=?)''',
            (name, country)) for name, country, _ in DESTINATIONS]
        transports = [db.value('SELECT transport_type_id FROM transport_type WHERE name=?', (name,))
                      for name, _ in TRANSPORTS]
        for index, (first, last, email) in enumerate(CUSTOMERS):
            number = index + 1
            package_name = PACKAGE_NAMES[index]
            package = db.one('SELECT package_id FROM packages WHERE name=?', (package_name,))
            if not package:
                legacy_name = f'Tour Demostración {number:02d}'
                old_package = db.one('SELECT package_id FROM packages WHERE name=?', (legacy_name,))
                if old_package:
                    package_id = old_package['package_id']
                    db.execute('UPDATE packages SET name=? WHERE package_id=?', (package_name, package_id))
                    modified = True
                else:
                    _, package_id = db.execute('''INSERT INTO packages (name,base_price,is_active)
                        VALUES (?,?,1)''', (package_name, '15000'))
                    modified = True
            else:
                package_id = package['package_id']
            for order, position in ((1, index), (2, (index + 1) % 10)):
                destination_id = destinations[position]['destination_id']
                if not db.one('''SELECT 1 AS found FROM package_destinations
                    WHERE package_id=? AND destination_id=?''', (package_id, destination_id)):
                    db.execute('''INSERT INTO package_destinations
                        (package_id,destination_id,transport_type_id,visit_order)
                        VALUES (?,?,?,?)''', (package_id, destination_id, transports[position], order))
                    modified = True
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
                modified = True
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
                modified = True
            document = CUSTOMER_RUTS[index]
            passenger = db.one('''SELECT reservation_passenger_id FROM reservation_passengers
                WHERE reservation_id=? AND document_number=?''', (reservation_id, document))
            if passenger:
                passenger_id = passenger['reservation_passenger_id']
            else:
                previous_document = f'PA-8100{number:03d}'
                old_passenger = db.one('''SELECT reservation_passenger_id FROM reservation_passengers
                    WHERE reservation_id=? AND document_number=? AND first_name=? AND last_name=?''',
                    (reservation_id, previous_document, first, last))
                if not old_passenger:
                    legacy_document = f'DEMO-{number:04d}'
                    old_passenger = db.one('''SELECT reservation_passenger_id FROM reservation_passengers
                        WHERE reservation_id=? AND document_number=? AND first_name=? AND last_name='Ejemplo' ''',
                        (reservation_id, legacy_document, f'Pasajero{number:02d}'))
                if old_passenger:
                    passenger_id = old_passenger['reservation_passenger_id']
                    db.execute('''UPDATE reservation_passengers
                        SET first_name=?,last_name=?,document_number=?
                        WHERE reservation_passenger_id=?''', (first, last, document, passenger_id))
                    modified = True
                else:
                    existing_passenger = db.one('''SELECT reservation_passenger_id
                        FROM reservation_passengers WHERE reservation_id=?
                        ORDER BY reservation_passenger_id LIMIT 1''', (reservation_id,))
                    if existing_passenger:
                        passenger_id = existing_passenger['reservation_passenger_id']
                    else:
                        _, passenger_id = db.execute('''INSERT INTO reservation_passengers
                            (reservation_id,first_name,last_name,document_number) VALUES (?,?,?,?)''',
                            (reservation_id, first, last, document))
                        modified = True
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
                    modified = True
                if not db.one('''SELECT progress_id FROM passenger_progress
                    WHERE reservation_passenger_id=? AND itinerary_id=?''', (passenger_id, itinerary_id)):
                    _, progress_id = db.execute('''INSERT INTO passenger_progress
                        (reservation_passenger_id,itinerary_id,trip_status_id)
                        VALUES (?,?,?)''', (passenger_id, itinerary_id, status_id))
                    ProgressHistoryDAO.record(db, progress_id, None, status_id,
                                              notes='Seguimiento registrado al confirmar la reserva')
                    modified = True
        for index, companions in ADDITIONAL_COMPANIONS.items():
            package_id = db.value('SELECT package_id FROM packages WHERE name=?', (PACKAGE_NAMES[index],))
            customer_id = customer_ids[index]
            matching = db.one('''SELECT r.reservation_id FROM reservations r
                JOIN package_departures d ON d.departure_id=r.departure_id
                WHERE r.user_id=? AND d.package_id=? AND r.status='confirmed'
                ORDER BY r.reservation_id LIMIT 1''', (customer_id, package_id))
            if matching:
                added = _seed_reservation_companions(
                    db, matching['reservation_id'], CUSTOMER_RUTS[index], companions)
                modified = modified or added
        modified = _migrate_report_passengers(db) or modified
        _seed_reporting_examples(db, customer_ids)
        for customer_index, document, companions in (
            (1, REPORT_PASSENGERS[0][2], REPORT_COMPANIONS),
            (2, REPORT_PASSENGERS[2][2], ACTIVE_COMPANIONS),
        ):
            example = db.one('''SELECT r.reservation_id FROM reservations r
                JOIN reservation_passengers rp ON rp.reservation_id=r.reservation_id
                WHERE r.user_id=? AND rp.document_number=? AND r.status='confirmed'
                ORDER BY r.reservation_id LIMIT 1''', (customer_ids[customer_index], document))
            if example:
                added = _seed_reservation_companions(
                    db, example['reservation_id'], document, companions, inherit_history=True)
                modified = modified or added
        after = tuple(db.value(f'SELECT COUNT(*) FROM {table}') for table in demo_tables)
        modified = modified or before != after
    if modified:
        print('Semilla de ejemplo cargada o actualizada correctamente.')
    else:
        print('La semilla de ejemplo ya estaba cargada. No se agregaron registros.')
