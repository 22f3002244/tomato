import json, math
from app.extensions import S, R
from app.models import User

def km(a, b):
    p, q = math.radians(a[0]), math.radians(b[0])
    h = math.sin((q - p) / 2) ** 2 + math.cos(p) * math.cos(q) * math.sin(math.radians(b[1] - a[1]) / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))

def snapshot(o):
    pos = R.geopos("riders:geo", o.rider_id)[0] if o.rider_id else None
    data = o.json() | {"rider_location": None, "eta_seconds": None}
    if pos and o.status in ("READY", "PICKED_UP"):
        here, shop = (pos[1], pos[0]), S.get(User, o.restaurant_id)
        stops = [here, (o.lat, o.lng)] if o.status == "PICKED_UP" else [here, (shop.lat, shop.lng), (o.lat, o.lng)]
        data["rider_location"] = {"lat": here[0], "lng": here[1]}
        data["eta_seconds"] = round(sum(km(x, y) for x, y in zip(stops, stops[1:])) / 5 * 1000)  # 5 m/s
    return data

def publish(o):
    R.publish(f"order:{o.id}", json.dumps(snapshot(o)))
