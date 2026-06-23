"""场景模板系统 — 预设场景 + AI 生成"""

from .templates import ScenarioTemplate, get_template, list_templates
from .generator import ScenarioGenerator

__all__ = ['ScenarioTemplate', 'get_template', 'list_templates', 'ScenarioGenerator']
