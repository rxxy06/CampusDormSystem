// =========================================================
// 🔐 双浮空卡片高斯模糊暗化联动控制内核
// =========================================================

function toggleFabMenu(event) {
    if (event) event.stopPropagation();
    const fabContainer = document.getElementById('fabContainer');
    if (fabContainer) fabContainer.classList.toggle('active');
}

document.addEventListener('click', function() {
    const fabContainer = document.getElementById('fabContainer');
    if (fabContainer && fabContainer.classList.contains('active')) {
        fabContainer.classList.remove('active');
    }
});

// 🚀 唤醒【个人信息】独立浮空卡片
function openInfoModal() {
    const overlay = document.getElementById('infoModalOverlay');
    if (!overlay) return;
    
    // 异步拉取后端在线的真实Session数据并规整填入卡片
    fetch('/api/auth/user_info')
    .then(res => res.json())
    .then(data => {
        document.getElementById('modalUserId').innerText = data.user_id || '未知';
        document.getElementById('modalUsername').innerText = data.username || '匿名用户';
        
        // 激活显示并拉开全屏暗化
        overlay.style.display = 'flex';
        requestAnimationFrame(() => overlay.classList.add('show'));
    })
    .catch(() => {
        alert("身份安全流断开，请重新登录。");
    });
}

function closeInfoModal() {
    const overlay = document.getElementById('infoModalOverlay');
    if (overlay) {
        overlay.classList.remove('show');
        setTimeout(() => { overlay.style.display = 'none'; }, 200);
    }
}

// 🚀 唤醒【账户密码管理】独立浮空卡片
function openPasswordModal() {
    const overlay = document.getElementById('pwdModalOverlay');
    if (overlay) {
        overlay.style.display = 'flex';
        requestAnimationFrame(() => overlay.classList.add('show'));
    }
}

function closePasswordModal() {
    const overlay = document.getElementById('pwdModalOverlay');
    if (overlay) {
        overlay.classList.remove('show');
        setTimeout(() => {
            overlay.style.display = 'none';
            const form = document.getElementById('globalChangePwdForm');
            if (form) form.reset();
        }, 200);
    }
}

// 拦截新密码流异步提交
document.addEventListener("DOMContentLoaded", function() {
    const pwdForm = document.getElementById('globalChangePwdForm');
    if (pwdForm) {
        pwdForm.addEventListener('submit', function(e) {
            e.preventDefault();
            const new_p = document.getElementById('newPwdInput').value;
            const confirm_p = document.getElementById('confirmPwdInput').value;

            if (new_p !== confirm_p) {
                alert("⚠️ 两次输入的新密码不一致，请检查！");
                return;
            }
            if (new_p.length < 4) {
                alert("⚠️ 为了账户安全，新密码长度不能少于4位！");
                return;
            }

            const formData = new FormData(this);
            fetch('/api/user/change_password', { method: 'POST', body: formData })
            .then(res => res.json())
            .then(data => {
                alert(data.message);
                if (data.code === 200) {
                    closePasswordModal();
                    window.location.href = '/login'; // 强制被踢出并跳转至登录门户
                }
            })
            .catch(err => alert("通讯故障: " + err.message));
        });
    }
});