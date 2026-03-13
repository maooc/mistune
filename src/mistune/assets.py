"""
Frontend assets for interactive Markdown features.
Provides Vanilla JavaScript and CSS for tabs, containers, and other interactive elements.
"""

# Vanilla JavaScript for interactive features
INTERACTIVE_JS = """
(function() {
    'use strict';

    // Initialize when DOM is ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initInteractiveFeatures);
    } else {
        initInteractiveFeatures();
    }

    function initInteractiveFeatures() {
        initTabs();
        initCollapsibleContainers();
        initCodeClusters();
    }

    // Tabs functionality
    function initTabs() {
        const tabContainers = document.querySelectorAll('.md-tabs');

        tabContainers.forEach(container => {
            const tabsId = container.getAttribute('data-tabs-id');
            const tabButtons = container.querySelectorAll('.md-tab-btn');
            const tabPanels = container.querySelectorAll('.md-tab-panel');

            // Set first tab as active by default
            if (tabButtons.length > 0 && !container.querySelector('.md-tab-btn-active')) {
                tabButtons[0].classList.add('md-tab-btn-active');
            }
            if (tabPanels.length > 0 && !container.querySelector('.md-tab-panel-active')) {
                tabPanels[0].classList.add('md-tab-panel-active');
            }

            // Add click handlers to tab buttons
            tabButtons.forEach((btn, index) => {
                btn.addEventListener('click', function(e) {
                    e.preventDefault();

                    const targetId = this.getAttribute('data-tab-target');

                    // Deactivate all tabs in this container
                    tabButtons.forEach(b => b.classList.remove('md-tab-btn-active'));
                    tabPanels.forEach(p => p.classList.remove('md-tab-panel-active'));

                    // Activate clicked tab
                    this.classList.add('md-tab-btn-active');

                    // Activate corresponding panel
                    const targetPanel = container.querySelector('[data-tab-id="' + targetId + '"]');
                    if (targetPanel) {
                        targetPanel.classList.add('md-tab-panel-active');
                    }

                    // Dispatch custom event
                    container.dispatchEvent(new CustomEvent('tabChange', {
                        detail: { tabId: targetId, tabIndex: index, tabsId: tabsId }
                    }));
                });
            });
        });
    }

    // Collapsible containers functionality
    function initCollapsibleContainers() {
        const containers = document.querySelectorAll('[data-container-type]');

        containers.forEach(container => {
            const title = container.querySelector('.md-tip-title');
            if (title) {
                title.style.cursor = 'pointer';
                title.addEventListener('click', function() {
                    container.classList.toggle('md-container-collapsed');

                    // Dispatch custom event
                    container.dispatchEvent(new CustomEvent('containerToggle', {
                        detail: {
                            containerId: container.id,
                            containerType: container.getAttribute('data-container-type'),
                            isCollapsed: container.classList.contains('md-container-collapsed')
                        }
                    }));
                });
            }
        });
    }

    // Code cluster tabs functionality
    function initCodeClusters() {
        const codeClusters = document.querySelectorAll('.md-code-cluster');

        codeClusters.forEach(cluster => {
            const clusterId = cluster.getAttribute('data-cluster-id');
            const tabButtons = cluster.querySelectorAll('.md-code-tab-btn');
            const tabPanels = cluster.querySelectorAll('.md-code-tab-panel');

            // Set first tab as active by default
            if (tabButtons.length > 0 && !cluster.querySelector('.md-code-tab-btn-active')) {
                tabButtons[0].classList.add('md-code-tab-btn-active');
            }
            if (tabPanels.length > 0 && !cluster.querySelector('.md-code-tab-panel-active')) {
                tabPanels[0].classList.add('md-code-tab-panel-active');
            }

            // Add click handlers to tab buttons
            tabButtons.forEach((btn, index) => {
                btn.addEventListener('click', function(e) {
                    e.preventDefault();

                    const targetId = this.getAttribute('data-code-tab-target');

                    // Deactivate all tabs in this cluster
                    tabButtons.forEach(b => b.classList.remove('md-code-tab-btn-active'));
                    tabPanels.forEach(p => p.classList.remove('md-code-tab-panel-active'));

                    // Activate clicked tab
                    this.classList.add('md-code-tab-btn-active');

                    // Activate corresponding panel
                    const targetPanel = cluster.querySelector('[data-code-tab-id="' + targetId + '"]');
                    if (targetPanel) {
                        targetPanel.classList.add('md-code-tab-panel-active');
                    }

                    // Dispatch custom event
                    cluster.dispatchEvent(new CustomEvent('codeTabChange', {
                        detail: { tabId: targetId, tabIndex: index, clusterId: clusterId }
                    }));
                });
            });
        });
    }

    // Expose API for programmatic control
    window.MistuneInteractive = {
        // Switch to a specific tab
        switchTab: function(tabsId, tabId) {
            const container = document.querySelector('[data-tabs-id="' + tabsId + '"]');
            if (!container) return false;

            const btn = container.querySelector('.md-tab-btn[data-tab-target="' + tabId + '"]');
            if (btn) {
                btn.click();
                return true;
            }
            return false;
        },

        // Get active tab info
        getActiveTab: function(tabsId) {
            const container = document.querySelector('[data-tabs-id="' + tabsId + '"]');
            if (!container) return null;

            const activeBtn = container.querySelector('.md-tab-btn-active');
            const activePanel = container.querySelector('.md-tab-panel-active');

            return {
                tabId: activeBtn ? activeBtn.getAttribute('data-tab-target') : null,
                tabName: activeBtn ? activeBtn.getAttribute('data-tab-name') : null,
                panelId: activePanel ? activePanel.getAttribute('data-tab-id') : null
            };
        },

        // Toggle container
        toggleContainer: function(containerId) {
            const container = document.getElementById(containerId);
            if (container && container.hasAttribute('data-container-type')) {
                container.classList.toggle('md-container-collapsed');
                return true;
            }
            return false;
        },

        // Re-initialize (useful for dynamically added content)
        reinit: function() {
            initInteractiveFeatures();
        },

        // Switch to a specific code tab
        switchCodeTab: function(clusterId, tabId) {
            const cluster = document.querySelector('[data-cluster-id="' + clusterId + '"]');
            if (!cluster) return false;

            const btn = cluster.querySelector('.md-code-tab-btn[data-code-tab-target="' + tabId + '"]');
            if (btn) {
                btn.click();
                return true;
            }
            return false;
        },

        // Get active code tab info
        getActiveCodeTab: function(clusterId) {
            const cluster = document.querySelector('[data-cluster-id="' + clusterId + '"]');
            if (!cluster) return null;

            const activeBtn = cluster.querySelector('.md-code-tab-btn-active');
            const activePanel = cluster.querySelector('.md-code-tab-panel-active');

            return {
                tabId: activeBtn ? activeBtn.getAttribute('data-code-tab-target') : null,
                tabName: activeBtn ? activeBtn.getAttribute('data-code-tab-name') : null,
                panelId: activePanel ? activePanel.getAttribute('data-code-tab-id') : null
            };
        }
    };
})();
"""

# CSS for interactive features
INTERACTIVE_CSS = """
/* Tabs Container Styles */
.md-tabs-container {
    border: 1px solid #e1e4e8;
    border-radius: 6px;
    margin: 1em 0;
    overflow: hidden;
}

.md-tabs-header {
    background: #f6f8fa;
    padding: 0.75em 1em;
    font-weight: 600;
    border-bottom: 1px solid #e1e4e8;
}

.md-tabs-nav {
    display: flex;
    background: #f6f8fa;
    border-bottom: 1px solid #e1e4e8;
    flex-wrap: wrap;
}

.md-tab-btn {
    padding: 0.75em 1.25em;
    border: none;
    background: transparent;
    cursor: pointer;
    font-size: 0.9em;
    color: #586069;
    border-bottom: 2px solid transparent;
    transition: all 0.2s ease;
}

.md-tab-btn:hover {
    color: #24292e;
    background: rgba(0, 0, 0, 0.05);
}

.md-tab-btn-active {
    color: #0366d6;
    border-bottom-color: #0366d6;
    font-weight: 500;
}

.md-tabs-content {
    padding: 1em;
}

.md-tab-panel {
    display: none;
}

.md-tab-panel-active {
    display: block;
    animation: fadeIn 0.3s ease;
}

@keyframes fadeIn {
    from { opacity: 0; }
    to { opacity: 1; }
}

/* Tip/Warning/Info Container Styles */
.md-tip,
.md-info,
.md-warning,
.md-danger,
.md-note {
    border-left: 4px solid;
    padding: 1em;
    margin: 1em 0;
    border-radius: 0 6px 6px 0;
    background: #f6f8fa;
}

.md-tip {
    border-left-color: #28a745;
    background: #f0fff4;
}

.md-info {
    border-left-color: #0366d6;
    background: #f1f8ff;
}

.md-warning {
    border-left-color: #f9a825;
    background: #fffbf0;
}

.md-danger {
    border-left-color: #d73a49;
    background: #fff5f5;
}

.md-note {
    border-left-color: #6f42c1;
    background: #f5f0ff;
}

.md-tip-title {
    font-weight: 600;
    margin-bottom: 0.5em;
    display: flex;
    align-items: center;
}

.md-tip-title::before {
    content: "";
    display: inline-block;
    width: 1em;
    height: 1em;
    margin-right: 0.5em;
    background-size: contain;
    background-repeat: no-repeat;
}

.md-tip-title-tip::before {
    content: "💡";
}

.md-tip-title-info::before {
    content: "ℹ️";
}

.md-tip-title-warning::before {
    content: "⚠️";
}

.md-tip-title-danger::before {
    content: "🚫";
}

.md-tip-title-note::before {
    content: "📝";
}

.md-tip-content {
    color: #24292e;
}

.md-tip-content p:first-child {
    margin-top: 0;
}

.md-tip-content p:last-child {
    margin-bottom: 0;
}

/* Collapsible state */
.md-container-collapsed .md-tip-content {
    display: none;
}

.md-container-collapsed .md-tip-title {
    margin-bottom: 0;
}

/* Code block enhancements */
pre[data-block-type="code"] {
    position: relative;
}

pre[data-language]::before {
    content: attr(data-language);
    position: absolute;
    top: 0;
    right: 0;
    padding: 0.25em 0.75em;
    font-size: 0.75em;
    color: #586069;
    background: rgba(0, 0, 0, 0.05);
    border-radius: 0 0 0 4px;
    text-transform: uppercase;
}

/* Responsive adjustments */
@media (max-width: 768px) {
    .md-tabs-nav {
        flex-direction: column;
    }

    .md-tab-btn {
        border-bottom: none;
        border-left: 2px solid transparent;
        text-align: left;
    }

    .md-tab-btn-active {
        border-left-color: #0366d6;
        border-bottom: none;
    }
}

/* Print styles */
@media print {
    .md-tab-panel {
        display: block !important;
    }

    .md-tabs-nav {
        display: none;
    }

    .md-tip-content {
        display: block !important;
    }
}

/* Code Cluster Styles */
.md-code-cluster {
    border: 1px solid #e1e4e8;
    border-radius: 6px;
    margin: 1em 0;
    overflow: hidden;
}

.md-code-cluster-nav {
    display: flex;
    background: #f6f8fa;
    border-bottom: 1px solid #e1e4e8;
    flex-wrap: wrap;
}

.md-code-tab-btn {
    padding: 0.5em 1em;
    border: none;
    background: transparent;
    cursor: pointer;
    font-size: 0.85em;
    color: #586069;
    border-bottom: 2px solid transparent;
    transition: all 0.2s ease;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
}

.md-code-tab-btn:hover {
    color: #24292e;
    background: rgba(0, 0, 0, 0.05);
}

.md-code-tab-btn-active {
    color: #0366d6;
    border-bottom-color: #0366d6;
    font-weight: 500;
}

.md-code-cluster-content {
    background: #f6f8fa;
}

.md-code-tab-panel {
    display: none;
}

.md-code-tab-panel-active {
    display: block;
    animation: fadeIn 0.3s ease;
}

.md-code-tab-panel > pre {
    margin: 0;
    border-radius: 0;
}

.md-code-tab-panel > pre > code {
    border-radius: 0;
}
"""

def get_assets() -> dict:
    """Get frontend assets for interactive features.

    Returns:
        dict with 'js' and 'css' keys containing the asset strings.
    """
    return {
        "js": INTERACTIVE_JS,
        "css": INTERACTIVE_CSS,
    }
