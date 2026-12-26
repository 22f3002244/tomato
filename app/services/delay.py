import time


def delay_reason(order):
    minutes_elapsed = (time.time() - order.created) / 60

    if order.status in ("DELIVERED", "CANCELLED") or minutes_elapsed < 30:
        return "NOT_LATE"

    if not order.paid:
        return "AWAITING_PAYMENT"

    if order.status in ("PLACED", "ACCEPTED"):
        return "RESTAURANT_SLOW"

    if not order.rider_id:
        return "NO_RIDER"

    return "RIDER_TRANSIT"
