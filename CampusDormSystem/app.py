from flask import Flask, render_template, jsonify, request, session, redirect, url_for
import pyodbc
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'campus_dorm_secure_key'

# 统一连接SQL Server
def get_db_connection():
    conn_str = (
        'DRIVER={ODBC Driver 17 for SQL Server};'
        'SERVER=172.20.10.9\\SQLEXPRESS,1433;'  
        'DATABASE=CampusDormDB;'
        'UID=sa;'
        'PWD=123456;'
    )
    return pyodbc.connect(conn_str)

#  1. 纯页面路由分发
@app.route('/')
@app.route('/login')
def login_page():
    return render_template('index.html')

@app.route('/student/dashboard')
def student_page():
    if session.get('role_id') != 1: return redirect(url_for('login_page'))
    return render_template('pages/student_dashboard.html')

@app.route('/admin/dashboard')
def admin_page():
    if session.get('role_id') != 2: return redirect(url_for('login_page'))
    return render_template('pages/admin_dashboard.html')

@app.route('/worker/dashboard')
def worker_page():
    if session.get('role_id') != 3: return redirect(url_for('login_page'))
    return render_template('pages/tech_dashboard.html')


# 2. 身份认证与安全 API
@app.route('/api/auth/login', methods=['POST'])
def api_login():
    user_id = request.form.get('user_id')
    password = request.form.get('password')
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT password_hash, username, role_id FROM User_Account WHERE user_id = ?", (user_id,))
    user = cursor.fetchone()
    cursor.close()
    conn.close()
    
    if user:
        db_password = str(user[0]).strip() if user[0] else ""
        input_password = str(password).strip() if password else ""
        if db_password == input_password or check_password_hash(user[0], password):
            session['user_id'] = user_id
            session['username'] = user[1]
            session['role_id'] = user[2]
            return jsonify({"code": 200, "role_id": user[2], "redirect_url": {1: "/student/dashboard", 2: "/admin/dashboard", 3: "/worker/dashboard"}[user[2]]})
    
    return jsonify({"code": 401, "message": "学号/工号或密码错误！"}), 401

@app.route('/api/auth/user_info')
def api_user_info():
    if 'user_id' not in session:
        return jsonify({"code": 401, "message": "未登录"}), 401
    return jsonify({"username": session.get('username'), "user_id": session.get('user_id')})


#  3. 工人端 API 接口组
@app.route('/api/worker/dashboard_data')
def api_get_worker_dashboard():
    if session.get('role_id') != 3: 
        return jsonify({"code": 403, "message": "权限不足"}), 403
        
    tech_user_id = session.get('user_id')        
    current_username = session.get('username')  
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    tech_id = None
    tech_name = "现场工程师"
    
    try:
        cursor.execute("""
            SELECT te.tech_id, te.name 
            FROM Technician te 
            WHERE te.name = ? OR CAST(te.tech_id AS VARCHAR(50)) = ?
        """, (str(current_username).strip(), str(tech_user_id).strip()))
        tech_info = cursor.fetchone()
        
        if not tech_info:
            cursor.execute("SELECT TOP 1 tech_id, name FROM Technician")
            tech_info = cursor.fetchone()
            
        if tech_info:
            tech_id = tech_info[0]
            tech_name = str(tech_info[1]).strip() if tech_info[1] else "现场工程师"
        else:
            cursor.close()
            conn.close()
            return jsonify({"code": 404, "message": "数据库表中没有任何维修工记录！"})
            
        cursor.execute("SELECT COUNT(*) FROM Repair_Ticket WHERE tech_id = ? AND status = N'处理中'", (tech_id,))
        current_active_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM Repair_Ticket WHERE tech_id = ? AND status = N'已完成'", (tech_id,))
        total_completed = cursor.fetchone()[0]
        
        cursor.execute("SELECT AVG(CAST(rating AS FLOAT)) FROM Repair_Ticket WHERE tech_id = ? AND rating IS NOT NULL AND rating > 0", (tech_id,))
        avg_rating_res = cursor.fetchone()[0]
        avg_rating = round(avg_rating_res, 1) if avg_rating_res is not None else 5.0 
        
        worker_status = "忙碌" if current_active_count > 5 else "空闲"
        
        cursor.execute("""
            SELECT t.ticket_id, ISNULL(b.building_name, '全校公共区域'), ISNULL(r.room_number, '常规'), 
                   ISNULL(c.category_name, '通用抢修'), t.description,
                   CONVERT(VARCHAR(16), t.created_at, 120) AS created_time
            FROM Repair_Ticket t
            LEFT JOIN Asset_Category c ON t.category_id = c.category_id
            LEFT JOIN Student s ON t.student_id = s.student_id
            LEFT JOIN Room r ON s.room_id = r.room_id
            LEFT JOIN Building b ON r.building_id = b.building_id
            WHERE t.tech_id = ? AND t.status = '处理中'
            ORDER BY t.created_at DESC
        """, (tech_id,))
        
        active_tasks = []
        for r in cursor.fetchall():
            active_tasks.append({
                "id": r[0], "building": str(r[1]).strip(), "room": str(r[2]).strip(), 
                "category": str(r[3]).strip(), "description": str(r[4]).strip() if r[4] else "暂无细节描述",
                "created_time": r[5] if r[5] else "刚刚"
            })
        
        cursor.execute("""
            SELECT t.ticket_id, ISNULL(b.building_name, N'校内区域'), ISNULL(r.room_number, N'常规'), 
                   ISNULL(c.category_name, N'通用抢修'), t.description, ISNULL(t.rating, 0), ISNULL(t.comment, N'暂无评语'),
                   CONVERT(VARCHAR(16), t.created_at, 120) AS created_time,
                   CONVERT(VARCHAR(16), t.completed_at, 120) AS completed_time
            FROM Repair_Ticket t
            LEFT JOIN Asset_Category c ON t.category_id = c.category_id
            LEFT JOIN Student s ON t.student_id = s.student_id
            LEFT JOIN Room r ON s.room_id = r.room_id
            LEFT JOIN Building b ON r.building_id = b.building_id
            WHERE t.tech_id = ? AND t.status = N'已完成'
            ORDER BY t.completed_at DESC
        """, (tech_id,))
        
        history_tasks = []
        for r in cursor.fetchall():
            history_tasks.append({
                "id": r[0], "building": str(r[1]).strip(), "room": str(r[2]).strip(), 
                "category": str(r[3]).strip(), "description": str(r[4]).strip() if r[4] else "暂无细节描述", 
                "rating": r[5] if r[5] else 5, "comment": str(r[6]).strip(),
                "created_time": r[7] if r[7] else "无记录", "completed_time": r[8] if r[8] else "未知"
            })
        
        cursor.close()
        conn.close()
        
        return jsonify({
            "username": tech_name,
            "kpi": { "avg_rating": avg_rating, "total_completed": total_completed, "active_orders": current_active_count, "status": worker_status },
            "active_tasks": active_tasks, "history_tasks": history_tasks
        })
    except Exception as e:
        if 'cursor' in locals(): cursor.close()
        if 'conn' in locals(): conn.close()
        print("🚨 维修工端错误:", str(e))
        return jsonify({"code": 500, "message": f"后端调度异常: {str(e)}"}), 500
    
@app.route('/api/worker/complete_task', methods=['POST'])
def api_worker_complete():
    if session.get('role_id') != 3: return jsonify({"code": 403, "message": "权限不足"}), 403
    ticket_id = request.form.get('ticket_id')
    
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE Repair_Ticket SET status = N'已完成', completed_at = GETDATE() WHERE ticket_id = ?", (ticket_id,))
        conn.commit()
        return jsonify({"code": 200, "message": "完工成功！已通知 student 进入确认打分闭环。"})
    except Exception as e:
        conn.rollback()
        return jsonify({"code": 500, "message": str(e)}), 500
    finally:
        cursor.close()
        conn.close()


#  4. 宿管端 API 接口组
@app.route('/api/admin/dashboard_data')
def api_admin_dashboard():
    if session.get('role_id') != 2: return jsonify({"code": 403, "message": "权限不足"}), 403
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        total_buildings = cursor.execute("SELECT COUNT(*) FROM Building").fetchone()[0]
        pending_count = cursor.execute("SELECT COUNT(*) FROM Repair_Ticket WHERE status = N'待审核'").fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM Asset_Category")
        total_categories = cursor.fetchone()[0] or 1
        
        cursor.execute("SELECT COUNT(DISTINCT category_id) FROM Repair_Ticket WHERE status IN (N'待审核', N'处理中')")
        active_fault_categories = cursor.fetchone()[0] or 0
        
        if total_categories > 0:
            facility_rate = round(((total_categories - active_fault_categories) / total_categories) * 100, 1)
            facility_rate = max(0.0, min(100.0, facility_rate))
        else:
            facility_rate = 100.0

        cursor.execute("SELECT COUNT(1) FROM Student WHERE room_id IS NOT NULL")
        actual_students = cursor.fetchone()[0] or 0
        
        cursor.execute("SELECT ISNULL(SUM(capacity), 0) FROM Room")
        total_capacity = cursor.fetchone()[0] or 0
        
        if total_capacity > 0:
            real_check_in_rate = float(round((actual_students / total_capacity) * 100, 1))
        else:
            real_check_in_rate = 0.0

        cursor.execute("""
            SELECT t.ticket_id, ISNULL(s.name, N'未知学生'), ISNULL(r.room_number, N'未知房间'), 
                   ISNULL(c.category_name, N'通用报修'), t.description, t.category_id, t.status, 
                   ISNULL(te.name, N'未指派'), ISNULL(s.student_id, N''),
                   CONVERT(VARCHAR(16), t.created_at, 120) AS created_time,
                   CONVERT(VARCHAR(16), t.completed_at, 120) AS completed_time,
                   CONVERT(VARCHAR(16), t.evaluated_at, 120) AS evaluated_time
            FROM Repair_Ticket t
            LEFT JOIN Student s ON t.student_id = s.student_id
            LEFT JOIN Room r ON s.room_id = r.room_id
            LEFT JOIN Asset_Category c ON t.category_id = c.category_id
            LEFT JOIN Technician te ON t.tech_id = te.tech_id
            WHERE t.status IN (N'待审核', N'处理中', N'已完成') 
            ORDER BY CASE 
                WHEN t.status = N'待审核' THEN 1 
                WHEN t.status = N'处理中' THEN 2 
                ELSE 3 
            END, t.created_at DESC
        """)
        
        tickets = [{
            "id": r[0], "student_name": str(r[1]).strip(), "room_number": str(r[2]).strip(), 
            "category": str(r[3]).strip(), "description": str(r[4]).strip() if r[4] else "暂无描述", "category_id": r[5], 
            "status": str(r[6]).strip(), "tech_name": str(r[7]).strip(), "student_id": str(r[8]).strip(),
            "created_time": r[9] if r[9] else "无记录", "completed_time": r[10] if r[10] else "未完工", "evaluated_time": r[11] if r[11] else "未结单"
        } for r in cursor.fetchall()]
        
        warnings = []
        try:
            cursor.execute("""
                SELECT 
                    ISNULL(b.building_name, N'全校公共区域') AS [building_name], 
                    ISNULL(ac.category_name, N'通用设备') AS [asset_name], 
                    COUNT(t.ticket_id) AS [fault_count],
                    ISNULL(ac.warning_threshold, 5) AS [warning_threshold]
                FROM Repair_Ticket t
                LEFT JOIN Asset_Category ac ON t.category_id = ac.category_id
                LEFT JOIN Student s ON t.student_id = s.student_id
                LEFT JOIN Room r ON s.room_id = r.room_id
                LEFT JOIN Building b ON r.building_id = b.building_id
                GROUP BY b.building_name, ac.category_name, ac.warning_threshold
                ORDER BY COUNT(t.ticket_id) DESC
            """)
            for r in cursor.fetchall():
                f_count = r[2] if r[2] else 0
                threshold = r[3] if r[3] else 5
                status_text = "严重超标" if f_count >= threshold else ("预警" if f_count >= (threshold - 1) else "正常")
                warnings.append({"building_name": str(r[0]).strip(), "asset_name": str(r[1]).strip(), "count": f_count, "status": status_text})
        except Exception as view_err:
            print("🚨 预警视图计算故障:", view_err)

        cursor.close()
        conn.close()
        return jsonify({"kpi": { "total_buildings": int(total_buildings), "check_in_rate": real_check_in_rate, "pending_count": int(pending_count), "facility_rate": float(facility_rate) }, "tickets": tickets, "warnings": warnings})
    except Exception as e:
        if 'cursor' in locals(): cursor.close()
        if 'conn' in locals(): conn.close()
        print("🚨 宿管大盘异常:", str(e))
        return jsonify({"code": 500, "message": f"后端异常: {str(e)}"}), 500

@app.route('/api/admin/rooms_matrix')
def api_admin_rooms_matrix():
    if session.get('role_id') != 2: return jsonify({"rooms": []})
    building_id = request.args.get('building_id') 
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        if not building_id or str(building_id).strip() == 'all':
            sql = """
                SELECT r.room_id, r.room_number, (SELECT COUNT(1) FROM Student s WHERE s.room_id = r.room_id) AS real_current_count, r.capacity,
                       ISNULL((SELECT TOP 1 name FROM Student WHERE room_id = r.room_id), N'暂无') AS leader,
                       (SELECT COUNT(1) FROM Repair_Ticket t WHERE t.student_id IN (SELECT student_id FROM Student WHERE room_id = r.room_id) AND t.status = N'已完成') AS history_faults, b.building_name
                FROM Room r JOIN Building b ON r.building_id = b.building_id
            """
            cursor.execute(sql)
        else:
            sql = """
                SELECT r.room_id, r.room_number, (SELECT COUNT(1) FROM Student s WHERE s.room_id = r.room_id) AS real_current_count, r.capacity,
                       ISNULL((SELECT TOP 1 name FROM Student WHERE room_id = r.room_id), N'暂无') AS leader,
                       (SELECT COUNT(1) FROM Repair_Ticket t WHERE t.student_id IN (SELECT student_id FROM Student WHERE room_id = r.room_id) AND t.status = N'已完成') AS history_faults, b.building_name
                FROM Room r JOIN Building b ON r.building_id = b.building_id WHERE r.building_id = ?
            """
            cursor.execute(sql, (int(building_id),))

        rooms = []
        for r in cursor.fetchall():
            r_num = f"{str(r[6]).strip()} - {str(r[1]).strip()}" if (not building_id or building_id == 'all') else str(r[1]).strip()
            rooms.append({"room_id": r[0], "room_number": r_num, "current_count": int(r[2]), "capacity": int(r[3]), "leader": str(r[4]).strip(), "history_faults": int(r[5])})
        cursor.close()
        conn.close()
        return jsonify({"rooms": rooms})
    except Exception as matrix_err:
        if 'cursor' in locals(): cursor.close()
        if 'conn' in locals(): conn.close()
        return jsonify({"rooms": [], "message": str(matrix_err)}), 500

@app.route('/api/admin/assign', methods=['POST'])
def api_admin_assign():
    if session.get('role_id') != 2: return jsonify({"code": 403, "message": "权限不足"}), 403
    ticket_id = request.form.get('ticket_id')
    category_id = request.form.get('category_id')
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("EXEC Pro_AutoAssignTicket ?, ?", (int(ticket_id), int(category_id)))
        conn.commit()
        cursor.execute("SELECT te.name, te.active_orders, te.status FROM Repair_Ticket t JOIN Technician te ON t.tech_id = te.tech_id WHERE t.ticket_id = ?", (ticket_id,))
        row = cursor.fetchone()
        if row is None: return jsonify({"code": 500, "message": "指派失败，未能关联到工匠！"}), 500
        return jsonify({"code": 200, "message": f"智能指派成功！已派给：{str(row[0]).strip()}，当前积压：{row[1]}单，状态：{str(row[2]).strip()}。"})
    except Exception as e:
        conn.rollback()
        return jsonify({"code": 500, "message": f"拒绝派单: {str(e)}"}), 500
    finally:
        cursor.close()
        conn.close()

@app.route('/api/admin/student_checkin', methods=['POST'])
def api_admin_student_checkin():
    if session.get('role_id') != 2: return jsonify({"code": 403, "message": "权限不足"})
    room_id = request.form.get('room_id') 
    student_id = request.form.get('student_id')
    name = request.form.get('name')
    gender = request.form.get('gender')
    phone = request.form.get('phone')
    
    if not room_id or not student_id or not name: return jsonify({"code": 400, "message": "关键入住字段缺失！"})
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT room_id FROM Student WHERE student_id = ?", (student_id,))
        if cursor.fetchone(): return jsonify({"code": 400, "message": "该学号已入住在册，无法重复登记！"})
            
        cursor.execute("SELECT capacity, room_number FROM Room WHERE room_id = ?", (int(room_id),))
        room_row = cursor.fetchone()
        capacity = int(room_row[0])
        room_number = str(room_row[1]).strip()
        
        cursor.execute("SELECT COUNT(1) FROM Student WHERE room_id = ?", (int(room_id),))
        real_count = int(cursor.fetchone()[0])
        if real_count >= capacity: return jsonify({"code": 400, "message": f"床位锁定失败：{room_number}房间实际已满员！"})
            
        cursor.execute("SELECT user_id FROM User_Account WHERE user_id = ?", (student_id,))
        if not cursor.fetchone():
            cursor.execute("INSERT INTO User_Account (user_id, password_hash, role_id, username) VALUES (?, '123456', 1, ?)", (student_id, name))
        
        cursor.execute("INSERT INTO Student (student_id, name, gender, phone, room_id) VALUES (?, ?, ?, ?, ?)", (student_id, name, gender, phone, int(room_id)))
        cursor.execute("UPDATE Room SET current_count = ? WHERE room_id = ?", (real_count + 1, int(room_id)))
        
        conn.commit()
        return jsonify({"code": 200, "message": f"🎉 学生【{name}】成功登记入驻 {room_number} 房间！初始密码统一为 123456。"})
    except Exception as e:
        conn.rollback()
        return jsonify({"code": 500, "message": f"入住失败: {str(e)}"}), 500
    finally:
        cursor.close()
        conn.close()

@app.route('/api/admin/student_checkout', methods=['POST'])
def api_student_checkout():
    if session.get('role_id') != 2: return jsonify({"code": 403, "message": "权限不足"}), 403
    student_id = request.form.get('student_id')
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT room_id, name FROM Student WHERE student_id = ?", (student_id,))
        student_info = cursor.fetchone()
        if not student_info: return jsonify({"code": 404, "message": "注销失败：未查到该 student 档案！"})
        room_id = student_info[0]
        s_name = student_info[1]
        
        cursor.execute("DELETE FROM Student WHERE student_id = ?", (student_id,))
        cursor.execute("DELETE FROM User_Account WHERE user_id = ?", (student_id,))
        if room_id:
            cursor.execute("UPDATE Room SET current_count = (SELECT COUNT(1) FROM Student WHERE room_id = ?) WHERE room_id = ?", (int(room_id), int(room_id)))
            
        conn.commit()
        return jsonify({"code": 200, "message": f"✅ 学生【s_name】退宿退学注销完成，床位已完美释放。"})
    except Exception as e:
        conn.rollback()
        return jsonify({"code": 500, "message": str(e)}), 500
    finally:
        cursor.close()
        conn.close()


# 5. 学生端 API 接口组
@app.route('/api/student/categories')
def api_get_categories():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT category_id, category_name FROM Asset_Category")
    categories = [{"id": int(r[0]), "name": str(r[1]).strip()} for r in cursor.fetchall()]
    cursor.close()
    conn.close()
    return jsonify({"categories": categories})

@app.route('/api/student/tickets')
def api_get_student_tickets():
    if session.get('role_id') != 1: return jsonify({"code": 403, "message": "权限不足"}), 403
    student_id = session.get('user_id')
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 🌟 核心过滤点：我们通过说明文本中是否打上 [隐藏标记] / [取消标记] 来进行完美软删除过滤，绝不修改非法的 status 字段
    cursor.execute("""
        SELECT t.ticket_id, ISNULL(c.category_name, N'通用报修') AS category_name, t.description, t.status, 
               CASE WHEN CAST(t.comment AS NVARCHAR(10)) = N'暂无评语' THEN 0 ELSE t.rating END AS rating, 
               ISNULL(t.comment, N'暂无评语') AS comment, CONVERT(VARCHAR(16), t.created_at, 120) AS created_time,
               CONVERT(VARCHAR(16), t.completed_at, 120) AS completed_time, CONVERT(VARCHAR(16), t.evaluated_at, 120) AS evaluated_time
        FROM Repair_Ticket t 
        LEFT JOIN Asset_Category c ON t.category_id = c.category_id 
        WHERE t.student_id = ? 
          AND t.description NOT LIKE N'%[已取消]%'
          AND t.description NOT LIKE N'%[已隐藏]%'
        ORDER BY t.created_at DESC
    """, (student_id,))
    tickets = [{"id": r[0], "category": str(r[1]).strip(), "description": str(r[2]).strip(), "status": str(r[3]).strip(), "rating": r[4] if r[4] else 5, "comment": str(r[5]).strip(), "created_time": r[6] if r[6] else "老数据", "completed_time": r[7] if r[7] else "流转中...", "evaluated_time": r[8] if r[8] else "尚未评价"} for r in cursor.fetchall()]
    cursor.close()
    conn.close()
    return jsonify({"tickets": tickets})

@app.route('/api/student/evaluate', methods=['POST'])
def api_student_evaluate():
    if session.get('role_id') != 1: return jsonify({"code": 403, "message": "权限不足"}), 403
    ticket_id = request.form.get('ticket_id')
    rating = request.form.get('rating')
    comment = request.form.get('comment')
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE Repair_Ticket SET rating = ?, comment = ?, status = N'已完成', evaluated_at = GETDATE() WHERE ticket_id = ?", (rating, comment, ticket_id))
        conn.commit()
        return jsonify({"code": 200, "message": "评价成功，该工单已正式归档结单！"})
    except Exception as e:
        conn.rollback()
        return jsonify({"code": 500, "message": str(e)}), 500
    finally:
        cursor.close()
        conn.close()

@app.route('/api/student/report', methods=['POST'])
def api_student_report():
    if session.get('role_id') != 1: return jsonify({"code": 403, "message": "权限不足"}), 403
    student_id = session.get('user_id')
    category_id = request.form.get('category_id')
    description = request.form.get('description')
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO Repair_Ticket (student_id, category_id, description, status, created_at) VALUES (?, ?, ?, N'待审核', GETDATE())", (student_id, category_id, description))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"code": 200, "message": "报修单提交成功！"})

@app.route('/api/student/buildings')
def api_get_buildings():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT building_id, building_name FROM Building")
    buildings = [{"id": r[0], "name": str(r[1]).strip()} for r in cursor.fetchall()]
    cursor.close()
    conn.close()
    return jsonify({"buildings": buildings})

@app.route('/api/student/rooms')
def api_get_rooms_by_building():
    building_id = request.args.get('building_id') 
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        sql = """
            SELECT r.room_id, r.room_number, 
                   (SELECT COUNT(1) FROM Student s WHERE s.room_id = r.room_id) AS real_current_count, 
                   r.capacity 
            FROM Room r 
            WHERE r.building_id = ?
        """
        cursor.execute(sql, (int(building_id),))
        rooms = [{"room_id": r[0], "room_number": str(r[1]).strip(), "current_count": int(r[2]), "capacity": int(r[3])} for r in cursor.fetchall()]
        return jsonify({"rooms": rooms})
    except Exception as e:
        return jsonify({"rooms": [], "message": str(e)}), 500
    finally:
        cursor.close()
        conn.close()

@app.route('/api/student/delete_ticket', methods=['POST'])
def api_student_delete_ticket():
    ticket_id = request.form.get('ticket_id')
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE Repair_Ticket SET description = CAST(description AS NVARCHAR(MAX)) + N' [已取消]' WHERE ticket_id = ?", (ticket_id,))
        conn.commit()
        return jsonify({"code": 200, "message": "工单已成功取消并撤回！"})
    except Exception as e:
        return jsonify({"code": 500, "message": str(e)}), 500
    finally:
        cursor.close()
        conn.close()

@app.route('/api/student/hide_history_ticket', methods=['POST'])
def api_student_hide_ticket():
    ticket_id = request.form.get('ticket_id')
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE Repair_Ticket SET description = CAST(description AS NVARCHAR(MAX)) + N' [已隐藏]' WHERE ticket_id = ?", (ticket_id,))
        conn.commit()
        return jsonify({"code": 200, "message": "该历史完工记录已被安全隐藏。"})
    except Exception as e:
        return jsonify({"code": 500, "message": str(e)}), 500
    finally:
        cursor.close()
        conn.close()

@app.route('/api/user/change_password', methods=['POST'])
def api_change_password():
    if 'user_id' not in session: return jsonify({"code": 401, "message": "登录已过期"}), 401
    user_id = session.get('user_id')
    old_password = request.form.get('old_password')
    new_password = request.form.get('new_password')
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT password_hash FROM User_Account WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    db_password = str(row[0]).strip() if (row and row[0]) else ""
    if not row or db_password != str(old_password).strip():
        cursor.close()
        conn.close()
        return jsonify({"code": 400, "message": "原密码输入错误！"}), 400
    cursor.execute("UPDATE User_Account SET password_hash = ? WHERE user_id = ?", (str(new_password).strip(), user_id))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"code": 200, "message": "密码修改成功！"})

if __name__ == '__main__':
    app.run(debug=True, port=5000)