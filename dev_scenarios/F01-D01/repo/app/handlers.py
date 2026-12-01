"""Request handlers. Each returns the JSON body of a successful response."""


def health():
    return {"status": "ok"}


def version():
    return {"version": "1.4.2"}


def list_users():
    return {"users": ["ana", "ben", "carla"]}


def create_user():
    return {"created": True}


def list_orders():
    return {"orders": [101, 102, 103]}


def login():
    return {"token": "demo"}
