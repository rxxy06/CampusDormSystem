import pyodbc
from werkzeug.security import generate_password_hash

def init_mock_data():
    conn = None
    cursor = None
    try:
        conn = pyodbc.connect(
            'DRIVER={ODBC Driver 17 for SQL Server};'
            'SERVER=tcp: 172.20.10.9,1433;'
            'DATABASE=CampusDormDB;'
            'UID=sa;'
            'PWD=123456;'
            'Connection Timeout=10;'
        )
        cursor = conn.cursor()
        print("数据库连接成功")

        print("1. 正在清理旧零散测试流水...")
        cursor.execute("""
            DELETE FROM Repair_Ticket;
            DELETE FROM Tech_Skill;
            DELETE FROM Student;
            DELETE FROM Technician;
            DELETE FROM User_Account;
            DELETE FROM Room;
            DELETE FROM Building;
            DELETE FROM Asset_Category;
        """)
        conn.commit()

        print("2. 正在注入校园基础架构数据（楼宇、房间、资产分类）...")
        # 楼栋规划：北苑男生楼，南苑女生楼
        # ========== 原有2栋 + 新增2男2女共6栋宿舍楼 ==========
        cursor.execute("""
        INSERT INTO Building (building_name, location, floor_count)
        VALUES
        ('北苑3号楼(男生宿舍)', '校区北侧（男生专属楼栋）', 6),
        ('南苑5号楼(女生宿舍)', '校区南侧（女生专属楼栋）', 6),
        -- 新增男生楼栋
        ('北苑1号楼(男生宿舍)', '校区北侧（男生专属楼栋）', 6),
        ('北苑2号楼(男生宿舍)', '校区北侧（男生专属楼栋）', 6),
        -- 新增女生楼栋
        ('南苑3号楼(女生宿舍)', '校区南侧（女生专属楼栋）', 6),
        ('南苑4号楼(女生宿舍)', '校区南侧（女生专属楼栋）', 6)
        """)
        conn.commit()

        # 获取原有楼栋ID
        cursor.execute("SELECT building_id FROM Building WHERE building_name LIKE '%北苑3号楼%'")
        beiyuan3_id = cursor.fetchone()[0]
        cursor.execute("SELECT building_id FROM Building WHERE building_name LIKE '%南苑5号楼%'")
        nanyuan5_id = cursor.fetchone()[0]

        # ========== 获取新增四栋楼宇ID ==========
        cursor.execute("SELECT building_id FROM Building WHERE building_name LIKE '%北苑1号楼%'")
        beiyuan1_id = cursor.fetchone()[0]
        cursor.execute("SELECT building_id FROM Building WHERE building_name LIKE '%北苑2号楼%'")
        beiyuan2_id = cursor.fetchone()[0]
        cursor.execute("SELECT building_id FROM Building WHERE building_name LIKE '%南苑3号楼%'")
        nanyuan3_id = cursor.fetchone()[0]
        cursor.execute("SELECT building_id FROM Building WHERE building_name LIKE '%南苑4号楼%'")
        nanyuan4_id = cursor.fetchone()[0]

        print(f"""获取到所有楼宇ID:
北苑1号楼={beiyuan1_id}, 北苑2号楼={beiyuan2_id}, 北苑3号楼={beiyuan3_id}
南苑3号楼={nanyuan3_id}, 南苑4号楼={nanyuan4_id}, 南苑5号楼={nanyuan5_id}""")

        # 原有男生两间宿舍、女生两间宿舍，每间4人
        cursor.execute("""
        INSERT INTO Room (room_number, building_id, capacity, current_count)
        VALUES
        ('302', ?, 4, 4),
        ('303', ?, 4, 4),
        ('501', ?, 4, 4),
        ('502', ?, 4, 4),
        -- 新增北苑1号楼宿舍
        ('302', ?, 4, 4),
        ('303', ?, 4, 4),
        -- 新增北苑2号楼宿舍
        ('302', ?, 4, 4),
        ('303', ?, 4, 4),
        -- 新增南苑3号楼宿舍
        ('302', ?, 4, 4),
        ('303', ?, 4, 4),
        -- 新增南苑4号楼宿舍
        ('302', ?, 4, 4),
        ('303', ?, 4, 4)
        """, (
            beiyuan3_id, beiyuan3_id,
            nanyuan5_id, nanyuan5_id,
            beiyuan1_id, beiyuan1_id,
            beiyuan2_id, beiyuan2_id,
            nanyuan3_id, nanyuan3_id,
            nanyuan4_id, nanyuan4_id
        ))

        # ========== 报修原因，共7类 ==========
        cursor.execute("""
        INSERT INTO Asset_Category (category_name, expected_life, warning_threshold)
        VALUES
        ('空调故障', 60, 10),
        ('网络断连', 24, 5),
        ('水管漏水', 120, 8),
        ('灯具损坏', 36, 6),
        ('电路跳闸', 80, 9),
        ('门锁故障', 48, 7),
        ('生活用具破损', 100, 12)
        """)
        conn.commit()

        print("3. 批量生成加盐哈希密码密文...")
        default_hash = generate_password_hash('123456')

        # 16名学生账号（8男8女）+ 新增1男1女，合计18人
        student_account_list = [
            # 男生8人
            ("20260001", "张力", default_hash, 1),
            ("20260002", "王禧陆", default_hash, 1),
            ("20260003", "孙凯", default_hash, 1),
            ("20260004", "吴佳一", default_hash, 1),
            ("20260005", "李正中", default_hash, 1),
            ("20260006", "褚绪", default_hash, 1),
            ("20260007", "蒋栋旭", default_hash, 1),
            ("20260008", "刘昊宇", default_hash, 1),
            # 女生8人
            ("20260009", "刘嘉", default_hash, 1),
            ("20260010", "赵昱", default_hash, 1),
            ("20260011", "陆艳婷", default_hash, 1),
            ("20260012", "何俞微", default_hash, 1),
            ("20260013", "龚志玲", default_hash, 1),
            ("20260014", "邓云芳", default_hash, 1),
            ("20260015", "李熔熔", default_hash, 1),
            ("20260016", "马雪谦", default_hash, 1),
            # ============ 1名男生、1名女生 ============
            ("20260017", "陈宇辰", default_hash, 1),
            ("20260018", "苏欣瑶", default_hash, 1),
        ]
        for uid, uname, pwd, rid in student_account_list:
            cursor.execute(
                "INSERT INTO User_Account (user_id, username, password_hash, role_id) VALUES (?, ?, ?, ?)",
                (uid, uname, pwd, rid)
            )
        # 宿管账号
        cursor.execute("INSERT INTO User_Account (user_id, username, password_hash, role_id) VALUES (?, ?, ?, ?)",
                      ('admin01', '王冬梅', default_hash, 2))
        cursor.execute("INSERT INTO User_Account (user_id, username, password_hash, role_id) VALUES (?, ?, ?, ?)",
                      ('admin02', '孙雪', default_hash, 2))

        # 维修工账号
        cursor.execute("INSERT INTO User_Account (user_id, username, password_hash, role_id) VALUES (?, ?, ?, ?)",
                       ('tech01', '刘景诚', default_hash, 3))
        cursor.execute("INSERT INTO User_Account (user_id, username, password_hash, role_id) VALUES (?, ?, ?, ?)",
                       ('tech02', '陈秉安', default_hash, 3))
        cursor.execute("INSERT INTO User_Account (user_id, username, password_hash, role_id) VALUES (?, ?, ?, ?)",
                       ('tech03', '杨守朴', default_hash, 3))
        cursor.execute("INSERT INTO User_Account (user_id, username, password_hash, role_id) VALUES (?, ?, ?, ?)",
                       ('tech04', '周承毅', default_hash, 3))
        cursor.execute("INSERT INTO User_Account (user_id, username, password_hash, role_id) VALUES (?, ?, ?, ?)",
                       ('tech05', '吴崇谨', default_hash, 3))
        conn.commit()

        # 获取原有4间宿舍ID
        cursor.execute("SELECT room_id FROM Room WHERE room_number = ? AND building_id = ?", ('302', beiyuan3_id))
        room_302_id = cursor.fetchone()[0]
        cursor.execute("SELECT room_id FROM Room WHERE room_number = ? AND building_id = ?", ('303', beiyuan3_id))
        room_303_id = cursor.fetchone()[0]
        cursor.execute("SELECT room_id FROM Room WHERE room_number = ? AND building_id = ?", ('501', nanyuan5_id))
        room_501_id = cursor.fetchone()[0]
        cursor.execute("SELECT room_id FROM Room WHERE room_number = ? AND building_id = ?", ('502', nanyuan5_id))
        room_502_id = cursor.fetchone()[0]

        # 新增宿舍ID：北苑1号楼302、南苑3号楼302
        cursor.execute("SELECT room_id FROM Room WHERE room_number = ? AND building_id = ?", ('302', beiyuan1_id))
        new_boy_room_id = cursor.fetchone()[0]
        cursor.execute("SELECT room_id FROM Room WHERE room_number = ? AND building_id = ?", ('302', nanyuan3_id))
        new_girl_room_id = cursor.fetchone()[0]

        print("4. 按性别分配宿舍：男生住北苑、女生住南苑，同宿舍性别统一")
        student_info_list = [
            # ========== 男生区 北苑3号楼 ==========
            # 302男生宿舍 4人
            ("20260001", "张力", "男", "13809274538", room_302_id),
            ("20260002", "王禧陆", "男", "19013502324", room_302_id),
            ("20260003", "孙凯", "男", "13837582796", room_302_id),
            ("20260004", "吴佳一", "男", "13889017049", room_302_id),
            # 303男生宿舍 4人
            ("20260005", "李正中", "男", "19530212230", room_303_id),
            ("20260006", "褚绪", "男", "19545730796", room_303_id),
            ("20260007", "蒋栋旭", "男", "13857632234", room_303_id),
            ("20260008", "刘昊宇", "男", "19547852036", room_303_id),

            # ========== 女生区 南苑5号楼 ==========
            # 501女生宿舍 4人
            ("20260009", "刘嘉", "女", "19088697854", room_501_id),
            ("20260010", "赵昱", "女", "19027630763", room_501_id),
            ("20260011", "陆艳婷", "女", "13811675897", room_501_id),
            ("20260012", "何俞微", "女", "13807842316", room_501_id),
            # 502女生宿舍 4人
            ("20260013", "龚志玲", "女", "13921700721", room_502_id),
            ("20260014", "邓云芳", "女", "13925601137", room_502_id),
            ("20260015", "李熔熔", "女", "13407962705", room_502_id),
            ("20260016", "马雪谦", "女", "13389012477", room_502_id),

            # ============ 新增一男一女信息 ============
            ("20260017", "陈宇辰", "男", "13755618890", new_boy_room_id),
            ("20260018", "苏欣瑶", "女", "13699827766", new_girl_room_id),
        ]
        for sid, name, gender, phone, rid in student_info_list:
            cursor.execute(
                "INSERT INTO Student (student_id, name, gender, phone, room_id) VALUES (?, ?, ?, ?, ?)",
                (sid, name, gender, phone, rid)
            )

        # 维修工信息
        cursor.execute("INSERT INTO Technician (name, phone, status, active_orders, avg_rating) VALUES (?, ?, ?, ?, ?)",
                       ('刘景诚', '13960314763', '空闲', 0, 5.00))
        cursor.execute("INSERT INTO Technician (name, phone, status, active_orders, avg_rating) VALUES (?, ?, ?, ?, ?)",
                       ('陈秉安', '18907251046', '空闲', 0, 5.00))
        cursor.execute("INSERT INTO Technician (name, phone, status, active_orders, avg_rating) VALUES (?, ?, ?, ?, ?)",
                       ('杨守朴', '18371314760', '空闲', 0, 5.00))
        cursor.execute("INSERT INTO Technician (name, phone, status, active_orders, avg_rating) VALUES (?, ?, ?, ?, ?)",
                       ('周承毅', '13596315637', '空闲', 0, 5.00))
        cursor.execute("INSERT INTO Technician (name, phone, status, active_orders, avg_rating) VALUES (?, ?, ?, ?, ?)",
                       ('吴崇谨', '19760325767', '空闲', 0, 5.00))
        conn.commit()

        # ============ 先一次性取出所有维修工ID，方便批量分配 ============
        tech_map = {}
        tech_names = ["刘景诚", "陈秉安", "杨守朴", "周承毅", "吴崇谨"]
        for name in tech_names:
            cursor.execute("SELECT tech_id FROM Technician WHERE name = ?", (name,))
            tech_map[name] = cursor.fetchone()[0]

        # ============ 取出所有报修分类ID ============
        cate_map = {}
        cate_names = [
            "空调故障", "网络断连", "水管漏水",
            "灯具损坏", "电路跳闸", "门锁故障", "生活用具破损"
        ]
        for cname in cate_names:
            cursor.execute("SELECT category_id FROM Asset_Category WHERE category_name = ?", (cname,))
            cate_map[cname] = cursor.fetchone()[0]

        # ==================== 配置：每个维修类别分配3位师傅 ====================
        category_tech_assign = {
            "空调故障":        ["刘景诚", "陈秉安", "杨守朴"],
            "网络断连":        ["陈秉安", "刘景诚", "周承毅"],
            "水管漏水":        ["杨守朴", "刘景诚", "吴崇谨"],
            "灯具损坏":        ["周承毅", "陈秉安", "杨守朴"],
            "电路跳闸":        ["周承毅", "杨守朴", "吴崇谨"],
            "门锁故障":        ["吴崇谨", "周承毅", "陈秉安"],
            "生活用具破损":    ["吴崇谨", "刘景诚", "周承毅"]
        }

        # 批量插入技能关联 Tech_Skill
        for cate_name, tech_name_list in category_tech_assign.items():
            cid = cate_map[cate_name]
            for tname in tech_name_list:
                tid = tech_map[tname]
                cursor.execute(
                    "INSERT INTO Tech_Skill (tech_id, category_id) VALUES (?, ?)",
                    (tid, cid)
                )
        conn.commit()

        print("✅ 数据初始化完成：")
        print("楼栋清单：北苑1、2、3号楼(男生)，南苑3、4、5号楼(女生)，楼栋性别隔离、同宿舍单一性别")
        print("原有16名学生 + 新增1男1女，总计18名学生，男女各9人")
        print("规则更新：每一类报修维修类别均绑定3名维修师傅，支持多人接单")

    except pyodbc.OperationalError as e:
        print(f"数据库连接失败：{e}")
        print("排查：1.是否机房内网 2.对方1433端口放行 3.SQL远程访问开启")
    except Exception as e:
        print(f"执行SQL出错：{e}")
        if conn:
            conn.rollback()
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

if __name__ == '__main__':
    init_mock_data()
