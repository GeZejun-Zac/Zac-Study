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
 DROP TABLE department;
 DROP TABLE employee;

 SELECT * FROM employee;

CREATE INDEX index_dname ON Department (d_name);

CREATE INDEX index_name ON employee (NAME); 
CREATE INDEX index_name2 ON employee (NAME(2)); 
EXPLAIN SELECT * FROM employee WHERE NAME ='张%'; 
EXPLAIN SELECT * FROM employee USE INDEX FOR JOIN(index_name2) WHERE NAME =' 
张%'; 

CREATE FULLTEXT INDEX fullindex_name ON employee (NAME);

CREATE INDEX index_ageaddress ON employee (age,address); 

ALTER TABLE employee ADD UNIQUE INDEX index_id(id ASC); 

SHOW INDEX FROM employee; 
SHOW INDEX FROM Department; 

DROP INDEX index_dname ON Department ; 

DROP INDEX index_name ON employee ; 

CREATE VIEW employee_view(id,NAME,sex,address) 
AS 
SELECT id,NAME,sex,address FROM employee WHERE age>20 
WITH LOCAL CHECK OPTION; 

DESC employee_view; 
SHOW CREATE VIEW employee_view; 

SELECT * FROM employee_view; 

ALTER VIEW employee_view(id,NAME,sex,address) 
AS 
SELECT id,NAME,sex,address FROM employee WHERE age<20 
WITH LOCAL CHECK OPTION; 

UPDATE employee SET sex='女' WHERE id=3; 

DROP VIEW employee_view; 

CREATE VIEW employee_view 
AS 
SELECT A.id,A.NAME,A.sex,A.address,B.d_name 
FROM employee A LEFT JOIN Department B ON A.d_id=B.d_id 
WHERE A.address LIKE '北京%'; 

CREATE VIEW employee_view3(员工号,姓名,性别,家庭住址,部门名) 
AS 
SELECT A.id,A.NAME,A.sex,A.address,B.d_name 
FROM employee A LEFT JOIN Department B ON A.d_id=B.d_id 
WHERE A.address LIKE '北京%';
