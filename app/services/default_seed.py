"""Idempotent seed of default data: roles, permissions, role-permission mappings,
and the default admin user.

Run at FastAPI lifespan startup (app/main.py).
Safe to execute on every restart/container recreate.
"""

from __future__ import annotations

import logging
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import SessionLocal
from app.models.role import Role, role_permissions as role_permissions_table
from app.models.permission import Permission
from app.models.user import User
from app.schemas.role import RoleCreate
from app.schemas.user import UserCreate
from app.services.role_service import RoleService
from app.services.user_service import UserService

logger = logging.getLogger(__name__)


# ── permission definitions ────────────────────────────────────────────────────

DEFAULT_PERMISSIONS = [
    # users
    ("users:create", "users", "Crear nuevos usuarios"),
    ("users:read", "users", "Consultar usuarios (listar, ver detalle)"),
    ("users:update", "users", "Actualizar usuarios"),
    ("users:delete", "users", "Eliminar usuarios"),
    # roles
    ("roles:create", "roles", "Crear nuevos roles"),
    ("roles:read", "roles", "Consultar roles (listar, ver detalle)"),
    ("roles:update", "roles", "Actualizar roles"),
    ("roles:delete", "roles", "Eliminar roles"),
    # permissions
    ("permissions:create", "permissions", "Crear nuevos permisos"),
    ("permissions:read", "permissions", "Consultar permisos (listar, ver detalle)"),
    ("permissions:update", "permissions", "Actualizar permisos"),
    ("permissions:delete", "permissions", "Eliminar permisos"),
    # documents
    ("documents:create", "documents", "Ingestar/crear documentos"),
    ("documents:read", "documents", "Consultar documentos (listar, buscar)"),
    ("documents:update", "documents", "Actualizar metadatos de documentos"),
    ("documents:delete", "documents", "Eliminar documentos del corpus"),
    # chat
    ("chat:create", "chat", "Crear conversaciones de chat"),
    ("chat:read", "chat", "Consultar historial de chat"),
    ("chat:update", "chat", "Actualizar registros de chat"),
    ("chat:delete", "chat", "Eliminar registros de chat"),
    # admin
    ("admin:all", "admin", "Acceso administrativo completo"),
]


# ── role ⇆ permission assignments ────────────────────────────────────────────

ADMIN_PERMISSIONS = [  # 21 permissions
    "users:create",
    "users:read",
    "users:update",
    "users:delete",
    "roles:create",
    "roles:read",
    "roles:update",
    "roles:delete",
    "permissions:create",
    "permissions:read",
    "permissions:update",
    "permissions:delete",
    "documents:create",
    "documents:read",
    "documents:update",
    "documents:delete",
    "chat:create",
    "chat:read",
    "chat:update",
    "chat:delete",
    "admin:all",
]

student_PERMISSIONS = [  # 7 permissions
    "users:create",
    "users:read",
    "users:update",
    "documents:read",
    "chat:create",
    "chat:read",
    "permissions:read",
]

READER_PERMISSIONS = [  # 5 permissions
    "users:read",
    "roles:read",
    "permissions:read",
    "documents:read",
    "chat:read",
]


def ensure_permissions(db: Session) -> int:
    """Create any default permissions that don't already exist. No-op if they do."""
    created = 0
    for full_name, category, description in DEFAULT_PERMISSIONS:
        existing = db.query(Permission).filter(Permission.name == full_name).first()
        if not existing:
            perm = Permission(name=full_name, category=category, description=description, is_active=True)
            db.add(perm)
            created += 1
    if created:
        db.commit()
    logger.info("Default permissions ensured (created=%d)", created)
    return created


def ensure_roles(db: Session) -> int:
    """Create default roles if they don't already exist. No-op if they do."""
    created = 0
    role_defs = [
        ("admin", "Administrador con acceso completo al sistema"),
        ("student", "Estudiante con acceso a operaciones de matrícula y consulta"),
        ("reader", "Solo lectura de documentos y listados"),
    ]
    for name, description in role_defs:
        existing = db.query(Role).filter(Role.name == name).first()
        if not existing:
            RoleService().create(RoleCreate(name=name, description=description))
            created += 1
    if created:
        db.commit()
    logger.info("Default roles ensured (created=%d)", created)
    return created


def ensure_role_permissions(db: Session) -> None:
    """Assign role⇔permission mappings per the authorization matrix.

    Idempotent: deletes existing assignments and recreates.
    """
    # Remove existing assignments
    db.query(role_permissions_table).delete()
    db.commit()

    assignments = {
        "admin": ADMIN_PERMISSIONS,
        "student": student_PERMISSIONS,
        "reader": READER_PERMISSIONS,
    }

    for role_name, perm_names in assignments.items():
        role = db.query(Role).filter(Role.name == role_name).first()
        if not role:
            logger.warning("Role '%s' not found; skipping permission assignments", role_name)
            continue
        for perm_name in perm_names:
            perm = db.query(Permission).filter(Permission.name == perm_name).first()
            if perm:
                db.execute(
                    role_permissions_table.insert().values(
                        role_id=role.id,
                        permission_id=perm.id,
                    )
                )

    db.commit()
    logger.info("Role-permission mappings ensured")


def ensure_default_user(db: Session) -> None:
    """Create the default admin user if it does not already exist.

    Reads DEFAULT_ADMIN_* from the app config (environment variables).
    Idempotent: skips creation if a user with DEFAULT_ADMIN_EMAIL already exists.
    """
    email = settings.DEFAULT_ADMIN_EMAIL
    name = settings.DEFAULT_ADMIN_NAME
    password = settings.DEFAULT_ADMIN_PASSWORD

    if not password:
        logger.warning("DEFAULT_ADMIN_PASSWORD not set; skipping default user creation")
        return

    existing = db.query(User).filter(User.email == email).first()
    if existing:
        logger.info("Default user already exists (email=%s)", email)
        return

    user_service = UserService()
    try:
        user_service.create(UserCreate(email=email, name=name, password=password))
        logger.info("Default user created (email=%s, name=%s)", email, name)
    except ValueError as e:
        if "Email already registered" in str(e):
            logger.warning("Default user email conflict (email=%s)", email)
        else:
            raise


def seed_default_data() -> None:
    """Call once at application startup, after db tables exist.

    Order matters: permissions → roles → role-permissions → default user.
    """
    db: Session = SessionLocal()
    try:
        logger.info("Seeding default data ...")
        ensure_permissions(db)
        ensure_roles(db)
        ensure_role_permissions(db)
        ensure_default_user(db)
        logger.info("Default data seeded successfully.")
    except Exception as exc:
        logger.error("Failed to seed default data: %s", exc)
        raise
    finally:
        db.close()