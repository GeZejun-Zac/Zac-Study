CREATE DATABASE db1;
CREATE DATABASE db2;
CREATE DATABASE JXGL;

USE JXGL;

CREATE TABLE student (
    学号 VARCHAR(20) PRIMARY KEY,
    姓名 VARCHAR(50),
    性别 ENUM('男','女'),
    出生日期 DATE,
    专业号 VARCHAR(10),
    班级编号 VARCHAR(20)
);

CREATE TABLE specialty (
    专业号 VARCHAR(10) PRIMARY KEY,
    专业名称 VARCHAR(50),
    学科门类 VARCHAR(50),
    国家编号 VARCHAR(20)
);

CREATE TABLE course (
    课程号 VARCHAR(20) PRIMARY KEY,
    课程名称 VARCHAR(100),
    学时 INT,
    学分 DECIMAL(3,1),
    开课学院 VARCHAR(50)
);

CREATE TABLE SC (
    学号 VARCHAR(20),
    课程号 VARCHAR(20),
    成绩 DECIMAL(4,1),
    PRIMARY KEY (学号, 课程号),
    FOREIGN KEY (学号) REFERENCES student(学号),
    FOREIGN KEY (课程号) REFERENCES course(课程号)
);

INSERT INTO student VALUES
(2023001, '张三', '男', '2002-05-15', 1001, 1),
(2023002, '李四', '女', '2003-02-20', 1002, 2),
(2023003, '王五', '男', '2002-11-08', 1001, 1),
(2023004, '赵六', '女', '2003-07-30', 1003, 3),
(2023005, '钱七', '男', '2002-09-12', 1004, 4),
(2023006, '孙八', '女', '2003-04-25', 1002, 2),
(2023007, '周九', '男', '2002-12-03', 1003, 3),
(2023008, '吴十', '女', '2003-08-18', 1004, 4);

INSERT INTO specialty VALUES 
(1001, '计算机科学与技术', '工学', '080901'),
(1002, '软件工程', '工学', '080902'),
(1003, '数据科学与大数据技术', '理学', '070101'),
(1004, '信息管理与信息系统', '管理学', '120102');

INSERT INTO course VALUES
(1, '数据库原理及应用', 64, 3, '计算机学院'),
(2, 'Java程序设计', 48, 2, '软件学院'),
(3, '数据结构', 56, 3, '计算机学院'),
(4, 'Python数据分析', 48, 2, '数据科学学院'),
(5, '管理学原理', 32, 2, '管理学院'),
(6, 'Web开发技术', 48, 2, '软件学院');

INSERT INTO sc VALUES
(2023001, 1, 85.5), (2023001, 2, 92.0), (2023001, 3, 88.5),
(2023002, 1, 78.0), (2023002, 4, 86.5), (2023002, 5, 91.0),
(2023003, 2, 84.5), (2023003, 3, 79.0), (2023003, 6, 87.5),
(2023004, 1, 93.5), (2023004, 4, 89.0), (2023004, 5, 82.5),
(2023005, 3, 76.5), (2023005, 5, 88.0), (2023005, 6, 84.5),
(2023006, 2, 90.5), (2023006, 4, 85.0), (2023006, 6, 92.5),
(2023007, 1, 81.0), (2023007, 3, 87.5), (2023007, 5, 83.0),
(2023008, 2, 89.5), (2023008, 4, 94.0), (2023008, 6, 79.5);

USE db1;
INSERT INTO test1 VALUES (1), (2), (3), (4), (5);

USE db2;
INSERT INTO test2 VALUES (10), (20), (30), (40), (50);


CREATE USER Testuser1@localhost IDENTIFIED BY '123456';

CREATE USER Testuser2@localhost; 
SELECT HOST, USER, authentication_string FROM mysql.user;

SET PASSWORD FOR ' Testuser2'@'localhost' = '000000';
ALTER USER ' Testuser2'@'localhost' IDENTIFIED BY '000000'

GRANT ALL ON *.* TO Testuser1@localhost WITH GRANT OPTION;
FLUSH PRIVILEGES;
SHOW GRANTS FOR 'Testuser1'@'localhost';

GRANT CREATE,DROP ON *.* TO Testuser2@localhost ;

CREATE TABLE jxgl.t1(id INT);
DROP TABLE jxgl.t1;

REVOKE ALL ON *.* FROM Testuser1@localhost,Testuser2@localhost;

DROP USER Testuser1@localhost,Testuser2@localhost;

ALTER USER ' root'@'localhost' IDENTIFIED BY '000000';

CREATE USER 'Testuser3'@'192.168.1.%' IDENTIFIED BY '123456';

CREATE ROLE role1,role2; 
GRANT ALL ON jxgl.* TO 'role1';
GRANT SELECT ON jxgl.student TO 'role1';
GRANT ALL ON db1.* TO 'role2';

SET GLOBAL activate_all_roles_on_login= ON;
CREATE USER Te1@'%' IDENTIFIED BY '123456';
CREATE USER Te2@'%' IDENTIFIED BY '123456';
CREATE USER Te3@'%' IDENTIFIED BY '123456';
GRANT 'role1' TO 'Te1','Te3';
GRANT 'role2' TO 'Te2';

REVOKE ALL ON *.* FROM role1;
REVOKE ALL ON *.* FROM role2;

DROP ROLE IF EXISTS 'role1';
DROP ROLE IF EXISTS 'role2';