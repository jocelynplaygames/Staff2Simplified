# 调用文件：ecommerce.config.database
# 被调用文件：pipeline/dags/generate_order_process.py, code/ecommerce/models/transaction.py

import psycopg2  # PostgreSQL数据库连接库
import random  # 随机数生成库
from datetime import datetime  # 日期时间处理库
from psycopg2.extras import execute_values  # PostgreSQL批量插入工具
from decimal import Decimal  # 高精度十进制数处理，避免浮点数精度问题
from ecommerce.config.database import db_config  # 导入数据库配置


class OrderRegistration(object):
    # 订单注册处理类 - 负责模拟电商订单的创建和处理流程
    # 包含订单数据的生成、验证、计算和存储
    # 支持随机用户选择、产品选择、折扣计算等业务逻辑

    def __init__(self):
        # 初始化订单注册对象
        # 建立PostgreSQL数据库连接，使用配置文件中的数据库参数
        # 支持Docker环境下的数据库连接
        self.conn = psycopg2.connect(**db_config)  # 创建数据库连接对象
        self.cur = self.conn.cursor()  # 创建数据库游标，用于执行SQL操作

    def __del__(self):
        # 析构函数：清理数据库连接资源
        # 关闭数据库游标和连接，防止资源泄漏
        self.cur.close()  # 关闭游标
        self.conn.close()  # 关闭数据库连接

    def fetch_random_user_by_role(self, role_name):
        # 根据角色随机获取用户ID
        # 通过角色名称查询具有该角色的随机用户
        # 支持客户(customer)和员工(staff)角色查询
        # 使用RANDOM()函数随机选择，限制返回1条记录
        self.cur.execute("SELECT id FROM users WHERE id IN (SELECT user_id FROM role_user WHERE role_id IN (SELECT id "
                         "FROM roles WHERE role_name = %s)) ORDER BY RANDOM() DESC LIMIT 1", (role_name,))
        result = self.cur.fetchone()  # 获取查询结果的第一行
        return result[0] if result else None  # 如果找到结果返回用户ID，否则返回None

    def fetch_user_address(self, user_id):
        # 获取用户的默认地址ID
        # 查询指定用户的地址信息，用于订单配送地址的确定
        self.cur.execute("SELECT id FROM addresses WHERE user_id = %s", (user_id,))
        result = self.cur.fetchone()  # 获取查询结果
        return result[0] if result else None  # 返回地址ID或None

    def fetch_random_available_products(self):
        # 随机获取可用的产品列表
        # 从库存大于0的产品中随机选择1-10个产品
        # 返回产品的基本信息用于订单计算
        num_of_product = random.randint(1, 10)  # 随机选择1-10个产品
        self.cur.execute("SELECT id, product_price, product_tax, product_quantity FROM products "
                         "WHERE product_quantity > 0 ORDER BY "
                         "RANDOM() LIMIT %s", (num_of_product,))
        return self.cur.fetchall()  # 返回所有查询结果

    def fetch_order_status_item(self, status_name='Pending'):
        # 获取指定状态的订单状态ID
        # 查询订单状态表中的状态ID，默认查询'Pending'(待处理)状态
        self.cur.execute("SELECT * FROM orderstatus WHERE order_status_name=%s LIMIT 1", (status_name,))
        result = self.cur.fetchone()  # 获取查询结果
        return result[0] if result else None  # 返回状态ID或None

    def fetch_random_order_status_item(self):
        # 随机获取一个订单状态ID
        # 从所有订单状态中随机选择一个，用于模拟订单状态的变化
        self.cur.execute("SELECT * FROM orderstatus ORDER BY RANDOM() LIMIT 1")
        result = self.cur.fetchone()  # 获取随机选择的状态
        return result[0] if result else None  # 返回状态ID

    def change_order_status(self, order_id, status_name):
        # 更改订单状态
        # 更新指定订单的状态，支持订单状态的生命周期管理
        # 先查询状态ID，再更新订单状态，使用事务确保数据一致性
        self.cur.execute("SELECT id FROM orderstatus WHERE order_status_name=%s LIMIT 1", (status_name,))
        result = self.cur.fetchone()  # 获取状态ID
        status_id = result[0] if result else None  # 提取状态ID

        if status_id:  # 如果状态存在
            self.cur.execute("""
                UPDATE orders SET order_status_id = %s WHERE id = %s
            """, (status_id, order_id))  # 更新订单状态
            self.conn.commit()  # 提交事务
        else:
            return None  # 状态不存在则返回None

    def fetch_random_shipping_method(self):
        # 随机获取配送方式ID
        # 从配送方式表中随机选择一个，用于订单配送方式的选择
        self.cur.execute("SELECT id FROM shippingmethods ORDER BY RANDOM() DESC LIMIT 1")
        result = self.cur.fetchone()  # 获取随机配送方式
        return result[0] if result else None  # 返回配送方式ID

    def fetch_random_payment_method(self):
        # 随机获取支付方式ID
        # 从支付方式表中随机选择一个，用于订单支付方式的选择
        self.cur.execute("SELECT id FROM paymentmethods ORDER BY RANDOM() DESC LIMIT 1")
        result = self.cur.fetchone()  # 获取随机支付方式
        return result[0] if result else None  # 返回支付方式ID

    def fetch_order_discount(self):
        # 获取可用的订单折扣
        # 查询未过期的折扣信息，随机选择一个可用折扣
        # 支持百分比和固定金额两种折扣类型
        self.cur.execute("SELECT id, type, value FROM discounts WHERE expired_at > %s ORDER BY RANDOM() DESC LIMIT 1",
                         (datetime.now(),))  # 只选择未过期的折扣
        return self.cur.fetchone()  # 返回折扣信息元组

    def calculate_order_amount(self, products):
        # 计算订单总金额
        # 根据产品列表计算订单的基础金额，不包含税费和折扣
        return sum(item[5] for item in products)  # 累加所有产品的小计金额

    def prepare_order_details_item(self, product):
        # 准备订单详情项数据
        # 处理产品信息，计算订单数量、价格、税费等
        # 生成订单详情所需的完整数据
        for index, item in enumerate(product):
            product_id = item[0]  # 产品ID
            order_quantity = max(1, int(item[3] * 0.1))  # 订单数量：库存的10%，最少1个
            product_price = item[1]  # 产品价格
            product_tax = item[2]  # 产品税率
            product_price_after_tax = product_price * (product_tax / Decimal('100'))  # 含税价格计算
            subtotal_amount = Decimal(product_price_after_tax * order_quantity)  # 小计金额计算

            product[index] = (product_id, order_quantity, product_price, product_tax, subtotal_amount)  # 更新产品数据
        return product  # 返回处理后的订单详情数据

    def save_order(self):
        # 保存订单到数据库
        # 完整的订单创建和保存流程，包含订单主表和详情表的插入
        # 支持事务处理和错误回滚
        
        # 随机选择客户和地址
        order_customer_id = self.fetch_random_user_by_role('customer')  # 随机选择客户
        order_address_id = self.fetch_user_address(order_customer_id)  # 获取客户地址

        print("----------------------------")
        print(order_address_id)
        print("----------------------------")

        # 验证客户和地址是否存在
        if order_customer_id and order_address_id:
            # 选择员工、状态和产品
            order_staff_id = self.fetch_random_user_by_role('staff')  # 随机选择员工
            order_status_id = self.fetch_order_status_item()  # 获取默认订单状态
            order_products = self.fetch_random_available_products()  # 随机选择产品
            prepared_order_items = self.prepare_order_details_item(order_products)  # 准备订单详情
            
            # 计算订单金额和税费
            order_amount = sum(item[1] * item[2] for item in prepared_order_items)  # 计算订单基础金额
            tax_amount = sum(item[2] * (item[3] / Decimal('100')) for item in prepared_order_items)  # 计算税费总额

            # 折扣处理逻辑 - 30%概率应用折扣
            if random.randint(0, 10) > 6:  # 随机数>6时应用折扣
                order_discount = self.fetch_order_discount()  # 获取可用折扣
                discount_id = order_discount[0]  # 折扣ID
                if order_discount[1] == 'percent':  # 百分比折扣
                    discount_amount = order_amount * (order_discount[2] / Decimal('100'))  # 计算折扣金额
                else:  # 固定金额折扣
                    discount_amount = order_amount - order_discount[2]  # 计算折扣金额
            else:
                discount_id = None  # 无折扣
                discount_amount = 0  # 折扣金额为0

            # 计算总金额
            total_amount = (order_amount + tax_amount) - discount_amount  # 总金额 = 订单金额 + 税费 - 折扣
            order_payment_method = self.fetch_random_payment_method()  # 随机选择支付方式
            order_shipping_method = self.fetch_random_shipping_method()  # 随机选择配送方式

            # 准备订单数据元组
            order_data = (
                order_customer_id, order_staff_id, order_address_id, order_amount, discount_amount, tax_amount,
                total_amount,
                discount_id, order_payment_method, None, order_status_id, order_shipping_method, None)

            try:
                # 开始数据库事务
                self.cur.execute("BEGIN;")

                # 插入订单主表
                insert_order_query = """
                    INSERT INTO orders (user_id, staff_id, address_id, order_amount, discount_amount, tax_amount,
                                        total_amount, discount_id, payment_method_id, payment_status_id, order_status_id,
                                        shipping_method_id, shipping_status_id)
                    VALUES %s RETURNING id
                """
                execute_values(self.cur, insert_order_query, [order_data])  # 批量插入订单数据
                order_id = self.cur.fetchone()[0] if self.cur.rowcount > 0 else None  # 获取新创建的订单ID

                print(order_products)

                # 插入订单详情表
                order_detail_data = [(order_id, *item) for item in prepared_order_items]  # 为每个产品创建订单详情记录
                insert_order_details_query = """
                    INSERT INTO orderdetails (order_id, product_id, quantity, product_price, product_tax, subtotal_amount)
                    VALUES %s
                    """
                execute_values(self.cur, insert_order_details_query, order_detail_data)  # 批量插入订单详情

                print(order_detail_data)

                # 提交事务
                self.conn.commit()  # 提交所有数据库更改
                print("Simulation completed successfully!")
                return order_id  # 返回新创建的订单ID

            except Exception as e:
                # 异常回滚
                self.conn.rollback()  # 回滚事务，撤销所有更改
                print(f"Error occurred: {e}")
                return None  # 返回None表示创建失败
        else:
            return None  # 客户或地址不存在，返回None


def main():
    # 主函数：用于独立测试订单创建功能
    # 创建OrderRegistration实例并执行订单保存操作
    order_registration_model = OrderRegistration()  # 创建订单注册对象
    order_registration_model.save_order()  # 执行订单保存操作


if __name__ == "__main__":
    main()  # 当脚本直接运行时执行主函数
