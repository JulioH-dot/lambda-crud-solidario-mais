from sqlalchemy.exc import SQLAlchemyError
from ..infra.db import SessionLocal
from ..models.models import Donation
from ..enums.enums import PaymentStatus


class DonationService:
    def get_donations(self):
        with SessionLocal() as session:
            return session.query(Donation).all()

    def get_donation_by_id(self, donation_id):
        with SessionLocal() as session:
            return session.query(Donation).filter(Donation.id == donation_id).first()

    def create_donation(self, donor_name, donor_email, amount, institution_id, payment_status):
        with SessionLocal() as session:
            try:
                # garante que o status é enum
                if isinstance(payment_status, str):
                    payment_status = PaymentStatus(payment_status)

                donation = Donation(
                    donor_name=donor_name,
                    donor_email=donor_email,
                    amount=amount,
                    institution_id=institution_id,
                    payment_status=payment_status
                )
                session.add(donation)
                session.commit()
                session.refresh(donation)
                return {"id": donation.id, "donor_name": donation.donor_name, "donor_email": donation.donor_email, "amount": donation.amount, "institution_id": donation.institution_id, "payment_status": donation.payment_status}
            except SQLAlchemyError as e:
                session.rollback()
                raise e

    def update_donation(self, donation_id, **kwargs):
        with SessionLocal() as session:
            donation = session.query(Donation).filter(Donation.id == donation_id).first()
            if not donation:
                return None

            for key, value in kwargs.items():
                if key == "payment_status" and isinstance(value, str):
                    value = PaymentStatus(value)
                if hasattr(donation, key):
                    setattr(donation, key, value)

            try:
                session.commit()
                session.refresh(donation)
                return donation
            except SQLAlchemyError as e:
                session.rollback()
                raise e
