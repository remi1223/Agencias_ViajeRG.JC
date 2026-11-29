from datetime import date
from decimal import Decimal

from dominio.reglas import entero_positivo, texto
from persistencia.connection import sesion
from servicios.autenticacion import exigir_admin, exigir_sesion
from servicios.pagos import ValidacionPago


class ReservasService:
    def __init__(self, pago=None):
        self.pago = pago or ValidacionPago()

    def reservar(self, usuario, departure_id, passengers, payment_reference):
        customer = exigir_sesion(usuario)
        departure_id = entero_positivo(departure_id,'Salida')
        if not isinstance(passengers,(list,tuple)) or not passengers:
            raise ValueError('Debe registrar al menos un pasajero.')
        seen = set()
        normalized = []
        for passenger in passengers:
            if not isinstance(passenger,(list,tuple)) or len(passenger)!=3:
                raise ValueError('Cada pasajero necesita nombre, apellido y documento.')
            first = texto(passenger[0],'Nombre del pasajero',80)
            last = texto(passenger[1],'Apellido del pasajero',80)
            document = texto(passenger[2],'Documento',30).upper()
            if document in seen:
                raise ValueError('Los documentos no pueden repetirse en la misma reserva.')
            seen.add(document)
            normalized.append((first,last,document))
        if not self.pago.verificar(payment_reference):
            raise ValueError('Pago rechazado. El modo de demostración acepta DEMO-OK y no cobra dinero.')
        with sesion(escritura=True) as db:
            dep = db.one('''SELECT dep.*,p.is_active,t.name AS trip_status
                FROM package_departures dep
                JOIN packages p ON p.package_id=dep.package_id
                JOIN trip_status t ON t.trip_status_id=dep.trip_status_id
                WHERE dep.departure_id=?''', (departure_id,))
            if not dep or not dep['is_active'] or dep['trip_status']!='Planned':
                raise ValueError('Salida inexistente, inactiva o no disponible para reservas.')
            itinerary = db.all('''SELECT pd.visit_order,d.name AS destination_name,d.base_cost,
                t.name AS transport_name FROM package_destinations pd
                JOIN destinations d ON d.destination_id=pd.destination_id
                JOIN transport_type t ON t.transport_type_id=pd.transport_type_id
                WHERE pd.package_id=? ORDER BY pd.visit_order''',(dep['package_id'],))
            if len(itinerary) < 2:
                raise ValueError('El paquete debe contar con dos destinos como mínimo.')
            n = len(normalized)
            affected,_ = db.execute('''UPDATE package_departures SET available_slots=available_slots-?
                WHERE departure_id=? AND available_slots>=?''',(n,departure_id,n))
            if affected != 1:
                raise ValueError('La salida no tiene suficientes cupos disponibles.')
            amount = Decimal(str(dep['price'])) * n
            _, rid = db.execute('''INSERT INTO reservations
                (user_id,departure_id,reservation_date,number_of_people,total_amount,status)
                VALUES (?,?,?,?,?,?)''',(customer['user_id'],departure_id,date.today().isoformat(),n,str(amount),'confirmed'))
            passenger_ids = []
            for first,last,document in normalized:
                _,pid = db.execute('''INSERT INTO reservation_passengers
                   (reservation_id,first_name,last_name,document_number) VALUES (?,?,?,?)''',
                   (rid,first,last,document))
                passenger_ids.append(pid)
            itinerary_ids = []
            for item in itinerary:
                _, iid = db.execute('''INSERT INTO reservation_itinerary
                    (reservation_id,visit_order,destination_name,transport_name,agreed_cost)
                    VALUES (?,?,?,?,?)''',(
                    rid,item['visit_order'],item['destination_name'],item['transport_name'],str(item['base_cost'])))
                itinerary_ids.append(iid)
            status_id = db.value("SELECT trip_status_id FROM trip_status WHERE name='Planned'")
            for pid in passenger_ids:
                for iid in itinerary_ids:
                    db.execute('''INSERT INTO passenger_progress
                        (reservation_passenger_id,itinerary_id,trip_status_id)
                        VALUES (?,?,?)''',(pid,iid,status_id))
            return rid

    def listar_reservas(self, usuario, todas=False):
        session = exigir_sesion(usuario)
        if todas:
            exigir_admin(session)
        with sesion() as db:
            sql='''SELECT r.reservation_id,r.user_id,u.email,r.departure_id,p.name AS package_name,
                     d.start_date,d.end_date,r.reservation_date,r.number_of_people,r.total_amount,r.status
                     FROM reservations r
                     JOIN users u ON r.user_id=u.user_id
                     JOIN package_departures d ON r.departure_id=d.departure_id
                     JOIN packages p ON d.package_id=p.package_id'''
            if not todas:
                sql += ' WHERE r.user_id=?'
            sql += ' ORDER BY r.reservation_id DESC'
            return db.all(sql,() if todas else (session['user_id'],))

    def detalle(self, usuario, reservation_id):
        user=exigir_sesion(usuario)
        reservation_id=entero_positivo(reservation_id,'Reserva')
        with sesion() as db:
            reservation=db.one('SELECT * FROM reservations WHERE reservation_id=?',(reservation_id,))
            if reservation is None:
                raise ValueError('Reserva inexistente.')
            if reservation['user_id'] != user['user_id'] and user['role'] != 'admin':
                raise PermissionError('No puede consultar esta reserva.')
            passengers=db.all('SELECT * FROM reservation_passengers WHERE reservation_id=? ORDER BY reservation_passenger_id',
                              (reservation_id,))
            itinerary=db.all('SELECT * FROM reservation_itinerary WHERE reservation_id=? ORDER BY visit_order',
                             (reservation_id,))
            progress=db.all('''SELECT pr.progress_id,pr.reservation_passenger_id,pr.itinerary_id,
                ts.name AS trip_status,pr.started_at,pr.completed_at,pr.responsible_user_id,
                ri.destination_name,ri.visit_order,rp.first_name,rp.last_name
                FROM passenger_progress pr
                JOIN reservation_passengers rp ON rp.reservation_passenger_id=pr.reservation_passenger_id
                JOIN reservation_itinerary ri ON ri.itinerary_id=pr.itinerary_id
                JOIN trip_status ts ON ts.trip_status_id=pr.trip_status_id
                WHERE rp.reservation_id=? ORDER BY rp.reservation_passenger_id,ri.visit_order''',
                (reservation_id,))
            return {'reservation':reservation,'passengers':passengers,'itinerary':itinerary,'progress':progress}

    def cancelar(self, usuario, reservation_id):
        user=exigir_sesion(usuario)
        reservation_id=entero_positivo(reservation_id,'Reserva')
        with sesion(escritura=True) as db:
            reservation=db.one('SELECT * FROM reservations WHERE reservation_id=?',(reservation_id,))
            if not reservation:
                raise ValueError('Reserva inexistente.')
            if user['role']!='admin' and user['user_id']!=reservation['user_id']:
                raise PermissionError('No puede cancelar esta reserva.')
            if reservation['status']!='confirmed':
                raise ValueError('La reserva ya está cancelada.')
            dep=db.one('''SELECT ts.name AS state FROM package_departures pd
                JOIN trip_status ts ON ts.trip_status_id=pd.trip_status_id
                WHERE pd.departure_id=?''',(reservation['departure_id'],))
            if dep['state']!='Planned':
                raise ValueError('No se puede cancelar un viaje ya iniciado o finalizado.')
            affected,_=db.execute("UPDATE reservations SET status='cancelled' WHERE reservation_id=? AND status='confirmed'",
                                  (reservation_id,))
            if affected!=1:
                raise ValueError('No se pudo cancelar la reserva.')
            db.execute('UPDATE package_departures SET available_slots=available_slots+? WHERE departure_id=?',
                       (reservation['number_of_people'],reservation['departure_id']))

    def actualizar_progreso(self, admin, progress_id, status_name):
        session=exigir_admin(admin)
        progress_id=entero_positivo(progress_id,'Progreso')
        if status_name not in ('Planned','In Progress','Completed','Cancelled'):
            raise ValueError('Estado no válido.')
        with sesion(escritura=True) as db:
            record=db.one('''SELECT pr.progress_id,pr.started_at,pr.completed_at,
                    rp.reservation_id AS passenger_reservation,ri.reservation_id AS itinerary_reservation,
                    r.status AS reservation_status
                    FROM passenger_progress pr
                    JOIN reservation_passengers rp ON rp.reservation_passenger_id=pr.reservation_passenger_id
                    JOIN reservation_itinerary ri ON ri.itinerary_id=pr.itinerary_id
                    JOIN reservations r ON r.reservation_id=rp.reservation_id
                    WHERE pr.progress_id=?''',(progress_id,))
            if not record:
                raise ValueError('Registro de avance inexistente.')
            if record['passenger_reservation']!=record['itinerary_reservation']:
                raise ValueError('El itinerario y el pasajero no pertenecen a la misma reserva.')
            if record['reservation_status']=='cancelled' and status_name!='Cancelled':
                raise ValueError('La reserva está cancelada.')
            now=date.today().isoformat()
            started=record['started_at']
            completed=record['completed_at']
            if status_name=='In Progress' and started is None:
                started=now
            if status_name=='Completed':
                started=started or now
                completed=now
            status_id=db.value('SELECT trip_status_id FROM trip_status WHERE name=?',(status_name,))
            db.execute('''UPDATE passenger_progress SET trip_status_id=?,started_at=?,completed_at=?,
                responsible_user_id=? WHERE progress_id=?''',
                (status_id,started,completed,session['user_id'],progress_id))
