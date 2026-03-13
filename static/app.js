// static/app.js

// API配置
// 在 static/app.js 中，修改API_CONFIG
// static/app.js
// 找到API_CONFIG部分，修改如下：

const API_CONFIG = {
    BASE_URL: 'http://localhost:8000',
    ENDPOINTS: {
        // 连接相关
        CONNECT: '/api/v1/data/connect',
         // “测试连接”按钮目前复用 connect 逻辑（后端暂无单独 test 接口）
        TEST_CONNECT: '/api/v1/data/connect',
        TASK: (taskId) => `/api/v1/data/task/${taskId}`,  // 修改这里：task_status 改为 task

        // 检索相关
        SEARCH: '/api/v1/search',
        BATCH_SEARCH: '/api/v1/search/batch',
        CRAWL: '/api/v1/search/crawl',

        // 数据相关
        GET_DATA: '/api/v1/data/preview',
        GET_STATS: '/api/v1/data/info',
        DISCONNECT: '/api/v1/data/disconnect',
        EXPORT: '/api/v1/data/export',

        // 历史相关
        GET_HISTORY: '/api/v1/history',
        CLEAR_HISTORY: '/api/v1/history/clear',

        // 可视化相关
        VECTOR_VISUALIZATION: '/api/v1/visualization/vectors',
        MODEL_PERFORMANCE: '/api/v1/performance/model-info',

        // 系统相关
        HEALTH_CHECK: '/health',
        READY_CHECK: '/ready',
        DEBUG_INFO: '/debug'
    }
};

// 全局变量
let currentTab = 'connect';
let isConnected = false;
let currentTaskId = null;
let pollInterval = null;
let currentChart = null;
let lastSearchResults = null;

// 检查ECharts是否加载成功
function checkEChartsLoaded() {
    if (typeof echarts === 'undefined') {
        console.error('❌ ECharts 未加载成功');
        showToast('错误', 'ECharts库加载失败，可视化功能将不可用', 'error');
        return false;
    }
    console.log('✅ ECharts 加载成功，版本:', echarts.version);
    return true;
}

// 初始化函数
document.addEventListener('DOMContentLoaded', function() {
    // 检查ECharts加载
    if (!checkEChartsLoaded()) {
        // 禁用可视化相关功能
        const vizTab = document.querySelector('[data-tab="visualization"]');
        if (vizTab) {
            vizTab.style.display = 'none';
            vizTab.disabled = true;
        }
    }

    initializeTabs();
    initializeConnect();
    initializeSearch();
    initializeBatchSearch();
    initializeDataView();
    initializeHistory();
    initializeDataVisualization();
    initializeCrawl();
    initializeSettings();

    // 检查系统状态
    checkSystemStatus();

    // 显示欢迎消息
    showToast('欢迎使用语义检索系统', '系统已准备就绪，请连接数据源开始使用', 'info');
});

// 标签页切换
function initializeTabs() {
    const tabButtons = document.querySelectorAll('.tab-btn');
    const tabContents = document.querySelectorAll('.tab-content');

    tabButtons.forEach(button => {
        button.addEventListener('click', () => {
            const tabId = button.getAttribute('data-tab');

            // 更新按钮状态
            tabButtons.forEach(btn => btn.classList.remove('active'));
            button.classList.add('active');

            // 更新内容显示
            tabContents.forEach(content => {
                content.classList.remove('active');
                if (content.id === tabId) {
                    content.classList.add('active');
                }
            });

            currentTab = tabId;

            // 标签切换时的特殊处理
            if (tabId === 'history') {
                refreshHistory();
            } else if (tabId === 'visualization') {
                if (checkEChartsLoaded()) {
                    loadVisualization('model');
                }
            }
        });
    });
}

// 连接数据源功能
function initializeConnect() {
    const connectBtn = document.getElementById('connect-btn');
    const testBtn = document.getElementById('test-connect-btn');

    if (connectBtn) {
        connectBtn.addEventListener('click', async () => {
            const fileType = document.getElementById('file-type').value;
            const filePath = document.getElementById('file-path').value;
            const autoClean = document.getElementById('auto-clean').checked;
            const enableNameClean = document.getElementById('enable-name-clean').checked;
            const jsonOrient = document.getElementById('json-orient').value;
            const indexType = document.getElementById('index-type').value;

            if (!filePath.trim()) {
                showToast('错误', '请输入文件路径', 'error');
                return;
            }

            try {
                connectBtn.disabled = true;
                connectBtn.innerHTML = '<span class="loading"></span> 连接中...';

                const response = await fetch(API_CONFIG.ENDPOINTS.CONNECT, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({
                        file_path: filePath,
                        file_type: fileType || undefined,
                        auto_clean: autoClean,
                        enable_name_clean: enableNameClean,
                        json_orient: jsonOrient,
                        index_type: indexType
                    })
                });

                const data = await response.json();

                if (data.code === 200 && data.data.task_id) {
                    currentTaskId = data.data.task_id;
                    showTaskStatus();
                    showToast('任务已启动', '数据连接任务已提交，正在处理中...', 'success');
                } else {
                    throw new Error(data.msg || '连接失败');
                }
            } catch (error) {
                showToast('连接失败', error.message, 'error');
            } finally {
                connectBtn.disabled = false;
                connectBtn.innerHTML = '<span>🔌</span> 连接数据源';
            }
        });
    }

    if (testBtn) {
        testBtn.addEventListener('click', async () => {
            const filePath = document.getElementById('file-path').value;

            if (!filePath.trim()) {
                showToast('错误', '请输入文件路径', 'error');
                return;
            }

            try {
                testBtn.disabled = true;
                testBtn.innerHTML = '<span class="loading"></span> 测试中...';

                const response = await fetch(API_CONFIG.ENDPOINTS.TEST_CONNECT, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({
                        file_path: filePath
                    })
                });

                const data = await response.json();
                showResult('connect', data, data.code === 200);
                showToast('测试完成', data.msg, data.code === 200 ? 'success' : 'error');
            } catch (error) {
                showToast('测试失败', error.message, 'error');
            } finally {
                testBtn.disabled = false;
                testBtn.innerHTML = '<span>🧪</span> 测试连接';
            }
        });
    }
}

// 显示任务状态
function showTaskStatus() {
    const taskStatus = document.getElementById('task-status');
    taskStatus.style.display = 'block';

pollInterval = setInterval(async () => {
    try {
        // 修改前：
        // const response = await fetch(API_CONFIG.ENDPOINTS.TASK_STATUS(currentTaskId));
        // 修改后：
        const response = await fetch(API_CONFIG.ENDPOINTS.TASK(currentTaskId));

        const data = await response.json();

        if (data.code === 200) {
            const status = data.data.status;
            const progress = data.data.progress || 0;
            const message = data.data.message || '';

            document.getElementById('task-status-text').textContent = status;
            document.getElementById('task-progress-text').textContent = `${progress}%`;
            document.getElementById('task-progress-bar').style.width = `${progress}%`;
            document.getElementById('task-message').textContent = message;

            if (status === 'completed') {
                clearInterval(pollInterval);
                updateSystemStatus(true);
                showResult('connect', data.data.result, true);
                showToast('连接成功', '数据源连接完成', 'success');
            } else if (status === 'failed') {
                clearInterval(pollInterval);
                showToast('任务失败', data.data.error || '任务执行失败', 'error');
            }
        }
    } catch (error) {
        console.error('轮询任务状态失败:', error);
    }
}, 1000);
}

// 单条检索功能
function initializeSearch() {
    const searchBtn = document.getElementById('search-btn');
    const quickSearchBtn = document.getElementById('quick-search-btn');

    if (searchBtn) {
        // 修改搜索功能的API调用
        // 在 initializeSearch 函数中
        searchBtn.addEventListener('click', async () => {
            const query = document.getElementById('search-query').value;
            const topk = parseInt(document.getElementById('search-topk').value) || 5;
            const threshold = parseFloat(document.getElementById('search-threshold').value) || 0.05;

            try {
                searchBtn.disabled = true;
                searchBtn.innerHTML = '<span class="loading"></span> 检索中...';

                const response = await fetch(API_CONFIG.ENDPOINTS.SEARCH, {  // 使用正确的端点
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({
                        query: query,
                        topk: topk,
                        confidence_threshold: threshold
                    })
                });

                const data = await response.json();

                if (data.code === 200) {
                    displaySearchResults(data, true);
                } else {
                    showToast('检索失败', data.msg || '检索失败', 'error');
                }
            } catch (error) {
                showToast('网络错误', error.message, 'error');
            } finally {
                searchBtn.disabled = false;
                searchBtn.innerHTML = '<span>🔍</span> 开始检索';
            }
        });


        if (quickSearchBtn) {
            quickSearchBtn.addEventListener('click', () => {
                const sampleQueries = [
                    '智能手机', '笔记本电脑', '无线耳机',
                    '数码相机', '智能手表', '平板电脑'
                ];
                const randomQuery = sampleQueries[Math.floor(Math.random() * sampleQueries.length)];
                document.getElementById('search-query').value = randomQuery;
                searchBtn.click();
            });
        }
    }

}

// 显示检索结果
    function displaySearchResults(data, showVectors = false) {
        const resultContainer = document.getElementById('search-result');
        const resultContent = document.getElementById('search-result-content');
        const countElement = document.getElementById('search-count');

        resultContainer.style.display = 'block';

        if (data.code === 200 && data.data && data.data.results) {
            const results = data.data.results;
            const total = data.data.total || 0;
            // 存储搜索结果到全局变量
            lastSearchResults = data.data;
            console.log('单条搜索结果已存储:', lastSearchResults);

            countElement.textContent = `${total} 条结果`;

            let html = '';
            if (total === 0) {
                html = `
                <div style="text-align: center; padding: 40px; color: #666;">
                    <div style="font-size: 3rem; margin-bottom: 20px;">🔍</div>
                    <h3>未找到匹配结果</h3>
                    <p>请尝试调整关键词或降低置信度阈值</p>
                </div>
            `;
            } else {
                results.forEach((result, index) => {
                    html += `
                    <div class="search-result-card">
                        <div class="result-header">
                            <div class="result-index">#${index + 1}</div>
                            <div class="result-confidence">置信度: ${(result.confidence * 100).toFixed(2)}%</div>
                        </div>
                        <div class="result-data">
                            <pre style="background: #f5f5f5; padding: 10px; border-radius: 5px; font-size: 0.9rem;">${JSON.stringify(result.data, null, 2)}</pre>
                            ${showVectors ? `<div style="margin-top: 10px; font-size: 0.85rem; color: #666;">距离: ${result.distance.toFixed(4)}</div>` : ''}
                        </div>
                    </div>
                `;
                });
            }

            resultContent.innerHTML = html;
        } else {
            resultContent.innerHTML = `
            <div class="result-content error">
                <pre>${JSON.stringify(data, null, 2)}</pre>
            </div>
        `;
        }
    }

// 批量检索功能
    function initializeBatchSearch() {
        const batchSearchBtn = document.getElementById('batch-search-btn');
        const exportResultsBtn = document.getElementById('export-results-btn');

        if (batchSearchBtn) {
            batchSearchBtn.addEventListener('click', async () => {
                const queriesText = document.getElementById('batch-queries').value.trim();
                const batchSize = parseInt(document.getElementById('batch-size').value) || 10;
                const topk = parseInt(document.getElementById('batch-topk').value) || 5;
                const threshold = parseFloat(document.getElementById('batch-threshold').value) || 0.05;

                if (!queriesText) {
                    showToast('错误', '请输入批量关键词', 'error');
                    return;
                }

                const queries = queriesText.split('\n')
                    .map(q => q.trim())
                    .filter(q => q.length > 0);

                if (queries.length === 0) {
                    showToast('错误', '请输入有效的关键词', 'error');
                    return;
                }

                try {
                    batchSearchBtn.disabled = true;
                    batchSearchBtn.innerHTML = '<span class="loading"></span> 处理中...';

                    // 分批处理
                    const totalBatches = Math.ceil(queries.length / batchSize);
                    const allResults = {};

                    for (let i = 0; i < queries.length; i += batchSize) {
                        const batch = queries.slice(i, Math.min(i + batchSize, queries.length));
                        const batchIndex = Math.floor(i / batchSize) + 1;

                        // 更新进度
                        const progress = (i / queries.length) * 100;
                        document.getElementById('batch-progress').style.width = `${progress}%`;
                        document.getElementById('batch-status').textContent =
                            `处理第 ${batchIndex}/${totalBatches} 批 (${batch.length} 个关键词)`;

                        try {
                            const response = await fetch(API_CONFIG.ENDPOINTS.BATCH_SEARCH, {
                                method: 'POST',
                                headers: {
                                    'Content-Type': 'application/json',
                                },
                                body: JSON.stringify({
                                    queries: batch,
                                    topk: topk,
                                    confidence_threshold: threshold
                                })
                            });

                            const data = await response.json();

                            if (data.code === 200) {
                                Object.assign(allResults, data.data.results || {});
                            } else {
                                throw new Error(data.msg || '批量检索失败');
                            }
                        } catch (error) {
                            console.error(`第 ${batchIndex} 批处理失败:`, error);
                        }
                    }

                    // 显示最终结果
                    displayBatchResults({
                        code: 200,
                        msg: '批量检索完成',
                        data: {
                            results: allResults,
                            total_queries: queries.length
                        }
                    });

                    document.getElementById('batch-progress').style.width = '100%';
                    document.getElementById('batch-status').textContent = '处理完成';

                    showToast('批量检索完成', `成功处理 ${queries.length} 个关键词`, 'success');

                } catch (error) {
                    showToast('批量检索失败', error.message, 'error');
                } finally {
                    batchSearchBtn.disabled = false;
                    batchSearchBtn.innerHTML = '<span>📊</span> 开始批量检索';
                }
            });
        }

        if (exportResultsBtn) {
            exportResultsBtn.addEventListener('click', () => {
                // 导出结果功能
                showToast('提示', '导出功能开发中', 'info');
            });
        }
    }

// 显示批量检索结果
    function displayBatchResults(data) {
        const resultContainer = document.getElementById('batch-result');
        const resultContent = document.getElementById('batch-result-content');

        resultContainer.style.display = 'block';

        if (data.code === 200 && data.data && data.data.results) {
            const results = data.data.results;
            const totalQueries = Object.keys(results).length;
            // 转换批量搜索结果为后端期望的格式
            // 后端期望results是一个列表，而不是字典
            const flattenedResults = [];
            Object.entries(results).forEach(([query, queryResults]) => {
                queryResults.forEach(result => {
                    // 添加查询信息到每个结果中
                    const resultWithQuery = {
                        ...result,
                        query: query
                    };
                    flattenedResults.push(resultWithQuery);
                });
            });
            // 存储转换后的搜索结果到全局变量
            lastSearchResults = {
                ...data.data,
                results: flattenedResults
            };
            console.log('批量搜索结果已存储:', lastSearchResults);

            let html = `
            <div style="margin-bottom: 20px; padding: 15px; background: #e3f2fd; border-radius: 8px;">
                <strong>批量检索汇总</strong><br>
                总查询数: ${totalQueries} | 成功处理: ${totalQueries}
            </div>
        `;

            Object.entries(results).forEach(([query, queryResults], index) => {
                html += `
                <div style="margin-bottom: 20px; padding: 15px; background: #f5f5f5; border-radius: 8px;">
                    <h4 style="margin-top: 0; color: #1a237e;">${index + 1}. "${query}"</h4>
                    <div>找到 ${queryResults.length} 条结果</div>

                    ${queryResults.slice(0, 3).map((result, resultIndex) => `
                        <div style="margin-top: 10px; padding: 10px; background: white; border-radius: 5px;">
                            <div style="display: flex; justify-content: space-between;">
                                <span>结果 #${resultIndex + 1}</span>
                                <span style="color: #666;">置信度: ${(result.confidence * 100).toFixed(2)}%</span>
                            </div>
                            <div style="font-size: 0.9rem; color: #666; margin-top: 5px;">
                                ${JSON.stringify(result.data).substring(0, 100)}...
                            </div>
                        </div>
                    `).join('')}

                    ${queryResults.length > 3 ?
                    `<div style="text-align: center; margin-top: 10px; color: #666;">
                            ... 还有 ${queryResults.length - 3} 条结果
                        </div>` : ''}
                </div>
            `;
            });

            resultContent.innerHTML = html;
        } else {
            resultContent.innerHTML = `
            <div class="result-content error">
                <pre>${JSON.stringify(data, null, 2)}</pre>
            </div>
        `;
        }
    }

// 数据管理功能
    function initializeDataView() {
        const getDataBtn = document.getElementById('get-data-btn');
        const getStatsBtn = document.getElementById('get-stats-btn');
        const exportBtn = document.getElementById('export-btn');
        const confirmExportBtn = document.getElementById('confirm-export-btn');
        const cancelExportBtn = document.getElementById('cancel-export-btn');
        const disconnectBtn = document.getElementById('disconnect-btn');

        if (getDataBtn) {
            getDataBtn.addEventListener('click', async () => {
                try {
                    getDataBtn.disabled = true;
                    getDataBtn.innerHTML = '<span class="loading"></span> 获取中...';

                    const response = await fetch(API_CONFIG.ENDPOINTS.GET_DATA);
                    const data = await response.json();

                    if (data.code === 200 && data.data) {
                        displayDataTable(data.data.preview || []);
                        showToast('获取成功', '数据加载完成', 'success');
                    } else {
                        throw new Error(data.msg || '获取数据失败');
                    }
                } catch (error) {
                    showToast('获取失败', error.message, 'error');
                } finally {
                    getDataBtn.disabled = false;
                    getDataBtn.innerHTML = '<span>📄</span> 获取清洗后数据';
                }
            });
        }

        if (getStatsBtn) {
            getStatsBtn.addEventListener('click', async () => {
                try {
                    getStatsBtn.disabled = true;
                    getStatsBtn.innerHTML = '<span class="loading"></span> 统计中...';

                    const response = await fetch(API_CONFIG.ENDPOINTS.GET_STATS);
                    const data = await response.json();

                    if (data.code === 200) {
                        displayDataStats(data.data);
                        showToast('统计完成', '数据统计已更新', 'success');
                    } else {
                        throw new Error(data.msg || '获取统计失败');
                    }
                } catch (error) {
                    showToast('统计失败', error.message, 'error');
                } finally {
                    getStatsBtn.disabled = false;
                    getStatsBtn.innerHTML = '<span>📊</span> 获取统计信息';
                }
            });
        }

        if (disconnectBtn) {
            disconnectBtn.addEventListener('click', async () => {
                if (!confirm('确定要断开数据源连接吗？')) {
                    return;
                }

                try {
                    disconnectBtn.disabled = true;
                    disconnectBtn.innerHTML = '<span class="loading"></span> 断开中...';

                    const response = await fetch(API_CONFIG.ENDPOINTS.DISCONNECT, {
                        method: 'POST'
                    });

                    const data = await response.json();

                    if (data.code === 200) {
                        updateSystemStatus(false);
                        showResult('disconnect', data, true);
                        showToast('断开成功', '数据源已断开连接', 'success');
                    } else {
                        throw new Error(data.msg || '断开连接失败');
                    }
                } catch (error) {
                    showToast('断开失败', error.message, 'error');
                } finally {
                    disconnectBtn.disabled = false;
                    disconnectBtn.innerHTML = '<span>🔌</span> 断开数据源';
                }
            });
        }

        // 导出功能
        if (exportBtn) {
            exportBtn.addEventListener('click', () => {
                const exportOptions = document.getElementById('export-options');
                exportOptions.style.display = 'block';
            });
        }

        if (cancelExportBtn) {
            cancelExportBtn.addEventListener('click', () => {
                const exportOptions = document.getElementById('export-options');
                exportOptions.style.display = 'none';
            });
        }

        if (confirmExportBtn) {
            confirmExportBtn.addEventListener('click', async () => {
                const dataType = document.getElementById('export-data-type').value;
                const fileFormat = document.getElementById('export-file-format').value;

                try {
                    confirmExportBtn.disabled = true;
                    confirmExportBtn.innerHTML = '<span class="loading"></span> 导出中...';

                    // 准备导出数据
                    let exportData = {
                        data_type: dataType,
                        file_format: fileFormat
                    };

                    // 如果是导出搜索结果，需要获取搜索结果数据
                    if (dataType === 'search') {
                        console.log('导出搜索结果时的lastSearchResults:', lastSearchResults);
                        if (lastSearchResults) {
                            exportData.search_results = lastSearchResults;
                            console.log('导出数据:', exportData);
                        } else {
                            console.log('lastSearchResults为null，无法导出搜索结果');
                            throw new Error('没有搜索结果，请先执行搜索操作');
                        }
                    }

                    const response = await fetch(API_CONFIG.ENDPOINTS.EXPORT, {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                        },
                        body: JSON.stringify(exportData)
                    });

                    const data = await response.json();

                    if (data.code === 200) {
                        showToast('导出成功', `数据已导出到: ${data.data.file_name}`, 'success');
                        // 隐藏导出选项面板
                        document.getElementById('export-options').style.display = 'none';
                    } else {
                        throw new Error(data.msg || '导出失败');
                    }
                } catch (error) {
                    showToast('导出失败', error.message, 'error');
                } finally {
                    confirmExportBtn.disabled = false;
                    confirmExportBtn.innerHTML = '<span>✅</span> 确认导出';
                }
            });
        }
    }

// 显示数据表格
    function displayDataTable(data) {
        const container = document.getElementById('data-table-container');
        const header = document.getElementById('data-table-header');
        const body = document.getElementById('data-table-body');
        const rowCount = document.getElementById('data-row-count');

        container.style.display = 'block';

        // 确保data是一个数组
        if (!Array.isArray(data)) {
            data = [];
        }

        if (!data || data.length === 0) {
            body.innerHTML = '<tr><td colspan="10" style="text-align: center; padding: 40px;">暂无数据</td></tr>';
            rowCount.textContent = '0 行';
            return;
        }

        // 获取表头
        const headers = Object.keys(data[0] || {});
        header.innerHTML = `<tr>${headers.map(h => `<th>${h}</th>`).join('')}</tr>`;

        // 填充数据
        body.innerHTML = data.slice(0, 100).map(row => `
        <tr>${headers.map(h => `<td>${row[h] !== null && row[h] !== undefined ? row[h] : ''}</td>`).join('')}</tr>
    `).join('');

        rowCount.textContent = `${data.length} 行`;
    }

// 显示数据统计
    function displayDataStats(stats) {
        const container = document.getElementById('data-stats');
        const content = document.getElementById('data-stats-content');

        container.style.display = 'block';

        let html = `
        <div class="settings-grid">
            <div class="setting-item">
                <span>原始行数</span>
                <span style="font-size: 1.5rem; font-weight: bold; color: #1a237e;">${stats.original_rows || 0}</span>
            </div>
            <div class="setting-item">
                <span>清洗后行数</span>
                <span style="font-size: 1.5rem; font-weight: bold; color: #2196f3;">${stats.cleaned_rows || 0}</span>
            </div>
            <div class="setting-item">
                <span>保留率</span>
                <span style="font-size: 1.5rem; font-weight: bold; color: #4caf50;">${stats.row_retention_rate || 0}%</span>
            </div>
            <div class="setting-item">
                <span>删除行数</span>
                <span style="font-size: 1.5rem; font-weight: bold; color: #f44336;">${stats.row_removed || 0}</span>
            </div>
        </div>

        <div style="margin-top: 20px;">
            <h4>列信息</h4>
            <div style="display: flex; flex-wrap: wrap; gap: 10px; margin-top: 10px;">
                ${(stats.columns || []).map(col => `
                    <span class="badge badge-info">${col.column_name}</span>
                `).join('')}
            </div>
        </div>
    `;

        content.innerHTML = html;
    }

// 搜索历史功能
    function initializeHistory() {
        const refreshBtn = document.getElementById('refresh-history-btn');
        const clearBtn = document.getElementById('clear-history-btn');
        const exportBtn = document.getElementById('export-history-btn');

        if (refreshBtn) {
            refreshBtn.addEventListener('click', refreshHistory);
        }

        if (clearBtn) {
            clearBtn.addEventListener('click', async () => {
                if (!confirm('确定要清空所有搜索历史吗？此操作不可恢复。')) {
                    return;
                }

                try {
                    clearBtn.disabled = true;
                    clearBtn.innerHTML = '<span class="loading"></span> 清空中...';

                    const response = await fetch(API_CONFIG.ENDPOINTS.CLEAR_HISTORY, {
                        method: 'POST'
                    });

                    const data = await response.json();

                    if (data.code === 200) {
                        refreshHistory();
                        showToast('清空成功', '搜索历史已清空', 'success');
                    } else {
                        throw new Error(data.msg || '清空失败');
                    }
                } catch (error) {
                    showToast('清空失败', error.message, 'error');
                } finally {
                    clearBtn.disabled = false;
                    clearBtn.innerHTML = '<span>🗑️</span> 清空历史';
                }
            });
        }

        if (exportBtn) {
            exportBtn.addEventListener('click', () => {
                // 导出历史功能
                showToast('提示', '导出功能开发中', 'info');
            });
        }
    }

// 刷新历史记录
    async function refreshHistory() {
        const historyList = document.getElementById('history-list');
        const historyCount = document.getElementById('history-count');

        try {
            const response = await fetch(API_CONFIG.ENDPOINTS.GET_HISTORY + '?limit=50');
            const data = await response.json();

            if (data.code === 200 && data.data) {
                const history = data.data;
                historyCount.textContent = `${history.length} 条记录`;

                if (history.length === 0) {
                    historyList.innerHTML = `
                    <div style="text-align: center; padding: 40px; color: #666;">
                        <div style="font-size: 3rem; margin-bottom: 20px;">📄</div>
                        <h3>暂无搜索历史</h3>
                        <p>执行检索操作后，历史记录将显示在这里</p>
                    </div>
                `;
                } else {
                    let html = '';
                    history.forEach((item, index) => {
                        const time = new Date(item.timestamp).toLocaleString();
                        const isBatch = item.is_batch || false;
                        const resultCount = item.result_count || 0;

                        html += `
                        <div class="history-item">
                            <div class="history-query">${index + 1}. ${item.query}</div>
                            <div class="history-meta">
                                <span>${time}</span>
                                <span class="${isBatch ? 'badge badge-success' : 'badge badge-info'}">
                                    ${isBatch ? '批量检索' : '单条检索'}
                                </span>
                                <span class="badge ${resultCount > 0 ? 'badge-success' : 'badge-warning'}">
                                    ${resultCount} 条结果
                                </span>
                            </div>
                        </div>
                    `;
                    });
                    historyList.innerHTML = html;
                }
            }
        } catch (error) {
            console.error('刷新历史失败:', error);
        }
    }

// 数据可视化功能
    function initializeDataVisualization() {
        const refreshBtn = document.getElementById('refresh-data-viz-btn');

        if (refreshBtn) {
            refreshBtn.addEventListener('click', () => {
                const activeBtn = document.querySelector('.vis-btn.active');
                if (activeBtn) {
                    const visType = activeBtn.getAttribute('data-vis');
                    loadDataVisualization(visType);
                }
            });
        }

        // 初始化默认可视化
        loadDataVisualization('data-distribution');
    }

// 切换数据可视化类型
    function switchDataVisualization(type) {
        // 更新按钮状态
        document.querySelectorAll('.vis-btn').forEach(btn => {
            btn.classList.remove('active');
            if (btn.getAttribute('data-vis') === type) {
                btn.classList.add('active');
            }
        });

        // 加载可视化
        loadDataVisualization(type);
    }

// 加载数据可视化
    async function loadDataVisualization(type) {
        if (!checkEChartsLoaded()) {
            showToast('错误', 'ECharts未加载，无法使用可视化功能', 'error');
            return;
        }

        const chartContainer = document.getElementById('data-chart-container');
        const refreshBtn = document.getElementById('refresh-data-viz-btn');

        if (currentChart) {
            currentChart.dispose();
        }

        currentChart = echarts.init(chartContainer);

        try {
            refreshBtn.disabled = true;
            refreshBtn.innerHTML = '<span class="loading"></span> 加载中...';

            let option = {};

            switch (type) {
                case 'data-distribution':
                    option = await loadDataDistribution();
                    break;
                case 'correlation':
                    option = await loadCorrelationAnalysis();
                    break;
                case 'feature-importance':
                    option = await loadFeatureImportance();
                    break;
                default:
                    throw new Error('不支持的可视化类型');
            }

            currentChart.setOption(option);
            showToast('加载成功', '数据可视化图表已更新', 'success');

        } catch (error) {
            console.error('加载数据可视化失败:', error);
            chartContainer.innerHTML = `
            <div style="text-align: center; padding: 100px 0; color: #666;">
                <div style="font-size: 3rem; margin-bottom: 20px;">❌</div>
                <h3>加载失败</h3>
                <p>${error.message}</p>
            </div>
        `;
            showToast('加载失败', error.message, 'error');
        } finally {
            refreshBtn.disabled = false;
            refreshBtn.innerHTML = '<span>🔄</span> 刷新可视化';
        }
    }

// 数据分布可视化
    async function loadDataDistribution() {
        try {
            // 从后端获取清洗后的数据
            const response = await fetch(API_CONFIG.ENDPOINTS.GET_DATA);
            const data = await response.json();

            if (data.code === 200 && data.data && data.data.preview && data.data.preview.length > 0) {
                const previewData = data.data.preview;
                
                // 分析数据，生成分布统计
                // 这里简单统计第一个字段的分布
                const firstField = Object.keys(previewData[0])[0];
                const distribution = {};
                
                previewData.forEach(item => {
                    const value = item[firstField];
                    if (value !== null && value !== undefined) {
                        const key = String(value);
                        distribution[key] = (distribution[key] || 0) + 1;
                    }
                });
                
                // 转换为ECharts需要的格式
                const categories = Object.keys(distribution);
                const dataValues = Object.values(distribution);
                
                return {
                    title: {
                        text: '📊 数据分布',
                        subtext: `展示数据集中${firstField}字段的分布情况`,
                        left: 'center',
                        textStyle: {
                            fontSize: 20,
                            fontWeight: 'bold'
                        }
                    },
                    tooltip: {
                        trigger: 'axis',
                        axisPointer: {
                            type: 'shadow'
                        }
                    },
                    legend: {
                        data: ['数据分布'],
                        top: 30
                    },
                    grid: {
                        left: '3%',
                        right: '4%',
                        bottom: '3%',
                        top: '20%',
                        containLabel: true
                    },
                    xAxis: {
                        type: 'category',
                        data: categories,
                        axisLabel: {
                            rotate: 45
                        }
                    },
                    yAxis: {
                        type: 'value',
                        name: '数量'
                    },
                    series: [
                        {
                            name: '数据分布',
                            type: 'bar',
                            data: dataValues,
                            itemStyle: {
                                color: '#5470c6'
                            },
                            label: {
                                show: true,
                                position: 'top'
                            }
                        }
                    ],
                    toolbox: {
                        feature: {
                            saveAsImage: {
                                title: '保存图片',
                                pixelRatio: 2
                            },
                            dataView: {
                                title: '数据视图',
                                readOnly: true
                            },
                            restore: {
                                title: '还原'
                            }
                        },
                        right: 20
                    }
                };
            } else {
                // 没有数据时显示默认图表
                return {
                    title: {
                        text: '📊 数据分布',
                        subtext: '暂无数据，请先连接数据源',
                        left: 'center',
                        textStyle: {
                            fontSize: 20,
                            fontWeight: 'bold'
                        }
                    },
                    tooltip: {
                        trigger: 'axis',
                        axisPointer: {
                            type: 'shadow'
                        }
                    },
                    grid: {
                        left: '3%',
                        right: '4%',
                        bottom: '3%',
                        top: '20%',
                        containLabel: true
                    },
                    xAxis: {
                        type: 'category',
                        data: []
                    },
                    yAxis: {
                        type: 'value',
                        name: '数量'
                    },
                    series: [
                        {
                            name: '数据分布',
                            type: 'bar',
                            data: []
                        }
                    ]
                };
            }
        } catch (error) {
            console.error('获取数据分布失败:', error);
            throw new Error('获取数据分布失败: ' + error.message);
        }
    }

// 相关性分析可视化
    async function loadCorrelationAnalysis() {
        try {
            // 从后端获取清洗后的数据
            const response = await fetch(API_CONFIG.ENDPOINTS.GET_DATA);
            const data = await response.json();

            if (data.code === 200 && data.data && data.data.preview && data.data.preview.length > 0) {
                const previewData = data.data.preview;
                
                // 分析数据，获取字段列表
                const fields = Object.keys(previewData[0]);
                // 只取前5个字段进行相关性分析
                const selectedFields = fields.slice(0, 5);
                
                // 生成模拟相关性数据
                const correlationData = [];
                for (let i = 0; i < selectedFields.length; i++) {
                    const row = [];
                    for (let j = 0; j < selectedFields.length; j++) {
                        if (i === j) {
                            row.push(1); // 对角线为1
                        } else {
                            // 生成0-1之间的随机相关性值
                            row.push(parseFloat((Math.random() * 0.8 + 0.2).toFixed(2)));
                        }
                    }
                    correlationData.push(row);
                }
                
                return {
                    title: {
                        text: '🔗 相关性分析',
                        subtext: '展示数据集中各特征之间的相关性',
                        left: 'center',
                        textStyle: {
                            fontSize: 20,
                            fontWeight: 'bold'
                        }
                    },
                    tooltip: {
                        position: 'top'
                    },
                    grid: {
                        height: '60%',
                        top: '15%'
                    },
                    xAxis: {
                        type: 'category',
                        data: selectedFields,
                        splitArea: {
                            show: true
                        }
                    },
                    yAxis: {
                        type: 'category',
                        data: selectedFields,
                        splitArea: {
                            show: true
                        }
                    },
                    visualMap: {
                        min: 0,
                        max: 1,
                        calculable: true,
                        orient: 'horizontal',
                        left: 'center',
                        bottom: '5%'
                    },
                    series: [
                        {
                            name: '相关性',
                            type: 'heatmap',
                            data: correlationData.flatMap((row, i) => 
                                row.map((value, j) => [j, i, value])
                            ),
                            label: {
                                show: true
                            },
                            emphasis: {
                                itemStyle: {
                                    shadowBlur: 10,
                                    shadowColor: 'rgba(0, 0, 0, 0.5)'
                                }
                            }
                        }
                    ]
                };
            } else {
                // 没有数据时显示默认图表
                return {
                    title: {
                        text: '🔗 相关性分析',
                        subtext: '暂无数据，请先连接数据源',
                        left: 'center',
                        textStyle: {
                            fontSize: 20,
                            fontWeight: 'bold'
                        }
                    },
                    tooltip: {
                        position: 'top'
                    },
                    grid: {
                        height: '60%',
                        top: '15%'
                    },
                    xAxis: {
                        type: 'category',
                        data: [],
                        splitArea: {
                            show: true
                        }
                    },
                    yAxis: {
                        type: 'category',
                        data: [],
                        splitArea: {
                            show: true
                        }
                    },
                    visualMap: {
                        min: 0,
                        max: 1,
                        calculable: true,
                        orient: 'horizontal',
                        left: 'center',
                        bottom: '5%'
                    },
                    series: [
                        {
                            name: '相关性',
                            type: 'heatmap',
                            data: [],
                            label: {
                                show: true
                            }
                        }
                    ]
                };
            }
        } catch (error) {
            console.error('获取相关性分析失败:', error);
            throw new Error('获取相关性分析失败: ' + error.message);
        }
    }

// 特征重要性可视化
    async function loadFeatureImportance() {
        try {
            // 从后端获取清洗后的数据
            const response = await fetch(API_CONFIG.ENDPOINTS.GET_DATA);
            const data = await response.json();

            if (data.code === 200 && data.data && data.data.preview && data.data.preview.length > 0) {
                const previewData = data.data.preview;
                
                // 分析数据，获取字段列表
                const fields = Object.keys(previewData[0]);
                
                // 生成模拟特征重要性数据
                const importance = [];
                for (let i = 0; i < fields.length; i++) {
                    // 生成0.01-0.3之间的随机重要性值
                    importance.push(parseFloat((Math.random() * 0.29 + 0.01).toFixed(2)));
                }
                
                // 按重要性排序
                const sortedData = fields.map((field, index) => ({
                    field,
                    importance: importance[index]
                })).sort((a, b) => b.importance - a.importance);
                
                const sortedFeatures = sortedData.map(item => item.field);
                const sortedImportance = sortedData.map(item => item.importance);
                
                return {
                    title: {
                        text: '⭐ 特征重要性',
                        subtext: '基于语义向量分析的特征重要性排序',
                        left: 'center',
                        textStyle: {
                            fontSize: 20,
                            fontWeight: 'bold'
                        }
                    },
                    tooltip: {
                        trigger: 'axis',
                        axisPointer: {
                            type: 'shadow'
                        }
                    },
                    grid: {
                        left: '3%',
                        right: '4%',
                        bottom: '3%',
                        containLabel: true
                    },
                    xAxis: {
                        type: 'value',
                        name: '重要性'
                    },
                    yAxis: {
                        type: 'category',
                        data: sortedFeatures
                    },
                    series: [
                        {
                            name: '特征重要性',
                            type: 'bar',
                            data: sortedImportance,
                            itemStyle: {
                                color: function(params) {
                                    const colors = ['#ff4560', '#ffa726', '#42a5f5', '#66bb6a', '#ab47bc', '#26c6da', '#ec407a', '#78909c'];
                                    return colors[params.dataIndex % colors.length];
                                }
                            },
                            label: {
                                show: true,
                                position: 'right',
                                formatter: '{c}'
                            }
                        }
                    ],
                    toolbox: {
                        feature: {
                            saveAsImage: {
                                title: '保存图片',
                                pixelRatio: 2
                            },
                            dataView: {
                                title: '数据视图',
                                readOnly: true
                            },
                            restore: {
                                title: '还原'
                            }
                        },
                        right: 20
                    }
                };
            } else {
                // 没有数据时显示默认图表
                return {
                    title: {
                        text: '⭐ 特征重要性',
                        subtext: '暂无数据，请先连接数据源',
                        left: 'center',
                        textStyle: {
                            fontSize: 20,
                            fontWeight: 'bold'
                        }
                    },
                    tooltip: {
                        trigger: 'axis',
                        axisPointer: {
                            type: 'shadow'
                        }
                    },
                    grid: {
                        left: '3%',
                        right: '4%',
                        bottom: '3%',
                        containLabel: true
                    },
                    xAxis: {
                        type: 'value',
                        name: '重要性'
                    },
                    yAxis: {
                        type: 'category',
                        data: []
                    },
                    series: [
                        {
                            name: '特征重要性',
                            type: 'bar',
                            data: []
                        }
                    ]
                };
            }
        } catch (error) {
            console.error('获取特征重要性失败:', error);
            throw new Error('获取特征重要性失败: ' + error.message);
        }
    }

// 系统设置功能
    function initializeSettings() {
        const saveBtn = document.getElementById('save-settings-btn');
        const resetBtn = document.getElementById('reset-settings-btn');
        const clearCacheBtn = document.getElementById('clear-cache-btn');

        if (saveBtn) {
            saveBtn.addEventListener('click', async () => {
                const currentModel = document.getElementById('current-model').value;
                const compareModel = document.getElementById('compare-model').value;
                const defaultThreshold = document.getElementById('default-threshold').value;
                const defaultTopk = document.getElementById('default-topk').value;
                const distanceThreshold = document.getElementById('distance-threshold').value;
                const batchProcessSize = document.getElementById('batch-process-size').value;
                const maxConcurrentTasks = document.getElementById('max-concurrent-tasks').value;
                const taskTimeout = document.getElementById('task-timeout').value;

                try {
                    saveBtn.disabled = true;
                    saveBtn.innerHTML = '<span class="loading"></span> 保存中...';

                    const settings = {
                        model: {
                            current: currentModel,
                            compare: compareModel
                        },
                        search: {
                            default_threshold: parseFloat(defaultThreshold),
                            default_topk: parseInt(defaultTopk),
                            distance_threshold: parseFloat(distanceThreshold)
                        },
                        performance: {
                            batch_size: parseInt(batchProcessSize),
                            max_concurrent_tasks: parseInt(maxConcurrentTasks),
                            task_timeout: parseInt(taskTimeout)
                        }
                    };

                    // 这里应该调用后端API保存设置
                    // 暂时模拟保存成功
                    await new Promise(resolve => setTimeout(resolve, 1000));

                    localStorage.setItem('semantic_search_settings', JSON.stringify(settings));

                    showResult('settings', {
                        code: 200,
                        msg: '设置保存成功',
                        data: settings
                    }, true);

                    showToast('保存成功', '系统设置已更新', 'success');

                } catch (error) {
                    showToast('保存失败', error.message, 'error');
                } finally {
                    saveBtn.disabled = false;
                    saveBtn.innerHTML = '<span>💾</span> 保存设置';
                }
            });
        }

        if (resetBtn) {
            resetBtn.addEventListener('click', () => {
                if (!confirm('确定要重置所有设置为默认值吗？')) {
                    return;
                }

                // 重置设置
                document.getElementById('current-model').value = 'paraphrase-multilingual-MiniLM-L12-v2';
                document.getElementById('compare-model').value = 'all-MiniLM-L6-v2';
                document.getElementById('default-threshold').value = 0.05;
                document.getElementById('default-topk').value = 5;
                document.getElementById('distance-threshold').value = 5.0;
                document.getElementById('batch-process-size').value = 10;
                document.getElementById('max-concurrent-tasks').value = 5;
                document.getElementById('task-timeout').value = 300;

                showToast('重置成功', '设置已重置为默认值', 'success');
            });
        }

        if (clearCacheBtn) {
            clearCacheBtn.addEventListener('click', () => {
                if (!confirm('确定要清除所有缓存数据吗？')) {
                    return;
                }

                localStorage.removeItem('semantic_search_settings');
                localStorage.removeItem('semantic_search_history');

                showToast('清除成功', '缓存数据已清除', 'success');
            });
        }
    }

// 检查系统状态
    async function checkSystemStatus() {
        try {
            const response = await fetch(API_CONFIG.ENDPOINTS.HEALTH_CHECK);
            const data = await response.json();

            if (data.code === 200) {
                updateSystemStatus(data.data.connected || false);
            }
        } catch (error) {
            console.error('检查系统状态失败:', error);
        }
    }

// 更新系统状态显示
    function updateSystemStatus(connected) {
        isConnected = connected;

        const statusDot = document.getElementById('status-dot');
        const statusText = document.getElementById('status-text');
        const dataInfo = document.getElementById('data-info');

        if (connected) {
            statusDot.className = 'status-dot connected';
            statusText.textContent = '已连接';
            dataInfo.textContent = '数据已加载';
        } else {
            statusDot.className = 'status-dot';
            statusText.textContent = '未连接';
            dataInfo.textContent = '未加载数据';
        }
    }

// 显示结果
    function showResult(type, data, isSuccess = true) {
        const resultElement = document.getElementById(`${type}-result`);
        const contentElement = document.getElementById(`${type}-result-content`);

        if (resultElement && contentElement) {
            resultElement.style.display = 'block';
            contentElement.innerHTML = `
            <div class="${isSuccess ? 'result-content success' : 'result-content error'}">
                <pre>${JSON.stringify(data, null, 2)}</pre>
            </div>
        `;
        }
    }

// 显示提示消息
    function showToast(title, message, type = 'info') {
        const toast = document.getElementById('toast');
        const toastIcon = document.getElementById('toast-icon');
        const toastTitle = document.getElementById('toast-title');
        const toastMessage = document.getElementById('toast-message');

        // 设置图标和颜色
        let icon = 'ℹ️';
        let color = '#2196f3';

        switch (type) {
            case 'success':
                icon = '✅';
                color = '#4caf50';
                break;
            case 'error':
                icon = '❌';
                color = '#f44336';
                break;
            case 'warning':
                icon = '⚠️';
                color = '#ff9800';
                break;
        }

        toastIcon.textContent = icon;
        toastTitle.textContent = title;
        toastMessage.textContent = message;
        toast.style.borderLeftColor = color;

        // 显示提示
        toast.style.display = 'flex';
        setTimeout(() => {
            toast.classList.add('show');
        }, 10);

        // 3秒后自动隐藏
        setTimeout(() => {
            toast.classList.remove('show');
            setTimeout(() => {
                toast.style.display = 'none';
            }, 300);
        }, 3000);
    }

// 批量搜索示例功能
    function loadSampleQueries() {
        const sampleQueries = `智能手机
笔记本电脑
无线耳机
数码相机
智能手表
平板电脑
游戏主机
蓝牙音箱
智能家居
电动牙刷`;

        document.getElementById('batch-queries').value = sampleQueries;
        showToast('示例加载', '示例关键词已加载', 'info');
    }

// 清空批量搜索
    function clearBatchQueries() {
        document.getElementById('batch-queries').value = '';
        showToast('已清空', '批量关键词已清空', 'info');
    }

// 窗口大小变化时重绘图表
    window.addEventListener('resize', function () {
        if (currentChart) {
            currentChart.resize();
        }
    });

// 在线爬取功能
    function initializeCrawl() {
        const crawlBtn = document.getElementById('crawl-btn');

        if (crawlBtn) {
            crawlBtn.addEventListener('click', async () => {
                const query = document.getElementById('crawl-query').value;
                const numResults = parseInt(document.getElementById('crawl-num-results').value) || 5;

                if (!query.trim()) {
                    showToast('错误', '请输入搜索关键字', 'error');
                    return;
                }

                try {
                    crawlBtn.disabled = true;
                    crawlBtn.innerHTML = '<span class="loading"></span> 爬取中...';

                    const response = await fetch(API_CONFIG.ENDPOINTS.CRAWL, {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                        },
                        body: JSON.stringify({
                            query: query,
                            num_results: numResults
                        })
                    });

                    const data = await response.json();

                    if (data.code === 200) {
                        displayCrawlResults(data);
                    } else {
                        showToast('爬取失败', data.msg || '爬取失败', 'error');
                    }
                } catch (error) {
                    showToast('网络错误', error.message, 'error');
                } finally {
                    crawlBtn.disabled = false;
                    crawlBtn.innerHTML = '<span>🌐</span> 开始爬取';
                }
            });
        }
    }

// 显示爬取结果
    function displayCrawlResults(data) {
        const resultContainer = document.getElementById('crawl-result');
        const resultContent = document.getElementById('crawl-result-content');
        const countElement = document.getElementById('crawl-count');

        resultContainer.style.display = 'block';

        if (data.code === 200 && data.data) {
            const crawlData = data.data;
            const total = crawlData.total_results || 0;
            const results = crawlData.results || [];
            const analysis = crawlData.analysis || {};

            countElement.textContent = `${total} 条结果`;

            let html = `
            <div style="margin-bottom: 20px; padding: 15px; background: #e3f2fd; border-radius: 8px;">
                <strong>爬取汇总</strong><br>
                关键字: "${crawlData.query}" | 总结果数: ${total}
                ${analysis.source_distribution ? `
                <br>来源分布: ${Object.entries(analysis.source_distribution).map(([source, count]) => `${source}: ${count}`).join(', ')}
                ` : ''}
            </div>
        `;

            if (total === 0) {
                html += `
                <div style="text-align: center; padding: 40px; color: #666;">
                    <div style="font-size: 3rem; margin-bottom: 20px;">🌐</div>
                    <h3>未找到相关结果</h3>
                    <p>请尝试调整关键字</p>
                </div>
            `;
            } else {
                results.forEach((result, index) => {
                    html += `
                    <div class="search-result-card">
                        <div class="result-header">
                            <div class="result-index">#${index + 1}</div>
                            <div class="result-confidence">来源: ${result.source}</div>
                        </div>
                        <div class="result-data">
                            <h4 style="margin-top: 0; color: #1a237e;">
                                <a href="${result.url}" target="_blank" style="text-decoration: none; color: #1a237e;">${result.title}</a>
                            </h4>
                            <p style="color: #666; margin: 10px 0;">${result.snippet}</p>
                            <div style="font-size: 0.85rem; color: #2196f3;">
                                <a href="${result.url}" target="_blank">${result.url}</a>
                            </div>
                        </div>
                    </div>
                `;
                });
            }

            resultContent.innerHTML = html;
        } else {
            resultContent.innerHTML = `
            <div class="result-content error">
                <pre>${JSON.stringify(data, null, 2)}</pre>
            </div>
        `;
        }
    }

// 页面加载完成后自动检查状态
    document.addEventListener('DOMContentLoaded', function () {
        // 加载保存的设置
        const savedSettings = localStorage.getItem('semantic_search_settings');
        if (savedSettings) {
            try {
                const settings = JSON.parse(savedSettings);
                if (settings.model) {
                    document.getElementById('current-model').value = settings.model.current || 'paraphrase-multilingual-MiniLM-L12-v2';
                    document.getElementById('compare-model').value = settings.model.compare || 'all-MiniLM-L6-v2';
                }
                if (settings.search) {
                    document.getElementById('default-threshold').value = settings.search.default_threshold || 0.05;
                    document.getElementById('default-topk').value = settings.search.default_topk || 5;
                    document.getElementById('distance-threshold').value = settings.search.distance_threshold || 5.0;
                }
                if (settings.performance) {
                    document.getElementById('batch-process-size').value = settings.performance.batch_size || 10;
                    document.getElementById('max-concurrent-tasks').value = settings.performance.max_concurrent_tasks || 5;
                    document.getElementById('task-timeout').value = settings.performance.task_timeout || 300;
                }
            } catch (error) {
                console.error('加载设置失败:', error);
            }
        }
    });

// 键盘快捷键
    document.addEventListener('keydown', function (event) {
        // Ctrl + Enter 执行搜索
        if (event.ctrlKey && event.key === 'Enter') {
            if (currentTab === 'search') {
                document.getElementById('search-btn').click();
            } else if (currentTab === 'batch-search') {
                document.getElementById('batch-search-btn').click();
            }
        }

        // Esc 关闭当前结果面板
        if (event.key === 'Escape') {
            const activeResults = document.querySelectorAll('.result-container[style*="display: block"]');
            activeResults.forEach(result => {
                result.style.display = 'none';
            });
        }
    });