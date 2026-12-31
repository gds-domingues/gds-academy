"""Modelos de identidade: usuário UUID, organização pessoal, perfil e papéis."""

from __future__ import annotations

import uuid
from typing import ClassVar

from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.core.validators import RegexValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone

username_validator = RegexValidator(
    regex=r"^[\w.@+-]{3,150}$",
    message="Use de 3 a 150 caracteres: letras, números e @/./+/-/_.",
)


class Role(models.TextChoices):
    STUDENT = "student", "Aluno"
    AUTHOR = "author", "Autor"
    REVIEWER = "reviewer", "Revisor"
    ADMIN = "admin", "Administrador"


class Language(models.TextChoices):
    PT_BR = "pt-BR", "Português (Brasil)"
    EN = "en", "English"


class Organization(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField("nome", max_length=160)
    slug = models.SlugField("identificador", max_length=80, unique=True)
    is_demo = models.BooleanField("demonstração", default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "organização"
        verbose_name_plural = "organizações"
        ordering: ClassVar[list[str]] = ["name", "id"]

    def __str__(self) -> str:
        return self.name


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(
        self,
        username: str,
        password: str | None,
        **extra_fields: object,
    ) -> User:
        if not username:
            raise ValueError("O nome de usuário é obrigatório.")
        user = self.model(username=username, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(
        self,
        username: str,
        password: str | None = None,
        **extra_fields: object,
    ) -> User:
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(username, password, **extra_fields)

    def create_superuser(
        self,
        username: str,
        password: str | None = None,
        **extra_fields: object,
    ) -> User:
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superusuário exige is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superusuário exige is_superuser=True.")
        return self._create_user(username, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """Usuário customizado com UUID aleatório desde a primeira migração."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    username = models.CharField(
        "nome de usuário",
        max_length=150,
        unique=True,
        validators=[username_validator],
        error_messages={"unique": "Já existe uma conta com este nome de usuário."},
    )
    display_name = models.CharField("nome exibido", max_length=150, blank=True)
    email = models.EmailField("e-mail", blank=True)
    is_active = models.BooleanField("ativo", default=True)
    demo_student = models.BooleanField(default=False, editable=False)
    is_staff = models.BooleanField("equipe", default=False)
    date_joined = models.DateTimeField("data de entrada", default=timezone.now)
    objects: ClassVar[UserManager] = UserManager()

    USERNAME_FIELD = "username"
    REQUIRED_FIELDS: ClassVar[list[str]] = []

    class Meta:
        verbose_name = "usuário"
        verbose_name_plural = "usuários"
        ordering: ClassVar[list[str]] = ["username", "id"]

    def __str__(self) -> str:
        return self.username


class Profile(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
        verbose_name="usuário",
    )
    language = models.CharField(
        "idioma",
        max_length=10,
        choices=Language.choices,
        default=Language.PT_BR,
    )
    timezone_name = models.CharField(
        "fuso horário",
        max_length=64,
        default="UTC",
        db_column="tz",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "perfil"
        verbose_name_plural = "perfis"
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(
                condition=Q(language__in=Language.values),
                name="accounts_profile_language_valid",
            ),
        ]

    def __str__(self) -> str:
        return f"Perfil de {self.user_id}"


class Membership(models.Model):
    preferred = models.BooleanField(default=False)
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name="memberships",
        verbose_name="organização",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="memberships",
        verbose_name="usuário",
    )
    role = models.CharField("papel", max_length=20, choices=Role.choices, default=Role.STUDENT)
    is_active = models.BooleanField("ativo", default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "vínculo"
        verbose_name_plural = "vínculos"
        ordering: ClassVar[list[str]] = ["created_at", "id"]
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["organization", "user"],
                name="accounts_membership_unique_org_user",
            ),
            models.CheckConstraint(
                condition=Q(role__in=Role.values),
                name="accounts_membership_role_valid",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["user", "is_active"], name="accounts_mem_user_active_idx"),
            models.Index(fields=["organization", "role"], name="accounts_mem_org_role_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.user_id} · {self.role} · {self.organization_id}"
