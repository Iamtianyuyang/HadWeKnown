"""场景模板 API"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from v1.scenarios.templates import list_templates, get_template
from v1.scenarios.generator import ScenarioGenerator

router = APIRouter()


class GenerateRequest(BaseModel):
    description: str
    agent_count: int = 10
    total_days: int = 365


class GenerateAgentsRequest(BaseModel):
    template_id: str
    count: int = 5


class GenerateEventsRequest(BaseModel):
    template_id: str
    count: int = 20


@router.get("/templates")
async def get_templates():
    """获取所有场景模板"""
    return list_templates()


@router.get("/templates/{template_id}")
async def get_template_detail(template_id: str):
    """获取场景模板详情"""
    template = get_template(template_id)
    if not template:
        raise HTTPException(status_code=404, detail=f"Template not found: {template_id}")
    return {
        "id": template.id,
        "name": template.name,
        "description": template.description,
        "icon": template.icon,
        "category": template.category,
        "tags": template.tags,
        "total_days": template.total_days,
        "agent_count": template.agent_count,
        "agent_profiles": template.agent_profiles,
        "environment": template.environment,
        "event_keywords": template.event_keywords,
        "prompt_template": template.prompt_template,
        "default_params": template.default_params,
    }


@router.post("/generate")
async def generate_scenario(req: GenerateRequest):
    """AI 生成自定义场景"""
    from backend.services.simulation_service import simulation_service

    if not simulation_service.llm:
        raise HTTPException(status_code=400, detail="LLM not configured. Please set API key first.")

    generator = ScenarioGenerator(llm=simulation_service.llm)
    try:
        template = await generator.generate_from_description(
            description=req.description,
            agent_count=req.agent_count,
            total_days=req.total_days,
        )
        return {
            "id": template.id,
            "name": template.name,
            "description": template.description,
            "icon": template.icon,
            "category": template.category,
            "tags": template.tags,
            "agent_profiles": template.agent_profiles,
            "environment": template.environment,
            "event_keywords": template.event_keywords,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate/agents")
async def generate_agents(req: GenerateAgentsRequest):
    """为现有场景生成更多角色"""
    from backend.services.simulation_service import simulation_service

    template = get_template(req.template_id)
    if not template:
        raise HTTPException(status_code=404, detail=f"Template not found: {req.template_id}")

    if not simulation_service.llm:
        raise HTTPException(status_code=400, detail="LLM not configured.")

    generator = ScenarioGenerator(llm=simulation_service.llm)
    try:
        agents = await generator.generate_agents(template, req.count)
        return {"agents": agents}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate/events")
async def generate_events(req: GenerateEventsRequest):
    """为现有场景生成更多事件"""
    from backend.services.simulation_service import simulation_service

    template = get_template(req.template_id)
    if not template:
        raise HTTPException(status_code=404, detail=f"Template not found: {req.template_id}")

    if not simulation_service.llm:
        raise HTTPException(status_code=400, detail="LLM not configured.")

    generator = ScenarioGenerator(llm=simulation_service.llm)
    try:
        events = await generator.generate_events(template, req.count)
        return {"events": events}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
