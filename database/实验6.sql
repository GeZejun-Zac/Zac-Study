CREATE DATABASE CompanyInfo;

USE CompanyInfo;

CREATE TABLE product ( 
id INT NOT NULL PRIMARY KEY ,
NAME VARCHAR(20) NOT NULL ,
`function` VARCHAR(50) ,
company VARCHAR(20) NOT NULL,
address VARCHAR(50)
);
CREATE TABLE operate ( 
op_id INT NOT NULL PRIMARY KEY AUTO_INCREMENT ,
op_name VARCHAR(200) NOT NULL ,
op_time DATETIME NOT NULL,
 op_desc VARCHAR(100)
);

CREATE TRIGGER Tproduct_bf_insert BEFORE INSERT
ON product FOR EACH ROW 
INSERT INTO operate(op_name, op_time, op_desc) VALUES(USER(),NOW(),'插入信息');

CREATE TRIGGER Tproduct_af_update AFTER UPDATE
ON product FOR EACH ROW 
INSERT INTO operate(op_name, op_time, op_desc) VALUES(USER(),NOW(),'修改信息');

CREATE TRIGGER Tproduct_af_del AFTER DELETE
ON product FOR EACH ROW 
INSERT INTO operate(op_name, op_time, op_desc) VALUES(USER(),NOW(),'删除信息');

INSERT INTO product(id,NAME,`function`,company,address) 
VALUES(1,'abc','治疗感冒', '北京 abc 制药厂','北京市昌平区');

UPDATE product SET address='北京市海淀区' WHERE id=1;

DELETE FROM product WHERE id=1;

SELECT * FROM operate ;

SHOW TRIGGERS;
SHOW CREATE TRIGGER Tproduct_af_update;
SELECT * FROM information_schema.triggers WHERE trigger_name='Tproduct_af_update';

DROP TRIGGER Tproduct_af_update;

DELIMITER $$
CREATE EVENT event1 
ON SCHEDULE EVERY 1 MINUTE 
 STARTS CURDATE() 
ON COMPLETION PRESERVE ENABLE COMMENT ''
DO 
BEGIN
INSERT INTO operate(op_name, op_time, op_desc) VALUES(CURRENT_USER(),NOW(),'分
钟事件添加');
END$$
DELIMITER ;


ALTER EVENT event1 DISABLE;
SELECT * FROM operate; 
ALTER EVENT event1 ENABLE;
SELECT * FROM operate; 

SHOW EVENTS;
SHOW CREATE EVENT event1;
SELECT * FROM information_schema.events WHERE event_name ='event1'


DROP EVENT event1

