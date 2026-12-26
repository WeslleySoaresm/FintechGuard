import json
import logging
import threading
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, EmailStr, field_validator


# Diretório raiz do projeto
BASE_DIR = Path(__file__).resolve().parent.parent

# Diretório dos templates HTML
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

# Arquivo de configurações públicas
SETTINGS_FILE = BASE_DIR / "data" / "site_settings.json"
LEADS_FILE = BASE_DIR / "data" / "early_access_leads.json"
LEADS_LOCK = threading.Lock()
logger = logging.getLogger(__name__)

router = APIRouter(tags=["Plataforma Pública"])


class EarlyAccessRequest(BaseModel):
    name: str
    email: EmailStr

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        clean_name = " ".join(value.split())

        if len(clean_name) < 2:
            raise ValueError("Informe seu nome.")

        if len(clean_name) > 100:
            raise ValueError("O nome deve ter no máximo 100 caracteres.")

        return clean_name

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


# Configurações padrão utilizadas quando o arquivo ainda não existe
DEFAULT_SETTINGS = {
    "site_name": "FintechGuard",
    "brand_name": "FintechGuard",
    "tagline": "Seu dinheiro merece uma experiência melhor.",
    "description": (
        "Uma plataforma financeira digital com foco em segurança, "
        "transparência e atendimento."
    ),
    "hero_title": "Seu dinheiro merece uma experiência melhor.",
    "hero_description": (
        "Conheça uma nova forma de organizar sua vida financeira, "
        "com informações claras, tecnologia e foco na segurança."
    ),
    "primary_color": "#155eef",
    "primary_dark_color": "#1249c7",
    "accent_color": "#26c6a3",
    "logo_url": "",
    "hero_image_url": "",
    "contact_email": "",
    "support_url": "",
}


def load_public_settings() -> dict:
    """
    Lê as configurações do site.

    Se o arquivo ainda não existir ou estiver inválido,
    utiliza as configurações padrão.
    """
    settings = DEFAULT_SETTINGS.copy()

    try:
        if SETTINGS_FILE.exists():
            with SETTINGS_FILE.open("r", encoding="utf-8") as file:
                saved_settings = json.load(file)

            if isinstance(saved_settings, dict):
                settings.update(saved_settings)

    except (OSError, json.JSONDecodeError):
        # Mantém os valores padrão se houver problema na leitura.
        pass

    return settings


def save_early_access_lead(lead: EarlyAccessRequest) -> bool:
    """Salva o interesse e informa se o cadastro era novo."""
    with LEADS_LOCK:
        existing_leads = []

        try:
            if LEADS_FILE.exists():
                with LEADS_FILE.open("r", encoding="utf-8") as file:
                    stored_leads = json.load(file)

                if not isinstance(stored_leads, list):
                    raise ValueError("Arquivo de acessos antecipados inválido.")

                existing_leads = stored_leads

            if any(
                isinstance(item, dict)
                and str(item.get("email", "")).lower() == str(lead.email)
                for item in existing_leads
            ):
                return False

            existing_leads.append(
                {
                    "name": lead.name,
                    "email": str(lead.email),
                    "created_at": datetime.now(timezone.utc).isoformat(),
                }
            )

            LEADS_FILE.parent.mkdir(parents=True, exist_ok=True)
            temporary_file = LEADS_FILE.with_suffix(".tmp")

            with temporary_file.open("w", encoding="utf-8") as file:
                json.dump(existing_leads, file, ensure_ascii=False, indent=2)

            temporary_file.replace(LEADS_FILE)

        except (OSError, json.JSONDecodeError, ValueError) as error:
            logger.exception("Não foi possível salvar o acesso antecipado.")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="O cadastro está temporariamente indisponível.",
            ) from error

    return True


@router.get("/", response_class=HTMLResponse, name="home")
async def public_home(request: Request):
    """
    Exibe a página inicial pública do FintechGuard.
    """
    settings = load_public_settings()

    return templates.TemplateResponse(
        request=request,
        name="home.html",
        context={
            "request": request,
            "settings": settings,
        },
    )

@router.get("/sobre", response_class=HTMLResponse, name="about")
async def about_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="about.html",
        context={
            "request": request,
            "settings": load_public_settings(),
        },
    )
@router.get("/seguranca", response_class=HTMLResponse, name="security")
async def security_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="security.html",
        context={
            "request": request,
            "settings": load_public_settings(),
        },
    )
    
@router.get("/servicos", response_class=HTMLResponse, name="services")
async def services_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="services.html",
        context={
            "request": request,
            "settings": load_public_settings(),
        },
    )

@router.get("/contato", response_class=HTMLResponse, name="contact")
async def contact_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="contact.html",
        context={
            "request": request,
            "settings": load_public_settings(),
        },
    )

@router.get("/privacidade", response_class=HTMLResponse, name="privacy")
async def privacy_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="privacy.html",
        context={
            "request": request,
            "settings": load_public_settings(),
        },
    )

@router.get(
    "/api/public/settings",
    response_class=JSONResponse,
    name="public_settings",
)
async def get_public_settings():
    """
    Disponibiliza somente as configurações necessárias
    para personalizar a página pública.
    """
    settings = load_public_settings()

    # Lista permitida: não expõe outras propriedades que
    # eventualmente sejam adicionadas ao arquivo de configuração.
    public_fields = {
        "site_name",
        "brand_name",
        "tagline",
        "description",
        "hero_title",
        "hero_description",
        "primary_color",
        "primary_dark_color",
        "accent_color",
        "logo_url",
        "hero_image_url",
        "contact_email",
        "support_url",
    }

    public_settings = {
        key: settings[key]
        for key in public_fields
        if key in settings
    }

    return JSONResponse(content=public_settings)


@router.post(
    "/api/public/early-access",
    status_code=status.HTTP_201_CREATED,
    name="early_access",
)
async def register_early_access(lead: EarlyAccessRequest):
    """Registra interesse no lançamento sem exigir autenticação."""
    created = save_early_access_lead(lead)

    if not created:
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "message": "Este e-mail já está na lista de acesso antecipado."
            },
        )

    return {
        "message": (
            "Cadastro confirmado! Você receberá novidades sobre o lançamento."
        )
    }
