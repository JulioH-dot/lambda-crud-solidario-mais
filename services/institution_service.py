from ..infra.db import SessionLocal
from ..models.models import Institution
from ..infra.db import SessionLocal

from sqlalchemy.exc import SQLAlchemyError



class InstitutionService:
    def list_institutions(self):
        with SessionLocal() as session:
            return session.query(Institution).all()

    def get_institution_by_id(self, institution_id):
        with SessionLocal() as session:
            return session.query(Institution).filter(Institution.id == institution_id).first()

            logo_url=body.get("logo_url"),
    def create_institution(self, name, description, profile_id, logo_url):
        with SessionLocal() as session:
            try:
                institution = Institution(name=name, description=description, profile_id=profile_id, logo_url=logo_url )
                session.add(institution)
                session.commit()
                session.refresh(institution)  # Garante que o ID foi carregado
                return {"id": institution.id, "name": institution.name, "description": institution.description, "profile_id": institution.profile_id, "logo_url": institution.logo_url}
            except SQLAlchemyError as e:
                session.rollback()
                raise e

    def update_institution(self, institution_id, name=None):
        with SessionLocal() as session:
            institution = session.query(Institution).filter(Institution.id == institution_id).first()
            if not institution:
                return None
            if name:
                institution.name = name
            try:
                session.commit()
                return institution
            except SQLAlchemyError as e:
                session.rollback()
                raise e
