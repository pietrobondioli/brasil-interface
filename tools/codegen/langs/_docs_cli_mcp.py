"""CLI and MCP reference data builder for the Starlight docs backend."""

from typing import Any

from tools.codegen import model, names
from tools.codegen.langs import _rust_cli_mcp


def build_cli_mcp(domains: list[model.Domain], cli_cmd_tpl: str) -> dict[str, Any]:
    """Build docs/src/data/generated/cli-mcp.json directly from the spec model and rust_cli metadata."""
    commands: list[dict[str, Any]] = []
    by_tool: dict[str, list[dict[str, str]]] = {}

    for d in domains:
        for fn in d.functions:
            cli_domain = names.kebab(fn.domain)
            cli_op = names.kebab(fn.op)
            cmd = cli_cmd_tpl.replace("{domain:kebab}", cli_domain).replace("{op:kebab}", cli_op)
            opts: list[dict[str, Any]] = []
            parts = [cmd, *(f"<{p['name']}>" for p in fn.params)]
            for o in fn.options:
                flag = "--" + names.kebab(o.name)
                value = "" if o.type == "bool" else f" <{'|'.join(o.enum_values) or names.kebab(o.name)}>"
                parts.append(f"[{flag}{value}]")
                opts.append(
                    {
                        "name": o.name,
                        "flag": flag,
                        "type": o.type,
                        "default": o.default,
                        "choices": o.enum_values,
                        "mcpAllowed": not (fn.mcp_tool == "api_call" and o.name == _rust_cli_mcp.STRIPPED_MCP_OPTION),
                    }
                )
            commands.append(
                {
                    "id": fn.id,
                    "domain": fn.domain,
                    "op": fn.op,
                    "slug": f"{fn.domain.lower()}/{fn.op.lower()}",
                    "cliDomain": cli_domain,
                    "cliOp": cli_op,
                    "usage": " ".join(parts),
                    "summary": fn.summary,
                    "package": d.package,
                    "kind": fn.kind,
                    "mcpTool": fn.mcp_tool,
                    "params": fn.params,
                    "options": opts,
                }
            )
            by_tool.setdefault(fn.mcp_tool, []).append(
                {"id": fn.id, "domain": fn.domain, "op": fn.op, "slug": f"{fn.domain.lower()}/{fn.op.lower()}"}
            )

    tools: list[dict[str, Any]] = []
    for tool_name, (idempotent, open_world) in _rust_cli_mcp.MCP_ANNOTATIONS.items():
        tools.append(
            {
                "name": tool_name,
                "description": _rust_cli_mcp.MCP_INTRO[tool_name],
                "idempotent": idempotent,
                "openWorld": open_world,
                "requiresNetwork": tool_name == "api_call",
                "strippedOptions": [_rust_cli_mcp.STRIPPED_MCP_OPTION] if tool_name == "api_call" else [],
                "functions": by_tool.get(tool_name, []),
            }
        )

    return {"header": model.HEADER, "commands": commands, "mcpTools": tools}
