#做任何业务都是数据库/模型先确定。
# from enum import Enum
# from typing import Optional,List,TypedDict,Any
# from pydantic import BaseModel,Field
#
# class LeaveType(str,Enum):
#     annual = "annual"
#     sick = "sick"
#     personal = "personal"
#     other = "other"
#
# #这个类表示的就是请假单，模型就是一组数据
# #模型类对应关系型数据库的表结构，一个对象对应表中的一行。这叫“对象-关系映射ORM”
# class LeaveRequest(BaseModel):
#     ...
#
#
# class LeaveStatus(TypedDict,total=False): #total 所有的不一定是必须的
#     ...

from enum import Enum
from typing import Optional, List, TypedDict, Any
from pydantic import BaseModel, Field

class LeaveType(str, Enum):                                    #用枚举状态是固定的，流程严格，不允许被写错或者写成非法值
    """
    定义假期类型表
    """
    annual = "annual"      # 年假
    sick = "sick"          # 病假
    personal = "personal"  # 事假
    other = "other"

"""
这个类表示的是请假单，模型就是一组数据
模型类对应关系型数据库的表结构，一个对象对应表中的一行。这叫“对象-关系映射ORM”
ORM = 用 Python 类 来映射（对应）数据库表，用 Python 对象 来对应数据库的一行记录
"""

class LeaveRequest(BaseModel):
    """"
    定义请假单表
    """
    requester: str
    leave_type: LeaveType = LeaveType.annual
    start_time: Optional[str] = None                          # "YYYYT-MM-DD HH:MM"
    end_time: Optional[str] = None
    duration_days: Optional[float] = None
    reason: Optional[str] = None

class LeaveState(TypedDict, total=False):
    """""
    定义请假流程状态记录的表
    """
    text: str
    requester: str
    user_role: str

    req: dict            # LeaveRequest as dict
    missing_fields: List[str]
    violations: List[str]

    answer: str
    confirmed: bool
    leave_id: Optional[str]  # LV-XXXXXXXX