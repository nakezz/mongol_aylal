import pymysql

pymysql.version_info = (2, 2, 1, 'final', 0)   # Django 5 requires mysqlclient >= 2.2.1
pymysql.install_as_MySQLdb()