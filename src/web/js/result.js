/**
 * HL7/FHIR Mock Generator - Result Page JavaScript
 */

(function() {
    'use strict';

    // DOM Elements
    const resultCount = document.getElementById('resultCount');
    const resultType = document.getElementById('resultType');
    const resultContainer = document.getElementById('resultContainer');
    const downloadBtn = document.getElementById('downloadBtn');
    const copyAllBtn = document.getElementById('copyAllBtn');

    // State from URL params
    let results = [];
    let dataType = 'hl7';

    function init() {
        parseUrlParams();
        renderResults();
        setupEventListeners();
    }

    function parseUrlParams() {
        const params = new URLSearchParams(window.location.search);
        const dataParam = params.get('data');
        dataType = params.get('type') || 'hl7';

        if (dataParam) {
            try {
                results = JSON.parse(decodeURIComponent(dataParam));
            } catch (e) {
                console.error('Failed to parse result data:', e);
                results = [];
            }
        }

        // Update header
        resultCount.textContent = `${results.length} 条消息`;
        resultType.textContent = dataType.toUpperCase();
    }

    function renderResults() {
        if (!results || results.length === 0) {
            resultContainer.innerHTML = '<p class="placeholder">没有生成结果</p>';
            return;
        }

        resultContainer.innerHTML = results.map((item, index) => {
            const content = typeof item === 'object' ? JSON.stringify(item, null, 2) : item;
            return `
                <div class="result-item">
                    <div class="result-item-header">
                        <span class="result-item-index">消息 #${index + 1}</span>
                        <span class="result-item-type">${dataType.toUpperCase()}</span>
                    </div>
                    <div class="result-item-content">${escapeHtml(content)}</div>
                </div>
            `;
        }).join('');
    }

    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    function setupEventListeners() {
        downloadBtn.addEventListener('click', handleDownload);
        copyAllBtn.addEventListener('click', handleCopyAll);
    }

    function handleDownload() {
        if (!results || results.length === 0) {
            alert('没有可下载的结果');
            return;
        }

        const isJson = dataType === 'fhir';
        const ext = isJson ? 'json' : 'txt';
        const content = isJson
            ? JSON.stringify(results, null, 2)
            : results.join('\n\n');

        const blob = new Blob([content], { type: 'text/plain;charset=utf-8' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `mock_${dataType}_${Date.now()}.${ext}`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
    }

    function handleCopyAll() {
        if (!results || results.length === 0) {
            alert('没有可复制的内容');
            return;
        }

        const content = dataType === 'fhir'
            ? JSON.stringify(results, null, 2)
            : results.join('\n\n');

        navigator.clipboard.writeText(content).then(() => {
            alert('已复制到剪贴板');
        }).catch(err => {
            alert('复制失败: ' + err.message);
        });
    }

    init();
})();