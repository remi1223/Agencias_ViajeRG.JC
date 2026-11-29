from dominio.reglas import entero_positivo, monto, texto
from persistencia.connection import sesion
from servicios.autenticacion import exigir_admin


class CatalogoService:
    def listar_paises(self):
        with sesion() as db:
            return db.all('SELECT country_id,name FROM countries ORDER BY name')

    def agregar_pais(self, admin, name):
        exigir_admin(admin)
        with sesion(escritura=True) as db:
            _, id_nuevo = db.execute('INSERT INTO countries (name) VALUES (?)', (texto(name,'País',100),))
            return id_nuevo

    def listar_destinos(self, solo_activos=False):
        with sesion() as db:
            sql = '''SELECT d.destination_id,d.name,c.name AS country,d.description,d.base_cost,d.is_active
                     FROM destinations d JOIN countries c ON c.country_id=d.country_id'''
            if solo_activos:
                sql += ' WHERE d.is_active=1'
            return db.all(sql+' ORDER BY d.destination_id')

    def agregar_destino(self, admin, name, country_id, base_cost, description=''):
        exigir_admin(admin)
        name = texto(name,'Destino',120)
        country_id = entero_positivo(country_id,'País')
        cost = monto(base_cost,'Costo base')
        with sesion(escritura=True) as db:
            if not db.one('SELECT 1 AS found FROM countries WHERE country_id=?',(country_id,)):
                raise ValueError('El país no existe.')
            _, id_nuevo = db.execute('''INSERT INTO destinations (name,country_id,description,base_cost,is_active)
                   VALUES (?,?,?,?,1)''',(name,country_id,description.strip() if description else None,str(cost)))
            return id_nuevo

    def editar_destino(self, admin, destination_id, name, country_id, base_cost, description=''):
        exigir_admin(admin)
        destination_id = entero_positivo(destination_id,'Destino')
        country_id = entero_positivo(country_id,'País')
        with sesion(escritura=True) as db:
            if not db.one('SELECT 1 AS found FROM countries WHERE country_id=?',(country_id,)):
                raise ValueError('País inexistente.')
            count,_ = db.execute('''UPDATE destinations SET name=?,country_id=?,base_cost=?,description=?
                                      WHERE destination_id=?''',(
                texto(name,'Destino',120),country_id,str(monto(base_cost,'Costo')),
                description.strip() if description else None,destination_id))
            if not count:
                raise ValueError('Destino inexistente.')

    def desactivar_destino(self, admin, destination_id):
        exigir_admin(admin)
        with sesion(escritura=True) as db:
            count,_ = db.execute('UPDATE destinations SET is_active=0 WHERE destination_id=?',
                                 (entero_positivo(destination_id,'Destino'),))
            if not count:
                raise ValueError('Destino inexistente.')

    def listar_transportes(self):
        with sesion() as db:
            return db.all('SELECT * FROM transport_type ORDER BY transport_type_id')

    def listar_estados(self):
        with sesion() as db:
            return db.all('SELECT * FROM trip_status ORDER BY trip_status_id')
