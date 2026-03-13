"""
Code block clustering plugin for Mistune.

This plugin automatically clusters adjacent code blocks with different languages
into a tabbed interface structure. This is useful for documentation that shows
the same example in multiple programming languages.

Example:
    ```python
    print("Hello")
    ```

    ```javascript
    console.log("Hello");
    ```

Will be rendered as a tabbed interface with "Python" and "JavaScript" tabs.
"""
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Tuple
import re

if TYPE_CHECKING:
    from ..block_parser import BlockParser
    from ..core import BlockState
    from ..markdown import Markdown


class CodeClusterPlugin:
    """Plugin to cluster adjacent code blocks into tabbed interfaces."""

    def __init__(self, max_gap: int = 1):
        """
        Initialize the code cluster plugin.

        :param max_gap: Maximum number of non-code tokens between code blocks
                       to still consider them as a cluster. Default is 1 (allows
                       a single blank line between code blocks).
        """
        self.max_gap = max_gap
        self._cluster_counter = 0

    def __call__(self, md: "Markdown") -> None:
        """Register the plugin with the Markdown instance."""
        if not md.enable_interactive:
            return

        # Register after_parse hook to cluster code blocks
        md.block.register_hook("after_parse", self._cluster_code_blocks)

        # Register token renderer if HTML renderer is used
        if md.renderer and md.renderer.NAME == "html":
            md.renderer.register("code_cluster", self._render_code_cluster)
            md.renderer.register("code_cluster_tab", self._render_code_cluster_tab)

    def _cluster_code_blocks(self, block: "BlockParser", state: "BlockState") -> None:
        """
        Post-process tokens to cluster adjacent code blocks.

        This method is called after parsing is complete. It traverses the token
        tree and groups adjacent code blocks into clusters.
        """
        state.tokens = self._process_tokens(state.tokens, state)

    def _process_tokens(
        self, tokens: List[Dict[str, Any]], state: "BlockState"
    ) -> List[Dict[str, Any]]:
        """Process a list of tokens and cluster adjacent code blocks."""
        result: List[Dict[str, Any]] = []
        i = 0

        while i < len(tokens):
            token = tokens[i]

            # Check if this is a code block that could start a cluster
            if token.get("type") == "block_code":
                cluster, next_idx = self._collect_cluster(tokens, i, state)
                if len(cluster) > 1:
                    # Create a cluster token
                    cluster_token = self._create_cluster_token(cluster, state)
                    result.append(cluster_token)
                    i = next_idx
                    continue
                elif cluster:
                    # Single code block, add as-is
                    result.append(cluster[0])
                    i = next_idx
                    continue

            # Process children if present
            if "children" in token:
                token["children"] = self._process_tokens(token["children"], state)

            result.append(token)
            i += 1

        return result

    def _collect_cluster(
        self,
        tokens: List[Dict[str, Any]],
        start_idx: int,
        state: "BlockState",
    ) -> Tuple[List[Dict[str, Any]], int]:
        """
        Collect a cluster of adjacent code blocks starting at start_idx.

        Returns:
            Tuple of (cluster_tokens, next_index)
        """
        cluster: List[Dict[str, Any]] = []
        i = start_idx
        gap_count = 0

        while i < len(tokens):
            token = tokens[i]

            if token.get("type") == "block_code":
                # Check if code block has a language identifier
                info = token.get("attrs", {}).get("info", "")
                lang = info.split()[0] if info else ""

                # Only cluster code blocks with different languages
                if not cluster or self._get_code_lang(cluster[-1]) != lang:
                    cluster.append(token)
                    gap_count = 0
                    i += 1
                else:
                    # Same language as previous, stop clustering
                    break
            elif token.get("type") in ("blank_line",):
                # Allow blank lines within max_gap
                gap_count += 1
                if gap_count > self.max_gap:
                    break
                i += 1
            else:
                # Non-code, non-blank token - stop clustering
                break

        return cluster, i

    def _get_code_lang(self, token: Dict[str, Any]) -> str:
        """Extract language from a code block token."""
        info = token.get("attrs", {}).get("info", "")
        return info.split()[0] if info else ""

    def _create_cluster_token(
        self, cluster: List[Dict[str, Any]], state: "BlockState"
    ) -> Dict[str, Any]:
        """Create a cluster token from a list of code block tokens."""
        self._cluster_counter += 1
        cluster_id = f"code-cluster-{self._cluster_counter}"

        # Create tab tokens for each code block
        tabs: List[Dict[str, Any]] = []
        for i, code_token in enumerate(cluster):
            lang = self._get_code_lang(code_token)
            label = self._format_lang_label(lang)

            tab_token = {
                "type": "code_cluster_tab",
                "code_token": code_token,
                "attrs": {
                    "id": f"{cluster_id}-{i}",
                    "label": label,
                    "lang": lang,
                    "active": i == 0,
                },
            }
            tabs.append(tab_token)

        return {
            "type": "code_cluster",
            "children": tabs,
            "attrs": {
                "id": cluster_id,
                "class": "md-code-cluster",
                "data-cluster-id": cluster_id,
                "tabs": [
                    {"id": f"{cluster_id}-{i}", "label": self._format_lang_label(self._get_code_lang(t))}
                    for i, t in enumerate(cluster)
                ],
            },
        }

    def _format_lang_label(self, lang: str) -> str:
        """Format language identifier as a human-readable label."""
        if not lang:
            return "Code"

        # Common language mappings
        lang_labels = {
            "js": "JavaScript",
            "ts": "TypeScript",
            "py": "Python",
            "rb": "Ruby",
            "go": "Go",
            "rs": "Rust",
            "cpp": "C++",
            "cs": "C#",
            "sh": "Shell",
            "bash": "Bash",
            "zsh": "Zsh",
            "ps1": "PowerShell",
            "yml": "YAML",
            "yaml": "YAML",
            "json": "JSON",
            "xml": "XML",
            "html": "HTML",
            "css": "CSS",
            "scss": "SCSS",
            "sass": "Sass",
            "less": "Less",
            "sql": "SQL",
            "graphql": "GraphQL",
        }

        return lang_labels.get(lang.lower(), lang.capitalize())

    def _render_code_cluster(self, text: str, **attrs: Any) -> str:
        """Render a code cluster as a tabbed interface."""
        from ..renderers.html import HTMLRenderer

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

    def _render_code_cluster_tab(self, text: str, **attrs: Any) -> str:
        """Render a single code cluster tab."""
        tab_id = attrs.get("id", "")
        tab_label = attrs.get("label", "")
        is_active = attrs.get("active", False)

        active_class = " md-code-tab-panel-active" if is_active else ""

        html = f'<div class="md-code-tab-panel{active_class}" data-code-tab-id="{tab_id}" data-code-tab-name="{tab_label}">\n'
        html += text
        html += '</div>\n'
        return html


def code_cluster_plugin(md: "Markdown") -> None:
    """Convenience function to create and register the code cluster plugin."""
    plugin = CodeClusterPlugin()
    plugin(md)
