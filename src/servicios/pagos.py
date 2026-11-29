import hmac
import os


class ValidacionPago:
    def verificar(self, referencia):
        if os.getenv('PAYMENT_MODE', 'demo') != 'demo':
            raise RuntimeError('No existe integración con un proveedor de pagos real.')
        if not isinstance(referencia, str):
            return False
        return hmac.compare_digest(referencia.strip().upper(), 'DEMO-OK')
