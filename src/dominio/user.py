from dataclasses import dataclass
from datetime import date, datetime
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

