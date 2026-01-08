import random
import string


def generate_order_id():
    return "order_" + "".join(
        random.choices(string.ascii_letters + string.digits, k=16)
    )

def generate_payment_id():
    return "pay_" + "".join(
        random.choices(string.ascii_letters + string.digits, k=16)
    )
