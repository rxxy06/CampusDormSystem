// =========================================================
// 🛠️ 工人端核心控制脚本（支持时间戳闭环与数据无刷新同步版）
// =========================================================

document.addEventListener("DOMContentLoaded", function() {
    // 1. 手写原生接管左侧固定菜单页签的无刷新点击秒切
    bindWorkerMenuSwitcher();

    // 2. 页面开门初始化，拉取后端聚合大盘数据
    loadWorkerDashboard();
});

// 🛠️ 原生无刷新侧边栏面板切换控制机
function bindWorkerMenuSwitcher() {
    const btnActive = document.getElementById('menu-active-tasks');
    const btnHistory = document.getElementById('menu-history-tasks');
    
    const paneActive = document.getElementById('pane-active-tasks');
    const paneHistory = document.getElementById('pane-history-tasks');

    if (btnActive && btnHistory && paneActive && paneHistory) {
        // 点击进行中菜单
        btnActive.addEventListener('click', function() {
            btnActive.classList.add('active');
            btnHistory.classList.remove('active');
            
            paneActive.classList.add('active');
            paneHistory.classList.remove('active');
        });

        // 点击历史菜单
        btnHistory.addEventListener('click', function() {
            btnHistory.classList.add('active');
            btnActive.classList.remove('active');
            
            paneHistory.classList.add('active');
            paneActive.classList.remove('active');
        });
    }
}

// 🛠️ 核心同步驱动：抓取后端聚合看板，清洗各表数据
function loadWorkerDashboard() {
    fetch('/api/worker/dashboard_data')
    .then(res => {
        if(!res.ok) throw new Error("工程师登录凭证异常");
        return res.json();
    })
    .then(data => {
        // 1. 渲染左侧个人中心基础绩效数据
        const uName = data.username ? String(data.username).trim() : '未知工匠';
        document.getElementById('workerTitle').innerText = `${uName} 师傅`;
        document.getElementById('avatarName').innerText = uName.charAt(0); // 提取第一个字作为精美头像
        
        // 渲染平均分和总单量
        document.getElementById('kpiAvgRating').innerText = data.kpi.avg_rating;
        document.getElementById('kpiTotalCompleted').innerText = data.kpi.total_completed;
        document.getElementById('workerStatusBadge').innerText = `当前负荷: ${data.kpi.active_orders} 单 (${data.kpi.status})`;
        document.getElementById('activeCountBadge').innerText = `未结单: ${data.active_tasks.length} 件`;

        // 2. 渲染正在处理中的抢修任务单
        const activeContainer = document.getElementById('activeTasksListContainer');
        activeContainer.innerHTML = '';
        
        if (!data.active_tasks || data.active_tasks.length === 0) {
            activeContainer.innerHTML = `
                <div class="col-12 w-100 text-center text-muted py-5 bg-white rounded-3 border">
                    🎉 太棒了！目前身上没有任何未完工的任务，处于饱满待命状态。
                </div>`;
        } else {
            data.active_tasks.forEach(t => {
                activeContainer.innerHTML += `
                    <div class="col">
                        <div class="card h-100 shadow-sm border-0 p-4 bg-white rounded-3">
                            <div class="d-flex justify-content-between align-items-start mb-2">
                                <h5 class="fw-bold text-dark mb-0">${t.building} - ${t.room}房间</h5>
                                <span class="badge bg-primary-subtle text-primary border border-primary-subtle px-2 py-1 small">${t.category}</span>
                            </div>
                            <p class="text-secondary small flex-grow-1 my-3" style="white-space: pre-line;">📋 故障详情：${t.description}</p>
                            
                            <div class="text-start text-muted mb-3" style="font-size: 11px; color: #94a3b8 !important;">
                                ⏱️ 学生报修时间：${t.created_time || '刚刚'}
                            </div>

                            <button onclick="completeTask(${t.id})" class="btn btn-success fw-bold w-100 py-2 border-0 shadow-sm" style="background:#10b981;">
                                ⚡ 我已维修完毕，提交完工
                            </button>
                        </div>
                    </div>`;
            });
        }

        // 3. 渲染右侧面板（历史完工记录、星级评价与双时间线轴）
        const historyContainer = document.getElementById('historyTasksListContainer');
        historyContainer.innerHTML = '';

        if (!data.history_tasks || data.history_tasks.length === 0) {
            historyContainer.innerHTML = `
                <div class="col-12 w-100 text-center text-muted py-5 bg-white rounded-3 border">
                    暂无历史服务回执档案登记。
                </div>`;
        } else {
            data.history_tasks.forEach(t => {
                try {
                    // 安全防御：强转星级整数
                    let ratingValid = parseInt(t.rating);
                    if (isNaN(ratingValid) || ratingValid < 0) ratingValid = 0;

                    let starsHtml = '';
                    if (ratingValid === 0) {
                        starsHtml = `<span class="badge bg-warning-subtle text-warning border border-warning-subtle rounded-pill small">等待学生确认</span>`;
                    } else {
                        let repeatCount = Math.max(1, Math.min(5, ratingValid));
                        starsHtml = `<span class="text-warning fw-bold fs-5">${'★'.repeat(repeatCount)}</span>`;
                    }

                    const commentText = t.comment ? String(t.comment).trim() : '暂无评语';

                    historyContainer.innerHTML += `
                        <div class="col">
                            <div class="card h-100 shadow-sm border-0 p-4 bg-white rounded-3">
                                <div class="d-flex justify-content-between align-items-center mb-3">
                                    <strong class="text-dark">工单 #${t.id} <span class="text-muted fw-normal">(${t.category})</span></strong>
                                    ${starsHtml}
                                </div>
                                <p class="text-muted small mb-3">📍 地点：${t.building} - ${t.room}</p>
                                <div class="p-3 bg-light rounded text-secondary small mb-3" style="border: 1px solid #e2e8f0; border-radius: 6px;">
                                    <strong>💬 学生反馈：</strong>${commentText}
                                </div>
                                
                                <div class="d-flex justify-content-between text-muted pt-2 border-top" style="font-size: 11px; color: #64748b !important;">
                                    <span>⏱️ 报修：${t.created_time || '老数据'}</span>
                                    <span class="text-success fw-bold">✅ 结单：${t.completed_time || '刚刚'}</span>
                                </div>
                            </div>
                        </div>`;
                } catch (innerErr) {
                    console.error("渲染单条历史工单发生崩溃:", innerErr);
                }
            });
        }
    })
    .catch(err => {
        console.error("工人大盘核心流加载失败:", err);
    });
}

// ⚡ 点击提交完工动作
function completeTask(ticketId) {
    if(!confirm("您确认该现场的设备故障已经全部妥善修复，申请结单吗？")) return;
    
    const fd = new FormData();
    fd.append('ticket_id', ticketId);

    fetch('/api/worker/complete_task', { method: 'POST', body: fd })
    .then(res => res.json())
    .then(data => {
        alert(data.message);
        // 核心高光同步：完工后立刻原地呼叫重绘函数，无刷新状态切换大盘数据
        loadWorkerDashboard(); 
    })
    .catch(err => {
        alert("网络传输链路故障: " + err.message);
    });
}