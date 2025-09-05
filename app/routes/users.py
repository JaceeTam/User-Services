"""Archivo para el manejo de validación en usuarios"""

from typing import List, Tuple
from fastapi import APIRouter, Depends, HTTPException, Header, status
from requests import Session

from app import crud
from app.security.auth import verify_token
from app.security.security import is_admin, check_user_permission
from app.database import SessionLocal
from app.schemas import DireccionUserCreate, DireccionUserOut, UserCreate, UserOut
from app.crud import (
    create_user_address,
    get_addresses_by_user_id,
    get_user_by_email,
    get_user_by_uuid,
    update_user_address,
    update_user_phone,
    update_user_document_and_number,
    update_user_status,
    get_users_with_addresses,
    get_user_activity_statistics,
)

router = APIRouter()


@router.get("/protected")
def protected_route(user_data=Depends(verify_token)):
    """Verificación de Token Enviado"""
    return {
        "message": "Acceso autorizado",
        "email": user_data["email"],
        "decoded_token": user_data["decoded_token"],
    }


def get_db():
    """Genera una sesión de base de datos por solicitud."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/me", response_model=UserOut)
def get_or_create_user(
    db: Session = Depends(get_db),
    authorization: str = Header(...),
):
    """Crea automáticamente un usuario si no existe, o lo devuelve si ya existe"""

    user_data = verify_token(authorization)

    # Verificar si el 'user_data' contiene un 'decoded_token'
    decoded_token = user_data.get("decoded_token")
    email = user_data.get("email")

    # Verificar que los datos esenciales estén presentes
    if not email or not decoded_token or not decoded_token.get("uid"):
        raise HTTPException(status_code=400, detail="Token inválido o incompleto")

    # Acceder al resto de la información del token (si está presente)
    name = decoded_token.get("name", "No name")
    photo = decoded_token.get("picture")
    phone = decoded_token.get("phone") or None
    document = decoded_token.get("document") or None
    number = decoded_token.get("number") or None
    provider_sign_in = decoded_token.get("firebase", {}).get(
        "sign_in_provider", "unknown"
    )
    uuid = decoded_token.get("uid")

    # Buscar si el usuario ya existe
    existing_user = crud.get_user_by_email(db, email)
    if existing_user:
        return existing_user

    name_parts = name.split(" ")

    if len(name_parts) == 4:
        nombre_usuario = " ".join(name_parts[:2]).title()
        apellido_usuario = " ".join(name_parts[2:]).title()
    elif len(name_parts) == 3:
        nombre_usuario = name_parts[0].title()
        apellido_usuario = " ".join(name_parts[1:]).title()
    elif len(name_parts) >= 2:
        nombre_usuario = name_parts[0].title()
        apellido_usuario = " ".join(name_parts[1:]).title()
    elif len(name_parts) == 1:
        nombre_usuario = name_parts[0].title()
        apellido_usuario = "Sin Apellido"
    else:
        nombre_usuario = "Usuario"
        apellido_usuario = "Desconocido"

    user_create = UserCreate(
        nombre_usuario=nombre_usuario,
        apellido_usuario=apellido_usuario,
        email_usuario=email,
        foto_usuario=photo,
        telefono_usuario=phone,
        documento_usuario=document,
        numero_documento_usuario=number,
        uuid_usuario=uuid,
        tipo_login=provider_sign_in,
    )

    new_user = crud.create_user(db, user_create)
    return new_user


@router.put("/{user_uuid}/update_phone")
def set_user_phone(
    user_uuid: str,
    telefono: str,
    db: Session = Depends(get_db),
    user_data=Depends(verify_token),
):
    """Agregar o actualizar el número de teléfono de un usuario"""

    check_user_permission(user_data, user_uuid)

    # Llamar a la función de actualización del teléfono
    return update_user_phone(db, user_uuid, telefono)


@router.put("/{user_uuid}/update_data_doc", response_model=UserOut)
def set_user_document_and_number(
    user_uuid: str,
    doc: str,
    number: str,
    db: Session = Depends(get_db),
    user_data=Depends(verify_token),
):
    """Agregar o actualizar el número y documento de un usuario"""

    check_user_permission(user_data, user_uuid)

    # Llamar a la función para actualizar documento y número
    return update_user_document_and_number(db, user_uuid, doc, number)


@router.get("/lookup-by-email/", response_model=UserOut)
def read_user_by_email(
    email: str, db: Session = Depends(get_db), user_data=Depends(verify_token)
):
    """Busqueda de datos del usuario mediante EMAIL"""

    # Verificar que el 'email' proporcionado en la URL coincida con el 'email' en el token
    if email != user_data.get("email"):
        raise HTTPException(
            status_code=403,
            detail="No tienes permiso para acceder a los datos de este usuario",
        )

    # Buscar al usuario por el email proporcionado
    user = get_user_by_email(db, email)
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    return user


@router.get("/lookup-by-uuid/", response_model=UserOut)
def read_user_by_uuid(
    uuid: str, db: Session = Depends(get_db), user_data=Depends(verify_token)
):
    """Busqueda de datos del usuario mediante UUID"""

    check_user_permission(user_data, uuid)

    # Buscar al usuario por el uuid proporcionado
    user = get_user_by_uuid(db, uuid)
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    return user


@router.post(
    "/{user_uuid}/address/set",
    response_model=DireccionUserOut,
    status_code=status.HTTP_201_CREATED,
)
def create_address_for_user(
    user_uuid: str,
    address: DireccionUserCreate,
    db: Session = Depends(get_db),
    user_data=Depends(verify_token),
):
    """Crear Dirección de envío para un usuario (permitir múltiples direcciones)"""

    check_user_permission(user_data, user_uuid)

    # Crear la dirección para el usuario
    return create_user_address(db, user_uuid, address)


@router.get("/{user_uuid}/address/details", response_model=List[DireccionUserOut])
def read_address_for_user(
    user_uuid: str,
    db: Session = Depends(get_db),
    user_data=Depends(verify_token),
):
    """Obtener todas las direcciones de envío del Usuario"""

    check_user_permission(user_data, user_uuid)

    # Obtener las direcciones del usuario
    addresses = get_addresses_by_user_id(db, user_uuid)
    if not addresses:
        raise HTTPException(
            status_code=404, detail="No se encontraron direcciones para el usuario"
        )

    return addresses


@router.put("/{user_uuid}/address/modify", response_model=DireccionUserOut)
def update_address_for_user(
    user_uuid: str,
    address: DireccionUserCreate,
    db: Session = Depends(get_db),
    user_data=Depends(verify_token),
):
    """Actualizar la dirección de envío existente para un usuario"""

    check_user_permission(user_data, user_uuid)

    updated_address = update_user_address(db, user_uuid, address)
    return updated_address


@router.put("/{user_uuid}/update_status", response_model=UserOut)
def update_user_status_route(
    user_uuid: str,
    is_active: bool,
    db: Session = Depends(get_db),
    user_data=Depends(verify_token),
):
    """Actualizar el estado de activación (is_active) de un usuario"""

    check_user_permission(user_data, user_uuid)

    # Validar que 'is_active' sea un booleano
    if not isinstance(is_active, bool):
        raise HTTPException(
            status_code=400, detail="El valor de 'is_active' debe ser un booleano"
        )

    # Actualizar el estado de activación del usuario
    return update_user_status(db, user_uuid, is_active)


# TO ADMIN


@router.get("/users/to-admin", response_model=List[UserOut])
def get_users(db: Session = Depends(get_db), user_data: dict = Depends(is_admin)):
    """Obtener todos los usuarios"""
    users = crud.get_all_users(db)
    if not users:
        raise HTTPException(status_code=404, detail="No se encontraron usuarios")
    return users


@router.get("/users/count", response_model=int)
def count_users(db: Session = Depends(get_db), user_data: dict = Depends(is_admin)):
    """Contar el número total de usuarios"""
    total_users = crud.count_all_users(db)
    return total_users


@router.get("/users/active", response_model=List[UserOut])
def get_active_users_route(
    db: Session = Depends(get_db), user_data: dict = Depends(is_admin)
):
    """Obtener solo los usuarios activos"""
    users = crud.get_active_users(db)
    if not users:
        raise HTTPException(
            status_code=404, detail="No se encontraron usuarios activos"
        )
    return users


@router.get("/users/inactive", response_model=List[UserOut])
def get_inactive_users_route(
    db: Session = Depends(get_db), user_data: dict = Depends(is_admin)
):
    """Obtener solo los usuarios inactivos"""
    users = crud.get_inactive_users(db)
    if not users:
        raise HTTPException(
            status_code=404, detail="No se encontraron usuarios inactivos"
        )
    return users


@router.get("/users/activity-statistics", response_model=dict)
def get_user_activity_statistics_route(
    db: Session = Depends(get_db), user_data=Depends(is_admin)
):
    """Obtener estadísticas de actividad de usuarios (activos/inactivos)"""
    stats = get_user_activity_statistics(db)
    return stats


@router.get(
    "/users/with-addresses", response_model=List[Tuple[UserOut, DireccionUserOut]]
)
def get_users_with_addresses_route(
    db: Session = Depends(get_db), user_data=Depends(is_admin)
):
    """Obtener usuarios junto con sus direcciones de envío"""
    users_with_addresses = get_users_with_addresses(db)
    return users_with_addresses
