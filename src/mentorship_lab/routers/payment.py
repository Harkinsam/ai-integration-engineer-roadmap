"""Payment API router - endpoints for payment operations."""

from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from mentorship_lab.database import get_db
from mentorship_lab.schemas.payment import (
    PaymentInitRequest,
    PaymentInitResponse,
    PaymentTransactionRead,
    PaymentVerifyResponse,
)
from mentorship_lab.services.order_service import OrderService
from mentorship_lab.services.payment_service import PaymentService

router = APIRouter(prefix="/payments", tags=["payments"])


async def get_payment_service(
    session: AsyncSession = Depends(get_db),
) -> PaymentService:
    """Dependency provider for PaymentService."""
    return PaymentService(session)


async def get_order_service(
    session: AsyncSession = Depends(get_db),
) -> OrderService:
    """Dependency provider for OrderService."""
    return OrderService(session)


@router.post(
    "/initiate",
    response_model=PaymentInitResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Initiate payment for a cart",
)
async def initiate_payment(
    request: PaymentInitRequest,
    service: Annotated[PaymentService, Depends(get_payment_service)],
) -> PaymentInitResponse:
    """Initiate a Flutterwave payment for a cart.

    Creates a payment transaction record and returns the payment URL
    where the customer completes the payment.

    Args:
        request: Payment initialization request with cart_id and customer info

    Returns:
        PaymentInitResponse with payment_url, tx_ref, and payment_id
    """
    try:
        return await service.initiate_payment(request)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Payment initialization failed: {str(e)}",
        )


@router.get(
    "/verify/{tx_ref}",
    response_model=PaymentVerifyResponse,
    summary="Verify payment status",
)
async def verify_payment(
    tx_ref: str,
    service: Annotated[PaymentService, Depends(get_payment_service)],
) -> PaymentVerifyResponse:
    """Verify payment status by transaction reference.

    Args:
        tx_ref: Transaction reference from payment initiation

    Returns:
        PaymentVerifyResponse with payment status and details
    """
    try:
        return await service.verify_payment(tx_ref)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Payment verification failed: {str(e)}",
        )


@router.get(
    "/callback",
    summary="Payment callback endpoint (for redirect flow from Flutterwave)",
)
async def payment_callback(
    request: Request,
    service: Annotated[PaymentService, Depends(get_payment_service)],
    tx_ref: str | None = None,
    status: str | None = None,
    transaction_id: str | None = None,
    session_id: str = "demo-session",
):
    """Handle payment callback from Flutterwave redirect.

    This is called when Flutterwave redirects the user back to your site
    after payment completion. It verifies the payment and redirects back
    to the chat UI with the transaction reference.

    Args:
        request: Raw FastAPI Request object
        service: PaymentService instance
        tx_ref: Transaction reference from query parameters
        status: Status from Flutterwave query parameters
        transaction_id: Gateway transaction ID
        session_id: Agent session ID to resume conversation

    Returns:
        Redirect to chat UI with tx_ref and session_id for auto-verification
    """
    from fastapi.responses import RedirectResponse

    # Safe extraction in case query params are repeated by gateway
    actual_tx_ref = tx_ref or request.query_params.get("tx_ref")
    actual_session = session_id if (session_id and session_id != "demo-session") else (request.query_params.get("session_id") or "demo-session")

    if not actual_tx_ref:
        return RedirectResponse(
            url=f"/chat?payment_error=Missing+transaction+reference&session_id={actual_session}",
            status_code=302,
        )

    try:
        result = await service.verify_payment(actual_tx_ref)
        # Redirect back to chat UI with tx_ref for auto-verification
        # Frontend detects this and triggers agent verification
        frontend_url = f"/chat?tx_ref={actual_tx_ref}&session_id={actual_session}&payment_status={result.status}"
        return RedirectResponse(url=frontend_url, status_code=302)
    except ValueError as e:
        # Redirect with error
        frontend_url = f"/chat?tx_ref={actual_tx_ref}&session_id={actual_session}&payment_error={str(e)}"
        return RedirectResponse(url=frontend_url, status_code=302)
    except Exception as e:
        frontend_url = f"/chat?tx_ref={actual_tx_ref}&session_id={actual_session}&payment_error=Verification+failed"
        return RedirectResponse(url=frontend_url, status_code=302)


@router.post(
    "/webhook/flutterwave",
    status_code=status.HTTP_200_OK,
    summary="Flutterwave webhook endpoint",
)
async def flutterwave_webhook(
    request: Request,
    service: Annotated[PaymentService, Depends(get_payment_service)],
    x_flutterwave_signature: Annotated[str | None, Header(alias="verif-hash")] = None,
) -> dict[str, str]:
    """Handle Flutterwave webhook notifications.

    This endpoint receives payment status updates from Flutterwave.
    On successful payment, it automatically creates an order.

    Args:
        request: Raw request body
        x_flutterwave_signature: Webhook signature for verification (verif-hash header)
        service: PaymentService instance

    Returns:
        Success response
    """
    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid JSON payload")

    try:
        payment_tx = await service.handle_webhook(payload, x_flutterwave_signature)
        if payment_tx:
            return {"status": "success", "message": f"Payment {payment_tx.tx_ref} processed"}
        return {"status": "ignored", "message": "Event not processed"}
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Webhook processing failed: {str(e)}",
        )


@router.get(
    "/{tx_ref}",
    response_model=PaymentTransactionRead,
    summary="Get payment transaction details",
)
async def get_payment(
    tx_ref: str,
    service: Annotated[PaymentService, Depends(get_payment_service)],
) -> PaymentTransactionRead:
    """Get payment transaction details by reference.

    Args:
        tx_ref: Transaction reference

    Returns:
        PaymentTransactionRead with transaction details
    """
    payment = await service.get_payment(tx_ref)
    if not payment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Payment {tx_ref} not found",
        )
    return payment