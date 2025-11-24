import json
import re
from uuid import UUID
import bcrypt
from app.services.donation_service import DonationService
from app.services.institution_service import InstitutionService
from app.services.profile_service import ProfileService, EmailAlreadyExistsError
from app.services.jwt_service import create_jwt, decode_jwt, create_refresh_token, decode_refresh_token
from app.enums.enums import PaymentStatus

def lambda_handler(event, context):
    http_method = event.get("httpMethod")
    path = event.get("path")
    path_params = event.get("pathParameters") or {}
    headers = event.get("headers") or {}
    body = json.loads(event.get("body") or "{}")

    donation_service = DonationService()
    institution_service = InstitutionService()
    profile_service = ProfileService()

    # -------------------------
    # Autenticação: login
    # -------------------------
    if path == "/auth/login" and http_method == "POST":
        email = body.get("email")
        password = body.get("password")

        user = profile_service.get_profile_by_email(email)
        if not user:
            return {"statusCode": 401, "body": json.dumps({"message": "Invalid credentials"})}

        # validar hash
        if not bcrypt.checkpw(password.encode("utf-8"), user.password_hash.encode("utf-8")):
            return {"statusCode": 401, "body": json.dumps({"message": "Invalid credentials"})}

        access_token = create_jwt(user.id)
        refresh_token = create_refresh_token(user.id)
        return {
            "statusCode": 200,
            "body": json.dumps({
                "profile_id": str(user.id),
                "access_token": access_token,
                "refresh_token": refresh_token
            })
        }
    # -------------------------
    # Refresh token
    # -------------------------
    if path == "/auth/refresh" and http_method == "POST":
        token = body.get("refresh_token")
        payload = decode_refresh_token(token)

        if not payload:
            return {"statusCode": 401, "body": json.dumps({"message": "Invalid or expired refresh token"})}

        user_id = payload["user_id"]
        new_access_token = create_jwt(user_id)

        return {
            "statusCode": 200,
            "body": json.dumps({"access_token": new_access_token})
        }

    # -------------------------
    # Validação JWT para endpoints protegidos
    # -------------------------
    protected_paths = [
        "/donations", "/donations/",
        "/institutions", "/institutions/",
        "/profiles", "/profiles/"
    ]
    if any(path.startswith(p) for p in protected_paths) and http_method in ["POST", "PUT", "GET"]:
        auth_header = headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            access_token = auth_header.split(" ")[1]
            payload = decode_jwt(access_token)
            if not payload:
                return {"statusCode": 401, "body": json.dumps({"message": "Invalid or expired token"})}
            user_id = payload["user_id"]
        else:
            return {"statusCode": 401, "body": json.dumps({"message": "Missing token"})}

    # -------------------------
    # Profiles
    # -------------------------
    if path == "/profiles" and http_method == "POST":

        name = (body.get("name") or "").strip()
        email = (body.get("email") or "").strip().lower()
        password = body.get("password")

        if not name or not email or not password:
            return {"statusCode": 400, "body": json.dumps({"message": "Invalid name, email or password"})}

        try:
            profile = profile_service.create_profile(name=name, email=email, password=password)
        except EmailAlreadyExistsError:
            return {"statusCode": 409, "body": json.dumps({"message": "Email already registered"})}
        except Exception:
            # logar internamente e retornar mensagem genérica
            return {"statusCode": 500, "body": json.dumps({"message": "Internal server error"})}
            # return {"statusCode": 500, "body": json.dumps({"message": err})}

        access_token = create_jwt(profile["id"])
        refresh_token = create_refresh_token(profile["id"])

        return {
            "statusCode": 201,
            "body": json.dumps({
                "profile_id": str(profile["id"]),
                "access_token": access_token,
                "refresh_token": refresh_token
            })
        }

    elif path == "/profiles" and http_method == "GET":
        profiles = profile_service.get_profiles()
        return {"statusCode": 200, "body": json.dumps([{"id": str(p.id), "name": p.name, "email": p.email} for p in profiles])}

    elif path.startswith("/profiles/") and http_method == "GET":
        profile_id = path_params.get("id") or path.split("/")[-1]
        profile = profile_service.get_profile_by_id(profile_id)
        if not profile:
            return {"statusCode": 404, "body": json.dumps({"message": "Profile not found"})}
        return {"statusCode": 200, "body": json.dumps({"id": str(profile.id), "name": profile.name, "email": profile.email})}

    # -------------------------
    # Institutions
    # -------------------------
    if path == "/institutions" and http_method == "POST":
        institution = institution_service.create_institution(
            name=body.get("name"),
            description=body.get("description"),
            logo_url=body.get("logo_url"),
            profile_id=body.get("profile_id")
        )
        return {"statusCode": 201, "body": json.dumps({"institution_id": str(institution["id"])})}

    elif path == "/institutions" and http_method == "GET":
        institutions = institution_service.list_institutions()
        return {"statusCode": 200, "body": json.dumps([{
            "id": str(i.id),
            "name": i.name,
            "description": i.description,
            "logo_url": i.logo_url,
            "profile_id": str(i.profile_id) if i.profile_id else None
        } for i in institutions])}

    elif path.startswith("/institutions/") and http_method == "GET":
        institution_id = path_params.get("id")
        institution = institution_service.get_institution_by_id(institution_id)
        if not institution:
            return {"statusCode": 404, "body": json.dumps({"message": "Institution not found"})}
        return {"statusCode": 200, "body": json.dumps({
            "id": str(institution.id),
            "name": institution.name,
            "description": institution.description,
            "logo_url": institution.logo_url,
            "profile_id": str(institution.profile_id) if institution.profile_id else None
        })}

    # -------------------------
    # Donations
    # -------------------------
    if path == "/donations" and http_method == "POST":
        donation = donation_service.create_donation(
            donor_name=body.get("donor_name"),
            donor_email=body.get("donor_email"),
            amount=body.get("amount"),
            institution_id=body.get("institution_id"),
            payment_status=body.get("payment_status", PaymentStatus.pending.value)
        )
        return {"statusCode": 201, "body": json.dumps({"donation_id": str(donation["id"])})}

    elif path.startswith("/donations/") and http_method == "PUT":
        donation_id = path_params.get("id") or path.split("/")[-1]
        try:
            donation = donation_service.update_donation(
                donation_id=donation_id,
                payment_id=body.get("payment_id"),
                payment_status=body.get("payment_status", PaymentStatus.success.value)
            )
        except ValueError as e:
            return {"statusCode": 400, "body": json.dumps({"message": str(e)})}

        if not donation:
            return {"statusCode": 404, "body": json.dumps({"message": "Donation not found"})}

        return {"statusCode": 200, "body": json.dumps({
            "id": str(donation.id),
            "payment_id": donation.payment_id,
            "payment_status": donation.payment_status.value
        })}

    elif path == "/donations" and http_method == "GET":
        donations = donation_service.get_donations()
        return {"statusCode": 200, "body": json.dumps([{
            "id": str(d.id),
            "donor_name": d.donor_name,
            "donor_email": d.donor_email,
            "amount": float(d.amount),
            "payment_status": d.payment_status.value,
            "institution_id": str(d.institution_id)
        } for d in donations])}

    elif path.startswith("/donations/") and http_method == "GET":
        donation_id = path_params.get("id") or path.split("/")[-1]
        if not donation_id:
            return {"statusCode": 400, "body": json.dumps({"message": "Donation ID is required"})}

        try:
            donation_id = UUID(donation_id)  # garante o tipo correto
        except ValueError:
            return {"statusCode": 400, "body": json.dumps({"message": "Invalid donation ID"})}
        
        donation = donation_service.get_donation_by_id(donation_id)
        if not donation:
            return {"statusCode": 404, "body": json.dumps({"message": "Donation not found"})}
        return {"statusCode": 200, "body": json.dumps({
            "id": str(donation.id),
            "donor_name": donation.donor_name,
            "donor_email": donation.donor_email,
            "amount": float(donation.amount),
            "payment_status": donation.payment_status.value,
            "institution_id": str(donation.institution_id)
        })}

    # -------------------------
    # Rota inválida
    # -------------------------
    return {"statusCode": 400, "body": json.dumps({"message": "Invalid route"})}
