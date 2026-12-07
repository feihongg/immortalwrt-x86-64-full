'use strict';
'require view';
return view.extend({
    render: function() {
        var url = 'http://' + (location.hostname.indexOf(':') >= 0 ? '[' + location.hostname + ']' : location.hostname) + ':2024/';
        var link = E('a', {href: url, target: '_blank', rel: 'noopener noreferrer', 'class': 'cbi-button cbi-button-action'}, '打开 DaeStudio（2024）');
        return E('div', {}, [E('h2', {}, 'DaeStudio'), link,
            location.protocol === 'https:' ? E('p', {}, '请在新标签页中打开面板。') : E('iframe', {src: url, style: 'width:100%;height:78vh;border:0', allow: 'clipboard-write'})]);
    },
    handleSave: null, handleSaveApply: null, handleReset: null
});
