# 调用文件：ecommerce.config.database
# 被调用文件：pipeline/dags/user_registretion.py

from faker import Faker  # 生成假数据，如名字、邮箱等
import psycopg2  # 连接 PostgreSQL 数据库
from psycopg2.extras import execute_values  # 批量插入数据更高效
import hashlib  # 密码加密用
from ecommerce.config.database import db_config  # 数据库配置

class User(object):
    """
    用户数据生成类
        
    调用关系：
    - 被Airflow DAG调用：user_registretion.py
    - 依赖Faker库：生成模拟数据
    - 依赖数据库配置：ecommerce.config.database
    """

"""    Faker ➜ 生成假数据 ➜ 整理成 user_data 列表
                    ⇩
     使用 execute_values ➜ 批量插入 PostgreSQL 数据库
                    ⇩
     成功 ➜ commit()
     失败 ➜ rollback()"""


    def __init__(self):
        self.conn = psycopg2.connect(**db_config) # 数据库连接对象
        self.cur = self.conn.cursor() # 游标，用来执行 SQL 语句
        self.fake = Faker()  # 初始化Faker实例,创建一个 Faker() 实例
        # Airflow容器中安装Faker库

    def __del__(self):
        self.cur.close()
        self.conn.close()

    def generate_fake_users(self, num_users=1):
        """
        生成模拟用户数据
        
        生成的数据字段：
        - username: 随机用户名
        - password: SHA256加密的随机密码
        - email: 随机邮箱地址
        - mobile: 随机手机号码
        - created_at: 过去一年内的随机创建时间
        
        安全处理：
        - 密码使用SHA256哈希加密
        - 确保密码不会以明文形式存储
        
        错误处理：
        - 使用try-catch捕获数据库异常
        - 失败时自动回滚事务
        - 记录详细的错误信息
        """
        try:
            user_data = []
            for _ in range(num_users):
                # 生成随机用户名
                username = self.fake.user_name()
                
                # 生成随机密码并进行SHA256加密
                password = hashlib.sha256(self.fake.password().encode('utf-8')).hexdigest()
                
                # 生成随机邮箱
                email = self.fake.email()
                
                # 生成随机手机号
                mobile = self.fake.phone_number()
                
                # 生成过去一年内的随机创建时间
                created_at = self.fake.date_time_between(start_date='-1y', end_date='now')
                
                # 将用户数据添加到列表中
                user_data.append((username, password, email, mobile, created_at))

            # 批量插入用户数据
            query = "INSERT INTO users (username, password, email, mobile, created_at) VALUES %s RETURNING id"
# INSERT INTO users (...) VALUES %s: 这是一个插入语句模板，%s 是一个占位符，由 execute_values 帮我们填充。
# RETURNING id: 插入完成后，让数据库返回每一行新插入记录的 id 值。这是 PostgreSQL 的特性。
            execute_values(self.cur, query, user_data)
#execute_values(...) 是 psycopg2 提供的 批量插入工具。它会帮你把 user_data 转换成 SQL 中合法的 VALUES 列表。比普通的 executemany() 快很多，适合大量插入数据。
            #execute_values：传入 user_data（一个元组列表），一口气插入全部数据。
            #RETURNING id：PostgreSQL 会返回每一行生成的 id（可以拿来做后续操作）。


# user_data，是一个元组列表，例如：
# user_data = [
#     ("xiaowang", "加密密码1", "wang@example.com", "13800000000", "2024-09-10 12:00:00"),
#     ("xiaozhang", "加密密码2", "zhang@example.com", "13800000001", "2024-09-11 13:30:00"),
# ]

            #commit()：提交事务，数据才会真的写入。
            self.conn.commit()

        except psycopg2.Error as e:
            # 数据库错误时回滚事务
            self.conn.rollback()
            print(f"Error while generating users: {e}")
            #如果出错了，而且你已经执行了 INSERT，但没有及时处理，数据库就会处在一个不一致状态（比如插入了一半）。 所以你需要 rollback()


def main():
    """
    主函数：用于独立测试用户生成功能
    """
    user_model_generator = User() #创建一个 User 类的实例,这个实例会：自动连接数据库（见 __init__ 方法）;准备好生成假用户数据的功能
    user_model_generator.generate_fake_users(10)#调用上面这个“生成器”，并让它：生成 10 个假用户，并插入到数据库中


if __name__ == "__main__":
    main()
