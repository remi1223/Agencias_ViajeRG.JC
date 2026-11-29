from persistencia.connection import sesion


class UserDAO:
    def get_user_by_email(self, email):
        with sesion() as db:
            return db.one('SELECT * FROM users WHERE email=?',(email.strip().lower(),))

    def get_user_by_id(self, user_id):
        with sesion() as db:
            return db.one('SELECT user_id,first_name,last_name,email,role FROM users WHERE user_id=?',(user_id,))

    def list_users(self):
        with sesion() as db:
            return db.all('SELECT user_id,first_name,last_name,email,role FROM users ORDER BY user_id')


class DestinationDAO:
    def get_by_id(self, destination_id):
        with sesion() as db:
            return db.one('SELECT * FROM destinations WHERE destination_id=?',(destination_id,))


class PackageDAO:
    def get_by_id(self, package_id):
        with sesion() as db:
            return db.one('SELECT * FROM packages WHERE package_id=?',(package_id,))


class ReservationDAO:
    def get_by_id(self, reservation_id):
        with sesion() as db:
            return db.one('SELECT * FROM reservations WHERE reservation_id=?',(reservation_id,))
