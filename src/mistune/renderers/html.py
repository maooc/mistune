import uuid
from typing import Any, ClassVar, Dict, Iterable, Optional, Tuple, Literal
from ..core import BaseRenderer, BlockState
from ..util import escape as escape_text
from ..util import safe_entity, striptags


TABS_CSS = """
<style class="mistune-tabs-style">
.tabs-container{position:relative;margin:1rem 0}
.tabs-nav{display:flex;flex-wrap:wrap;gap:0.25rem;border-bottom:2px solid #e2e8f0;margin-bottom:1rem}
.tabs-nav-item{padding:0.5rem 1rem;cursor:pointer;border:1px solid transparent;border-bottom:none;border-radius:0.25rem 0.25rem 0 0;background:#f8fafc;transition:all .2s}
.tabs-nav-item:hover{background:#e2e8f0}
.tabs-nav-item.active{background:#fff;border-color:#e2e8f0 #e2e8f0 #fff;margin-bottom:-2px}
.tab-content{display:none;padding:1rem;border:1px solid #e2e8f0;border-top:none;border-radius:0 0 0.25rem 0.25rem}
.tab-content.tab-active{display:block}
.tip-container{padding:1rem;border-radius:0.5rem;margin:1rem 0}
.tip-tip{background:#e0f2fe;border-left:4px solid #0ea5e9}
.tip-note{background:#f0f9ff;border-left:4px solid #3b82f6}
.tip-warning{background:#fffbeb;border-left:4px solid #f59e0b}
.tip-danger{background:#fef2f2;border-left:4px solid #ef4444}
.tip-info{background:#f0fdf4;border-left:4px solid #22c55e}
.tip-success{background:#f0fdf4;border-left:4px solid #10b981}
.tip-caution{background:#fef3c7;border-left:4px solid #f59e0b}
.tip-title{font-weight:600;margin-bottom:0.5rem}
.tip-content>:last-child{margin-bottom:0}
.container-tabs,.container-tip,.container-note,.container-warning{margin:1rem 0}
</style>
"""

TABS_JS = """
<script class="mistune-tabs-script">
(function(){
var styleInjected=false;
function injectStyle(){if(!styleInjected){document.head.insertAdjacentHTML('beforeend',`__CSS__`);styleInjected=true}}
function initTabs(c){
  injectStyle();
  var tabs=c.querySelectorAll('.tab-content'),nav=document.createElement('div');nav.className='tabs-nav';
  tabs.forEach(function(t,i){
    var n=t.getAttribute('data-tab-name')||'Tab '+(i+1),id=t.getAttribute('data-tab-id')||('tab-'+i);
    t.id=id;var btn=document.createElement('button');btn.className='tabs-nav-item'+(t.classList.contains('tab-active')||i===0?' active':'');
    btn.textContent=n;btn.setAttribute('data-tab-target',id);
    btn.onclick=function(){
      nav.querySelectorAll('.tabs-nav-item').forEach(function(b){b.classList.remove('active')});
      tabs.forEach(function(x){x.classList.remove('tab-active')});
      this.classList.add('active');document.getElementById(this.getAttribute('data-tab-target')).classList.add('tab-active');
      var g=c.getAttribute('data-tabs-group');if(g){localStorage.setItem('tabs-'+g,this.getAttribute('data-tab-target'))}
    };
    nav.appendChild(btn);
    if(i===0&&!t.classList.contains('tab-active')){t.classList.add('tab-active')}
  });
  c.insertBefore(nav,c.firstChild);
  var g=c.getAttribute('data-tabs-group');if(g){var s=localStorage.getItem('tabs-'+g);if(s){var b=nav.querySelector('[data-tab-target="'+s+'"]');if(b)b.click()}}
}
function init(){document.querySelectorAll('.tabs-container').forEach(initTabs)}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init);else init();
})();
</script>
""".replace("__CSS__", TABS_CSS.strip().replace("\n", "").replace("`", "\\`"))


class HTMLRenderer(BaseRenderer):
    """A renderer for converting Markdown to HTML."""

    _escape: bool
    _inject_tabs_assets: bool
    _has_tabs: bool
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
        inject_tabs_assets: bool = False
    ) -> None:
        super(HTMLRenderer, self).__init__()
        self._allow_harmful_protocols = allow_harmful_protocols
        self._escape = escape
        self._inject_tabs_assets = inject_tabs_assets
        self._has_tabs = False

    def render_tokens(self, tokens: Iterable[Dict[str, Any]], state: BlockState) -> str:
        result = super().render_tokens(tokens, state)
        if self._inject_tabs_assets and self._has_tabs:
            result = TABS_JS + result
        return result

    def render_token(self, token: Dict[str, Any], state: BlockState) -> str:
        # backward compitable with v2
        func = self._get_method(token["type"])
        attrs = token.get("attrs")

        if "raw" in token:
            text = token["raw"]
        elif "children" in token:
            text = self.render_tokens(token["children"], state)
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
        if info is not None:
            info = safe_entity(info.strip())
        if info:
            lang = info.split(None, 1)[0]
            html += ' class="language-' + lang + '"'
        return html + ">" + escape_text(code) + "</code></pre>\n"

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
            return html + ">\n" + text + "</ol>\n"
        return "<ul>\n" + text + "</ul>\n"

    def list_item(self, text: str) -> str:
        return "<li>" + text + "</li>\n"

    def tabs(self, text: str, **attrs: Any) -> str:
        self._has_tabs = True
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

    def tab_item(self, text: str, name: str = "", **attrs: Any) -> str:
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

    def tip(self, text: str, name: str = "", **attrs: Any) -> str:
        classes = [f"tip-{name}", "tip-container"]
        extra_class = attrs.get("class")
        if extra_class:
            classes.append(extra_class)
        
        html = f'<div class="{" ".join(classes)}" data-tip-type="{name}">\n'
        html += text
        html += "</div>\n"
        return html

    def tip_title(self, text: str) -> str:
        return f'<p class="tip-title">{text}</p>\n'

    def tip_content(self, text: str) -> str:
        return f'<div class="tip-content">{text}</div>\n'

    def container(self, text: str, type: str = "", title: str = "", **attrs: Any) -> str:
        if type == "tab":
            self._has_tabs = True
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
            self._has_tabs = True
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
