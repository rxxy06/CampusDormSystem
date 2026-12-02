DELETE FROM Repair_Ticket;
        DELETE FROM Tech_Skill;
        DELETE FROM Student;
        DELETE FROM Technician;
        DELETE FROM User_Account;
        DELETE FROM Room;
        DELETE FROM Building;
        DELETE FROM Asset_Category;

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

SELECT building_id FROM Building WHERE building_name LIKE '%北苑3号楼%'
SELECT building_id FROM Building WHERE building_name LIKE '%南苑5号楼%'
SELECT building_id FROM Building WHERE building_name LIKE '%北苑1号楼%'
SELECT building_id FROM Building WHERE building_name LIKE '%北苑2号楼%'
SELECT building_id FROM Building WHERE building_name LIKE '%南苑3号楼%'
SELECT building_id FROM Building WHERE building_name LIKE '%南苑4号楼%'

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

INSERT INTO Asset_Category (category_name, expected_life, warning_threshold)
VALUES
('空调故障', 60, 10),
('网络断连', 24, 5),
('水管漏水', 120, 8),
('灯具损坏', 36, 6),
('电路跳闸', 80, 9),
('门锁故障', 48, 7),
('生活用具破损', 100, 12)

INSERT INTO User_Account (user_id, username, password_hash, role_id) VALUES (?, ?, ?, ?)

SELECT room_id FROM Room WHERE room_number = ? AND building_id = ?

INSERT INTO Student (student_id, name, gender, phone, room_id) VALUES (?, ?, ?, ?, ?)

INSERT INTO Technician (name, phone, status, active_orders, avg_rating) VALUES (?, ?, ?, ?, ?)

SELECT tech_id FROM Technician WHERE name = ?
SELECT category_id FROM Asset_Category WHERE category_name = ?

INSERT INTO Tech_Skill (tech_id, category_id) VALUES (?, ?)
