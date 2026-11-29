import re
import hashlib
import hmac
import secrets

from dominio.reglas import texto
from persistencia.connection import sesion


EMAIL_PATTERN = re.compile(r'^[^\s@]+@[^\s@]+\.[^\s@]+$')


def crear_hash(password):
    password = texto(password, 'Contraseña', 128)
    if len(password.encode('utf8')) > 72 or len(password) < 8:
        raise ValueError('La contraseña debe tener al menos 8 caracteres y no exceder 72 bytes.')
    salt = secrets.token_bytes(16)
    work = hashlib.scrypt(password.encode('utf8'),salt=salt,n=16384,r=8,p=1,dklen=32)
    return f'scrypt$16384$8$1${salt.hex()}${work.hex()}'


def registrar_usuario(first_name, last_name, email, password, role='customer', admin=None):
    first_name = texto(first_name, 'Nombre', 80)
    last_name = texto(last_name, 'Apellido', 80)
    email = texto(email, 'Correo', 150).lower()
    if not EMAIL_PATTERN.fullmatch(email):
        raise ValueError('Correo electrónico no válido.')
    if role not in ('admin','customer'):
        raise ValueError('Rol no válido.')
    if role == 'admin':
        if admin is None:
            with sesion() as db:
                if db.value('SELECT COUNT(*) FROM users') != 0:
                    raise PermissionError('Solo un administrador puede crear otras cuentas admin.')
        else:
            exigir_admin(admin)
    password_hash = crear_hash(password)
    with sesion(escritura=True) as db:
        if db.one('SELECT user_id FROM users WHERE email=?', (email,)):
            raise ValueError('El correo ya está registrado.')
        _, uid = db.execute('INSERT INTO users (first_name,last_name,email,password_hash,role) VALUES (?,?,?,?,?)',
                            (first_name,last_name,email,password_hash,role))
        return uid


def autenticar(email, password):
    if not isinstance(email, str) or not isinstance(password, str):
        return None
    with sesion() as db:
        user = db.one('SELECT * FROM users WHERE email=?', (email.strip().lower(),))
    if not user:
        return None
    try:
        algo,n,r,p,salt,stored = user['password_hash'].split('$')
        if algo != 'scrypt' or (n,r,p) != ('16384','8','1'):
            return None
        computed = hashlib.scrypt(password.encode('utf8'),salt=bytes.fromhex(salt),n=16384,r=8,p=1,dklen=32)
        match = hmac.compare_digest(computed,bytes.fromhex(stored))
    except (ValueError, TypeError, AttributeError):
        return None
    return {key: value for key,value in user.items() if key != 'password_hash'} if match else None


def exigir_sesion(session):
    if not isinstance(session, dict) or not isinstance(session.get('user_id'), int):
        raise PermissionError('Debe iniciar sesión.')
    with sesion() as db:
        actual = db.one('SELECT user_id,first_name,last_name,email,role FROM users WHERE user_id=?', (session['user_id'],))
    if not actual or actual['email'] != session.get('email') or actual['role'] != session.get('role'):
        raise PermissionError('Sesión inválida o permisos modificados.')
    return actual


def exigir_admin(session):
    user = exigir_sesion(session)
    if user['role'] != 'admin':
        raise PermissionError('Acción exclusiva del administrador.')
    return user
