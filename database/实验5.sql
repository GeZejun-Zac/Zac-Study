CREATE DATABASE supermarket;
USE supermarket;
DROP DATABASE supermarket;

CREATE TABLE Food(
foodid INT NOT NULL PRIMARY KEY AUTO_INCREMENT,
NAME VARCHAR(20) NOT NULL,
Company VARCHAR(30) NOT NULL,
Buying_price FLOAT,
Product_date DATE,
expiring_date DATE,
address VARCHAR(50)
);
CREATE TABLE sales(
Id INT PRIMARY KEY NOT NULL AUTO_INCREMENT COMMENT '自编号',
Foodid INT NOT NULL COMMENT '食品编号',
Price FLOAT NOT NULL COMMENT '价格',
Amount INT NOT NULL COMMENT '数量',
sale_date DATE NOT NULL COMMENT '销售日期'
);

INSERT INTO food(NAME,company,Buying_price,product_date,expiring_date,address) VALUES
 ('QQ 饼干','QQ 饼干厂',12,'2020-12-12','2021-12-11','北京'),
 ('MN 牛奶','MN 牛奶厂',5.5,'2021-6-1','2022-5-31','河北'),
 ('EE 果冻','EE 果冻厂',4.5,'2021-6-7','2021-12-6','北京'),
 ('FF 咖啡','FF 咖啡厂',20,'2019-11-01','2021-10-31','天津'),
 ('GG 奶糖','GG 食品厂',15,'2018-10-29','2021-10-28','广东'),
 ('GG 牛奶','GG 食品厂',4.5,'2019-10-25','2021-10-24','广东');

INSERT INTO sales(foodid,price,amount,sale_date) VALUES
 (1,15,1,NOW()),
 (1,15,3, NOW()),
 (3,5,4, NOW()),
 (3,4.8,100, NOW()),
 (4,30,2, NOW()),
 (5,16,10, NOW()),
 (6,6,20, NOW()),
 (3,5,31, NOW()),
 (6,5,12, NOW());
 
 DELIMITER $$
CREATE PROCEDURE Ged_Company_food
(
sccs VARCHAR(20)
)
READS SQL DATA
BEGIN
 SELECT foodid,NAME, Buying_price,product_date,expiring_date 
 FROM food WHERE company=sccs;
END$$
DELIMITER ;

DELIMITER $$
CREATE PROCEDURE Get_Sales
(
)
READS SQL DATA
BEGIN
 -- 销售总额
 -- SELECT * FROM sales ;
 SELECT ROUND(SUM(price*amount),2) AS 销售额 FROM sales 
 WHERE DATE(sale_date) = DATE( NOW());
 -- 当天销售额
 SELECT a.foodid,a.xse,food.name
 FROM 
 (
 SELECT foodid,ROUND(SUM(price*amount),2) AS xse FROM sales 
 WHERE DATE(sale_date) = DATE( NOW())
 GROUP BY foodid
 ) a LEFT JOIN food ON a.foodid=food.foodid;
 
 -- 当月销售额
 SELECT a.foodid,a.xse,food.name
 FROM 
 (
 SELECT foodid,ROUND(SUM(price*amount),2) AS xse FROM sales 
 WHERE YEAR(sale_date) = YEAR( NOW())
 AND MONTH(sale_date) = MONTH( NOW())
 GROUP BY foodid
 ) a LEFT JOIN food ON a.foodid=food.foodid;
END$$
DELIMITER ;

DROP PROCEDURE Pfood_price_count;
#使用“DELIMITER &&”将 SQL 语句的结束符号变成&&
DELIMITER &&
CREATE PROCEDURE Pfood_price_count 
( IN price_info1 FLOAT,
 IN price_info2 FLOAT, 
 OUT n INT 
 )
 READS SQL DATA
 BEGIN
 /*
 # 不用游标的处理方法
 #用 SELECT … INTO 语句来为输出变量 count 赋值
 SELECT COUNT(*) INTO n,avg(Buying_price) into @avgprice FROM food
 WHERE Buying_price>price_info1 AND Buying_price<price_info2 
 AND expiring_date > NOW();
 */ 
 #定义变量 temp
 DECLARE done INT DEFAULT 1; 
 DECLARE temp FLOAT;
 DECLARE sxrq DATE;
 DECLARE s FLOAT;
 DECLARE i INT;
 #定义游标 match_price
 DECLARE match_price CURSOR FOR SELECT Buying_price,expiring_date FROM food;
 #定义条件处理。如果没有遇到关闭游标，就退出存储过程
 DECLARE CONTINUE HANDLER FOR NOT FOUND SET done=0;
#为临时变量 s,i 赋值
 SET s=0,i=0;
 #打开游标
 OPEN match_price;
 #执行循环
 REPEAT
 #使用游标 match_price
 FETCH match_price INTO temp,sxrq;
 #执行条件语句
 IF temp>price_info1 AND temp<price_info2 AND sxrq >NOW() THEN 
 SET s=s+temp,i=i+1;
 END IF;
 #结束循环
 UNTIL done=0 END REPEAT;
 #关闭游标
 CLOSE match_price;
 IF i>0 THEN SET @avgprice=s/i; END IF; -- 均价
 SET n=i; -- 商品数量
END&&
#将 SQL 语句的结束符号变成“;”
DELIMITER ;

CALL Ged_Company_food('GG 食品厂');
CALL Get_Sales();
SET @avgprice=0;
SET @count=0;
CALL Pfood_price_count(3,10,@count) ;
SELECT @count,@avgprice;

DROP PROCEDURE Ged_Company_food;
DROP PROCEDURE Pfood_price_count;

DELIMITER $$
CREATE FUNCTION GET_price(spid INTEGER)
RETURNS FLOAT READS SQL DATA 
 BEGIN
 RETURN(SELECT Buying_price FROM food WHERE foodid=spid);
 END $$
DELIMITER ;

SELECT GET_price(2);

DROP FUNCTION GET_price;

DELIMITER $$
CREATE FUNCTION GET_sum(n INTEGER,m INTEGER)
RETURNS FLOAT NO SQL 
BEGIN
 DECLARE s FLOAT;
 SET s=0;
 WHILE (n<=m) DO
 IF (n MOD 2 =1) THEN
 SET s=s+n;
 END IF;
 SET n=n+1;
 END WHILE;
 RETURN(s);
 END$$
DELIMITER ;
# 调用
SELECT GET_sum(7,9);





 
 