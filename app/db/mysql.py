import os
import pymysql
from contextlib import contextmanager                     #快速创建上下文管理器的python标准库  进去时候是 __enter__ 出去的时候是__exit__

MYSQL_HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
MYSQL_USER = os.getenv("MYSQL_USER", "kw")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "123456")
MYSQL_DB = os.getenv("MYSQL_DB", "enterprise_kb")

@contextmanager
def get_conn():                                            #@contextmanager 把这个函数变成一个上下文管理器，让它能被 with 使用。
    """
    运用上下文管理器获得数据库连接对象，防止连接泄露
    :return:
    """
    conn = pymysql.connect(
        host=MYSQL_HOST, port=MYSQL_PORT,
        user=MYSQL_USER, password=MYSQL_PASSWORD,
        database=MYSQL_DB, charset="utf8mb4",
        autocommit=True,                                  #执行SQL自动提交（不需要手动.commit（））
        cursorclass=pymysql.cursors.DictCursor,           #查询数据库时，数据以字典的形式返回，默认是Tuple（元组）
    )
    try:
        yield conn
    finally:
        conn.close()


def get_leave_balance(requester: str) -> dict | None:
    """
    查询一个员工的余额，并返回一个字典
    :param requester: 员工
    :return:    字典
    """
    with get_conn() as conn:                             #创建一个pymysql_connection对象， 在yield之后 把 conn交给with
        with conn.cursor() as cur:                       #创建游标对象，用于执行SQL语句
            cur.execute(                                 #游标对象的固定方法，发送，替换参数，执行，结果缓存到cursor对象的缓存里面
                "SELECT annual_days, sick_days, personal_days FROM leave_balances WHERE requester=%s",
                (requester,)
            )
            return cur.fetchone()                        #只读取一行的数据，因为是查询一个员工，要是查询多个可以fetchall


def insert_leave_request(req: dict) -> str:
    """
    req expects keys: leave_id, requester, leave_type, start_time, end_time, duration_days, reason
    向数据库添加一个员工的请假单
    return：员工的请假编号
    """
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO leave_requests
                (leave_id, requester, leave_type, start_time, end_time, duration_days, reason, status)
                VALUES (%s,%s,%s,%s,%s,%s,%s,'PENDING')
                """,
                (
                    req["leave_id"], req["requester"], req["leave_type"],
                    req["start_time"], req["end_time"], req["duration_days"],
                    req.get("reason")
                )
            )
    return req["leave_id"]


def get_leave_request(leave_id: str) -> dict | None:
    """
    根据请假编号，在数据库中查询对应的请假信息
    :param leave_id:  请假编号
    :return:        一行数据，没有就返回None
    """
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM leave_requests WHERE leave_id=%s", (leave_id,))
            return cur.fetchone()


def cancel_leave_request(leave_id: str) -> bool:
    """
    根据请假编号，把待审批（PENDING）改成已取消（CANCELLED）
    :param leave_id:
    :return:
    """
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE leave_requests SET status='CANCELLED' WHERE leave_id=%s AND status='PENDING'",
                (leave_id,)
            )
            return cur.rowcount > 0                   #cur.rowcount表示你上一步，execute 执行完sql语句 所 影响的行数  行数>0 说明被修改了 小于0或者=0 说明 没有被修改，可能是没找到这个编号或者是 状态不是CANCELLED