import hmac


class PaymentValidator:
    def verify(self, referencia):
        if not isinstance(referencia, str):
            return False
        return hmac.compare_digest(referencia.strip().upper(), 'DEMO-OK')
