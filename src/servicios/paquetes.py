from datetime import date
from decimal import Decimal

from dominio.reglas import entero_positivo, monto, rango_fechas, texto
from persistencia.connection import sesion
from servicios.autenticacion import exigir_admin


class PaquetesService:
    def listar_paquetes(self, solo_activos=False):
        with sesion() as db:
            where = 'WHERE p.is_active=1' if solo_activos else ''
            return db.all(f'''SELECT p.package_id,p.name,p.base_price,p.is_active,
                (SELECT COUNT(*) FROM package_destinations pd WHERE pd.package_id=p.package_id) AS destinations_count
                FROM packages p {where} ORDER BY p.package_id''')

    def itinerario(self, package_id):
        with sesion() as db:
            return db.all('''SELECT pd.visit_order,d.destination_id,d.name AS destination,
                    d.base_cost,d.is_active,t.transport_type_id,t.name AS transport
                    FROM package_destinations pd
                    JOIN destinations d ON d.destination_id=pd.destination_id
                    JOIN transport_type t ON t.transport_type_id=pd.transport_type_id
                    WHERE pd.package_id=? ORDER BY pd.visit_order''',
                    (entero_positivo(package_id,'Paquete'),))

    def listar_salidas(self, solo_disponibles=False):
        with sesion() as db:
            sql = '''SELECT dep.departure_id,dep.package_id,p.name AS package_name,
                dep.start_date,dep.end_date,dep.price,dep.available_slots,
                ts.name AS trip_status,p.is_active
                FROM package_departures dep
                JOIN packages p ON p.package_id=dep.package_id
                JOIN trip_status ts ON ts.trip_status_id=dep.trip_status_id'''
            if solo_disponibles:
                sql += " WHERE p.is_active=1 AND dep.available_slots>0 AND ts.name='Planned'"
            return db.all(sql+' ORDER BY dep.start_date,dep.departure_id')

    def _validar_etapas(self, db, stops):
        if not isinstance(stops, (list,tuple)) or len(stops) < 2:
            raise ValueError('El paquete necesita al menos dos destinos.')
        seen = set()
        total = Decimal('0')
        for index,pair in enumerate(stops, start=1):
            if not isinstance(pair,(list,tuple)) or len(pair)!=2:
                raise ValueError('Cada destino necesita un ID y un transporte.')
            did = entero_positivo(pair[0],'ID destino')
            tid = entero_positivo(pair[1],'ID transporte')
            if did in seen:
                raise ValueError('No se puede repetir el mismo destino en un paquete.')
            seen.add(did)
            destination = db.one('SELECT base_cost,is_active FROM destinations WHERE destination_id=?',(did,))
            if not destination or not destination['is_active']:
                raise ValueError(f'El destino {did} no existe o está inactivo.')
            if not db.one('SELECT 1 AS found FROM transport_type WHERE transport_type_id=?',(tid,)):
                raise ValueError(f'El transporte {tid} no existe.')
            total += Decimal(str(destination['base_cost']))
        return total

    def crear_paquete(self, admin, name, base_price, stops, start_date, end_date, slots, price=None):
        exigir_admin(admin)
        name = texto(name,'Nombre del paquete',150)
        base = monto(base_price,'Precio base')
        first,last = rango_fechas(start_date,end_date)
        slots = entero_positivo(slots,'Cupos')
        with sesion(escritura=True) as db:
            cost = self._validar_etapas(db,stops)
            effective_price = monto(price,'Precio de salida') if price is not None else base+cost
            _,package_id = db.execute('INSERT INTO packages (name,base_price,is_active) VALUES (?,?,1)',
                                      (name,str(base)))
            for order,(destination_id,transport_type_id) in enumerate(stops,start=1):
                db.execute('''INSERT INTO package_destinations (package_id,destination_id,transport_type_id,visit_order)
                              VALUES (?,?,?,?)''', (package_id,int(destination_id),int(transport_type_id),order))
            status_id = db.value("SELECT trip_status_id FROM trip_status WHERE name='Planned'")
            _,departure_id = db.execute('''INSERT INTO package_departures
                (package_id,trip_status_id,start_date,end_date,available_slots,price)
                VALUES (?,?,?,?,?,?)''',(package_id,status_id,first.isoformat(),last.isoformat(),slots,str(effective_price)))
            return package_id,departure_id

    def nueva_salida(self, admin, package_id, start_date, end_date, slots, price=None):
        exigir_admin(admin)
        package_id = entero_positivo(package_id,'Paquete')
        first,last = rango_fechas(start_date,end_date)
        slots = entero_positivo(slots,'Cupos')
        with sesion(escritura=True) as db:
            pkg = db.one('SELECT * FROM packages WHERE package_id=?',(package_id,))
            if not pkg or not pkg['is_active']:
                raise ValueError('Paquete inexistente o inactivo.')
            stops = db.all('SELECT destination_id,transport_type_id FROM package_destinations WHERE package_id=? ORDER BY visit_order',
                           (package_id,))
            cost = self._validar_etapas(db,[(x['destination_id'],x['transport_type_id']) for x in stops])
            effective = monto(price,'Precio') if price is not None else Decimal(str(pkg['base_price']))+cost
            status_id = db.value("SELECT trip_status_id FROM trip_status WHERE name='Planned'")
            _,departure_id = db.execute('''INSERT INTO package_departures
                (package_id,trip_status_id,start_date,end_date,available_slots,price)
                VALUES (?,?,?,?,?,?)''',(package_id,status_id,first.isoformat(),last.isoformat(),slots,str(effective)))
            return departure_id

    def desactivar_paquete(self, admin, package_id):
        exigir_admin(admin)
        with sesion(escritura=True) as db:
            affected,_ = db.execute('UPDATE packages SET is_active=0 WHERE package_id=?',
                                    (entero_positivo(package_id,'Paquete'),))
            if not affected:
                raise ValueError('No se encontró el paquete.')

    def estado_salida(self, admin, departure_id, status_name):
        exigir_admin(admin)
        if status_name not in ('Planned','In Progress','Completed','Cancelled'):
            raise ValueError('Estado no válido.')
        with sesion(escritura=True) as db:
            status_id = db.value('SELECT trip_status_id FROM trip_status WHERE name=?',(status_name,))
            affected,_ = db.execute('UPDATE package_departures SET trip_status_id=? WHERE departure_id=?',
                                    (status_id,entero_positivo(departure_id,'Salida')))
            if not affected:
                raise ValueError('Salida inexistente.')
