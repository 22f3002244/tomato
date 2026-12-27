from flask import Blueprint, jsonify, render_template

bp = Blueprint("web", __name__)

TAGS = [
    {"name": "1. Auth", "description": "Create an account or log in to get your access token."},
    {"name": "2. Orders", "description": "Place an order, check its status, update progress, or watch live updates."},
    {"name": "3. Payments", "description": "Mark an order as paid via signed payment webhook."},
    {"name": "4. Riders", "description": "Update rider GPS location, view nearby delivery offers, and accept a job."},
    {"name": "5. Support", "description": "Ask a plain-English question about your order status or delay."},
    {"name": "6. Testing", "description": "Quickly generate test riders, restaurants, and customers (dev only)."},
]

SPECS = {
    ("/api/auth/register", "post"): {
        "tags": ["1. Auth"],
        "summary": "Create a new account",
        "description": "Register as a customer, restaurant, or rider. Password must be at least 8 characters. Restaurants must include lat/lng.",
        "body": {"email": "newuser@tomato.test", "password": "Test@1234", "role": "customer"},
    },
    ("/api/auth/login", "post"): {
        "tags": ["1. Auth"],
        "summary": "Log in and get your token",
        "description": "Use a seeded demo account (customer@tomato.test, restaurant@tomato.test, rider@tomato.test, or admin@tomato.test) with password Test@1234, then copy the returned token into the Authorize button above.",
        "body": {"email": "customer@tomato.test", "password": "Test@1234"},
    },
    ("/api/orders", "post"): {
        "tags": ["2. Orders"],
        "summary": "Place a new food order (Customer)",
        "description": "Creates an order at a restaurant. Requires a unique Idempotency-Key header so accidental double-clicks don't create duplicate orders.",
        "auth": True,
        "params": [
            {"name": "Idempotency-Key", "in": "header", "required": True, "schema": {"type": "string", "default": "order-demo-1"}}
        ],
        "body": {"restaurant_id": 2, "items": [{"name": "Margherita Pizza", "qty": 2, "price": 150}]},
    },
    ("/api/orders/{oid}", "get"): {
        "tags": ["2. Orders"],
        "summary": "View order details",
        "description": "Returns the current status, total, payment state, and assigned rider for an order.",
        "auth": True,
        "params": [{"name": "oid", "in": "path", "required": True, "schema": {"type": "integer", "default": 1}}],
    },
    ("/api/orders/{oid}/status", "post"): {
        "tags": ["2. Orders"],
        "summary": "Update order status",
        "description": "Move an order forward: Restaurant sets ACCEPTED -> READY; Rider sets PICKED_UP -> DELIVERED.",
        "auth": True,
        "params": [{"name": "oid", "in": "path", "required": True, "schema": {"type": "integer", "default": 1}}],
        "body": {"status": "ACCEPTED"},
    },
    ("/api/orders/{oid}/track", "get"): {
        "tags": ["2. Orders"],
        "summary": "Stream live order updates (SSE)",
        "description": "Opens a live event stream with order status, rider coordinates, and ETA. Easier to view on the Home page tracker.",
        "auth": True,
        "params": [{"name": "oid", "in": "path", "required": True, "schema": {"type": "integer", "default": 1}}],
    },
    ("/api/payments/webhook", "post"): {
        "tags": ["3. Payments"],
        "summary": "Confirm payment (Signed Webhook)",
        "description": "Receives payment confirmation with an X-Signature HMAC header (t=<timestamp>,v1=<hex_sig>).",
        "params": [
            {"name": "X-Signature", "in": "header", "required": True, "schema": {"type": "string", "default": "t=0,v1=signature"}}
        ],
        "body": {"id": "evt_1", "type": "payment.succeeded", "data": {"order_id": 1, "amount": 300}},
    },
    ("/api/riders/{rid}/location", "post"): {
        "tags": ["4. Riders"],
        "summary": "Update rider GPS location (Rider)",
        "description": "Keeps the rider online for 60 seconds and updates their position for nearby dispatch and customer ETA.",
        "auth": True,
        "params": [{"name": "rid", "in": "path", "required": True, "schema": {"type": "integer", "default": 3}}],
        "body": {"lat": 19.077, "lng": 72.878},
    },
    ("/api/riders/{rid}/offers", "get"): {
        "tags": ["4. Riders"],
        "summary": "Check pending delivery offers (Rider)",
        "description": "Lists active delivery offers assigned to this rider.",
        "auth": True,
        "params": [{"name": "rid", "in": "path", "required": True, "schema": {"type": "integer", "default": 3}}],
    },
    ("/api/riders/{rid}/offers/{fid}/accept", "post"): {
        "tags": ["4. Riders"],
        "summary": "Accept a delivery offer (Rider)",
        "description": "Claims the order for this rider before the 30-second offer expires.",
        "auth": True,
        "params": [
            {"name": "rid", "in": "path", "required": True, "schema": {"type": "integer", "default": 3}},
            {"name": "fid", "in": "path", "required": True, "schema": {"type": "integer", "default": 1}},
        ],
    },
    ("/api/support/ask", "post"): {
        "tags": ["5. Support"],
        "summary": "Ask support about an order (Customer)",
        "description": "Answers questions like 'Where is my order?' using live order data and optional AI.",
        "auth": True,
        "body": {"order_id": 1, "question": "Where is my order?"},
    },
    ("/api/eval/actors", "post"): {
        "tags": ["6. Testing"],
        "summary": "Create batch demo accounts",
        "description": "Creates multiple riders, restaurants, and customers at once near a coordinate (requires ENABLE_EVAL=1).",
        "body": {"riders": 1, "restaurants": 1, "customers": 1, "near": {"lat": 19.076, "lng": 72.8777}, "rider_capacity": 2},
    },
}


@bp.get("/openapi.json")
def openapi():
    paths = {}
    for (path, method), cfg in SPECS.items():
        op = {
            "tags": cfg["tags"],
            "summary": cfg["summary"],
            "description": cfg["description"],
            "responses": {"200": {"description": "Success"}},
        }
        if cfg.get("auth"):
            op["security"] = [{"BearerAuth": []}]
        if cfg.get("params"):
            op["parameters"] = cfg["params"]
        if "body" in cfg:
            op["requestBody"] = {
                "required": True,
                "content": {
                    "application/json": {
                        "schema": {"type": "object"},
                        "example": cfg["body"],
                    }
                },
            }
        paths.setdefault(path, {})[method] = op

    return jsonify(
        openapi="3.0.0",
        info={
            "title": "Tomato API",
            "version": "0.1",
            "description": "Step-by-step API playground. Start at **1. Auth -> Log in**, copy your token, click **Authorize**, and test any endpoint below.",
        },
        tags=TAGS,
        components={
            "securitySchemes": {
                "BearerAuth": {
                    "type": "http",
                    "scheme": "bearer",
                    "bearerFormat": "JWT",
                }
            }
        },
        paths=paths,
    )


@bp.get("/")
def home():
    return render_template("index.html", flow=["PLACED", "ACCEPTED", "READY", "PICKED_UP", "DELIVERED"])


@bp.get("/docs")
def docs():
    return render_template("docs.html")
