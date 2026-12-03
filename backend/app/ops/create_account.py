"""Owner-only command for initial admin and individually assigned demo accounts."""
import argparse
from getpass import getpass
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models import User
from app.schemas.auth import UserRegister


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--role", choices=("admin", "candidate"), required=True)
    args = parser.parse_args()
    data = UserRegister(name=input("Display name: "), email=input("Email: "), password=getpass("New password: "))
    if data.password != getpass("Confirm password: "):
        raise SystemExit("Passwords did not match")
    with SessionLocal.begin() as db:
        if db.query(User.id).filter_by(email=data.email.lower()).first():
            raise SystemExit("Account already exists. No changes made.")
        db.add(User(name=data.name.strip(), email=data.email.lower(), role=args.role,
                    password_hash=hash_password(data.password)))
    print("Account created.")


if __name__ == "__main__":
    main()
