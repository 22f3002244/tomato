from werkzeug.security import generate_password_hash
from app.models import User
from app.extensions import S

for role in ("customer", "restaurant", "rider", "admin"):
    email = f"{role}@tomato.test"
    if not S.query(User).filter_by(email=email).first():
        S.add(User(email=email, role=role, password=generate_password_hash("Test@1234"), lat=19.076, lng=72.8777))
S.commit()
for u in S.query(User).filter(User.email.like("%@tomato.test")):
    print(u.id, u.role, u.email)
