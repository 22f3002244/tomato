import time

def delay_reason(o):
    mins = (time.time() - o.created) / 60
    if o.status in ("DELIVERED", "CANCELLED") or mins < 30:
        return "NOT_LATE"
    if not o.paid:
        return "AWAITING_PAYMENT"
    if o.status in ("PLACED", "ACCEPTED"):
        return "RESTAURANT_SLOW"
    return "NO_RIDER" if not o.rider_id else "RIDER_TRANSIT"
