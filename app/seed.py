from app.database import SessionLocal
from app.models import Topic, AdminUser
from app.auth import hash_password
import os


SAMPLE_TOPICS = [
    {"id": "azure-devops", "name": "Azure DevOps", "category": "Developer Tools", "description": "Azure Boards, Pipelines, Repos, and more"},
    {"id": "github", "name": "GitHub", "category": "Developer Tools", "description": "GitHub platform, Copilot, Actions, and ecosystem"},
    {"id": "visual-studio", "name": "Visual Studio", "category": "Developer Tools", "description": "Visual Studio IDE and extensions"},
    {"id": "vs-code", "name": "VS Code", "category": "Developer Tools", "description": "Visual Studio Code editor and extensions"},
    {"id": "dotnet", "name": ".NET", "category": "Frameworks", "description": ".NET runtime, ASP.NET, MAUI, and libraries"},
    {"id": "azure-ai", "name": "Azure AI", "category": "AI & ML", "description": "Azure OpenAI, Cognitive Services, ML platform"},
    {"id": "microsoft-365", "name": "Microsoft 365", "category": "Productivity", "description": "Microsoft 365 platform, Graph API, Teams development"},
    {"id": "power-platform", "name": "Power Platform", "category": "Low Code", "description": "Power Apps, Power Automate, Power BI"},
    {"id": "azure-cloud", "name": "Azure Cloud", "category": "Cloud", "description": "Azure compute, storage, networking, and services"},
    {"id": "windows", "name": "Windows", "category": "Platforms", "description": "Windows platform, WinUI, and developer experience"},
    {"id": "security", "name": "Security", "category": "Security", "description": "Microsoft Security, Defender, identity and access"},
    {"id": "general", "name": "General / Other", "category": "General", "description": "General feedback about the MVP Summit experience"},
]


def seed_topics():
    db = SessionLocal()
    try:
        existing = db.query(Topic).count()
        if existing > 0:
            return

        for t in SAMPLE_TOPICS:
            db.add(Topic(**t))

        admin_username = os.getenv("ADMIN_USERNAME", "admin")
        admin_password = os.getenv("ADMIN_PASSWORD", "change-me")
        existing_admin = db.query(AdminUser).filter_by(username=admin_username).first()
        if not existing_admin:
            db.add(AdminUser(
                username=admin_username,
                password_hash=hash_password(admin_password),
                role="admin",
            ))

        db.commit()
    finally:
        db.close()
