// 爆款视频复刻智能体 - 管理面板JavaScript

// 全局变量
let resourceChart = null;
let taskChart = null;
let autoRefresh = true;
let refreshInterval = 5000; // 5秒
let refreshTimer = null;
let systemHistory = [];

// 初始化
document.addEventListener('DOMContentLoaded', function() {
    updateTime();
    loadData();
    startAutoRefresh();
    
    // 初始化图表
    initCharts();
    
    // 设置事件监听器
    setupEventListeners();
});

// 设置事件监听器
function setupEventListeners() {
    // 自动刷新开关
    const autoRefreshCheckbox = document.getElementById('auto-refresh');
    if (autoRefreshCheckbox) {
        autoRefreshCheckbox.addEventListener('change', function() {
            autoRefresh = this.checked;
            if (autoRefresh) {
                startAutoRefresh();
            } else {
                stopAutoRefresh();
            }
        });
    }
    
    // 刷新间隔选择
    const refreshSelect = document.getElementById('refresh-interval');
    if (refreshSelect) {
        refreshSelect.addEventListener('change', function() {
            refreshInterval = parseInt(this.value);
            if (autoRefresh) {
                stopAutoRefresh();
                startAutoRefresh();
            }
        });
    }
}

// 更新时间
function updateTime() {
    const now = new Date();
    const timeStr = now.toLocaleTimeString('zh-CN');
    const dateStr = now.toLocaleDateString('zh-CN', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit'
    });
    
    const timeElement = document.getElementById('current-time');
    if (timeElement) {
        timeElement.textContent = `${dateStr} ${timeStr}`;
    }
    
    // 每秒更新一次时间
    setTimeout(updateTime, 1000);
}

// 加载数据
async function loadData() {
    try {
        showLoading(true);
        
        const response = await fetch('/admin/api/monitoring');
        if (!response.ok) {
            throw new Error(`HTTP错误: ${response.status}`);
        }
        
        const data = await response.json();
        
        updateDashboard(data);
        updateCharts(data);
        updateTables(data);
        updateLogs(data);
        
        // 更新系统历史
        if (data.system && data.system.current) {
            updateSystemHistory(data.system.current);
        }
        
    } catch (error) {
        console.error('加载数据失败:', error);
        showError('加载数据失败: ' + error.message);
    } finally {
        showLoading(false);
    }
}

// 显示加载状态
function showLoading(show) {
    const loadingElement = document.getElementById('loading-indicator');
    if (loadingElement) {
        loadingElement.style.display = show ? 'block' : 'none';
    }
    
    const refreshBtn = document.querySelector('.refresh-btn');
    if (refreshBtn) {
        if (show) {
            refreshBtn.innerHTML = '<i class="bi bi-arrow-clockwise spin"></i>';
            refreshBtn.disabled = true;
        } else {
            refreshBtn.innerHTML = '<i class="bi bi-arrow-clockwise"></i>';
            refreshBtn.disabled = false;
        }
    }
}

// 显示错误
function showError(message) {
    // 创建或更新错误提示
    let errorAlert = document.getElementById('error-alert');
    if (!errorAlert) {
        errorAlert = document.createElement('div');
        errorAlert.id = 'error-alert';
        errorAlert.className = 'alert alert-danger alert-dismissible fade show';
        errorAlert.style.position = 'fixed';
        errorAlert.style.top = '20px';
        errorAlert.style.right = '20px';
        errorAlert.style.zIndex = '2000';
        errorAlert.style.minWidth = '300px';
        
        errorAlert.innerHTML = `
            <strong>错误!</strong> <span id="error-message"></span>
            <button type="button" class="btn-close" onclick="this.parentElement.remove()"></button>
        `;
        
        document.body.appendChild(errorAlert);
    }
    
    document.getElementById('error-message').textContent = message;
    
    // 5秒后自动消失
    setTimeout(() => {
        if (errorAlert && errorAlert.parentElement) {
            errorAlert.remove();
        }
    }, 5000);
}

// 显示成功消息
function showSuccess(message) {
    // 创建或更新成功提示
    let successAlert = document.getElementById('success-alert');
    if (!successAlert) {
        successAlert = document.createElement('div');
        successAlert.id = 'success-alert';
        successAlert.className = 'alert alert-success alert-dismissible fade show';
        successAlert.style.position = 'fixed';
        successAlert.style.top = '20px';
        successAlert.style.right = '20px';
        successAlert.style.zIndex = '2000';
        successAlert.style.minWidth = '300px';
        
        successAlert.innerHTML = `
            <strong>成功!</strong> <span id="success-message"></span>
            <button type="button" class="btn-close" onclick="this.parentElement.remove()"></button>
        `;
        
        document.body.appendChild(successAlert);
    }
    
    document.getElementById('success-message').textContent = message;
    
    // 3秒后自动消失
    setTimeout(() => {
        if (successAlert && successAlert.parentElement) {
            successAlert.remove();
        }
    }, 3000);
}

// 更新仪表板
function updateDashboard(data) {
    // 系统状态
    if (data.system && data.system.current) {
        const sys = data.system.current;
        
        // 更新状态指示器
        updateStatusIndicator('cpu-status', sys.cpu_percent, 80, 90);
        updateStatusIndicator('memory-status', sys.memory_percent, 80, 90);
        updateStatusIndicator('disk-status', sys.disk_usage_percent, 80, 90);
        
        // 更新健康状态
        const healthElement = document.getElementById('system-health');
        if (healthElement) {
            const isHealthy = data.system.healthy !== false;
            healthElement.className = isHealthy ? 'badge bg-success' : 'badge bg-danger';
            healthElement.textContent = isHealthy ? '健康' : '异常';
        }
    }

    // 任务统计
    if (data.tasks && data.tasks.statistics) {
        const stats = data.tasks.statistics;
        const runningCount = data.tasks.running?.length || 0;
        
        updateStatCard('running-tasks', runningCount);
        updateStatCard('completed-tasks', stats.completed_tasks || 0);
        updateStatCard('failed-tasks', stats.failed_tasks || 0);
        
        const rate = stats.success_rate || 0;
        updateStatCard('success-rate', `${(rate * 100).toFixed(1)}%`);
        
        // 更新总任务数
        const totalTasks = stats.total_tasks || 0;
        const totalElement = document.getElementById('total-tasks');
        if (totalElement) {
            totalElement.textContent = totalTasks;
        }
    }
}

// 更新状态指示器
function updateStatusIndicator(elementId, value, warningThreshold, dangerThreshold) {
    const element = document.getElementById(elementId);
    if (!element) return;
    
    element.textContent = `${value.toFixed(1)}%`;
    
    // 根据阈值设置颜色
    if (value >= dangerThreshold) {
        element.className = 'text-danger fw-bold';
    } else if (value >= warningThreshold) {
        element.className = 'text-warning fw-bold';
    } else {
        element.className = 'text-success fw-bold';
    }
}

// 更新统计卡片
function updateStatCard(elementId, value) {
    const element = document.getElementById(elementId);
    if (element) {
        // 添加动画效果
        const oldValue = parseFloat(element.textContent) || 0;
        const newValue = parseFloat(value) || value;
        
        if (!isNaN(oldValue) && !isNaN(newValue)) {
            animateValue(element, oldValue, newValue, 500);
        } else {
            element.textContent = value;
        }
    }
}

// 数值动画
function animateValue(element, start, end, duration) {
    if (start === end) return;
    
    const range = end - start;
    const increment = end > start ? 1 : -1;
    const stepTime = Math.abs(Math.floor(duration / range));
    let current = start;
    
    const timer = setInterval(function() {
        current += increment;
        element.textContent = Math.round(current);
        
        if (current === end) {
            clearInterval(timer);
        }
    }, stepTime);
}

// 初始化图表
function initCharts() {
    // 资源图表
    const resourceCtx = document.getElementById('resourceChart');
    if (resourceCtx) {
        resourceChart = new Chart(resourceCtx.getContext('2d'), {
            type: 'line',
            data: {
                labels: [],
                datasets: [
                    {
                        label: 'CPU使用率',
                        data: [],
                        borderColor: '#4a9cff',
                        backgroundColor: 'rgba(74, 156, 255, 0.1)',
                        borderWidth: 2,
                        tension: 0.4,
                        fill: true
                    },
                    {
                        label: '内存使用率',
                        data: [],
                        borderColor: '#28a745',
                        backgroundColor: 'rgba(40, 167, 69, 0.1)',
                        borderWidth: 2,
                        tension: 0.4,
                        fill: true
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'top',
                        labels: {
                            font: {
                                size: 12
                            }
                        }
                    },
                    tooltip: {
                        mode: 'index',
                        intersect: false
                    }
                },
                scales: {
                    x: {
                        title: {
                            display: true,
                            text: '时间'
                        },
                        grid: {
                            display: false
                        }
                    },
                    y: {
                        beginAtZero: true,
                        max: 100,
                        title: {
                            display: true,
                            text: '使用率 (%)'
                        },
                        ticks: {
                            callback: function(value) {
                                return value + '%';
                            }
                        }
                    }
                },
                interaction: {
                    intersect: false,
                    mode: 'nearest'
                }
            }
        });
    }

    // 任务图表
    const taskCtx = document.getElementById('taskChart');
    if (taskCtx) {
        taskChart = new Chart(taskCtx.getContext('2d'), {
            type: 'doughnut',
            data: {
                labels: ['运行中', '已完成', '失败'],
                datasets: [{
                    data: [0, 0, 0],
                    backgroundColor: [
                        '#4a9cff',
                        '#28a745',
                        '#dc3545'
                    ],
                    borderWidth: 1,
                    borderColor: '#fff'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: {
                            font: {
                                size: 12
                            },
                            padding: 20
                        }
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                const label = context.label || '';
                                const value = context.raw || 0;
                                const total = context.dataset.data.reduce((a, b) => a + b, 0);
                                const percentage = total > 0 ? Math.round((value / total) * 100) : 0;
                                return `${label}: ${value} (${percentage}%)`;
                            }
                        }
                    }
                },
                cutout: '60%'
            }
        });
    }
}

// 更新图表
function updateCharts(data) {
    if (!data.system || !data.tasks) return;

    // 更新资源图表
    const sys = data.system.current;
    if (resourceChart && sys) {
        const now = new Date();
        const timeLabel = now.toLocaleTimeString('zh-CN', { 
            hour: '2-digit', 
            minute: '2-digit',
            second: '2-digit'
        });
        
        // 添加到历史数据
        systemHistory.push({
            time: timeLabel,
            cpu: sys.cpu_percent,
            memory: sys.memory_percent
        });
        
        // 限制历史数据长度
        if (systemHistory.length > 20) {
            systemHistory = systemHistory.slice(-20);
        }
        
        // 更新图表数据
        resourceChart.data.labels = systemHistory.map(item => item.time);
        resourceChart.data.datasets[0].data = systemHistory.map(item => item.cpu);
        resourceChart.data.datasets[1].data = systemHistory.map(item => item.memory);
        resourceChart.update('none');
    }

    // 更新任务图表
    if (taskChart && data.tasks.statistics) {
        const stats = data.tasks.statistics;
        const runningCount = data.tasks.running?.length || 0;
        
        taskChart.data.datasets[0].data = [
            runningCount,
            stats.completed_tasks || 0,
            stats.failed_tasks || 0
        ];
        taskChart.update();
    }
}

// 更新表格
function updateTables(data) {
    // 运行中任务表格
    const runningTable = document.getElementById('running-tasks-table');
    if (runningTable && data.tasks) {
        const tasks = data.tasks.running || [];
        
        if (tasks.length === 0) {
            runningTable.innerHTML = `
                <tr>
                    <td colspan="6" class="text-center text-muted py-4">
                        <i class="bi bi-inbox"></i> 暂无运行中任务
                    </td>
                </tr>
            `;
        } else {
            let html = '';
            tasks.forEach(task => {
                const startTime = new Date(task.start_time * 1000);
                const duration = task.duration || (Date.now() / 1000 - task.start_time);
                
                html += `
                    <tr>
                        <td><code>${task.task_id.substring(0, 8)}...</code></td>
                        <td><span class="badge bg-info">${task.task_type}</span></td>
                        <td>
                            <div class="progress">
                                <div class="progress-bar" role="progressbar" 
                                     style="width: ${task.progress}%">
                                    ${task.progress.toFixed(1)}%
                                </div>
                            </div>
                        </td>
                        <td>${startTime.toLocaleTimeString('zh-CN')}</td>
                        <td>${formatDuration(duration)}</td>
                        <td>
                            <button class="btn btn-sm btn-outline-danger" 
                                    onclick="cancelTask('${task.task_id}')">
                                <i class="bi bi-x-circle"></i>
                            </button>
                        </td>
                    </tr>
                `;
            });
            runningTable.innerHTML = html;
        }
    }
    
    // 最近任务表格
    const recentTable = document.getElementById('recent-tasks-table');
    if (recentTable && data.tasks && data.tasks.recent) {
        const recentTasks = data.tasks.recent.slice(0, 10);
        
        if (recentTasks.length === 0) {
            recentTable.innerHTML = `
                <tr>
                    <td colspan="7" class="text-center text-muted py-4">
                        <i class="bi bi-inbox"></i> 暂无最近任务
                    </td>
                </tr>
            `;
        } else {
            let html = '';
            recentTasks.forEach(task => {
                const startTime = new Date(task.start_time * 1000);
                const endTime = task.end_time ? new Date(task.end_time * 1000) : null;
                const statusClass = task.status === 'completed' ? 'success' : 
                                  task.status === 'failed' ? 'danger' : 'warning';
                
                html += `
                    <tr>
                        <td><code>${task.task_id.substring(0, 8)}...</code></td>
                        <td><span class="badge bg-info">${task.task_type}</span></td>
                        <td><span class="badge bg-${statusClass}">${task.status}</span></td>
                        <td>${formatFileSize(task.input_size)}</td>
                        <td>${formatFileSize(task.output_size)}</td>
                        <td>${formatDuration(task.duration || 0)}</td>
                        <td>${startTime.toLocaleDateString('zh-CN')}</td>
                    </tr>
                `;
            });
            recentTable.innerHTML = html;
        }
    }
}

// 更新日志
function updateLogs(data) {
    const logContainer = document.getElementById('log-container');
    if (!logContainer || !data.logs) return;
    
    const logs = data.logs.recent_errors || [];
    
    if (logs.length === 0) {
        logContainer.innerHTML = `
            <div class="text-center text-muted py-4">
                <i class="bi bi-inbox"></i> 暂无日志
            </div>
        `;
    } else {
        let html = '';
        logs.forEach(log => {
            const logClass = log.includes('ERROR') ? 'log-error' :
                           log.includes('WARNING') ? 'log-warning' :
                           log.includes('INFO') ? 'log-info' : '';
            
            html += `
                <div class="log-entry ${logClass}">
                    ${escapeHtml(log)}
                </div>
            `;
        });
        logContainer.innerHTML = html;
        
        // 滚动到底部
        logContainer.scrollTop = logContainer.scrollHeight;
    }
}

// 工具函数
function formatDuration(seconds) {
    if (seconds < 60) {
        return `${seconds.toFixed(1)}秒`;
    } else if (seconds < 3600) {
        return `${(seconds / 60).toFixed(1)}分钟`;
    } else {
        return `${(seconds / 3600).toFixed(1)}小时`;
    }
}

function formatFileSize(bytes) {
    if (bytes === 0) return '0 B';
