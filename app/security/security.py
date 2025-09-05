"""Securidad para operaciones en DB"""

import os
from fastapi import Depends, HTTPException, status
from app.security.auth import verify_token


ADMIN_EMAILS = os.getenv("ADMIN_EMAILS", "").split(",")


def is_admin(user_data: dict = Depends(verify_token)) -> dict:
    """Verifica si el usuario es admin basado en su email."""
    user_email = user_data.get("email")

    if user_email not in ADMIN_EMAILS:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acceso restringido a administradores",
        )
    return {"email": user_email}


def check_user_permission(user_data: dict, identifier: str, key: str = "uid"):
    """Verifica que el 'identifier' en la URL coincida con el valor del 'key' en el token (por defecto 'uid')."""
    if identifier != user_data.get("decoded_token", {}).get(key):
        raise HTTPException(
            status_code=403,
            detail=f"No tienes permiso para acceder a los datos de este usuario ({key})",
        )
