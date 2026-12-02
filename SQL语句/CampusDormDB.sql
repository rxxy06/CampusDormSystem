CREATE DATABASE CampusDormDB;
GO
USE CampusDormDB;
GO

-- =========================================================
-- 📁 1. 物理表结构创建 (遵循外键依赖拓扑顺序)
-- =========================================================

-- (1) 楼宇表
CREATE TABLE Building (
    building_id INT IDENTITY(1,1) PRIMARY KEY,
    building_name NVARCHAR(50) NOT NULL,
    location NVARCHAR(100) NOT NULL,
    floor_count INT NOT NULL
);

-- (2) 房间表
CREATE TABLE Room (
    room_id INT IDENTITY(1,1) PRIMARY KEY,
    room_number NVARCHAR(20) NOT NULL,
    building_id INT NOT NULL,
    capacity INT NOT NULL DEFAULT 4,
    current_count INT NOT NULL DEFAULT 0,
    CONSTRAINT FK_Room_Building FOREIGN KEY (building_id) REFERENCES Building(building_id) ON DELETE CASCADE
);

-- (3) 学生表
CREATE TABLE Student (
    student_id NVARCHAR(50) PRIMARY KEY, -- 学号作为主键
    name NVARCHAR(50) NOT NULL,
    gender NVARCHAR(10) NOT NULL CHECK (gender IN (N'男', N'女')),
    phone NVARCHAR(20) NULL,
    room_id INT NULL,
    CONSTRAINT FK_Student_Room FOREIGN KEY (room_id) REFERENCES Room(room_id) ON DELETE SET NULL
);

-- (4) 用户凭证表 (安全中心：集中管理三端登录，消除冗余)
CREATE TABLE User_Account (
    user_id NVARCHAR(50) PRIMARY KEY, -- 对应学号或工号
    username NVARCHAR(50) NOT NULL,
    password_hash NVARCHAR(255) NOT NULL, -- 存储 werkzeug 加盐哈希密文
    role_id INT NOT NULL CHECK (role_id IN (1, 2, 3)) -- 1:学生, 2:宿管, 3:维修工
);

-- (5) 维修工表
CREATE TABLE Technician (
    tech_id INT IDENTITY(1,1) PRIMARY KEY,
    tech_code NVARCHAR(50) NOT NULL, -- 对应 User_Account 的 user_id
    name NVARCHAR(50) NOT NULL,
    gender NVARCHAR(10) NOT NULL CHECK (gender IN (N'男', N'女')),
    phone NVARCHAR(20) NULL
);

-- (6) 资产故障分类表
CREATE TABLE Asset_Category (
    category_id INT IDENTITY(1,1) PRIMARY KEY,
    category_name NVARCHAR(50) NOT NULL,
    expected_life INT NOT NULL,       -- 预期寿命（月）
    warning_threshold INT NOT NULL    -- 报警阈值（故障次数）
);

-- (7) 报修工单主表 (业务状态机 + 三节点物理时间轴)
CREATE TABLE Repair_Ticket (
    ticket_id INT IDENTITY(1,1) PRIMARY KEY,
    student_id NVARCHAR(50) NULL, -- 设为 NULL 允许学生级联隐藏，保持后勤流水不炸
    category_id INT NOT NULL,
    tech_id INT NULL,
    description NVARCHAR(MAX) NOT NULL,
    status NVARCHAR(20) NOT NULL DEFAULT N'待审核' CHECK (status IN (N'待审核', N'处理中', N'已完成')),
    rating INT NULL CHECK (rating BETWEEN 1 AND 5),
    comment NVARCHAR(MAX) NULL,
    created_at DATETIME NOT NULL DEFAULT GETDATE(), -- 节点1：学生提报时间轴
    completed_at DATETIME NULL,                    -- 节点2：工人完工时间轴
    evaluated_at DATETIME NULL,                    -- 节点3：最终评价结单时间轴
    CONSTRAINT FK_Ticket_Student FOREIGN KEY (student_id) REFERENCES Student(student_id) ON DELETE SET NULL,
    CONSTRAINT FK_Ticket_Category FOREIGN KEY (category_id) REFERENCES Asset_Category(category_id),
    CONSTRAINT FK_Ticket_Tech FOREIGN KEY (tech_id) REFERENCES Technician(tech_id)
);

-- (8) 技工技能关联纽带表 (将多对多拆解为标准 1:N 达到 3NF)
CREATE TABLE Tech_Skill (
    tech_id INT NOT NULL,
    category_id INT NOT NULL,
    CONSTRAINT PK_Tech_Skill PRIMARY KEY (tech_id, category_id),
    CONSTRAINT FK_Skill_Tech FOREIGN KEY (tech_id) REFERENCES Technician(tech_id) ON DELETE CASCADE,
    CONSTRAINT FK_Skill_Category FOREIGN KEY (category_id) REFERENCES Asset_Category(category_id) ON DELETE CASCADE
);
GO

-- =========================================================
-- 📁 2. 高光智能数据视图设计 (喂饱宿管端统计大屏)
-- =========================================================

-- 视图 (一)：资产寿命与报修频次热力预警视图
CREATE VIEW V_Asset_Warning AS
SELECT 
    b.building_name,
    ac.category_name,
    COUNT(t.ticket_id) AS fault_count,
    ac.warning_threshold,
    CASE 
        WHEN COUNT(t.ticket_id) >= ac.warning_threshold THEN N'🔴 极高危高频故障（触发呼吸灯）'
        ELSE N'🟢 状态正常'
    END AS alert_level
FROM Repair_Ticket t
JOIN Student s ON t.student_id = s.student_id
JOIN Room r ON s.room_id = r.room_id
JOIN Building b ON r.building_id = b.building_id
JOIN Asset_Category ac ON t.category_id = ac.category_id
GROUP BY b.building_name, ac.category_name, ac.warning_threshold;
GO

-- =========================================================
-- 📁 3. 核心流转：🤖 智能多维权重派单存储过程
-- =========================================================
CREATE PROCEDURE Pro_AutoAssignTicket
    @TicketID INT,
    @CategoryID INT
AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @TargetTechID INT;

    -- 通过 CTE 运算，优先筛选具备该项技能（Tech_Skill）、身上正在进行的单子最少、且历史评分最高的工匠
    ;WITH TechScore_CTE AS (
        SELECT 
            t.tech_id,
            (SELECT COUNT(1) FROM Repair_Ticket r WHERE r.tech_id = t.tech_id AND r.status IN (N'待审核', N'处理中')) AS active_ticket_count,
            ISNULL((SELECT AVG(CAST(rating AS FLOAT)) FROM Repair_Ticket r WHERE r.tech_id = t.tech_id AND r.rating IS NOT NULL), 5.0) AS avg_rating
        FROM Technician t
        INNER JOIN Tech_Skill ts ON t.tech_id = ts.tech_id
        WHERE ts.category_id = @CategoryID
    )
    SELECT TOP 1 @TargetTechID = tech_id
    FROM TechScore_CTE
    ORDER BY 
        active_ticket_count ASC,  -- 权重1：优先派给身上单子最少的人
        avg_rating DESC,          -- 权重2：工单数一样时，优先派给评分最高的人
        tech_id ASC;

    -- 兜底拦截：如果没有任何在册技工掌握这一项技能，随机抓取全库单子最少且分高的人保底，防止系统卡死
    IF @TargetTechID IS NULL
    BEGIN
        ;WITH AllTech_CTE AS (
            SELECT 
                tech_id,
                (SELECT COUNT(1) FROM Repair_Ticket r WHERE r.tech_id = t.tech_id AND r.status IN (N'待审核', N'处理中')) AS active_ticket_count,
                ISNULL((SELECT AVG(CAST(rating AS FLOAT)) FROM Repair_Ticket r WHERE r.tech_id = t.tech_id AND r.rating IS NOT NULL), 5.0) AS avg_rating
            FROM Technician t
        )
        SELECT TOP 1 @TargetTechID = tech_id FROM AllTech_CTE ORDER BY active_ticket_count ASC, avg_rating DESC;
    END

    -- 执行物理状态机流转原子更新
    IF @TargetTechID IS NOT NULL
    BEGIN
        UPDATE Repair_Ticket
        SET tech_id = @TargetTechID,
            status = N'处理中'
        WHERE ticket_id = @TicketID;
    END
END;
GO