import re
import uuid
from typing import TYPE_CHECKING, Any, Dict, List, Match, Optional

from ._base import DirectivePlugin

if TYPE_CHECKING:
    from ..block_parser import BlockParser
    from ..core import BlockState
    from ..markdown import Markdown


class Tabs(DirectivePlugin):
    """Tabs directive plugin for creating tabbed content containers.
    
    This plugin integrates with BlockParser's lifecycle hooks for proper
    container nesting and parent-child relationship management.
    
    Syntax:
        ::: tabs
        ::: tab "Tab Name 1"
        Content for tab 1
        :::
        ::: tab "Tab Name 2"
        Content for tab 2
        :::
        :::
    """

    TAB_PATTERN = re.compile(r'^tab\s+"([^"]+)"(?:\s+(.*))?$')

    def parse_tab(self, block: "BlockParser", m: Match[str], state: "BlockState") -> Dict[str, Any]:
        options = dict(self.parse_options(m))
        title = self.parse_title(m)
        content = self.parse_content(m)
        
        tab_name = ""
        tab_attrs = {}
        
        if title:
            tab_match = self.TAB_PATTERN.match(title.strip())
            if tab_match:
                tab_name = tab_match.group(1)
                extra = tab_match.group(2)
                if extra:
                    tab_attrs["extra"] = extra
        
        if "active" in options:
            tab_attrs["active"] = options["active"].lower() == "true"
        
        if "id" in options:
            tab_attrs["id"] = options["id"]
        
        attrs = {"type": "tab", "title": tab_name, **tab_attrs}
        block._run_container_enter_hooks("tab", attrs, state)
        
        children = list(self.parse_tokens(block, content, state))
        
        block._run_container_exit_hooks("tab", attrs, state)
        
        return {
            "type": "tab_item",
            "children": children,
            "attrs": {
                "name": tab_name,
                **tab_attrs
            }
        }

    def parse_tabs(self, block: "BlockParser", m: Match[str], state: "BlockState") -> Dict[str, Any]:
        options = dict(self.parse_options(m))
        content = self.parse_content(m)
        
        tabs_attrs = {}
        if "group" in options:
            tabs_attrs["group"] = options["group"]
        if "sync" in options:
            tabs_attrs["sync"] = options["sync"].lower() == "true"
        
        attrs = {"type": "tabs", **tabs_attrs}
        state.push_container("tabs")
        block._run_container_enter_hooks("tabs", attrs, state)
        
        children = list(self.parse_tokens(block, content, state))
        
        block._run_container_exit_hooks("tabs", attrs, state)
        state.pop_container()
        
        tab_items = []
        for child in children:
            if child.get("type") == "tab_item":
                tab_items.append(child)
        
        return {
            "type": "tabs",
            "children": tab_items,
            "attrs": tabs_attrs
        }

    def __call__(self, directive: "BaseDirective", md: "Markdown") -> None:
        from ._base import BaseDirective
        directive.register("tabs", self.parse_tabs)
        directive.register("tab", self.parse_tab)

        assert md.renderer is not None
        if md.renderer.NAME == "html":
            md.renderer.register("tabs", render_tabs)
            md.renderer.register("tab_item", render_tab_item)


def render_tabs(text: str, **attrs: Any) -> str:
    group = attrs.get("group", "")
    sync = attrs.get("sync", False)
    
    container_id = ""
    if group:
        container_id = f' id="tabs-{group}"'
    
    classes = ["tabs-container"]
    if sync:
        classes.append("tabs-sync")
    
    html = f'<div class="{" ".join(classes)}"{container_id} data-tabs-group="{group}">\n'
    html += text
    html += "</div>\n"
    return html


def render_tab_item(text: str, name: str = "", **attrs: Any) -> str:
    tab_id = attrs.get("id", str(uuid.uuid4())[:8])
    active = attrs.get("active", False)
    extra = attrs.get("extra", "")
    
    classes = ["tab-content"]
    if active:
        classes.append("tab-active")
    
    html = f'<div class="{" ".join(classes)}" data-tab-name="{name}" data-tab-id="{tab_id}"'
    if extra:
        html += f' data-tab-extra="{extra}"'
    html += ">\n"
    html += text
    html += "</div>\n"
    return html


__all__ = ["Tabs"]
