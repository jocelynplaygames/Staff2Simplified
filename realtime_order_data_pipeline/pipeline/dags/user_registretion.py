# 调用文件：ecommerce.models.user, ecommerce.models.role_user, ecommerce.models.address
# 被调用文件：Airflow调度器

from datetime import timedelta, datetime  # 导入日期时间处理库
from airflow import DAG  # 导入Airflow DAG类
from airflow.operators.python import PythonOperator  # 导入Python操作符，用于执行Python函数

from ecommerce.models.user import User  # 导入用户生成类
from ecommerce.models.role_user import RoleUser  # 导入用户角色分配类
from ecommerce.models.address import Address  # 导入地址生成类

#instance 就是「类的一个实例」，也叫「对象」。
def user_info(num_users=1):
    # 生成用户信息任务函数
    # 创建User实例
    instance = User()  # 创建 User 类的一个实例（对象）
    instance.generate_fake_users(num_users=num_users)  # 调用这个实例的 generate_fake_users 方法，生成指定数量的模拟用户


def user_address():
    instance = Address()  # 创建地址生成对象
    instance.generate_addresses()  # 生成用户地址信息


def assign_role():
    # 角色分配：客户角色(customer)普通购物用户，员工角色(staff)系统工作人员，管理员角色(admin)系统管理员
    instance = RoleUser()  # 创建角色分配对象
    instance.assign_roles_to_users()  # 为用户分配角色


# def insert_role():
#     # 插入角色数据任务函数(已注释)
#     # 创建Role实例，生成基础角色数据，包括customer、staff、admin等角色
#     instance = Role()
#     instance.generate_roles()





# DAG默认参数配置
default_args = {
    'owner': 'airflow',  # DAG所有者
    'email_on_failure': False,  # 失败时不发送邮件
    'email_on_retry': False,  # 重试时不发送邮件
    'retries': 3,  # 最大重试次数
    'retry_delay': timedelta(minutes=5)  # 重试间隔时间
}



# 创建用户注册DAG
with DAG('ecommerce_user_registration',
         start_date=datetime(2023, 12, 1),  # DAG开始日期
         schedule_interval='* * * * *',  # 每分钟执行一次;Airflow 里用的定时规则，叫 cron 表达式。
         default_args=default_args, 
         catchup=False) as dag:  # 不执行历史任务

    # 注释掉的角色插入任务
    # insert_role_to_db = PythonOperator(
    #     task_id='insert_role_to_db',
    #     python_callable=insert_role
    # )

    # 生成用户信息任务
    generate_user_info = PythonOperator(# 告诉 Airflow：把这件事当作任务执行！
        task_id='generate_user_info',  # 任务ID
        python_callable=user_info,  # 要调用的 Python 函数，这里是 user_info()
        op_args=[2]  # 把 2 当作参数传给上面的函数 user_info(num_users=2)
    )

    # 分配用户角色任务
    assign_role_to_user = PythonOperator(
        task_id='assign_role_to_user',  # 任务ID
        python_callable=assign_role  # 调用的Python函数
    )

    # 生成用户地址任务
    generate_user_address = PythonOperator(
        task_id='generate_user_address',  # 任务ID
        python_callable=user_address  # 调用的Python函数
    )

# 注释掉的任务依赖关系
# insert_role_to_db >> generate_user_info >> assign_role_to_user >> generate_user_address

# 当前的任务依赖关系：生成用户 -> 分配角色 -> 生成地址
generate_user_info >> assign_role_to_user >> generate_user_address  # 设置任务执行顺序
