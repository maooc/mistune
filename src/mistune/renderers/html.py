from typing import Any, ClassVar, Dict, Optional, Tuple, Literal, List
from ..core import BaseRenderer, BlockState
from ..util import escape as escape_text
from ..util import safe_entity, striptags


class HTMLRenderer(BaseRenderer):
    """A renderer for converting Markdown to HTML."""

    _escape: bool
    NAME: ClassVar[Literal["html"]] = "html"
    HARMFUL_PROTOCOLS: ClassVar[Tuple[str, ...]] = (
        "javascript:",
        "vbscript:",
        "file:",
        "data:",
    )
    GOOD_DATA_PROTOCOLS: ClassVar[Tuple[str, ...]] = (
        "data:image/gif;",
        "data:image/png;",
        "data:image/jpeg;",
        "data:image/webp;",
    )

    def __init__(
        self,
        escape: bool = True,
        allow_harmful_protocols: Optional[bool] = None,
        enable_interactive: bool = False,
    ) -> None:
        super(HTMLRenderer, self).__init__()
        self._allow_harmful_protocols = allow_harmful_protocols
        self._escape = escape
        self._enable_interactive = enable_interactive
        self._interactive_tokens: List[Dict[str, Any]] = []

    def render_token(self, token: Dict[str, Any], state: BlockState) -> str:
        # backward compitable with v2
        func = self._get_method(token["type"])
        attrs = token.get("attrs")

        if "raw" in token:
            text = token["raw"]
        elif "children" in token:
            text = self.render_tokens(token["children"], state)
        elif "code_token" in token:
            # Special handling for code_cluster_tab which wraps a code token
            text = self.render_token(token["code_token"], state)
        else:
            if attrs:
                return func(**attrs)
            else:
                return func()
        if attrs:
            return func(text, **attrs)
        else:
            return func(text)

    def safe_url(self, url: str) -> str:
        """Ensure the given URL is safe. This method is used for rendering
        links, images, and etc.
        """
        if self._allow_harmful_protocols is True:
            return escape_text(url)

        _url = url.lower()
        if self._allow_harmful_protocols and _url.startswith(tuple(self._allow_harmful_protocols)):
            return escape_text(url)

        if _url.startswith(self.HARMFUL_PROTOCOLS) and not _url.startswith(self.GOOD_DATA_PROTOCOLS):
            return "#harmful-link"
        return escape_text(url)

    def text(self, text: str) -> str:
        if self._escape:
            return escape_text(text)
        return safe_entity(text)

    def emphasis(self, text: str) -> str:
        return "<em>" + text + "</em>"

    def strong(self, text: str) -> str:
        return "<strong>" + text + "</strong>"

    def link(self, text: str, url: str, title: Optional[str] = None) -> str:
        s = '<a href="' + self.safe_url(url) + '"'
        if title:
            s += ' title="' + safe_entity(title) + '"'
        return s + ">" + text + "</a>"

    def image(self, text: str, url: str, title: Optional[str] = None) -> str:
        src = self.safe_url(url)
        alt = escape_text(striptags(text))
        s = '<img src="' + src + '" alt="' + alt + '"'
        if title:
            s += ' title="' + safe_entity(title) + '"'
        return s + " />"

    def codespan(self, text: str) -> str:
        return "<code>" + escape_text(text) + "</code>"

    def linebreak(self) -> str:
        return "<br />\n"

    def softbreak(self) -> str:
        return "\n"

    def inline_html(self, html: str) -> str:
        if self._escape:
            return escape_text(html)
        return html

    def paragraph(self, text: str) -> str:
        return "<p>" + text + "</p>\n"

    def heading(self, text: str, level: int, **attrs: Any) -> str:
        tag = "h" + str(level)
        html = "<" + tag
        _id = attrs.get("id")
        if _id:
            html += ' id="' + _id + '"'
        return html + ">" + text + "</" + tag + ">\n"

    def blank_line(self) -> str:
        return ""

    def thematic_break(self) -> str:
        return "<hr />\n"

    def block_text(self, text: str) -> str:
        return text

    def block_code(self, code: str, info: Optional[str] = None) -> str:
        html = "<pre><code"
        data_attrs = ""
        if info is not None:
            info = safe_entity(info.strip())
        if info:
            lang = info.split(None, 1)[0]
            html += ' class="language-' + lang + '"'
            if self._enable_interactive:
                data_attrs += f' data-language="{lang}"'

        if self._enable_interactive:
            data_attrs += ' data-block-type="code"'

        return html + data_attrs + ">" + escape_text(code) + "</code></pre>\n"

    def block_quote(self, text: str) -> str:
        return "<blockquote>\n" + text + "</blockquote>\n"

    def block_html(self, html: str) -> str:
        if self._escape:
            return "<p>" + escape_text(html.strip()) + "</p>\n"
        return html + "\n"

    def block_error(self, text: str) -> str:
        return '<div class="error"><pre>' + text + "</pre></div>\n"

    def list(self, text: str, ordered: bool, **attrs: Any) -> str:
        if ordered:
            html = "<ol"
            start = attrs.get("start")
            if start is not None:
                html += ' start="' + str(start) + '"'
            if self._enable_interactive:
                html += ' data-list-type="ordered"'
            return html + ">\n" + text + "</ol>\n"
        html = "<ul"
        if self._enable_interactive:
            html += ' data-list-type="unordered"'
        return html + ">\n" + text + "</ul>\n"

    def list_item(self, text: str) -> str:
        return "<li>" + text + "</li>\n"

    # Interactive container renderers

    def tabs_container(self, text: str, **attrs: Any) -> str:
        """Render tabs container with interactive classes and data attributes."""
        container_id = attrs.get("id", "tabs")
        container_class = attrs.get("class", "md-tabs")
        title = attrs.get("title")

        html = f'<div class="{container_class}" id="{container_id}" data-tabs-id="{container_id}">\n'

        if title:
            html += f'<div class="md-tabs-header">{title}</div>\n'

        html += '<div class="md-tabs-nav">\n'

        # Render tab buttons
        tabs_data = attrs.get("tabs", [])
        for i, tab_info in enumerate(tabs_data):
            active_class = " md-tab-btn-active" if i == 0 else ""
            tab_id = tab_info.get("id", f"{container_id}-{i}")
            tab_label = tab_info.get("label", f"Tab {i+1}")
            html += f'<button class="md-tab-btn{active_class}" data-tab-target="{tab_id}" data-tab-name="{tab_label}">{tab_label}</button>\n'

        html += '</div>\n'
        html += '<div class="md-tabs-content">\n'
        html += text
        html += '</div>\n'
        html += '</div>\n'
        return html

    def tab_panel(self, text: str, **attrs: Any) -> str:
        """Render individual tab panel."""
        tab_id = attrs.get("id", "")
        tab_label = attrs.get("label", "")
        is_active = attrs.get("active", False)

        active_class = " md-tab-panel-active" if is_active else ""

        html = f'<div class="md-tab-panel{active_class}" data-tab-id="{tab_id}" data-tab-name="{tab_label}">\n'
        html += text
        html += '</div>\n'
        return html

    def tip_container(self, text: str, **attrs: Any) -> str:
        """Render tip/warning/info container with interactive classes."""
        container_id = attrs.get("id", "")
        container_class = attrs.get("class", "md-tip")
        container_type = attrs.get("data-container-type", "tip")

        html = f'<div class="{container_class}" id="{container_id}" data-container-type="{container_type}">\n'
        html += text
        html += '</div>\n'
        return html

    def tip_title(self, text: str, **attrs: Any) -> str:
        """Render tip container title."""
        container_type = attrs.get("container_type", "tip")
        return f'<div class="md-tip-title md-tip-title-{container_type}">{text}</div>\n'

    def tip_content(self, text: str) -> str:
        """Render tip container content."""
        return f'<div class="md-tip-content">{text}</div>\n'

    # Code cluster renderers

    def code_cluster(self, text: str, **attrs: Any) -> str:
        """Render a code cluster as a tabbed interface."""
        cluster_id = attrs.get("id", "code-cluster")
        container_class = attrs.get("class", "md-code-cluster")
        tabs_data = attrs.get("tabs", [])

        html = f'<div class="{container_class}" id="{cluster_id}" data-cluster-id="{cluster_id}">\n'
        html += '<div class="md-code-cluster-nav">\n'

        # Render tab buttons
        for i, tab_info in enumerate(tabs_data):
            active_class = " md-code-tab-btn-active" if i == 0 else ""
            tab_id = tab_info.get("id", f"{cluster_id}-{i}")
            tab_label = tab_info.get("label", f"Tab {i+1}")
            html += f'<button class="md-code-tab-btn{active_class}" data-code-tab-target="{tab_id}" data-code-tab-name="{tab_label}">{tab_label}</button>\n'

        html += '</div>\n'
        html += '<div class="md-code-cluster-content">\n'
        html += text
        html += '</div>\n'
        html += '</div>\n'
        return html

    def code_cluster_tab(self, text: str, **attrs: Any) -> str:
        """Render a single code cluster tab panel."""
        tab_id = attrs.get("id", "")
        tab_label = attrs.get("label", "")
        is_active = attrs.get("active", False)

        active_class = " md-code-tab-panel-active" if is_active else ""

        html = f'<div class="md-code-tab-panel{active_class}" data-code-tab-id="{tab_id}" data-code-tab-name="{tab_label}">\n'
        html += text
        html += '</div>\n'
        return html
