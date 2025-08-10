# 调用文件：os (Python标准库)
# 被调用文件：code/ecommerce/models/*.py

import os  # 导入操作系统接口模块

# =====================================================
# 数据库连接配置文件
# =====================================================
# 
# 功能描述：
# 本文件定义了项目使用的数据库连接配置
# 支持Docker环境和本地环境的数据库连接
# 
# 配置说明：
# - 使用环境变量进行配置管理
# - 支持不同环境的灵活切换
# - 遵循12-Factor App的配置原则
# 
# 环境变量说明：
# - POSTGRES_DB: 数据库名称
# - POSTGRES_USER: 数据库用户名
# - POSTGRES_PASSWORD: 数据库密码
# - POSTGRES_HOST: 数据库主机地址
# - POSTGRES_PORT: 数据库端口号
# 
# 使用场景：
# - Docker环境：使用环境变量配置
# - 本地开发：使用硬编码配置
# - 生产环境：通过环境变量注入
# =====================================================

# Docker环境数据库配置
# 功能：从环境变量读取数据库连接参数
# 适用：Docker容器化部署环境
# 优点：支持动态配置，便于容器编排
db_config = { # 使用了 Python 的标准库 os.getenv() 来读取环境变量。
    'dbname': os.getenv('POSTGRES_DB'),        # 数据库名称
    'user': os.getenv('POSTGRES_USER'),        # 数据库用户名
    'password': os.getenv('POSTGRES_PASSWORD'), # 数据库密码
    'host': os.getenv('POSTGRES_HOST'),        # 数据库主机地址
    'port': os.getenv('POSTGRES_PORT'),        # 数据库端口号
}

# 本地开发环境数据库配置(已注释)
# 功能：硬编码的本地数据库连接参数
# 适用：本地开发和测试环境
# 注意：生产环境请使用环境变量配置
# db_config = {
#     'dbname': 'ecommerce',      # 本地数据库名称
#     'user': 'postgres',         # 本地数据库用户名
#     'password': 1433,           # 本地数据库密码
#     'host': 'localhost',        # 本地数据库主机
#     'port': '5432',             # PostgreSQL默认端口
# }
