--工人端接口
SELECT COUNT(*) FROM Repair_Ticket WHERE tech_id = ? AND status = '处理中'
SELECT COUNT(*) FROM Repair_Ticket WHERE tech_id = ? AND status = '已完成'
SELECT AVG(CAST(rating AS FLOAT)) FROM Repair_Ticket WHERE tech_id = ? AND rating IS NOT NULL AND rating > 0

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

--宿管端接口
SELECT COUNT(*) FROM Building
SELECT COUNT(*) FROM Repair_Ticket WHERE status = '待审核'
SELECT COUNT(*) FROM Asset_Category
SELECT COUNT(DISTINCT category_id) FROM Repair_Ticket WHERE status IN ('待审核', '处理中')
SELECT COUNT(1) FROM Student WHERE room_id IS NOT NULL
SELECT ISNULL(SUM(capacity), 0) FROM Room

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

SELECT r.room_id, r.room_number, (SELECT COUNT(1) FROM Student s WHERE s.room_id = r.room_id) AS real_current_count, r.capacity,
        ISNULL((SELECT TOP 1 name FROM Student WHERE room_id = r.room_id), N'暂无') AS leader,
        (SELECT COUNT(1) FROM Repair_Ticket t WHERE t.student_id IN (SELECT student_id FROM Student WHERE room_id = r.room_id) AND t.status = N'已完成') AS history_faults, b.building_name
 FROM Room r JOIN Building b ON r.building_id = b.building_id

SELECT r.room_id, r.room_number, (SELECT COUNT(1) FROM Student s WHERE s.room_id = r.room_id) AS real_current_count, r.capacity,
        ISNULL((SELECT TOP 1 name FROM Student WHERE room_id = r.room_id), N'暂无') AS leader,
        (SELECT COUNT(1) FROM Repair_Ticket t WHERE t.student_id IN (SELECT student_id FROM Student WHERE room_id = r.room_id) AND t.status = N'已完成') AS history_faults, b.building_name
FROM Room r JOIN Building b ON r.building_id = b.building_id WHERE r.building_id = ?

SELECT te.name, te.active_orders, te.status FROM Repair_Ticket t JOIN Technician te ON t.tech_id = te.tech_id WHERE t.ticket_id = ?
SELECT room_id FROM Student WHERE student_id = ?
SELECT capacity, room_number FROM Room WHERE room_id = ?
SELECT COUNT(1) FROM Student WHERE room_id = ?
SELECT user_id FROM User_Account WHERE user_id = ?
INSERT INTO User_Account (user_id, password_hash, role_id, username) VALUES (?, '123456', 1, ?)
INSERT INTO Student (student_id, name, gender, phone, room_id) VALUES (?, ?, ?, ?, ?)
UPDATE Room SET current_count = ? WHERE room_id = ?
SELECT room_id, name FROM Student WHERE student_id = ?
DELETE FROM Student WHERE student_id = ?
DELETE FROM User_Account WHERE user_id = ?
UPDATE Room SET current_count = (SELECT COUNT(1) FROM Student WHERE room_id = ?) WHERE room_id = ?

--学生端接口
SELECT category_id, category_name FROM Asset_Category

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

UPDATE Repair_Ticket SET rating = ?, comment = ?, status = N'已完成', evaluated_at = GETDATE() WHERE ticket_id = ?

INSERT INTO Repair_Ticket (student_id, category_id, description, status, created_at) VALUES (?, ?, ?, N'待审核', GETDATE())
SELECT building_id, building_name FROM Building

SELECT r.room_id, r.room_number, 
       (SELECT COUNT(1) FROM Student s WHERE s.room_id = r.room_id) AS real_current_count, 
        r.capacity 
FROM Room r 
WHERE r.building_id = ?

UPDATE Repair_Ticket SET description = CAST(description AS NVARCHAR(MAX)) + N' [已取消]' WHERE ticket_id = ?
UPDATE Repair_Ticket SET description = CAST(description AS NVARCHAR(MAX)) + N' [已隐藏]' WHERE ticket_id = ?
SELECT password_hash FROM User_Account WHERE user_id = ?
UPDATE User_Account SET password_hash = ? WHERE user_id = ?


