let selectedBuildingId = 'all';

document.addEventListener("DOMContentLoaded", function () {
    // 1. 初始化加载大盘
    loadAdminDashboard();
    loadBuildingFilterButtons();

    // 2. 绑定主菜单与子菜单切换
    bindAdminMainMenuSwitcher();
    bindAdminSubMenuSwitcher();

    // 3. 设定 5 秒自动无刷新同步
    setInterval(loadAdminDashboard, 5000);
});

// 三向无刷新切换主路由
function bindAdminMainMenuSwitcher() {
    const btnRepair = document.getElementById('menu-repair-flow');
    const btnDorm = document.getElementById('menu-dorm-manage');
    const btnWarning = document.getElementById('menu-asset-warning');

    const paneRepair = document.getElementById('pane-repair-content');
    const paneDorm = document.getElementById('pane-dorm-content');
    const paneWarning = document.getElementById('pane-warning-content');

    const menuBtns = [btnRepair, btnDorm, btnWarning];
    const panes = [paneRepair, paneDorm, paneWarning];

    menuBtns.forEach((btn, i) => {
        if (btn && panes[i]) {
            btn.addEventListener('click', function (e) {
                e.preventDefault();
                menuBtns.forEach(b => b.classList.remove('active'));
                panes.forEach(p => p.style.setProperty('display', 'none', 'important'));

                btn.classList.add('active');
                panes[i].style.setProperty('display', 'block', 'important');

                if (i === 1) loadRoomMatrix();
            });
        }
    });
}

function bindAdminSubMenuSwitcher() {
    const tabMatrix = document.getElementById('subtab-matrix');
    const tabMember = document.getElementById('subtab-member');
    const boxMatrix = document.getElementById('box-matrix-view');
    const boxMember = document.getElementById('box-member-view');

    if (tabMatrix && tabMember && boxMatrix && boxMember) {
        tabMatrix.addEventListener('click', function (e) {
            e.preventDefault();
            tabMatrix.classList.add('active');
            tabMember.classList.remove('active');
            boxMatrix.style.setProperty('display', 'block', 'important');
            boxMember.style.setProperty('display', 'none', 'important');
        });

        tabMember.addEventListener('click', function (e) {
            e.preventDefault();
            tabMember.classList.add('active');
            tabMatrix.classList.remove('active');
            boxMatrix.style.setProperty('display', 'none', 'important');
            boxMember.style.setProperty('display', 'block', 'important');
        });
    }
}

function loadAdminDashboard() {
    fetch('/api/admin/dashboard_data')
        .then(res => res.json())
        .then(data => {
            const elBuildings = document.getElementById('kpiBuildings');
            const elDormRate = document.getElementById('kpiCheckIn');
            const elPending = document.getElementById('kpiPendingTasks');
            const elFacility = document.getElementById('kpiFacilityRate');

            if (elBuildings) elBuildings.innerText = `${data.kpi.total_buildings ?? 0} 栋`;

            if (elDormRate) {
                const rate = (data.kpi && data.kpi.check_in_rate !== undefined) ? data.kpi.check_in_rate : 0;
                elDormRate.innerText = `${rate} %`;
            }

            if (elPending) elPending.innerText = `${data.kpi.pending_count ?? 0} 单`;
            if (elFacility) elFacility.innerText = `${data.kpi.facility_rate ?? 100} %`;

            const tbody = document.getElementById('adminTable');
            if (!tbody) return;

            tbody.innerHTML = (!data.tickets || data.tickets.length === 0)
                ? '<tr><td colspan="6" class="text-center text-muted py-4">🎉 暂无待处理报修工单</td></tr>'
                : '';

            window.cachedTickets = data.tickets || [];

            window.cachedTickets.forEach((t, index) => {
                let actionHtml = '';
                let statusHtml = '';

                if (t.status === '已完成') {
                    actionHtml = `<button class="btn btn-sm btn-secondary" disabled>等待学生评价</button>`;
                    statusHtml = `<span class="text-success fw-bold">✅ 修复完毕 (待生验)</span>`;
                } else if (t.status === '处理中') {
                    actionHtml = `<button class="btn btn-sm btn-secondary" disabled>已成功派单</button>`;
                    statusHtml = `<span class="text-primary fw-bold">🛠️ 分派工匠：[${t.tech_name}]</span>`;
                } else {
                    actionHtml = `<button onclick="assignTicket(${t.id}, ${t.category_id})" class="btn-ai-assign">🤖 智能权重指派</button>`;
                    statusHtml = `<span class="text-warning fw-bold">⏳ 处于等待序列</span>`;
                }

                tbody.innerHTML += `
                <tr>
                    <td><span class="badge bg-dark">#${t.id}</span></td>
                    <td>${t.room_number}房间</td>
                    <td><span class="text-secondary small fw-bold">${t.category}</span></td>
                    <td id="status_cell_${t.id}">${statusHtml}</td>
                    <td><span class="text-muted small">${t.student_name}</span></td>
                    <td class="text-center">
                        <div class="d-flex gap-2 justify-content-center">
                            <button onclick="triggerDetailByIndex(${index})" class="btn btn-sm btn-outline-dark">🔍 查看详情</button>
                            ${actionHtml}
                        </div>
                    </td>
                </tr>`;
            });

            const warningContainer = document.getElementById('warningContainer');
            if (warningContainer) {
                warningContainer.innerHTML = '';
                if (!data.warnings || data.warnings.length === 0) {
                    warningContainer.innerHTML = '<div class="col-12 text-center text-muted py-4">🎉 空间资产运营状态良好，暂无预警设备。</div>';
                    return;
                }
                data.warnings.forEach(w => {
                    if (w.status === '预警' || w.status === '严重超标') {
                        warningContainer.innerHTML += `
                        <div class="col">
                            <div class="warning-card-danger h-100">
                                <h6 class="fw-bold text-white mb-2">🚨 深度超标预警：${w.building_name}</h6>
                                <p class="small mb-0 opacity-90" style="font-size:12px;">
                                    监测到该楼宇【${w.asset_name}】累计报修已达 <strong>${w.count}</strong> 次，超出安全阈值！
                                </p>
                            </div>
                        </div>`;
                    } else {
                        warningContainer.innerHTML += `
                        <div class="col">
                            <div class="warning-card-normal h-100">
                                <div class="d-flex justify-content-between align-items-center mb-2">
                                    <strong class="text-dark small">${w.asset_name}</strong>
                                    <span class="badge bg-success-subtle text-success" style="font-size:10px;">运行健康</span>
                                </div>
                                <div class="text-muted small">${w.building_name} — 历史累计上报 ${w.count} 次</div>
                            </div>
                        </div>`;
                    }
                });
            }
        }).catch(err => { console.error("大盘渲染挂起: ", err); });
}

function triggerDetailByIndex(index) {
    if (!window.cachedTickets || !window.cachedTickets[index]) return;
    const t = window.cachedTickets[index];

    let finishLine = (t.completed_time && t.completed_time !== '未完工')
        ? `<span class="text-primary fw-bold">🛠️ 维修完工时间：${t.completed_time}</span>`
        : `<span class="text-muted">⏳ 维修完工时间：工程师正在赶往现场...</span>`;

    let closeLine = (t.evaluated_time && t.evaluated_time !== '未结单' && t.evaluated_time !== '尚未评价')
        ? `<span class="text-success fw-bold">✅ 评价结单时间：${t.evaluated_time} (学生已打分验收)</span>`
        : (t.completed_time && t.completed_time !== '未完工' ? `<span class="text-warning fw-bold">⏳ 评价结单时间：师傅已交单，正等待学生打分评价</span>` : `<span class="text-muted">⏳ 评价结单时间：工单尚未修复</span>`);

    document.getElementById('ticketDetailBody').innerHTML = `
        <div class="mb-3"><strong>📍 工单流水位置：</strong><span class="text-primary fw-bold">${t.room_number}房间</span></div>
        <div class="mb-3"><strong>🎓 提报学生学号：</strong><span>${t.student_id}</span></div>
        <div class="mb-3"><strong>📋 申服故障类目：</strong><span class="badge bg-secondary px-2 py-1">${t.category}</span></div>
        <div class="p-3 mb-3 bg-light rounded border text-secondary" style="font-size:13px; line-height:1.6; white-space: pre-line;">
            <strong>🔍 故障深度描述文本：</strong><br>${t.description}
        </div>
        <div class="p-3 rounded" style="background-color:#f8fafc; border:1px solid #e2e8f0; font-size:11px; letter-spacing:1px;">
            <div class="fw-bold text-secondary mb-2">⏱️ 后勤流转生命周期时间线：</div>
            <div class="d-flex flex-column gap-2 ps-1">
                <span>📝 学生提报时间：${t.created_time}</span>
                ${finishLine}
                ${closeLine}
            </div>
        </div>`;

    const myModal = new bootstrap.Modal(document.getElementById('ticketDetailModal'));
    myModal.show();
}

function loadBuildingFilterButtons() {
    fetch('/api/student/buildings').then(res => res.json()).then(data => {
        const northBox = document.getElementById('building-list-north');
        const southBox = document.getElementById('building-list-south');
        if (!northBox || !southBox) return;

        northBox.innerHTML = `<button class="btn-accordion-item active" onclick="filterBuildingRooms('all','全校所有房间', this)">🌐 查看全校通盘网格</button>`;
        southBox.innerHTML = '';

        if (data.buildings) {
            const sortedBuildings = data.buildings.sort((a, b) => String(a.name).localeCompare(String(b.name), 'zh-CN'));
            sortedBuildings.forEach(b => {
                const btnHtml = `<button class="btn-accordion-item" onclick="filterBuildingRooms(${b.id},'${b.name}', this)">🏢 ${b.name}</button>`;
                if (b.name.includes('北苑')) {
                    northBox.innerHTML += btnHtml;
                } else {
                    southBox.innerHTML += btnHtml;
                }
            });
        }
    });
}

function filterBuildingRooms(buildingId, viewText, btnElement) {
    document.querySelectorAll('.btn-accordion-item').forEach(el => el.classList.remove('active'));
    btnElement.classList.add('active');
    document.getElementById('currentViewTitle').innerText = viewText;
    selectedBuildingId = buildingId;
    loadRoomMatrix();
}

function loadRoomMatrix() {
    fetch(`/api/admin/rooms_matrix?building_id=${selectedBuildingId}`).then(res => res.json()).then(data => {
        const container = document.getElementById('roomMatrixContainer');
        if (!container) return;
        container.innerHTML = '';
        if (!data.rooms) return;
        data.rooms.forEach(r => {
            const badgeColor = r.current_count >= 4 ? 'bg-danger' : 'bg-success';
            container.innerHTML += `
            <div class="col">
                <div class="room-box shadow-sm bg-white p-3 border rounded">
                    <div class="d-flex justify-content-between align-items-center mb-2"><strong>${r.room_number}</strong><span class="badge ${badgeColor}">${r.current_count} / 4 人</span></div>
                    <div class="text-muted small">宿舍长: ${r.leader || '暂无'}</div>
                    <div class="text-muted small mt-1">累计故障: <span class="text-danger fw-bold">${r.history_faults} 次</span></div>
                </div>
            </div>`;
        });
    });
}

function assignTicket(ticketId, categoryId) {
    const cellStatus = document.getElementById(`status_cell_${ticketId}`);
    const originalStatusHtml = cellStatus.innerHTML;
    cellStatus.innerHTML = `<div class="spinner-border spinner-border-sm text-primary"></div> <span class="text-muted small ms-1">算法决策中...</span>`;

    const fd = new FormData();
    fd.append('ticket_id', ticketId);
    fd.append('category_id', categoryId);

    fetch('/api/admin/assign', { method: 'POST', body: fd })
        .then(res => res.json())
        .then(data => {
            if (data.code === 200) {
                alert(data.message);
                loadAdminDashboard();
            } else {
                alert(data.message);
                cellStatus.innerHTML = originalStatusHtml;
            }
        }).catch(() => { cellStatus.innerHTML = originalStatusHtml; });
}

function handleAdminLogout() {
    if (!confirm("您确定要安全退出吗？")) return;
    window.location.href = '/login';
}

function handleCheckInStudent(e) {
    e.preventDefault();
    const form = e.target;
    const fd = new FormData(form);
    
    fetch('/api/admin/student_checkin', { method: 'POST', body: fd })
        .then(res => res.json())
        .then(data => { 
            alert(data.message); 
            if (data.code === 200) { 
                form.reset(); 
                
                loadAdminDashboard(); 
                loadRoomMatrix();      

                const roomSelect = document.getElementById('checkinRoomSelect');
                if (roomSelect) {
                    roomSelect.innerHTML = '<option value="">-- 请先选择楼宇 --</option>';
                    roomSelect.disabled = true;
                }
            } 
        })
        .catch(err => {
            console.error("入住通信崩溃:", err);
            alert("底层通信异常，请检查后端！");
        });
}

function handleCheckoutStudent() {
    const stuId = document.getElementById('checkoutStuIdInput').value.trim();
    if (!stuId) { alert("请输入学号！"); return; }
    if (!confirm(`确定注销该学生吗？`)) return;
    
    const fd = new FormData(); 
    fd.append('student_id', stuId);
    
    fetch('/api/admin/student_checkout', { method: 'POST', body: fd })
        .then(res => res.json())
        .then(data => { 
            alert(data.message); 
            if (data.code === 200) { 
                document.getElementById('checkoutStuIdInput').value = ''; 
                
                loadAdminDashboard();  
                loadRoomMatrix();      
            } 
        })
        .catch(err => {
            console.error("退宿通信崩溃:", err);
            alert("底层通信异常，请检查后端！");
        });
}

document.addEventListener("DOMContentLoaded", function () {
    fetch('/api/student/buildings').then(res => res.json()).then(data => {
        const checkinBSelect = document.getElementById('checkinBuildingSelect');
        if (checkinBSelect && data.buildings) {
            data.buildings.forEach(b => {
                checkinBSelect.innerHTML += `<option value="${b.id}">${b.name}</option>`;
            });
        }
    });
});

function loadCheckinRoomsByBuilding(buildingId) {
    const roomSelect = document.getElementById('checkinRoomSelect');
    if (!roomSelect) return;

    if (!buildingId) {
        roomSelect.innerHTML = '<option value="">-- 请先选择楼宇 --</option>';
        roomSelect.disabled = true;
        return;
    }

    roomSelect.disabled = false;
    roomSelect.innerHTML = '<option value="">正在加载空余床位...</option>';

    fetch(`/api/admin/rooms_matrix?building_id=${buildingId}`)
        .then(res => res.json())
        .then(data => {
            roomSelect.innerHTML = '<option value="">-- 请选择房间 --</option>';
            if (data && data.rooms && data.rooms.length > 0) {
                const availableRooms = data.rooms.filter(r => Number(r.current_count) < Number(r.capacity));
                
                if (availableRooms.length === 0) {
                    roomSelect.innerHTML = '<option value="">⚠️ 该楼宇所有房间均已满员</option>';
                    return;
                }
                
                availableRooms.forEach(r => {
                    roomSelect.innerHTML += `<option value="${r.room_id}">${r.room_number} (当前已住: ${r.current_count}/${r.capacity}人)</option>`;
                });
            } else {
                roomSelect.innerHTML = '<option value="">暂无房间数据</option>';
            }
        })
        .catch(err => {
            console.error("加载入住房间列表失败:", err);
            roomSelect.innerHTML = '<option value="">加载失败，请重试</option>';
        });
}