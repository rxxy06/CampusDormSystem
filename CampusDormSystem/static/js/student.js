let activeTickets = [];     // 承接进行中的工单数组（待审核、处理中）
let completedTickets = [];  // 承接已完工的工单数组（包含：待您评价验收、已妥善修复结单）

document.addEventListener("DOMContentLoaded", function () {
    // 1. 加载学生登录基本信息
    fetch('/api/auth/user_info')
        .then(res => res.json())
        .then(data => {
            if (data.username) {
                document.getElementById('stuName').innerText = `欢迎您，${data.username} 同学`;
            }
        }).catch(() => { });

    // 2. 动态加载故障类型
    loadFaultCategories();

    // 3. 智慧联动：捞全校楼宇列表
    loadAllBuildings();

    // 4. 智慧联动：监听楼宇下拉框的改变事件
    const bSelect = document.getElementById('buildingSelect');
    if (bSelect) {
        bSelect.addEventListener('change', function () {
            const buildingId = this.value;
            const roomSelect = document.getElementById('roomSelect');

            if (!roomSelect) return;

            if (!buildingId) {
                roomSelect.innerHTML = '<option value="">请先选择上方楼宇...</option>';
                roomSelect.disabled = true;
                return;
            }

            roomSelect.disabled = false;
            roomSelect.innerHTML = '<option value="">正在加载该楼宇房间...</option>';

            fetch(`/api/student/rooms?building_id=${buildingId}`)
                .then(res => res.json())
                .then(data => {
                    roomSelect.innerHTML = '<option value="">-- 请选择具体房间号 --</option>';
                    if (data.rooms) {
                        data.rooms.forEach(room => {
                            roomSelect.innerHTML += `<option value="${room.room_id}">${room.room_number} 房间</option>`;
                        });
                    }
                })
                .catch(() => {
                    roomSelect.innerHTML = '<option value="">房间列表加载失败</option>';
                });
        });
    }

    loadStudentTickets();
});

function loadFaultCategories() {
    fetch('/api/student/categories')
        .then(res => res.json())
        .then(data => {
            const selectCtrl = document.getElementById('categorySelect');
            if (!selectCtrl) return;
            selectCtrl.innerHTML = '<option value="">-- 请选择当前发生的故障类型 --</option>';
            if (data.categories) {
                data.categories.forEach(cat => {
                    selectCtrl.innerHTML += `<option value="${cat.id}">故障：${cat.name}</option>`;
                });
            }
        });
}

function loadAllBuildings() {
    fetch('/api/student/buildings')
        .then(res => res.json())
        .then(data => {
            const bSelect = document.getElementById('buildingSelect');
            if (!bSelect) return;
            bSelect.innerHTML = '<option value="">-- 请选择故障所在楼宇 --</option>';
            if (data.buildings) {
                data.buildings.forEach(b => {
                    bSelect.innerHTML += `<option value="${b.id}">${b.name}</option>`;
                });
            }
        });
}

// 🛠️ 核心驱动：数据数组完美分流
function loadStudentTickets() {
    // 🎯 核心修复：引入实时毫秒级时间戳，粉碎一切旧数据和浏览器自带的 Fetch 缓存拦截
    fetch('/api/student/tickets?t=' + new Date().getTime())
        .then(res => res.json())
        .then(data => {
            if (!data || !data.tickets) return;

            // 进行中只留“待审核”和“处理中”的单子
            activeTickets = data.tickets.filter(t => t.status === '待审核' || t.status === '处理中');
            
            // 只要师傅维修好了（status 为 已完成），不管评没评价，全归入完工历史大盘！
            completedTickets = data.tickets.filter(t => t.status === '已完成');

            renderActivePanel();
            renderCompletedPanel();
        });
}

function renderActivePanel() {
    const container = document.getElementById('activeTicketList');
    if (!container) return;
    
    // 🌟【最致命的修复点】：在开始动态追加前，必须强行把 DOM 容器先彻彻底底清空，否则删除成功后卡片依旧卡在网页上
    container.innerHTML = '';
    
    if (activeTickets.length === 0) {
        container.innerHTML = '<div class="text-center text-muted py-4">当前暂无正在流转中的工单。</div>';
        return;
    }

    activeTickets.forEach(t => {
        try {
            const currentStatus = t.status ? String(t.status).trim() : '未知状态';
            let badgeColor = 'bg-primary';
            let borderClass = 'border-primary';
            let actionArea = '';
            
            if (currentStatus === '待审核') {
                badgeColor = 'bg-warning text-dark';
                borderClass = 'border-warning';
                actionArea = `<button type="button" onclick="cancelTicket(${t.id})" class="btn btn-sm btn-outline-danger fw-bold shadow-sm" style="font-size:11px; padding: 4px 10px;">❌ 取消报修</button>`;
            } else if (currentStatus === '处理中') {
                badgeColor = 'bg-info text-white';
                borderClass = 'border-info';
                actionArea = `<span class="small text-muted">工程师正火速赶往现场...</span>`;
            }
            
            const descText = t.description ? String(t.description) : '暂无详细描述';
            const categoryText = t.category ? String(t.category).trim() : '通用报修';
            
            container.innerHTML += `
                <div class="ticket-card p-3 mb-3 border-start border-4 ${borderClass} bg-light rounded shadow-sm" style="text-align: left;">
                    <div class="d-flex justify-content-between align-items-center">
                        <strong class="text-dark">工单 #${t.id} - ${categoryText}</strong>
                        <span class="badge ${badgeColor}">${currentStatus}</span>
                    </div>
                    <p class="small text-muted mt-2 mb-2" style="white-space: pre-line;">${descText}</p>
                    <div class="small text-muted border-top pt-2 mb-2" style="font-size: 10px; line-height:1.4;">
                        <div>⏱️ 报修提报时间：${t.created_time}</div>
                    </div>
                    <div class="text-end mt-2">${actionArea}</div>
                </div>`;
        } catch (innerErr) {
            console.error(innerErr);
        }
    });
}

function renderCompletedPanel() {
    const container = document.getElementById('completedTicketList');
    if (!container) return;
    
    // 🌟【最致命的修复点】：在历史记录追加前，也必须强行把旧的 HTML 容器先完全抽空清干净
    container.innerHTML = '';
    
    if (completedTickets.length === 0) {
        container.innerHTML = '<div class="text-center text-muted py-4">暂无历史完工记录。</div>';
        return;
    }

    completedTickets.forEach(t => {
        try {
            const currentStatus = t.status ? String(t.status).trim() : '未知状态';
            const descText = t.description ? String(t.description) : '暂无详细描述';
            const categoryText = t.category ? String(t.category).trim() : '通用报修';
            
            let badgeColor = 'bg-success text-white';
            let borderClass = 'border-success';
            let actionArea = '';

            // 如果在完工历史中检测到这个单子“尚未评价”，在完工历史里就渲染带打分星星的反馈区
            if (t.evaluated_time === '尚未评价' || !t.evaluated_time) {
                badgeColor = 'bg-warning text-dark';
                borderClass = 'border-warning';
                actionArea = `
                    <form onsubmit="submitEvaluation(event, ${t.id})" class="mt-2 p-2 bg-white border rounded shadow-sm">
                        <div class="mb-1 d-flex align-items-center gap-2">
                            <label class="small fw-bold text-secondary mb-0" style="font-size:11px;">星级评分：</label>
                            <input type="hidden" name="rating" id="ratingInput_${t.id}" value="5" />
                            <div class="star-rating-group" data-ticket-id="${t.id}">
                                <span class="star-item active" data-value="1" onclick="handleStarClick(this, 1)">★</span>
                                <span class="star-item active" data-value="2" onclick="handleStarClick(this, 2)">★</span>
                                <span class="star-item active" data-value="3" onclick="handleStarClick(this, 3)">★</span>
                                <span class="star-item active" data-value="4" onclick="handleStarClick(this, 4)">★</span>
                                <span class="star-item active" data-value="5" onclick="handleStarClick(this, 5)">★</span>
                            </div>
                        </div>
                        <div class="mb-2">
                            <input type="text" name="comment" class="form-control form-control-sm" style="font-size:11px;" placeholder="请对本次维修服务给予真实反馈意见..." required />
                        </div>
                        <button type="submit" class="btn btn-sm btn-success w-100 fw-bold py-1" style="font-size:11px;">确认妥善修复并提交评价</button>
                    </form>`;
                
                container.innerHTML += `
                    <div class="ticket-card p-3 mb-3 border-start border-4 ${borderClass} bg-light rounded shadow-sm" style="text-align: left;">
                        <div class="d-flex justify-content-between align-items-center">
                            <strong class="text-dark">工单 #${t.id} - ${categoryText}</strong>
                            <span class="badge ${badgeColor}">待您评价验收</span>
                        </div>
                        <p class="small text-muted mt-2 mb-2" style="white-space: pre-line;">${descText}</p>
                        <div class="small text-muted border-top pt-2 mb-2" style="font-size: 10px; line-height:1.4;">
                            <div>⏱️ 报修提报时间：${t.created_time}</div>
                            <div>🛠️ 维修完工时间：${t.completed_time}</div>
                        </div>
                        <div class="mt-2">${actionArea}</div>
                    </div>`;
            } else {
                // 已经正常提交评价的历史闭单
                let ratingValid = parseInt(t.rating);
                if (isNaN(ratingValid) || ratingValid < 0) ratingValid = 5;
                let stars = '⭐'.repeat(ratingValid);
                let commentText = t.comment ? String(t.comment).trim() : '暂无评语';
                let deleteHistoryBtn = `<button type="button" onclick="deleteHistory(${t.id})" class="btn btn-sm btn-outline-secondary mt-2 fw-bold" style="font-size:11px; padding: 2px 6px;">🗑️ 隐藏记录</button>`;

                container.innerHTML += `
                    <div class="ticket-card p-3 mb-3 border-start border-4 border-success bg-light rounded shadow-sm" style="text-align: left;">
                        <div class="d-flex justify-content-between align-items-center">
                            <strong class="text-dark">工单 #${t.id} - ${categoryText}</strong>
                            <span class="badge bg-success">已妥善修复</span>
                        </div>
                        <p class="small text-muted mt-2 mb-1" style="white-space: pre-line;">${descText}</p>
                        <div class="mt-2 p-2 bg-success-subtle text-success rounded small border border-success-subtle" style="font-size:11px;">
                            <strong>我的评价：</strong> ${stars} | 评语：${commentText}
                        </div>
                        <div class="d-flex justify-content-between text-muted mt-3 border-top pt-2 align-items-center" style="font-size: 11px;">
                            <div class="d-flex flex-column gap-1" style="font-size:10px; color:#64748b;">
                                <span>⏱️ 报修提报时间：${t.created_time}</span>
                                <span>🛠️ 维修完工时间：${t.completed_time}</span>
                                <span>✅ 评价结单时间：${t.evaluated_time}</span>
                            </div>
                            <div>${deleteHistoryBtn}</div>
                        </div>
                    </div>`;
            }
        } catch (innerErr) {
            console.error(innerErr);
        }
    });

    initStarHoverEffects();
}

function initStarHoverEffects() {
    document.querySelectorAll('.star-rating-group').forEach(group => {
        const stars = group.querySelectorAll('.star-item');
        stars.forEach(star => {
            star.addEventListener('mouseenter', function() {
                const currentVal = parseInt(this.getAttribute('data-value'));
                stars.forEach(s => {
                    if (parseInt(s.getAttribute('data-value')) <= currentVal) s.classList.add('hover');
                    else s.classList.remove('hover');
                });
            });
            star.addEventListener('mouseleave', function() {
                stars.forEach(s => s.classList.remove('hover'));
            });
        });
    });
}

function handleStarClick(starEl, score) {
    const group = starEl.parentElement;
    const ticketId = group.getAttribute('data-ticket-id');
    const stars = group.querySelectorAll('.star-item');
    const inputCtrl = document.getElementById(`ratingInput_${ticketId}`);
    if (inputCtrl) inputCtrl.value = score;
    
    stars.forEach(s => {
        const sVal = parseInt(s.getAttribute('data-value'));
        if (sVal <= score) {
            s.classList.add('active');
            s.innerText = '★'; 
        } else {
            s.classList.remove('active');
            s.innerText = '☆'; 
        }
    });
}

function submitEvaluation(e, ticketId) {
    e.preventDefault();
    const form = e.target;
    const fd = new FormData(form);
    fd.append('ticket_id', ticketId);

    fetch('/api/student/evaluate', { method: 'POST', body: fd })
        .then(res => res.json())
        .then(data => {
            alert(data.message);
            loadStudentTickets();
        });
}

const reportFormCtrl = document.getElementById('reportForm');
if (reportFormCtrl) {
    reportFormCtrl.addEventListener('submit', function (e) {
        e.preventDefault();
        const bCtrl = document.getElementById('buildingSelect');
        const rCtrl = document.getElementById('roomSelect');

        if (!bCtrl.value || !rCtrl.value) {
            alert("请选择具体的楼宇和房间号后再提交！");
            return;
        }

        const bText = bCtrl.options[bCtrl.selectedIndex].text;
        const rText = rCtrl.options[rCtrl.selectedIndex].text;

        const formData = new FormData(this);
        const originalDesc = formData.get('description');
        const enrichedDesc = `【位置：${bText} - ${rText}】\n故障详情：${originalDesc}`;
        formData.set('description', enrichedDesc);

        fetch('/api/student/report', { method: 'POST', body: formData })
            .then(res => res.json())
            .then(data => {
                alert(data.message);
                this.reset();
                document.getElementById('roomSelect').innerHTML = '<option value="">请先选择上方楼宇...</option>';
                document.getElementById('roomSelect').disabled = true;
                loadStudentTickets();
            });
    });
}

function cancelTicket(ticketId) {
    if (!confirm("确定要取消并撤回报修工单 #" + ticketId + " 吗？")) return;
    const fd = new FormData();
    fd.append('ticket_id', ticketId);
    
    fetch('/api/student/delete_ticket', { method: 'POST', body: fd })
        .then(res => res.json())
        .then(data => {
            alert(data.message);
            // 🎯 重新清洗，强刷渲染
            loadStudentTickets();
        })
        .catch(err => console.error("注销工单失败:", err));
}

function deleteHistory(ticketId) {
    if (!confirm("确定删除该条历史记录吗？")) return;
    const fd = new FormData();
    fd.append('ticket_id', ticketId);
    
    fetch('/api/student/hide_history_ticket', { method: 'POST', body: fd })
        .then(res => res.json())
        .then(data => {
            alert(data.message);
            // 🎯 重新清洗，强刷渲染
            loadStudentTickets();
        })
        .catch(err => console.error("隐藏历史单失败:", err));
}