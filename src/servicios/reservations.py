from datetime import date
from decimal import Decimal

from complementos.validation import (
    MAX_PERSON_NAME_LENGTH,
    MAX_AMOUNT,
    MAX_PASSENGERS,
    MAX_DESCRIPTION_LENGTH,
    validate_document,
    validate_passenger_document,
    validate_identifier,
    validate_query_date_range,
    validate_text,
)
from dominio.passenger_progress import PassengerProgress
from dominio.reservation import Reservation
from dominio.reservation_itinerary import ReservationItinerary
from dominio.reservation_passenger import ReservationPassenger
from dominio.rules import positive_integer
from persistencia.connection import session
from persistencia.departure_dao import DepartureDAO
from persistencia.itinerary_dao import ItineraryDAO
from persistencia.package_dao import PackageDAO
from persistencia.package_destination_dao import PackageDestinationDAO
from persistencia.passenger_dao import PassengerDAO
from persistencia.progress_dao import ProgressDAO
from persistencia.progress_history_dao import ProgressHistoryDAO
from persistencia.reservation_dao import ReservationDAO
from persistencia.trip_status_dao import TripStatusDAO
from servicios.authentication import require_admin, require_customer, require_session
from servicios.payments import PaymentValidator


class ReservationService:
    def __init__(self, payment_validator=None):
        self.payment_validator = payment_validator or PaymentValidator()

    def book(self, usuario, departure_id, passengers, payment_confirmed):
        customer = require_customer(usuario)
        departure_id = positive_integer(departure_id, 'Salida')
        if not isinstance(passengers, (list, tuple)) or not passengers:
            raise ValueError('Debe registrar al menos un pasajero.')
        if len(passengers) > MAX_PASSENGERS:
            raise ValueError(f'Cada reserva admite como máximo {MAX_PASSENGERS} pasajeros.')
        seen = set()
        travelers = []
        for passenger in passengers:
            if not isinstance(passenger, (list, tuple)) or len(passenger) not in (3, 4):
                raise ValueError('Cada pasajero necesita nombre, apellido y documento.')
            first = validate_text(passenger[0], 'Nombre del pasajero', MAX_PERSON_NAME_LENGTH, kind='person')
            last = validate_text(passenger[1], 'Apellido del pasajero', MAX_PERSON_NAME_LENGTH, kind='person')
            document = (validate_passenger_document(passenger[2], passenger[3])
                        if len(passenger) == 4 else validate_document(passenger[2]))
            if document in seen:
                raise ValueError('Los documentos no pueden repetirse en la misma reserva.')
            seen.add(document)
            travelers.append(ReservationPassenger(0, 0, first, last, document))
        if not self.payment_validator.verify(payment_confirmed):
            raise ValueError('Debe confirmar el pago para registrar la reserva.')
        with session(write=True) as db:
            dep = DepartureDAO.get_model(departure_id, db)
            detail = DepartureDAO.get_booking_details(db, departure_id)
            if dep is None or detail is None or not detail['is_active'] or detail['trip_status'] != 'Planned':
                raise ValueError('Salida inexistente, inactiva o no disponible para reservas.')
            if dep.start_date < date.today():
                raise ValueError('No se puede reservar una salida cuya fecha ya pasó.')
            itinerary = PackageDestinationDAO.get_booking_snapshot(db, dep.package_id)
            if len(itinerary) < 2:
                raise ValueError('El paquete debe contar con dos destinos como mínimo.')
            n = len(travelers)
            if not dep.has_availability(n):
                raise ValueError('La salida no tiene suficientes cupos disponibles.')
            if not DepartureDAO.claim_slots(db, departure_id, n):
                raise ValueError('La salida no tiene suficientes cupos disponibles.')
            dep.update_slots(n)
            amount = dep.price * n
            if amount > MAX_AMOUNT:
                raise ValueError('El monto total supera el máximo permitido por la base de datos.')
            reservation = Reservation(0, customer['user_id'], departure_id, date.today(), n, amount, 'pending')
            reservation.confirm()
            reservation.reservation_id = ReservationDAO.create_model(reservation, db)
            passenger_ids = []
            for traveler in travelers:
                traveler.reservation_id = reservation.reservation_id
                traveler.reservation_passenger_id = PassengerDAO.create_model(traveler, db)
                passenger_ids.append(traveler.reservation_passenger_id)
            itinerary_ids = []
            for item in itinerary:
                stage = ReservationItinerary(
                    0, reservation.reservation_id, item['visit_order'], item['destination_name'],
                    item['transport_name'], Decimal(str(item['base_cost'])),
                )
                stage.itinerary_id = ItineraryDAO.create_model(stage, db)
                itinerary_ids.append(stage.itinerary_id)
            initial = db.one("SELECT * FROM trip_status WHERE name='Planned'")
            if initial is None:
                raise RuntimeError('No está configurado el estado inicial del seguimiento.')
            initial_status = TripStatusDAO.as_model(initial)
            for passenger_id in passenger_ids:
                for itinerary_id in itinerary_ids:
                    progress = PassengerProgress(0, passenger_id, itinerary_id, initial_status.trip_status_id, None, None, None)
                    progress.progress_id = ProgressDAO.create_model(progress, db)
                    ProgressHistoryDAO.record(
                        db, progress.progress_id, None, initial_status.trip_status_id,
                        notes='Seguimiento creado al confirmar la reserva',
                    )
            return reservation.reservation_id

    def list_reservations(self, user, all_records=False):
        authenticated = require_admin(user) if all_records else require_customer(user)
        with session() as db:
            records = ReservationDAO.list_detailed(db, None if all_records else authenticated['user_id'])
            return [{
                **row,
                'user_id': (reservation := ReservationDAO.as_model(row)).user_id,
                'departure_id': reservation.departure_id,
                'reservation_date': reservation.reservation_date.isoformat(),
                'number_of_people': reservation.number_of_people,
                'total_amount': str(reservation.total_amount),
                'status': reservation.status,
            } for row in records]

    def get_passengers_by_filters(self, admin, package_id=None, start_date=None, end_date=None, status=None):
        require_admin(admin)
        if package_id is not None:
            package_id = validate_identifier(package_id, 'Paquete')
        start, end = validate_query_date_range(start_date, end_date)
        valid_statuses = ('Planned', 'In Progress', 'Completed', 'Cancelled')
        if status is not None and status not in valid_statuses:
            raise ValueError('El estado del pasajero no es válido.')
        with session() as db:
            if package_id is not None and PackageDAO.get_model(package_id, db) is None:
                raise ValueError('El paquete seleccionado no existe.')
            rows = PassengerDAO.list_for_report(
                db, package_id, start.isoformat() if start else None,
                end.isoformat() if end else None,
            )
            report = []
            for row in rows:
                passenger = PassengerDAO.get_model(row['reservation_passenger_id'], db)
                total = int(row['total_stages'])
                completed = int(row['completed_stages'] or 0)
                active = int(row['active_stages'] or 0)
                cancelled = int(row['cancelled_stages'] or 0)
                if row['reservation_status'] == 'cancelled' or (total > 0 and cancelled == total):
                    passenger_status = 'Cancelled'
                elif total > 0 and completed == total:
                    passenger_status = 'Completed'
                elif active > 0 or completed > 0 or cancelled > 0:
                    passenger_status = 'In Progress'
                else:
                    passenger_status = 'Planned'
                if status is not None and passenger_status != status:
                    continue
                report.append({
                    'reservation_passenger_id': passenger.reservation_passenger_id,
                    'first_name': passenger.first_name,
                    'last_name': passenger.last_name,
                    'document_number': passenger.document_number,
                    'reservation_id': row['reservation_id'],
                    'package_id': row['package_id'],
                    'package_name': row['package_name'],
                    'departure_id': row['departure_id'],
                    'start_date': row['start_date'],
                    'status': passenger_status,
                    'completed_stages': completed,
                    'total_stages': total,
                })
            return report

    def list_customer_tracking_changes(self, usuario, reservation_id=None):
        customer = require_customer(usuario)
        if reservation_id is not None:
            reservation_id = validate_identifier(reservation_id, 'Reserva')
        with session() as db:
            if reservation_id is not None:
                reservation = ReservationDAO.get_model(reservation_id, db)
                if reservation is None or reservation.user_id != customer['user_id']:
                    raise PermissionError('No puede consultar el seguimiento de esta reserva.')
            return ProgressHistoryDAO.list_customer_changes(
                db, customer['user_id'], reservation_id,
            )

    def get_details(self, usuario, reservation_id):
        user = require_session(usuario)
        reservation_id = positive_integer(reservation_id, 'Reserva')
        with session() as db:
            reservation = ReservationDAO.get_model(reservation_id, db)
            if reservation is None:
                raise ValueError('Reserva inexistente.')
            if user['role'] == 'customer' and reservation.user_id != user['user_id']:
                raise PermissionError('No puede consultar esta reserva.')
            passenger_records = PassengerDAO.list_for_reservation(db, reservation_id)
            itinerary_records = ItineraryDAO.list_for_reservation(db, reservation_id)
            progress_records = ProgressDAO.list_for_reservation(db, reservation_id)
            passengers = [vars(PassengerDAO.as_model(record)).copy() for record in passenger_records]
            itinerary = []
            for record in itinerary_records:
                stage = ItineraryDAO.as_model(record)
                itinerary.append({
                    'itinerary_id': stage.itinerary_id,
                    'reservation_id': stage.reservation_id,
                    'visit_order': stage.visit_order,
                    'destination_name': stage.destination_name,
                    'transport_name': stage.transport_name,
                    'agreed_cost': str(stage.agreed_cost),
                })
            progress = []
            for record in progress_records:
                stage = ProgressDAO.get_model(record['progress_id'], db)
                progress.append({
                    **record,
                    'progress_id': stage.progress_id,
                    'reservation_passenger_id': stage.reservation_passenger_id,
                    'itinerary_id': stage.itinerary_id,
                    'started_at': stage.started_at.isoformat() if stage.started_at else None,
                    'completed_at': stage.completed_at.isoformat() if stage.completed_at else None,
                    'responsible_user_id': stage.responsible_user_id,
                })
            return {
                'reservation': {
                    'reservation_id': reservation.reservation_id,
                    'user_id': reservation.user_id,
                    'departure_id': reservation.departure_id,
                    'reservation_date': reservation.reservation_date.isoformat(),
                    'number_of_people': reservation.number_of_people,
                    'total_amount': str(reservation.total_amount),
                    'status': reservation.status,
                },
                'passengers': passengers,
                'itinerary': itinerary,
                'progress': progress,
            }

    def cancel(self, usuario, reservation_id):
        user = require_session(usuario)
        reservation_id = positive_integer(reservation_id, 'Reserva')
        with session(write=True) as db:
            reservation = ReservationDAO.get_model(reservation_id, db)
            if reservation is None:
                raise ValueError('Reserva inexistente.')
            if user['role'] == 'customer' and user['user_id'] != reservation.user_id:
                raise PermissionError('No puede cancelar esta reserva.')
            if reservation.status != 'confirmed':
                raise ValueError('La reserva ya está cancelada.')
            dep_status = DepartureDAO.get_status(db, reservation.departure_id)
            if dep_status is None or dep_status['state'] != 'Planned':
                raise ValueError('No se puede cancelar un viaje ya iniciado o finalizado.')
            if not ReservationDAO.cancel_confirmed(db, reservation_id):
                raise ValueError('No se pudo cancelar la reserva.')
            reservation.status = 'cancelled'
            DepartureDAO.restore_slots(db, reservation.departure_id, reservation.number_of_people)

    def get_progress_history(self, usuario, reservation_id, progress_id):
        user = require_session(usuario)
        reservation_id = validate_identifier(reservation_id, 'Reserva')
        progress_id = validate_identifier(progress_id, 'Progreso')
        if user['role'] not in ('admin', 'customer'):
            raise PermissionError('Rol no autorizado para consultar el seguimiento.')
        with session() as db:
            reservation = ReservationDAO.get_model(reservation_id, db)
            if reservation is None:
                raise ValueError('Reserva inexistente.')
            if user['role'] == 'customer' and reservation.user_id != user['user_id']:
                raise PermissionError('No puede consultar el historial de esta reserva.')
            current = db.one('''SELECT pr.progress_id, pr.reservation_passenger_id,
                rp.first_name AS passenger_first_name, rp.last_name AS passenger_last_name,
                ri.destination_name, ri.visit_order, ts.name AS current_status
                FROM passenger_progress pr
                JOIN reservation_passengers rp ON rp.reservation_passenger_id=pr.reservation_passenger_id
                JOIN reservation_itinerary ri ON ri.itinerary_id=pr.itinerary_id
                JOIN trip_status ts ON ts.trip_status_id=pr.trip_status_id
                WHERE pr.progress_id=? AND rp.reservation_id=? AND ri.reservation_id=?''',
                (progress_id, reservation_id, reservation_id))
            if current is None:
                raise ValueError('El avance no pertenece a la reserva seleccionada.')
            progress = ProgressDAO.get_model(progress_id, db)
            passenger = PassengerDAO.get_model(progress.reservation_passenger_id, db)
            events = ProgressHistoryDAO.list_for_progress(db, progress_id)
            result_events = []
            for event in events:
                change = ProgressHistoryDAO.get_model(event['history_id'], db)
                result_events.append({
                    **event,
                    'history_id': change.history_id,
                    'progress_id': change.progress_id,
                    'changed_at': change.changed_at.strftime('%Y-%m-%d %H:%M:%S.%f'),
                    'responsible_user_id': change.responsible_user_id,
                    'notes': change.notes,
                })
            return {
                'reservation_id': reservation.reservation_id,
                'passenger_name': f'{passenger.first_name} {passenger.last_name}',
                'destination_name': current['destination_name'],
                'visit_order': current['visit_order'],
                'current_status': current['current_status'],
                'events': result_events,
            }

    def update_progress(self, admin, progress_id, status_name, notes=None):
        authenticated = require_admin(admin)
        progress_id = validate_identifier(progress_id, 'Progreso')
        if status_name not in ('Planned', 'In Progress', 'Completed', 'Cancelled'):
            raise ValueError('Estado no válido.')
        if notes is not None:
            notes = validate_text(notes, 'Observación', MAX_DESCRIPTION_LENGTH, allow_empty=True, kind='description')
        with session(write=True) as db:
            record = ProgressDAO.get_tracking_details(db, progress_id)
            if record is None:
                raise ValueError('Registro de avance inexistente.')
            if record['passenger_reservation'] != record['itinerary_reservation']:
                raise ValueError('El itinerario y el pasajero no pertenecen a la misma reserva.')
            if record['reservation_status'] == 'cancelled' and status_name != 'Cancelled':
                raise ValueError('La reserva está cancelada.')
            row = db.one('SELECT * FROM trip_status WHERE name=?', (status_name,))
            if row is None:
                raise ValueError('El estado seleccionado no está registrado en la base de datos.')
            status = TripStatusDAO.as_model(row)
            progress = ProgressDAO.get_model(progress_id, db)
            if progress.trip_status_id == status.trip_status_id:
                return False
            previous_status = progress.trip_status_id
            if status_name == 'Planned':
                progress.started_at = None
                progress.completed_at = None
            elif status_name == 'In Progress':
                progress.mark_started()
                progress.completed_at = None
            elif status_name == 'Completed':
                progress.mark_completed()
            else:
                progress.completed_at = None
            progress.trip_status_id = status.trip_status_id
            progress.responsible_user_id = authenticated['user_id']
            if ProgressDAO.update_model(progress, db) != 1:
                raise RuntimeError('No fue posible actualizar el seguimiento.')
            ProgressHistoryDAO.record(
                db, progress_id, previous_status, status.trip_status_id,
                authenticated['user_id'], notes,
            )
            return True
