/**
 * HL7/FHIR Mock Generator - Main Page JavaScript
 */

(function() {
    'use strict';

    // API base URL - change this to your server address
    const API_BASE = 'http://localhost:5000/api';

    // DOM Elements
    const schemaTypeSelect = document.getElementById('schemaType');
    const schemaFileSelect = document.getElementById('schemaFile');
    const countInput = document.getElementById('count');
    const boundaryRatioInput = document.getElementById('boundaryRatio');
    const outputFormatSelect = document.getElementById('outputFormat');
    const generateBtn = document.getElementById('generateBtn');
    const clearBtn = document.getElementById('clearBtn');
    const statusMessage = document.getElementById('statusMessage');
    const resultContainer = document.getElementById('resultContainer');
    const downloadGroup = document.getElementById('downloadGroup');
    const downloadBtn = document.getElementById('downloadBtn');
    const copyBtn = document.getElementById('copyBtn');

    // State
    let generatedResults = [];

    // Initialize
    function init() {
        setupEventListeners();
        updateSchemaOptions();
    }

    function setupEventListeners() {
        schemaTypeSelect.addEventListener('change', updateSchemaOptions);
        generateBtn.addEventListener('click', handleGenerate);
        clearBtn.addEventListener('click', handleClear);
        downloadBtn.addEventListener('click', handleDownload);
        copyBtn.addEventListener('click', handleCopy);
    }

    function updateSchemaOptions() {
        const type = schemaTypeSelect.value;
        // Clear existing options except first
        while (schemaFileSelect.options.length > 1) {
            schemaFileSelect.remove(1);
        }

        const schemas = type === 'hl7'
            ? [
                { value: 'msh.json', label: 'MSH 段定义' },
                { value: 'pid.json', label: 'PID 段定义' },
                { value: 'obx.json', label: 'OBX 段定义' }
            ]
            : [
                { value: 'patient_fhir.json', label: 'FHIR Patient' },
                { value: 'observation_fhir.json', label: 'FHIR Observation' }
            ];

        schemas.forEach(schema => {
            const option = document.createElement('option');
            option.value = schema.value;
            option.textContent = schema.label;
            schemaFileSelect.appendChild(option);
        });
    }

    async function handleGenerate() {
        const schemaFile = schemaFileSelect.value;
        const count = parseInt(countInput.value, 10);
        const boundaryRatio = parseFloat(boundaryRatioInput.value);
        const type = schemaTypeSelect.value;
        const outputFormat = outputFormatSelect.value;

        if (!schemaFile) {
            showStatus('请选择 Schema 文件', 'error');
            return;
        }

        if (count < 1 || count > 1000) {
            showStatus('生成数量必须在 1-1000 之间', 'error');
            return;
        }

        if (boundaryRatio < 0 || boundaryRatio > 1) {
            showStatus('边界案例比例必须在 0-1 之间', 'error');
            return;
        }

        showStatus('正在生成 Mock 数据...', 'info');
        generateBtn.disabled = true;

        try {
            const response = await callGenerateAPI({
                schema: schemaFile,
                type: type,
                count: count,
                boundary_ratio: boundaryRatio,
                output_format: outputFormat
            });

            if (response.error) {
                throw new Error(response.error);
            }

            generatedResults = response.data || response.messages || [];
            displayResults(generatedResults, type);
            showStatus(`成功生成 ${generatedResults.length} 条 Mock 数据`, 'success');
            downloadGroup.classList.remove('hidden');
        } catch (error) {
            console.error('Generation failed:', error);
            showStatus(`生成失败: ${error.message}。提示: 请确保 Python API 服务已启动 (python src/python/api.py)`, 'error');
            // Show demo data for demonstration purposes
            displayDemoResults();
        } finally {
            generateBtn.disabled = false;
        }
    }

    async function callGenerateAPI(params) {
        const response = await fetch(`${API_BASE}/generate`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(params)
        });

        if (!response.ok) {
            throw new Error(`API 请求失败: ${response.status}`);
        }

        return response.json();
    }

    function displayDemoResults() {
        const type = schemaTypeSelect.value;
        let demoData = [];

        if (type === 'hl7') {
            demoData = [
                'MSH|^~\\&|HIS| Hospital |CMIS|Department|20260530120000||ADT^A01|MSG001|P|2.5',
                'PID|1||12345678^^^Hospital^MR||Zhang^San^Li||19850101|M|||13800138000',
                'PV1|1|I|Ward^101^01|||Dr^Wang^Surgeon|||||||VISIT'
            ];
        } else {
            demoData = [
                JSON.stringify({
                    resourceType: 'Patient',
                    id: 'demo-patient-001',
                    name: [{ family: 'Zhang', given: ['San'] }],
                    birthDate: '1985-01-01',
                    gender: 'male'
                }, null, 2)
            ];
        }

        generatedResults = demoData;
        displayResults(demoData, type);
        downloadGroup.classList.remove('hidden');
        showStatus('显示示例数据（API 服务未连接）', 'info');
    }

    function displayResults(results, type) {
        if (!results || results.length === 0) {
            resultContainer.innerHTML = '<p class="placeholder">没有生成结果</p>';
            return;
        }

        const isJson = outputFormatSelect.value === 'json';

        if (isJson) {
            const formatted = results.map((r, i) => {
                const obj = typeof r === 'string' ? { raw: r } : r;
                return `// --- 消息 ${i + 1} ---\n${JSON.stringify(obj, null, 2)}`;
            }).join('\n\n');
            resultContainer.textContent = formatted;
        } else {
            resultContainer.textContent = results.map((r, i) =>
                `// --- 消息 ${i + 1} ---\n${r}`
            ).join('\n\n');
        }
    }

    function handleClear() {
        generatedResults = [];
        resultContainer.innerHTML = '<p class="placeholder">点击「生成 Mock 数据」按钮开始生成...</p>';
        downloadGroup.classList.add('hidden');
        hideStatus();
    }

    function handleDownload() {
        if (!generatedResults || generatedResults.length === 0) {
            showStatus('没有可下载的结果', 'error');
            return;
        }

        const type = schemaTypeSelect.value;
        const isJson = outputFormatSelect.value === 'json';
        const ext = isJson ? 'json' : 'txt';
        const content = isJson
            ? JSON.stringify(generatedResults, null, 2)
            : generatedResults.join('\n\n');

        const blob = new Blob([content], { type: 'text/plain;charset=utf-8' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `mock_${type}_${Date.now()}.${ext}`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);

        showStatus('文件已开始下载', 'success');
    }

    function handleCopy() {
        if (!generatedResults || generatedResults.length === 0) {
            showStatus('没有可复制的内容', 'error');
            return;
        }

        const content = outputFormatSelect.value === 'json'
            ? JSON.stringify(generatedResults, null, 2)
            : generatedResults.join('\n\n');

        navigator.clipboard.writeText(content).then(() => {
            showStatus('已复制到剪贴板', 'success');
        }).catch(err => {
            showStatus('复制失败: ' + err.message, 'error');
        });
    }

    function showStatus(message, type) {
        statusMessage.textContent = message;
        statusMessage.className = `status-message ${type}`;
        statusMessage.classList.remove('hidden');
    }

    function hideStatus() {
        statusMessage.classList.add('hidden');
    }

    // Start
    init();
})();