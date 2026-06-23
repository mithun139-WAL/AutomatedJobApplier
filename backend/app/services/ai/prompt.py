from app.domains.ai.models import PromptTemplate
from app.services.base.service import AbstractService, ServiceResult


class PromptService(AbstractService):
    """Manages prompt template retrieval and rendering."""

    async def get_template(self, name: str) -> ServiceResult[PromptTemplate]:
        template = await self._uow.prompt_templates.get_by_name(name)
        if not template:
            return ServiceResult.fail(f"Prompt template '{name}' not found")
        return ServiceResult.ok(template)

    async def render(
        self, template_name: str, variables: dict
    ) -> ServiceResult[str]:
        template = await self._uow.prompt_templates.get_by_name(template_name)
        if not template:
            return ServiceResult.fail(f"Prompt template '{template_name}' not found")

        rendered = template.template_content
        for key, value in variables.items():
            rendered = rendered.replace(f"{{{{{key}}}}}", str(value))

        return ServiceResult.ok(rendered)
