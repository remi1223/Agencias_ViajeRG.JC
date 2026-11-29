from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass
class User:
    user_id: int
    first_name: str
    last_name: str
    email: str
    password_hash: str
    role: str

    def show_data(self):
        return f'{self.user_id} | {self.first_name} {self.last_name} | {self.email} | {self.role}'


@dataclass
class Country:
    country_id: int
    name: str

    def show_data(self):
        return f'{self.country_id} | {self.name}'


@dataclass
class Destination:
    destination_id: int
    name: str
    country_id: int
    description: str | None
    base_cost: Decimal
    is_active: bool

    def show_data(self):
        return f'{self.destination_id} | {self.name} | {self.base_cost} | {"Active" if self.is_active else "Inactive"}'

    def retire(self):
        self.is_active = False


@dataclass
class TransportType:
    transport_type_id: int
    name: str
    description: str | None

    def show_data(self):
        return f'{self.transport_type_id} | {self.name}'


@dataclass
class TripStatus:
    trip_status_id: int
    name: str
    description: str | None

    def show_data(self):
        return f'{self.trip_status_id} | {self.name}'


@dataclass
class Package:
    package_id: int
    name: str
    base_price: Decimal
    is_active: bool

    def show_data(self):
        return f'{self.package_id} | {self.name} | {self.base_price}'

    def validate_itinerary(self, stops=None):
        if stops is None:
            return False
        stops = list(stops)
        return len(stops) >= 2 and len(set(stops)) == len(stops)


@dataclass
class PackageDestination:
    package_id: int
    destination_id: int
    transport_type_id: int
    visit_order: int

    def show_data(self):
        return f'{self.package_id} | {self.visit_order} | {self.destination_id} | {self.transport_type_id}'


@dataclass
class PackageDeparture:
    departure_id: int
    package_id: int
    trip_status_id: int
    start_date: date
    end_date: date
    available_slots: int
    price: Decimal

    def has_availability(self, people):
        return isinstance(people,int) and people>0 and self.available_slots>=people

    def update_slots(self, people):
        if not self.has_availability(people):
            raise ValueError('No hay cupos suficientes.')
        self.available_slots-=people


@dataclass
class Reservation:
    reservation_id: int
    user_id: int
    departure_id: int
    reservation_date: date
    number_of_people: int
    total_amount: Decimal
    status: str

    def show_data(self):
        return f'{self.reservation_id} | Salida {self.departure_id} | {self.number_of_people} | {self.total_amount}'

    def confirm(self):
        self.status = 'confirmed'


@dataclass
class ReservationPassenger:
    reservation_passenger_id: int
    reservation_id: int
    first_name: str
    last_name: str
    document_number: str

    def show_data(self):
        return f'{self.reservation_passenger_id} | {self.first_name} {self.last_name} | {self.document_number}'


@dataclass
class ReservationItinerary:
    itinerary_id: int
    reservation_id: int
    visit_order: int
    destination_name: str
    transport_name: str
    agreed_cost: Decimal

    def show_data(self):
        return f'{self.visit_order} | {self.destination_name} | {self.transport_name} | {self.agreed_cost}'


@dataclass
class PassengerProgress:
    progress_id: int
    reservation_passenger_id: int
    itinerary_id: int
    trip_status_id: int
    started_at: date | None
    completed_at: date | None
    responsible_user_id: int | None

    def mark_started(self):
        self.started_at = self.started_at or date.today()

    def mark_completed(self):
        self.mark_started()
        self.completed_at = date.today()
