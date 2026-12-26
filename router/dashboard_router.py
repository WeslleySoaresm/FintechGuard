import os
from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

router = APIRouter(tags=["Dashboard"])

# Mapeia o caminho absoluto até a raiz do projeto e encontra a pasta 'templates'
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")

templates = Jinja2Templates(directory=TEMPLATES_DIR)

@router.get("/dashboard", response_class=HTMLResponse, name="dashboard")
@router.get(
    "/dashboard/{section}",
    response_class=HTMLResponse,
    name="dashboard_section",
)
async def render_dashboard(request: Request, section: str = "overview"):
    section_aliases = {
        "overview": "overview",
        "cartoes": "cards",
        "cards": "cards",
        "atividades": "activity",
        "activity": "activity",
        "seguranca": "security",
        "security": "security",
        "tickets": "tickets",
    }
    active_view = section_aliases.get(section)

    if active_view is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Página da plataforma não encontrada.",
        )

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={"active_view": active_view},
    )