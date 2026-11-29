from datetime import date, datetime
from decimal import Decimal, InvalidOperation


def texto(value, label, max_length=255):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'{label} es obligatorio.')
    value = value.strip()
    if len(value) > max_length:
        raise ValueError(f'{label} supera {max_length} caracteres.')
    return value


def entero_positivo(value, label):
    try:
        number = int(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f'{label} debe ser un entero positivo.') from error
    if str(value).strip() != str(number) or number <= 0:
        raise ValueError(f'{label} debe ser un entero positivo.')
    return number


def monto(value, label, positivo=False):
    try:
        number = Decimal(str(value))
    except (TypeError, ValueError, InvalidOperation) as error:
        raise ValueError(f'{label} no es válido.') from error
    if not number.is_finite() or number < 0 or (positivo and number == 0):
        raise ValueError(f'{label} no puede ser negativo ni inválido.')
    if number.as_tuple().exponent < -2:
        raise ValueError(f'{label} permite como máximo dos decimales.')
    if number > Decimal('9999999999.99'):
        raise ValueError(f'{label} es demasiado alto.')
    return number


def fecha(value, label):
    if isinstance(value, date):
        return value
    try:
        return datetime.strptime(str(value).strip(), '%Y-%m-%d').date()
    except (ValueError, TypeError) as error:
        raise ValueError(f'{label} debe tener formato AAAA-MM-DD.') from error


def rango_fechas(start, end):
    first = fecha(start, 'Fecha de inicio')
    last = fecha(end, 'Fecha de término')
    if last < first:
        raise ValueError('La fecha de término no puede anteceder a la de inicio.')
    return first, last
