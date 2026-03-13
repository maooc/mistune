from typing import TYPE_CHECKING, Any, Dict, Match

from ._base import DirectivePlugin

if TYPE_CHECKING:
    from ..block_parser import BlockParser
    from ..core import BlockState
    from ..markdown import Markdown


class Tip(DirectivePlugin):
    """Tip directive plugin for creating tip/note/warning containers.
    
    This plugin integrates with BlockParser's lifecycle hooks for proper
    container nesting and parent-child relationship management.
    
    Supported types: tip, note, warning, danger, info, success, caution
    
    Syntax:
        ::: tip "Optional Title"
        Tip content here
        :::
        
        ::: warning
        Warning content
        :::
    """

    SUPPORTED_TYPES = {
        "tip",
        "note", 
        "warning",
        "danger",
        "info",
        "success",
        "caution",
    }

    def parse(self, block: "BlockParser", m: Match[str], state: "BlockState") -> Dict[str, Any]:
        name = self.parse_type(m)
        options = dict(self.parse_options(m))
        title = self.parse_title(m)
        content = self.parse_content(m)
        
        attrs = {"name": name, "type": "tip"}
        
        if "class" in options:
            attrs["class"] = options["class"]
        
        if not title:
            title = name.capitalize()
        
        state.push_container(f"tip_{name}")
        block._run_container_enter_hooks("tip", attrs, state)
        
        children = list(self.parse_tokens(block, content, state))
        
        block._run_container_exit_hooks("tip", attrs, state)
        state.pop_container()
        
        result_children = [
            {
                "type": "tip_title",
                "text": title,
            },
            {
                "type": "tip_content", 
                "children": children,
            },
        ]
        
        return {
            "type": "tip",
            "children": result_children,
            "attrs": attrs,
        }

    def __call__(self, directive: "BaseDirective", md: "Markdown") -> None:
        from ._base import BaseDirective
        for name in self.SUPPORTED_TYPES:
            directive.register(name, self.parse)

        assert md.renderer is not None
        if md.renderer.NAME == "html":
            md.renderer.register("tip", render_tip)
            md.renderer.register("tip_title", render_tip_title)
            md.renderer.register("tip_content", render_tip_content)


def render_tip(text: str, name: str = "", **attrs: Any) -> str:
    classes = [f"tip-{name}", "tip-container"]
    extra_class = attrs.get("class")
    if extra_class:
        classes.append(extra_class)
    
    html = f'<div class="{" ".join(classes)}" data-tip-type="{name}">\n'
    html += text
    html += "</div>\n"
    return html


def render_tip_title(text: str) -> str:
    return f'<p class="tip-title">{text}</p>\n'


def render_tip_content(text: str) -> str:
    return f'<div class="tip-content">{text}</div>\n'


__all__ = ["Tip"]
