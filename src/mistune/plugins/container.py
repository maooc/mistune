import re
from typing import TYPE_CHECKING, Match, Optional

if TYPE_CHECKING:
    from ..block_parser import BlockParser
    from ..core import BaseRenderer, BlockState
    from ..markdown import Markdown

__all__ = ["plugin_container", "render_html_container"]

CONTAINER_PATTERN = re.compile(
    r'^ {0,3}:::\s*(?P<container_name>[a-zA-Z0-9_-]+)(?:[ \t]+(?P<container_title>[^\n]*))?\n'
    r'(?P<container_body>(?:.*\n)*?)'
    r'^ {0,3}:::\s*(?:\n|$)',
    re.M
)


def parse_container(block: "BlockParser", m: Match[str], state: "BlockState") -> Optional[int]:
    name = m.group("container_name")
    title = m.group("container_title")
    body = m.group("container_body")

    child = state.child_state(body)
    block.parse(child, block.block_quote_rules)

    token = {
        "type": "container",
        "attrs": {
            "name": name,
            "title": title.strip() if title else None,
        },
        "children": child.tokens,
    }
    state.append_token(token)
    return m.end()


def render_html_container(renderer: "BaseRenderer", text: str, name: str, title: Optional[str] = None) -> str:
    html = f'<div class="container {name}">\n'
    if title:
        html += f'<p class="container-title">{title}</p>\n'
    html += text
    html += '</div>\n'
    return html


def plugin_container(md: "Markdown") -> None:
    """A mistune plugin to support custom container blocks.

    The syntax is inspired by VuePress/Docusaurus container:

    .. code-block:: text

        ::: warning
        This is a warning message.
        :::

        ::: tip Title here
        This is a tip with title.
        :::

    :param md: Markdown instance
    """
    md.block.register("container", CONTAINER_PATTERN.pattern, parse_container, before="paragraph")

    if md.renderer and md.renderer.NAME == "html":
        md.renderer.register("container", render_html_container)
