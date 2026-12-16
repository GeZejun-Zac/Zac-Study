CREATE DATABASE IF NOT EXISTS CompanyInfo; 
DROP DATABASE CompanyInfo;
 
USE CompanyInfo; 

CREATE TABLE department( 
d_id INT NOT NULL PRIMARY KEY, 
d_name VARCHAR(20) NOT NULL UNIQUE, 
`function` VARCHAR(20), 
address VARCHAR(50) 
); 
CREATE TABLE employee( 
id INT NOT NULL PRIMARY KEY, 
NAME VARCHAR(20) NOT NULL, 
sex ENUM('男','女') NOT NULL, 
age INT, 
d_id INT NOT NULL, 
salary FLOAT, 
address VARCHAR(50), 
CONSTRAINT employee_fk FOREIGN KEY(d_id) 
REFERENCES department(d_id) 
); 
#添加数据 
INSERT INTO department VALUES (1001,'人事部','人事管理','北京'); 
INSERT INTO department VALUES (1002,'科研部','研发产品','广州'); 
INSERT INTO department VALUES (1003,'生产部','产品生产','天津'); 
INSERT INTO department VALUES (1004,'销售部','产品销售','上海'); 
INSERT INTO employee VALUES 
(8001,'韩鹏','男',25,1002,9000,'北京市海淀区'), 
(8002,'张峰','男',26,1001,7500,'北京市昌平区'), 
(8003,'欧阳','男',20,1003,6000,'湖南省永州市'), 
(8004,'王武','男',30,1001,8000,'北京市顺义区'), 
(8005,'欧阳宝贝','女',21,1002,7000,'北京市昌平区'), 
(8006,'呼延','男',28,1003,6800,'天津市南开区'), 
(8007,'刘恒','男',40,1001,6800,'北京市顺义区'); 
# 信息查阅 
SELECT * FROM employee;
UPDATE department SET address='北京' WHERE d_id='1002'
UPDATE employee SET salary=8500 WHERE NAME='欧阳'
DELETE FROM employee WHERE NAME='刘恒'
SELECT * FROM employee;
SELECT id,NAME,sex,age,d_id,salary,address FROM employee LIMIT 3,2;
SELECT d_id,d_name,`function` FROM department;
SELECT * FROM employee
WHERE d_id=ANY(
SELECT d_id FROM Department
WHERE d_name IN('人事部','科研部'));
SELECT * FROM employee WHERE age BETWEEN 25 AND 30;
SELECT d_id,COUNT(id) FROM employee GROUP BY d_id;
SELECT d_id,MAX(salary) FROM employee GROUP BY d_id;
SELECT Department.d_id,d_name,`function`,Department.address,id,NAME,age,sex,
salary,employee.address
FROM Department LEFT JOIN employee ON employee.d_id=Department.d_id;
SELECT d_id,SUM(salary) FROM employee GROUP BY d_id;
SELECT * FROM employee ORDER BY salary DESC;
SELECT d_id FROM employee UNION SELECT d_id FROM Department;
SELECT NAME,age,address FROM employee WHERE address LIKE '北京%';
SELECT A.d_id,b.sex,COUNT(*) AS rs
 FROM Department A INNER JOIN employee B ON A.d_id=B.d_id
 GROUP BY A.d_id,b.sex;
SELECT A.id 员工号,A.name 姓名,A.sex 性别,B.d_name 部门名称,A.address 家庭地址
 FROM employee A LEFT JOIN Department B ON A.d_id=B.d_id
 