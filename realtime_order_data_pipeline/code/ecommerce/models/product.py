# 调用文件：ecommerce.config.database
# 被调用文件：pipeline/dags/generate_product.py

import psycopg2  # PostgreSQL数据库连接库
from psycopg2.extras import execute_values  # PostgreSQL批量插入工具
from faker import Faker  # 导入Faker库，用于生成模拟数据
import random  # 随机数生成库

from ecommerce.config.database import db_config  # 导入数据库配置


class Product:
    # 产品数据生成类 - 负责生成模拟产品数据
    # 使用Faker库生成真实的产品信息，支持批量产品数据生成和数据库存储

    def __init__(self):
        # 初始化产品生成对象
        # 建立PostgreSQL数据库连接，创建数据库游标用于执行SQL操作
        # 支持Docker环境下的数据库连接
        self.conn = psycopg2.connect(**db_config)  # 创建数据库连接对象
        self.cur = self.conn.cursor()  # 创建数据库游标，用于执行SQL操作

    def __del__(self):
        # 析构函数：清理数据库连接资源
        # 关闭数据库游标和连接，防止资源泄漏
        self.cur.close()  # 关闭游标
        self.conn.close()  # 关闭数据库连接

    def get_category_ids(self):
        # 获取所有分类ID列表
        # 查询categories表中的所有分类ID，用于产品生成时随机选择分类
        # 确保产品生成前已有分类数据，支持产品与分类的关联关系
        self.cur.execute("SELECT id FROM categories")  # 查询所有分类ID
        return [row[0] for row in self.cur.fetchall()]  # 返回分类ID列表

    def get_brand_ids(self):
        # 获取所有品牌ID列表
        # 查询brands表中的所有品牌ID，用于产品生成时随机选择品牌
        # 确保产品生成前已有品牌数据，支持产品与品牌的关联关系
        self.cur.execute("SELECT id FROM brands")  # 查询所有品牌ID
        return [row[0] for row in self.cur.fetchall()]  # 返回品牌ID列表

    def generate_fake_products(self, num_products=20):
        # 生成模拟产品数据
        # 批量生成指定数量的模拟产品，自动生成产品的所有必要字段
        # 关联现有的分类和品牌，批量插入到数据库并处理事务
        # 使用execute_values进行批量插入，减少数据库连接开销，提高大量数据插入效率
        # 需要先有分类数据(categories表)和品牌数据(brands表)
        fake = Faker()  # 初始化Faker实例，用于生成模拟数据
        try:
            # 获取现有的分类和品牌ID
            category_ids = self.get_category_ids()  # 获取所有分类ID
            brand_ids = self.get_brand_ids()  # 获取所有品牌ID

            product_data = []  # 初始化产品数据列表
            for _ in range(num_products):  # 循环生成指定数量的产品
                # 生成随机产品名称
                product_name = fake.word()  # 使用Faker生成随机单词作为产品名称
                
                # 随机选择分类和品牌
                category_id = random.choice(category_ids)  # 从现有分类中随机选择
                brand_id = random.choice(brand_ids)  # 从现有品牌中随机选择
                
                # 生成随机产品描述
                product_description = fake.text()  # 使用Faker生成随机文本作为产品描述
                
                # 生成随机价格(10.0-1000.0)
                product_price = round(random.uniform(10.0, 1000.0), 2)  # 生成10-1000之间的随机价格，保留2位小数
                
                # 生成随机税率(0.0-20.0)
                product_tax = round(random.uniform(0.0, 20.0), 2)  # 生成0-20之间的随机税率，保留2位小数
                
                # 生成随机库存数量(1-100)
                product_quantity = random.randint(1, 100)  # 生成1-100之间的随机整数作为库存数量
                
                # 生成随机图片URL
                product_image_path = fake.image_url()  # 使用Faker生成随机图片URL

                # 将产品数据添加到列表中
                product_data.append((
                    product_name, category_id, brand_id, product_description,
                    product_price, product_tax, product_quantity, product_image_path
                ))  # 将产品数据元组添加到列表

            # 批量插入产品数据
            query = """INSERT INTO products 
                       (product_name, category_id, brand_id, product_description,
                       product_price, product_tax, product_quantity, product_image_path)
                       VALUES %s"""  # SQL插入语句
            execute_values(self.cur, query, product_data)  # 使用execute_values进行批量插入，提高性能
            
            # 提交事务
            self.conn.commit()  # 提交所有数据库更改

        except Exception as e:
            # 异常时回滚事务
            self.conn.rollback()  # 回滚事务，撤销所有更改
            print(f"Error while generating products: {e}")  # 打印错误信息


def main():
    # 主函数：用于独立测试产品生成功能
    # 创建Product实例并生成20个模拟产品，用于开发和调试目的
    product_model_generator = Product()  # 创建产品生成对象
    product_model_generator.generate_fake_products()  # 生成20个模拟产品


if __name__ == "__main__":
    main()  # 当脚本直接运行时执行主函数