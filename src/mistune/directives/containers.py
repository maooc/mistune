"""
Container directives for rich text enhancement.
Supports ::: tabs, ::: tip, ::: warning and other custom container blocks.
"""
import re
from typing import TYPE_CHECKING, Any, Dict, List, Match, Optional, Tuple, Union

from ._base import BaseDirective, DirectivePlugin

if TYPE_CHECKING:
    from ..block_parser import BlockParser
    from ..core import BlockState
    from ..markdown import Markdown


class ContainerParser:
    """Parser for container-style directives using ::: syntax."""
    name = "container_directive"

    # Pattern for containers with title (tip, warning, etc.)
    # Title is optional and should not start with === (which is for tabs)
    CONTAINER_PATTERN_WITH_TITLE = re.compile(
        r'^\s*:::\s*(?P<type>[a-zA-Z0-9_-]+)'
        r'(?:\s+\{(?P<id>[a-zA-Z0-9_-]+)\})?'
        r'(?:\s+(?P<title>(?!===)[^\n]*?))??\s*\n'
        r'(?P<content>(?:(?!^\s*:::).*(?:\n|$))*)'
        r'^\s*:::\s*(?:\n|$)',
        re.MULTILINE
    )

    # Pattern for tabs container (no title, starts with ===)
    TABS_CONTAINER_PATTERN = re.compile(
        r'^\s*:::\s*(?P<type>tabs)'
        r'(?:\s+\{(?P<id>[a-zA-Z0-9_-]+)\})?\s*\n'
        r'(?P<content>(?:(?!^\s*:::).*(?:\n|$))*)'
        r'^\s*:::\s*(?:\n|$)',
        re.MULTILINE
    )

    TAB_PATTERN = re.compile(
        r'^\s*===\s*"(?P<label>[^"]*)"\s*(?:\{(?P<attrs>[^}]*)\})?\s*\n'
        r'(?P<content>(?:(?!^\s*===)(?!^\s*:::).*(?:\n|$))*)',
        re.MULTILINE
    )

    @classmethod
    def parse_type(cls, m: Match[str]) -> str:
        return m.group("type")

    @classmethod
    def parse_id(cls, m: Match[str]) -> Optional[str]:
        return m.group("id")

    @classmethod
    def parse_title(cls, m: Match[str]) -> str:
        title = m.group("title") or ""
        return title.strip()

    @classmethod
    def parse_content(cls, m: Match[str]) -> str:
        return m.group("content") or ""


class TabsDirective(DirectivePlugin):
    """Tabs container directive for grouping code blocks or content.

    Example:
        ::: tabs {my-tabs}
        === "Python"
        ```python
        print("hello")
        ```

        === "JavaScript"
        ```javascript
        console.log("hello");
        ```
        :::
    """

    def parse(self, block: "BlockParser", m: Match[str], state: "BlockState") -> Dict[str, Any]:
        container_id = ContainerParser.parse_id(m) or self._generate_id(state)
        # Tabs container doesn't have a title
        title = None
        content = ContainerParser.parse_content(m)

        tab_panels: List[Dict[str, Any]] = []
        tabs_data: List[Dict[str, str]] = []
        code_blocks: List[Dict[str, Any]] = []

        for tab_match in ContainerParser.TAB_PATTERN.finditer(content):
            tab_label = tab_match.group("label")
            tab_attrs = self._parse_attrs(tab_match.group("attrs") or "")
            tab_content = tab_match.group("content")

            tab_id = f"{container_id}-{len(tab_panels)}"

            child = state.child_state(tab_content)
            block.parse(child)

            # Create a tab panel token
            tab_panel = {
                "type": "tab_panel",
                "id": tab_id,
                "label": tab_label,
                "attrs": {"id": tab_id, "label": tab_label, **tab_attrs},
                "children": child.tokens,
            }
            tab_panels.append(tab_panel)
            tabs_data.append({"id": tab_id, "label": tab_label})

            for token in child.tokens:
                if token.get("type") == "block_code":
                    code_blocks.append({
                        "tab_id": tab_id,
                        "tab_label": tab_label,
                        "code_info": token.get("attrs", {}).get("info", ""),
                        "token": token,
                    })

        attrs = {
            "id": container_id,
            "class": "md-tabs",
            "data-tabs-id": container_id,
            "tabs": tabs_data,
        }

        if title:
            attrs["title"] = title

        state.push_container("tabs", {
            "id": container_id,
            "tabs": [t["label"] for t in tabs_data],
            "code_blocks": code_blocks,
        })

        return {
            "type": "tabs_container",
            "children": tab_panels,
            "attrs": attrs,
        }

    def _generate_id(self, state: "BlockState") -> str:
        """Generate unique ID for tabs container."""
        parent = state.get_current_container()
        base_id = "tabs"
        if parent and "id" in parent:
            base_id = f"{parent['id']}-tabs"
        count = state.env.get("_tabs_counter", 0) + 1
        state.env["_tabs_counter"] = count
        return f"{base_id}-{count}"

    def _parse_attrs(self, attrs_str: str) -> Dict[str, str]:
        """Parse attribute string like: key="value" key2='value2'"""
        attrs = {}
        pattern = re.compile(r'(\w+)=["\']([^"\']+)["\']')
        for match in pattern.finditer(attrs_str):
            attrs[match.group(1)] = match.group(2)
        return attrs

    def __call__(self, directive: "BaseDirective", md: "Markdown") -> None:
        directive.register("tabs", self.parse)

        # Register renderers if HTML renderer is used
        if md.renderer and md.renderer.NAME == "html":
            md.renderer.register("tabs_container", render_tabs_container)
            md.renderer.register("tab_panel", render_tab_panel)


class TipDirective(DirectivePlugin):
    """Tip/Info/Warning container directive.

    Example:
        ::: tip
        This is a helpful tip!
        :::

        ::: warning
        This is a warning!
        :::
    """

    SUPPORTED_TYPES = {
        "tip": {"class": "md-tip", "default_title": "Tip"},
        "info": {"class": "md-info", "default_title": "Info"},
        "warning": {"class": "md-warning", "default_title": "Warning"},
        "danger": {"class": "md-danger", "default_title": "Danger"},
        "note": {"class": "md-note", "default_title": "Note"},
    }

    def parse(self, block: "BlockParser", m: Match[str], state: "BlockState") -> Dict[str, Any]:
        container_type = ContainerParser.parse_type(m)
        title = ContainerParser.parse_title(m)
        content = ContainerParser.parse_content(m)

        config = self.SUPPORTED_TYPES.get(container_type, {
            "class": f"md-{container_type}",
            "default_title": container_type.capitalize(),
        })

        if not title:
            title = config["default_title"]

        child = state.child_state(content)
        block.parse(child)

        container_id = self._generate_id(container_type, state)

        attrs = {
            "id": container_id,
            "class": config["class"],
            "data-container-type": container_type,
        }

        state.push_container(container_type, {"id": container_id})

        return {
            "type": "tip_container",
            "children": [
                {
                    "type": "tip_title",
                    "text": title,
                    "attrs": {"container_type": container_type},
                },
                {
                    "type": "tip_content",
                    "children": child.tokens,
                },
            ],
            "attrs": attrs,
        }

    def _generate_id(self, container_type: str, state: "BlockState") -> str:
        """Generate unique ID for container."""
        count = state.env.get(f"_{container_type}_counter", 0) + 1
        state.env[f"_{container_type}_counter"] = count
        return f"{container_type}-{count}"

    def __call__(self, directive: "BaseDirective", md: "Markdown") -> None:
        for name in self.SUPPORTED_TYPES:
            directive.register(name, self.parse)

        # Register renderers if HTML renderer is used
        if md.renderer and md.renderer.NAME == "html":
            md.renderer.register("tip_container", render_tip_container)
            md.renderer.register("tip_title", render_tip_title)
            md.renderer.register("tip_content", render_tip_content)


class ContainerDirective(BaseDirective):
    """Container-style directive using ::: syntax.

    This supports custom containers like:

    ::: tabs
    === "Tab 1"
    Content for tab 1
    === "Tab 2"
    Content for tab 2
    :::

    ::: tip
    This is a tip
    :::

    ::: warning
    This is a warning
    :::
    """

    parser = ContainerParser
    directive_pattern = r'^\s*:::\s*[a-zA-Z0-9_-]+'

    def __init__(self, plugins: List[DirectivePlugin]):
        super().__init__(plugins)
        self._pattern = re.compile(self.directive_pattern, re.MULTILINE)

    def parse_directive(self, block: "BlockParser", m: Match[str], state: "BlockState") -> Optional[int]:
        # Try tabs pattern first (no title)
        match = ContainerParser.TABS_CONTAINER_PATTERN.match(state.src, m.start())
        if match:
            self.parse_method(block, match, state)
            return match.end()

        # Try general container pattern
        match = ContainerParser.CONTAINER_PATTERN_WITH_TITLE.match(state.src, m.start())
        if match:
            self.parse_method(block, match, state)
            return match.end()

        return None

    def __call__(self, md: "Markdown") -> None:
        super().__call__(md)
        self.register_block_parser(md, before="fenced_code")


# HTML Renderers

def render_tabs_container(self: Any, text: str, **attrs: Any) -> str:
    """Render tabs container with interactive classes and data attributes."""
    container_id = attrs.get("id", "tabs")
    html = f'<div class="md-tabs-container" id="{container_id}" data-tabs-id="{container_id}">\n'

    title = attrs.get("title")
    if title:
        html += f'<div class="md-tabs-header">{title}</div>\n'

    html += '<div class="md-tabs-nav">\n'
    html += text
    html += '</div>\n'
    html += '</div>\n'
    return html


def render_tab_panel(self: Any, text: str, **attrs: Any) -> str:
    """Render individual tab panel."""
    tab_id = attrs.get("id", "")
    tab_label = attrs.get("label", "")
    is_active = attrs.get("active", False)

    active_class = " md-tab-active" if is_active else ""

    html = f'<div class="md-tab-panel{active_class}" data-tab-id="{tab_id}" data-tab-name="{tab_label}">\n'
    html += text
    html += '</div>\n'
    return html


def render_tip_container(self: Any, text: str, **attrs: Any) -> str:
    """Render tip/warning/info container with interactive classes."""
    container_id = attrs.get("id", "")
    container_class = attrs.get("class", "md-tip")
    container_type = attrs.get("data-container-type", "tip")

    html = f'<div class="{container_class}" id="{container_id}" data-container-type="{container_type}">\n'
    html += text
    html += '</div>\n'
    return html


def render_tip_title(self: Any, text: str, **attrs: Any) -> str:
    """Render tip container title."""
    container_type = attrs.get("container_type", "tip")
    return f'<div class="md-tip-title md-tip-title-{container_type}">{text}</div>\n'


def render_tip_content(self: Any, text: str) -> str:
    """Render tip container content."""
    return f'<div class="md-tip-content">{text}</div>\n'
