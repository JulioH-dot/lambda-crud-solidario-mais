from ..infra.db import SessionLocal
from ..models.models import Donation, Institution, Profile
from ..infra.db import SessionLocal
import bcrypt

from sqlalchemy.exc import SQLAlchemyError, IntegrityError

class EmailAlreadyExistsError(Exception):
    pass


class ProfileService:
    def get_profiles(self):
        with SessionLocal() as session:
            return session.query(Profile).all()

    def get_profile_by_id(self, profile_id):
        with SessionLocal() as session:
            return session.query(Profile).filter(Profile.id == profile_id).first()
        
    def get_profile_by_email(self, profile_email):
        with SessionLocal() as session:
            return session.query(Profile).filter(Profile.email == profile_email).first()

    def create_profile(self, name, email, password):
        with SessionLocal() as session:
            try:
                existing_profile = session.query(Profile).filter(Profile.email == email).first()
                if existing_profile:
                    raise EmailAlreadyExistsError("Email already registered")

                # gerar hash seguro
                password_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

                profile = Profile(name=name, email=email, password_hash=password_hash)
                session.add(profile)
                session.commit()
                session.refresh(profile)
                return {"id": profile.id, "name": profile.name, "email": profile.email}
            except IntegrityError:
                session.rollback()
                raise EmailAlreadyExistsError("Email already registered")

    def update_profile(self, profile_id, name=None, email=None):
        with SessionLocal() as session:
            profile = session.query(Profile).filter(Profile.id == profile_id).first()
            if not profile:
                return None
            if name:
                profile.name = name
            if email:
                profile.email = email
            try:
                session.commit()
                return profile
            except SQLAlchemyError as e:
                session.rollback()
                raise e