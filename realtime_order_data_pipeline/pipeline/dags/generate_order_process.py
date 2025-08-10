# 调用文件：ecommerce.models.order, ecommerce.models.transaction
# 被调用文件：Airflow调度器

from datetime import datetime, timedelta  # 导入日期时间处理库

from airflow import AirflowException  # 导入Airflow异常类
from ecommerce.models.order import OrderRegistration  # 导入订单处理类
from ecommerce.models.transaction import Transaction  # 导入交易处理类

from airflow.decorators import dag, task  # 导入Airflow装饰器，用于定义DAG和任务


@dag(
    dag_id='ecommerce_generate_order_process',  # DAG唯一标识符
    start_date=datetime(2023, 12, 1),  # DAG开始日期
    schedule=timedelta(minutes=1),  # 调度频率：每分钟执行一次
    catchup=False,  # 不执行历史任务
)
def order_process():
    # 电商订单处理工作流DAG - 模拟电商平台的订单创建和交易处理流程
    # 包含订单生成和交易处理两个主要任务，支持定时调度和任务依赖管理
    # 任务依赖：generate_transaction_for_order 依赖 generate_order_process
    # 确保订单创建成功后才进行交易处理
    
    @task(retries=5, retry_delay=timedelta(minutes=5))  # 任务装饰器，支持最多5次重试，每次间隔5分钟
    def generate_order_process():
        # 生成订单任务
        # 创建OrderRegistration实例，执行订单生成和保存操作，返回新创建的订单ID
        # 如果订单创建失败，抛出AirflowException，支持最多5次重试，每次间隔5分钟
        # 业务逻辑：随机选择客户和员工，随机选择产品和数量，计算订单金额、税费、折扣，保存订单到数据库
        order = OrderRegistration()  # 创建订单注册对象
        order_id = order.save_order()  # 执行订单保存操作
        print(order_id)  # 打印订单ID
        if order_id:  # 如果订单创建成功
            return order_id  # 返回订单ID

        raise AirflowException('Order not found...')  # 订单创建失败时抛出异常

    @task(retries=5, retry_delay=timedelta(minutes=5))  # 任务装饰器，支持最多5次重试，每次间隔5分钟
    def generate_transaction_for_order(order_id):
        # 为订单生成交易记录任务
        # 为指定订单创建交易记录，随机生成交易状态(成功/失败)，根据交易结果更新订单状态
        # 业务逻辑：创建Transaction实例，生成交易记录，根据交易状态更新订单状态
        # 交易成功：订单状态升级，交易失败：订单状态降级
        # 支持最多5次重试，每次间隔5分钟，确保交易处理的可靠性
        transaction = Transaction()  # 创建交易处理对象
        transaction.generate_transaction(order_id)  # 为指定订单生成交易记录

    # 定义任务依赖关系：先生成订单，再生成交易
    generate_transaction_for_order(generate_order_process())  # 设置任务依赖，确保订单创建成功后才进行交易处理


# 创建DAG实例
order_process()  # 实例化DAG对象
