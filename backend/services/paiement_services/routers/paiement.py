from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy.orm import Session, joinedload
from app.session import get_db
from app.schemas import PaymentCreate, PaymentUpdate
from app.models import Order, Payment, User
from app.core.config import settings
from app.core.security import get_current_user
from services.paiement_services.crud_paiement import (
    create_payment,
    get_payment_by_id,
    get_all_payments,
    update_payment,
    delete_payment
)
from services.order_services.crud_order import update_order_status
from app.schemas import OrderStatus
import os
import requests
from urllib.parse import urlencode, urljoin, urlparse

router = APIRouter(
    tags=["paiements"]
)


class PaymentStartRequest(BaseModel):
    order_id: int


@router.post("/start")
def start_fedapay_checkout(
    payload: PaymentStartRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Create the FedaPay transaction server-side and return its hosted URL."""
    order = db.query(Order).filter(
        Order.id == payload.order_id,
        Order.user_id == current_user.id,
    ).first()
    if not order:
        raise HTTPException(status_code=404, detail="Commande introuvable.")
    if order.status != OrderStatus.EN_ATTENTE.value:
        raise HTTPException(status_code=409, detail="Cette commande n’attend plus de paiement.")

    secret_key = (settings.FEDAPAY_SECRET_KEY or "").strip()
    if not secret_key:
        raise HTTPException(status_code=503, detail="La clé secrète FedaPay n’est pas configurée côté serveur.")

    base_url = (settings.FEDAPAY_API_BASE_URL or "https://sandbox-api.fedapay.com").rstrip("/")
    api_url = base_url if base_url.endswith("/v1") else f"{base_url}/v1"
    frontend_url = (os.getenv("FRONTEND_URL") or "http://localhost:3000").rstrip("/")
    callback_url = f"{frontend_url}/checkout?{urlencode({'order_id': order.id})}"
    user = db.query(User).filter(User.id == current_user.id).first()

    customer = {
        "firstname": (user.first_name or "Client") if user else "Client",
        "lastname": (user.last_name or "AfriqFood") if user else "AfriqFood",
        "email": user.email if user else current_user.email,
    }
    if user and user.phone_number:
        phone = "".join(char for char in user.phone_number if char.isdigit())
        if phone.startswith("229"):
            phone = phone[3:]
        if phone:
            customer["phone_number"] = {"number": phone, "country": "bj"}

    amount = int(round(float(order.total or 0)))
    if amount <= 0:
        raise HTTPException(status_code=400, detail="Le montant de la commande est invalide.")

    headers = {
        "Authorization": f"Bearer {secret_key}",
        "Accept": "application/json",
        "Content-Type": "application/json",
    }
    transaction_payload = {
        "description": f"Commande AfriqFood #{order.id}",
        "amount": amount,
        "currency": {"iso": "XOF"},
        "callback_url": callback_url,
        "custom_metadata": {"commande_id": order.id, "user_id": current_user.id},
        "customer": customer,
    }
    try:
        response = requests.post(f"{api_url}/transactions", headers=headers, json=transaction_payload, timeout=30)
        response.raise_for_status()
        data = response.json()
        transaction = data.get("v1/transaction") or data.get("transaction") or data
        transaction_id = transaction.get("id")
        if not transaction_id:
            raise ValueError("FedaPay n’a pas renvoyé d’identifiant de transaction.")

        token_response = requests.post(
            f"{api_url}/transactions/{transaction_id}/token",
            headers=headers,
            timeout=30,
        )
        token_response.raise_for_status()
        token_data = token_response.json()
        checkout_host = "https://checkout.fedapay.com" if "sandbox-api" not in api_url else "https://sandbox-checkout.fedapay.com"
        checkout_url = token_data.get("url")
        if checkout_url:
            checkout_url = urljoin(f"{checkout_host}/", checkout_url)
        elif token_data.get("token"):
            checkout_url = f"{checkout_host}/{token_data['token']}"
        if not checkout_url:
            raise ValueError("FedaPay n’a pas renvoyé de lien de paiement.")
        parsed_checkout_url = urlparse(checkout_url)
        checkout_domain = (parsed_checkout_url.hostname or "").lower().rstrip(".")
        is_fedapay_domain = checkout_domain == "fedapay.com" or checkout_domain.endswith(".fedapay.com")
        if parsed_checkout_url.scheme != "https" or not is_fedapay_domain:
            raise ValueError("FedaPay a renvoyé un domaine de paiement inattendu.")

        db.add(Payment(
            order_id=order.id,
            status="pending",
            faydapay_ref=str(transaction_id),
            amount=amount,
        ))
        db.commit()
        return {"success": True, "checkout_url": checkout_url, "transaction_id": str(transaction_id)}
    except requests.RequestException as exc:
        db.rollback()
        raise HTTPException(status_code=502, detail="FedaPay n’a pas pu préparer le lien de paiement. Réessayez dans un instant.") from exc
    except (ValueError, TypeError, KeyError) as exc:
        db.rollback()
        raise HTTPException(status_code=502, detail=str(exc)) from exc

@router.post("/", response_model=PaymentCreate)
def create_new_payment(payment: PaymentCreate, db: Session = Depends(get_db)):
    return create_payment(db, payment.dict())


@router.get("/my-payments")
def read_my_payments(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    payments = (
        db.query(Payment)
        .join(Order, Payment.order_id == Order.id)
        .options(joinedload(Payment.order))
        .filter(Order.user_id == current_user.id)
        .order_by(Payment.created_at.desc())
        .all()
    )
    return [
        {
            "id": payment.id,
            "order_id": payment.order_id,
            "order_status": payment.order.status if payment.order else None,
            "status": payment.status,
            "amount": payment.amount,
            "reference": payment.faydapay_ref,
            "created_at": payment.created_at.isoformat() if payment.created_at else None,
        }
        for payment in payments
    ]

@router.get("/{payment_id}", response_model=PaymentCreate)
def read_payment(payment_id: int, db: Session = Depends(get_db)):
    db_payment = get_payment_by_id(db, payment_id)
    if not db_payment:
        raise HTTPException(status_code=404, detail="Paiement non trouvé")
    return db_payment

@router.get("/", response_model=list[PaymentCreate])
def read_payments(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return get_all_payments(db, skip=skip, limit=limit)

@router.put("/{payment_id}", response_model=PaymentCreate)
def update_existing_payment(payment_id: int, payment: PaymentUpdate, db: Session = Depends(get_db)):
    db_payment = update_payment(db, payment_id, payment.dict(exclude_unset=True))
    if not db_payment:
        raise HTTPException(status_code=404, detail="Paiement non trouvé")
    return db_payment

@router.delete("/{payment_id}")
def delete_existing_payment(payment_id: int, db: Session = Depends(get_db)):
    db_payment = delete_payment(db, payment_id)
    if not db_payment:
        raise HTTPException(status_code=404, detail="Paiement non trouvé")
    return {"ok": True}


@router.post("/callback")
async def fedapay_callback(request: Request, db: Session = Depends(get_db)):
    data = await request.json()
    transaction_id = str(data.get("transaction_id") or data.get("id") or "").strip()
    if not transaction_id:
        raise HTTPException(status_code=400, detail="Identifiant de transaction manquant.")

    payment = db.query(Payment).filter(Payment.faydapay_ref == transaction_id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="Paiement associé introuvable.")
    order = db.query(Order).filter(Order.id == payment.order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Commande associée introuvable.")

    # Vérification auprès de FedaPay avec la clé secrète
    secret_key = (settings.FEDAPAY_SECRET_KEY or "").strip()
    if not secret_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Le paiement FedaPay n'est pas configuré sur le serveur.",
        )
    base_url = (settings.FEDAPAY_API_BASE_URL or "https://sandbox-api.fedapay.com").rstrip("/")
    api_url = base_url if base_url.endswith("/v1") else f"{base_url}/v1"
    fedapay_url = f"{api_url}/transactions/{transaction_id}"

    headers = {
        "Authorization": f"Bearer {secret_key}",
        "Content-Type": "application/json"
    }
    fedapay_response = requests.get(fedapay_url, headers=headers, timeout=15)
    if fedapay_response.status_code != 200:
        raise HTTPException(status_code=400, detail="Impossible de vérifier la transaction FedaPay")

    fedapay_data = fedapay_response.json()
    transaction = fedapay_data.get("v1/transaction") or fedapay_data.get("transaction") or fedapay_data
    fedapay_status = transaction.get("status")
    remote_amount = int(transaction.get("amount") or 0)
    expected_amount = int(round(float(order.total or 0)))

    if remote_amount != expected_amount:
        raise HTTPException(status_code=400, detail="Le montant de la transaction ne correspond pas à la commande.")

    if fedapay_status == "approved":
        payment.status = "approved"
        payment.amount = remote_amount
        if order.status != OrderStatus.PAYE.value:
            update_order_status(db, order.id, OrderStatus.PAYE, actor_email="fedapay-callback", role="system")
        db.commit()
        return {"success": True, "status": "approved", "message": "Paiement validé."}

    payment.status = fedapay_status or "pending"
    db.commit()
    return {"success": False, "status": payment.status, "message": "Paiement en attente ou non validé."}
