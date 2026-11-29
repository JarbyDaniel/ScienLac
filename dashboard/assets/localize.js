(function () {
    const textMap = {
        'Search': 'Buscar',
        'Select All': 'Seleccionar todo',
        'Deselect All': 'Deseleccionar todo',
        'No results found': 'Sin resultados',
        'Loading...': 'Cargando...',
        'Export': 'Exportar'
    };
    const modebarMap = {
        'Download plot as a png': 'Descargar como PNG',
        'Zoom': 'Zoom',
        'Pan': 'Desplazar',
        'Box Select': 'Seleccionar área',
        'Lasso Select': 'Selección libre',
        'Zoom in': 'Acercar',
        'Zoom out': 'Alejar',
        'Autoscale': 'Ajustar escala',
        'Reset axes': 'Restablecer ejes',
        'Toggle Spike Lines': 'Mostrar líneas guía'
    };

    function localize() {
        document.querySelectorAll('input.dash-dropdown-search').forEach(function (input) {
            if (input.placeholder !== 'Buscar') input.placeholder = 'Buscar';
        });

        document.querySelectorAll('#table_date .export').forEach(function (button) {
            if (button.textContent.trim() === 'Export') button.textContent = 'Exportar';
        });

        document.querySelectorAll('.dash-dropdown-actions button').forEach(function (button) {
            const text = button.textContent.trim();
            if (textMap[text]) button.textContent = textMap[text];
        });

        document.querySelectorAll('.dash-dropdown, .dash-options-list, .dash-dropdown-options, .dash-dropdown-actions').forEach(function (root) {
            const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
            let node;
            while ((node = walker.nextNode())) {
                const text = node.nodeValue.trim();
                if (textMap[text]) {
                    node.nodeValue = node.nodeValue.replace(text, textMap[text]);
                }
            }
        });

        document.querySelectorAll('.modebar-btn').forEach(function (button) {
            const title = button.getAttribute('data-title');
            if (title && modebarMap[title]) {
                button.setAttribute('data-title', modebarMap[title]);
            }
        });
    }

    const observer = new MutationObserver(localize);
    document.addEventListener('DOMContentLoaded', function () {
        localize();
        observer.observe(document.body, {childList: true, subtree: true});
    });
    setInterval(localize, 1200);
})();
