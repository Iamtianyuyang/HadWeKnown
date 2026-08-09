"""情景管理 CLI。

用法：
  python -m v1.scenarios.cli generate --description "..." --output <path>
  python -m v1.scenarios.cli list
  python -m v1.scenarios.cli show <scenario_id>
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path


def cmd_generate(args: argparse.Namespace) -> int:
    """用 LLM 生成新情景并保存到文件。"""
    from v1.scenarios.generator_v2 import EXAMPLE_OUTPUT, ScenarioGenerator
    from v1.simulation.llm import MockLLM, RuleBasedLLM

    class _StubLLM:
        """For mock/rule_based providers: returns example ScenarioConfig JSON.
        Real scenario generation requires --provider openai."""
        provider = "stub"
        call_count = 0
        cache_hits = 0
        async def acompletion(self, prompt: str) -> str:
            self.call_count += 1
            return EXAMPLE_OUTPUT

    if args.provider == "openai":
        from v1.simulation.run import _build_llm
        config_dir = Path(args.config_dir)
        cfg_path = config_dir / "simulation.yaml"
        if cfg_path.exists():
            import yaml
            cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
        else:
            cfg = {}
        try:
            llm = _build_llm(cfg)
        except Exception as e:
            print(f"Failed to build OpenAI LLM: {e}", file=sys.stderr)
            return 1
    else:
        # mock / rule_based: use stub for demo
        llm = _StubLLM()

    generator = ScenarioGenerator(llm)

    async def _run() -> int:
        config = await generator.generate_config(args.description)
        output_path = Path(args.output)
        config.save_to_file(output_path)
        print(f"Generated scenario config saved to: {output_path}")
        print(f"  scenario_id: {config.scenario_id}")
        print(f"  scenario_name: {config.scenario_name}")
        print(f"  category: {config.scenario_category}")
        print(f"  subjects: {[s.name for s in config.subjects]}")
        print(f"  final_milestone: {config.milestones.final_milestone_label}")
        errors = config.validate()
        if errors:
            print(f"  validation warnings: {errors}")
        return 0

    return asyncio.run(_run())


def cmd_list(args: argparse.Namespace) -> int:
    """列出所有可用情景。"""
    from v1.scenarios.config import list_scenarios

    scenarios = list_scenarios(args.scenarios_dir)
    print(f"Available scenarios ({len(scenarios)}):")
    for s in scenarios:
        print(f"  - {s['id']:15s} {s['name']:15s} [{s['category']}] ({s['source']})")
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    """显示某个情景的详情。"""
    from v1.scenarios.config import load_scenario

    try:
        config = load_scenario(args.scenario_id, args.scenarios_dir)
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    print(config.to_json(indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="HadWeKnown scenario management")
    sub = parser.add_subparsers(dest="command", required=True)

    gen = sub.add_parser("generate", help="Generate a new scenario config from description")
    gen.add_argument("--description", "-d", required=True, help="Natural language description")
    gen.add_argument("--output", "-o", required=True, help="Output JSON file path")
    gen.add_argument("--provider", "-p", default="mock",
                     choices=["mock", "rule_based", "openai"],
                     help="LLM provider (default: mock)")
    gen.add_argument("--config-dir", default="v1/config", help="Config dir for openai provider")
    gen.set_defaults(func=cmd_generate)

    ls = sub.add_parser("list", help="List available scenarios")
    ls.add_argument("--scenarios-dir", default="v1/scenarios", help="Scenarios directory")
    ls.set_defaults(func=cmd_list)

    show = sub.add_parser("show", help="Show a scenario config")
    show.add_argument("scenario_id", help="Scenario ID (e.g., gaokao, startup)")
    show.add_argument("--scenarios-dir", default="v1/scenarios", help="Scenarios directory")
    show.set_defaults(func=cmd_show)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
