import json
import math
from app.extensions import S, R
from app.models import User


def km(point_a, point_b):
    lat1 = math.radians(point_a[0])
    lat2 = math.radians(point_b[0])
    dlat = lat2 - lat1
    dlng = math.radians(point_b[1] - point_a[1])

    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlng / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))


def snapshot(order):
    pos = None
    if order.rider_id:
        pos = R.geopos("riders:geo", order.rider_id)[0]

    data = dict(order.json())
    data["rider_location"] = None
    data["eta_seconds"] = None

    if pos and order.status in ("READY", "PICKED_UP"):
        rider_coords = (pos[1], pos[0])
        customer_coords = (order.lat, order.lng)

        if order.status == "PICKED_UP":
            stops = [rider_coords, customer_coords]
        else:
            shop = S.get(User, order.restaurant_id)
            shop_coords = (shop.lat, shop.lng)
            stops = [rider_coords, shop_coords, customer_coords]

        total_km = 0.0
        for i in range(len(stops) - 1):
            total_km += km(stops[i], stops[i + 1])

        data["rider_location"] = {
            "lat": rider_coords[0],
            "lng": rider_coords[1],
        }
        data["eta_seconds"] = round(total_km / 5 * 1000)

    return data


def publish(order):
    payload = json.dumps(snapshot(order))
    R.publish(f"order:{order.id}", payload)
