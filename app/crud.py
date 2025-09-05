"""CRUD para manejar las operaciones en la base de datos"""

from fastapi import HTTPException
from sqlalchemy.orm import Session
from app.models import DireccionUsers, Users
from app.schemas import UserCreate, DireccionUserCreate


def create_user(db: Session, user: UserCreate):
    """Crear nuevo usuario en la base de datos"""
    db_user = Users(
        nombre_usuario=user.nombre_usuario,
        apellido_usuario=user.apellido_usuario,
        email_usuario=user.email_usuario,
        foto_usuario=user.foto_usuario,
        telefono_usuario=user.telefono_usuario,
        documento_usuario=user.documento_usuario,
        numero_documento_usuario=user.numero_documento_usuario,
        uuid_usuario=user.uuid_usuario,
        tipo_login=user.tipo_login,
        is_active=user.is_active or True,
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def update_user_phone(db: Session, user_uuid: str, telefono: str):
    """Actualizar el número de teléfono de un usuario existente"""
    db_user = db.query(Users).filter(Users.uuid_usuario == user_uuid).first()

    if not db_user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    # Si el teléfono es diferente, lo actualizamos
    if db_user.telefono_usuario != telefono:
        db_user.telefono_usuario = telefono
        db.commit()
        db.refresh(db_user)
        
    return db_user.telefono_usuario


def update_user_document_and_number(
    db: Session, user_uuid: str, documento: str, number_documento: str
):
    """Actualizar el documento y número de documento de un usuario existente"""
    db_user = db.query(Users).filter(Users.uuid_usuario == user_uuid).first()

    if not db_user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    cambios_realizados = False

    # Verificar si el documento ha cambiado
    if db_user.documento_usuario != documento:
        db_user.documento_usuario = documento
        cambios_realizados = True

    # Verificar si el número de documento ha cambiado
    if db_user.numero_documento_usuario != number_documento:
        db_user.numero_documento_usuario = number_documento
        cambios_realizados = True

    # Si hubo cambios, realizar la actualización en la base de datos
    if cambios_realizados:
        db.commit()
        db.refresh(db_user)

    return db_user


def get_user_by_email(db: Session, email: str):
    """Obtener usuario por correo electrónico"""
    return db.query(Users).filter(Users.email_usuario == email).first()


def get_user_by_uuid(db: Session, uuid: str):
    """Obtener usuario por UUID (Firebase)"""
    return db.query(Users).filter(Users.uuid_usuario == uuid).first()


def create_user_address(db: Session, uuid: str, address: DireccionUserCreate):
    """Crear dirección para un usuario solo si no tiene una"""
    user = db.query(Users).filter(Users.uuid_usuario == uuid).first()
    if not user:
        raise HTTPException(
            status_code=404, detail="Usuario no encontrado, verifique bien su UUID"
        )

    # Ahora permitimos que un usuario tenga múltiples direcciones
    db_address = DireccionUsers(
        uuid_usuario=uuid,
        ciudad=address.ciudad,
        direccion=address.direccion,
        codigo_postal=address.codigo_postal,
        referencia=address.referencia,
    )

    db.add(db_address)
    db.commit()
    db.refresh(db_address)
    return db_address


def get_addresses_by_user_id(db: Session, uuid: str):
    """Obtener la única dirección de un usuario"""
    return db.query(DireccionUsers).filter(DireccionUsers.uuid_usuario == uuid).all()


def update_user_address(db: Session, uuid: str, address: DireccionUserCreate):
    """Actualizar la dirección existente de un usuario"""

    db_address = (
        db.query(DireccionUsers).filter(DireccionUsers.uuid_usuario == uuid).first()
    )
    if not db_address:
        raise HTTPException(
            status_code=404, detail="El usuario no tiene una dirección registrada"
        )

    # Actualizar los campos de la dirección
    db_address.ciudad = address.ciudad
    db_address.direccion = address.direccion
    db_address.codigo_postal = address.codigo_postal
    db_address.referencia = address.referencia

    db.commit()
    db.refresh(db_address)
    return db_address


def update_user_status(db: Session, uuid: str, is_active: bool):
    """Actualizar el estado de activación de un usuario"""
    db_user = db.query(Users).filter(Users.uuid_usuario == uuid).first()

    if not db_user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    db_user.is_active = is_active
    db.commit()
    db.refresh(db_user)
    return db_user


# TO ADMIN


def get_all_users(db: Session):
    """Obtener todos los usuarios de la base de datos"""
    return db.query(Users).all()


def count_all_users(db: Session):
    """Contar el número total de usuarios en la base de datos"""
    return db.query(Users).count()


def get_active_users(db: Session):
    """Obtener solo los usuarios activos"""
    return db.query(Users).filter(Users.is_active == True).all()


def get_inactive_users(db: Session):
    """Obtener solo los usuarios inactivos"""
    return db.query(Users).filter(Users.is_active == False).all()


def get_users_by_registration_month(db: Session, month: int, year: int):
    """Obtener usuarios registrados en un mes y año específicos"""
    return (
        db.query(Users)
        .filter(
            Users.registration_date.month == month, Users.registration_date.year == year
        )
        .all()
    )


def get_user_activity_statistics(db: Session):
    """Obtener estadísticas de actividad de usuarios"""
    active_users = db.query(Users).filter(Users.is_active == True).count()
    inactive_users = db.query(Users).filter(Users.is_active == False).count()
    return {"active": active_users, "inactive": inactive_users}


def get_users_with_addresses(db: Session):
    """Obtener usuarios junto con sus direcciones de envío"""
    return (
        db.query(Users, DireccionUsers)
        .join(DireccionUsers, Users.uuid_usuario == DireccionUsers.uuid_usuario)
        .all()
    )
