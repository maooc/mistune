import re
import uuid
from typing import TYPE_CHECKING, Any, Dict, List, Match, Optional

if TYPE_CHECKING:
    from ..block_parser import BlockParser
    from ..core import BlockState
    from ..markdown import Markdown


CONTAINER_PATTERN = r'^(?P<container_mark>:{3,})\s*(?P<container_type>[a-zA-Z][a-zA-Z0-9_-]*)\s*(?:\"(?P<container_title>[^\"]*)\")?\s*$'


def _get_container_rules(block: "BlockParser") -> List[str]:
    return list(block.rules)


def parse_container(
    block: "BlockParser", 
    m: Match[str], 
    state: "BlockState"
) -> Optional[int]:
    """Parse a generic container block like ::: tabs or ::: tip.
    
    This function is called by the BlockParser through the registered parse method.
    It uses the container hooks from BlockParser for lifecycle management.
    """
    marker = m.group("container_mark")
    container_type = m.group("container_type")
    container_title = m.group("container_title") or ""
    
    marker_len = len(marker)
    cursor_start = m.end() + 1
    
    end_pattern = r'^ {0,3}:{3,}[ \t]*(?:\n|$)'
    if marker_len > 3:
        end_pattern = f'^ {{0,3}}:{{{marker_len},}}[ \\t]*(?:\\n|$)'
    end_re = re.compile(end_pattern, re.M)
    
    end_m = end_re.search(state.src, cursor_start)
    if end_m:
        content = state.src[cursor_start:end_m.start()]
        end_pos = end_m.end()
    else:
        content = state.src[cursor_start:]
        end_pos = state.cursor_max
    
    attrs = {"type": container_type, "title": container_title.strip() if container_title else ""}
    
    state.push_container(container_type)
    block._run_container_enter_hooks(container_type, attrs, state)
    
    child = state.child_state(content)
    rules = _get_container_rules(block)
    block.parse(child, rules)
    
    block._run_container_exit_hooks(container_type, attrs, state)
    state.pop_container()
    
    token = {
        "type": "container",
        "children": child.tokens,
        "attrs": attrs,
        "marker": marker,
    }
    
    state.append_token(token)
    return end_pos


def _container_enter_hook(
    block: "BlockParser",
    container_type: str,
    attrs: Dict[str, Any],
    state: "BlockState"
) -> None:
    """Hook called when entering a container.
    
    Maintains parent-child relationships for tabs and code block clustering.
    """
    if "container_nesting" not in state.env:
        state.env["container_nesting"] = []
    
    state.env["container_nesting"].append({
        "type": container_type,
        "attrs": attrs,
        "depth": state.container_depth,
    })
    
    if container_type == "tabs":
        if "tabs_groups" not in state.env:
            state.env["tabs_groups"] = {}
        group_id = attrs.get("group", str(uuid.uuid4())[:8])
        state.env["current_tabs_group"] = group_id
        state.env["tabs_groups"][group_id] = {
            "tabs": [],
            "parent": state.env.get("container_nesting", [])[-2] if len(state.env.get("container_nesting", [])) > 1 else None
        }


def _container_exit_hook(
    block: "BlockParser",
    container_type: str,
    attrs: Dict[str, Any],
    state: "BlockState"
) -> None:
    """Hook called when exiting a container.
    
    Cleans up nesting state and finalizes parent-child relationships.
    """
    if container_type == "tab":
        if "current_tabs_group" in state.env:
            group_id = state.env["current_tabs_group"]
            if group_id in state.env.get("tabs_groups", {}):
                state.env["tabs_groups"][group_id]["tabs"].append({
                    "name": attrs.get("title", ""),
                    "attrs": attrs,
                })
    
    if container_type == "tabs":
        state.env.pop("current_tabs_group", None)
    
    if "container_nesting" in state.env and state.env["container_nesting"]:
        state.env["container_nesting"].pop()


def container(md: "Markdown") -> None:
    """Plugin to enable generic container blocks.
    
    This plugin integrates with BlockParser's lifecycle hooks for proper
    container nesting and parent-child relationship management.
    
    Example:
        ::: tip
        This is a tip container
        :::
        
        :::: tabs
        ::: tab "First"
        Content
        :::
        ::::
    """
    md.block.register(
        "container",
        CONTAINER_PATTERN,
        parse_container,
        before="fenced_code",
    )
    
    md.block.add_container_enter_hook("*", _container_enter_hook)
    md.block.add_container_exit_hook("*", _container_exit_hook)
    
    if md.renderer and md.renderer.NAME == "html":
        md.renderer.register("container", render_container)


def render_container(
    text: str, 
    type: str = "", 
    title: str = "",
    **attrs: Any
) -> str:
    """Render a generic container to HTML."""
    if type == "tab":
        tab_id = attrs.get("id", str(uuid.uuid4())[:8])
        active = attrs.get("active", False)
        
        classes = ["tab-content"]
        if active:
            classes.append("tab-active")
        
        html = f'<div class="{" ".join(classes)}" data-tab-name="{title}" data-tab-id="{tab_id}">\n'
        html += text
        html += "</div>\n"
        return html
    
    if type == "tabs":
        classes = ["tabs-container"]
        html = f'<div class="{" ".join(classes)}" data-tabs-group="">\n'
        html += text
        html += "</div>\n"
        return html
    
    if type in ("tip", "note", "warning", "danger", "info", "success", "caution"):
        classes = [f"tip-{type}", "tip-container"]
        extra_class = attrs.get("class")
        if extra_class:
            classes.append(extra_class)
        
        html = f'<div class="{" ".join(classes)}" data-tip-type="{type}">\n'
        if title:
            html += f'<p class="tip-title">{title}</p>\n'
        html += f'<div class="tip-content">{text}</div>\n'
        html += "</div>\n"
        return html
    
    classes = [f"container-{type}", "custom-container"]
    
    html = f'<div class="{" ".join(classes)}" data-container-type="{type}"'
    if title:
        html += f' data-container-title="{title}"'
    html += ">\n"
    
    if title:
        html += f'<div class="container-title">{title}</div>\n'
    
    html += text
    html += "</div>\n"
    return html


__all__ = ["container", "parse_container", "render_container", "CONTAINER_PATTERN"]
