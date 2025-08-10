# 调用文件：ecommerce.config.database, ecommerce.models.order
# 被调用文件：pipeline/dags/generate_order_process.py

import random  # 随机数生成库

import psycopg2  # PostgreSQL数据库连接库
from ecommerce.models.order import OrderRegistration  # 导入订单处理类
from ecommerce.config.database import db_config  # 导入数据库配置


class Transaction(object):
    # 交易处理类 - 负责模拟电商交易的处理流程
    # 包含交易记录的创建和订单状态的更新
    # 支持交易成功和失败的不同处理逻辑

    def __init__(self):
        # 使用 psycopg2 库连接 PostgreSQL 数据库
        # db_config 是从你 ecommerce.config.database 里导入的配置
        # self.cur 是游标，用来执行 SQL 语句
        self.conn = psycopg2.connect(**db_config)  # 创建数据库连接对象
# db_config 是在ecommerce.config.database这个模块（文件）里定义的ython字典变量
#os.getenv('POSTGRES_DB')：去操作系统的环境变量中找名叫 POSTGRES_DB 的值,这些值通常是通过 .env 文件、Docker 配置、或者服务器环境配置提前设定好的，直接读取出来。
        #**db_config 是 Python 的语法糖，意思是把这个字典打散传进去,📌 字典 👉 自动把“键值对”作为函数参数传进去。
        #** 是 Python 的一种语法，叫 字典解包（dictionary unpacking）
        #conn 是 psycopg2 返回的连接对象（connection），不是字符串或 dict，而是一个类的实例，用于执行 SQL。
        self.cur = self.conn.cursor()  # 创建数据库游标，用于执行SQL操作

        #db_config 是一个 Python 字典，里面存的是数据库连接用的参数。它用 os.getenv(...) 从 环境变量 中读取数据库配置（比如 Docker 容器里的 .env 文件）。

    def __del__(self):
        # 析构函数：清理数据库连接资源
        # 关闭数据库游标和连接，防止资源泄漏
        self.cur.close()  # 关闭游标
        self.conn.close()  # 关闭数据库连接

    def get_order_data(self, order_id):
        # 根据订单ID获取订单数据，查询指定订单的基本信息，获取订单ID和总金额用于交易处理
        # 只查询订单的核心信息：ID和总金额
        if order_id:  # 如果订单ID存在
            self.cur.execute("SELECT id, total_amount FROM orders WHERE id = %s", (order_id,))  # 查询订单信息
# order_id 是你传进函数的参数, SQL 查的是 orders 表中 id = order_id 的记录,查出的这行被 fetchone() 拿回来，内容正是该订单的 id 和 total_amount
            order_id, amount = self.cur.fetchone()  # 获取查询结果并解包
            return order_id, amount  # 返回订单ID和总金额

# self.cur.execute(...) 意思是执行 SQL 查询，%s 是占位符，用于安全传值（防止 SQL 注入），(order_id,) 是一个 元组，里面的值会自动替换 %s
#self.cur.fetchone()。self.cur.fetchone() 表示“取出一行查询结果”，它返回的是一个元组，比如：(100, 299.99)，然后我们用 order_id, amount = self.cur.fetchone() 把这俩值解包出来，分别赋值给 order_id 和 amount
#最后返回 order_id 和 amount

        return None, None  # 如果订单ID不存在，返回None

    def change_order_status_based_on_transaction_status(self, order_id, status):
        # 根据交易状态更新订单状态
        # 根据交易的成功或失败状态，自动更新订单的状态
        # 模拟真实的订单生命周期管理
        order = OrderRegistration()  # 创建订单处理对象
        if status:  # 交易成功
            order_status_name = random.choice(['Processing', 'Shipped', 'Delivered'])  # 随机选择成功状态
            order.change_order_status(order_id, order_status_name)  # 更新订单状态
#.change_order_status这个函数是在当前这个类 Transaction 中自己定义的你在类里面定义了它，然后在别的函数里用 self. 调用它，这就是 OOP 面向对象的“类内调用”。
        else:  # 交易失败
            order_status_name = random.choice(['Pending', 'Cancelled'])  # 随机选择失败状态
            order.change_order_status(order_id, order_status_name)  # 更新订单状态

    def generate_transaction(self, orderid):
# 1. 随机决定交易是成功还是失败
# 2. 根据订单ID查到金额
# 3. 插入交易记录到 transactions 表
# 4. 提交到数据库
# 5. 自动更新订单状态
        status = random.choice(['true', 'false'])  # 随机选择交易成功或失败
        
        # 获取订单数据
        order_id, amount = self.get_order_data(orderid)  # 使用 上面刚刚定义的方法，查询订单信息
        
        # 设置交易类型和描述
        transaction_type = 'payment'  # 固定为支付类型
        description = f'Fake transaction description for order #{order_id}'  # 模拟交易描述
        # 从数据库中查了这个订单的金额（total_amount）和它的 ID。之后要写进交易表 transactions
        # 插入交易记录
        self.cur.execute(
            "INSERT INTO transactions (order_id, transaction_type, amount, description, status)"
            "VALUES (%s, %s, %s, %s, %s) RETURNING id",
            (order_id, transaction_type, amount, description, status))  # 插入交易记录并返回ID

        # 获取新创建的交易ID
        transaction_id = self.cur.fetchone()[0] if self.cur.rowcount > 0 else None  # 获取插入的交易ID
        # 表示最近一次 SQL 执行后影响的“行数”
# 如果有结果（插入成功），就取出那一行（包含 id），并取出第一列（即返回的 ID）
#self.cur.fetchone() 👉 拿到一行，比如 (128,)# [0] 👉 拿到元组里的第一个值：128 # ✅ 最终你就得到了这个新创建的交易的主键 ID。
        
        # 提交事务
        self.conn.commit()  # 提交数据库更改

        # 根据交易状态更新订单状态
        self.change_order_status_based_on_transaction_status(order_id, status)  # 更新订单状态


def main():
    # 主函数：用于独立测试交易生成功能
    # 创建Transaction实例并为指定订单生成交易记录
    transaction = Transaction()  # 创建交易处理对象
    transaction.generate_transaction(30)  # 为订单ID 30生成交易记录


if __name__ == '__main__':
    main()  # 当脚本直接运行时执行主函数
