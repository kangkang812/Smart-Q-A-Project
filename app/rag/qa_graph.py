from typing import TypedDict, List, Any

from langgraph.graph import StateGraph, START, END
from langchain_core.messages import HumanMessage, AIMessage

from app.rag.prompts import QA_SYSTEM, QA_USER
from app.deps import get_llm, get_vs


class QAState(TypedDict, total=False): #False 制定该类型字典所有字段都是可选字段， 默认是Ture,则实例必须包含所有字段
    question: str
    text: str
    user_role: str
    docs: List[Any]
    answer: str
    messages: List[Any]


def decide_retrieve(state: QAState) -> str:
    """
    决定是否检索，这里先写成检索，后期修改
    :param state:
    :return:
    """
    return "retrieve"

def decide_retrieve_node(state: QAState) -> dict:
    """
    节点 runnable：必须返回 dict
    这里只是一个no-op节点，真正路由在decide_retrieve()里完成
    """
    return {}

def retrieve(state: QAState) -> dict:
    """
    检索操作
    :param state:
    :return:
    """
    vs = get_vs()                                                #获取已经绑定嵌入模型的实例，后续检索都基于这个实例
    role = state.get("user_role", "public")                      #获取用户的角色，不存在就默认为public
    query = state.get("question") or state.get("text") or ""     #优先取question字段，然后看text字段，然后空值兜底

    retriever = vs.as_retriever(                                  #as_retriever把向量存储上了转为LangChain的标准检索器（Retriever））
        search_kwargs={
            "k": 8,                                               #指定检索时返回八个最相近的八个模块
            "filter": {"visibility": {"$in": ["public", role]}},  #只检索公共权限的和当前用户权限的
        }
    )
    docs = retriever.invoke(query)                                #执行相似性检索  发生了四步，1.将查询文本转化为向量  2.携带参数发起检索请求 3.ChromDB返回匹配结果 4.LangChain封装结果

    if not docs:                                                  #这种兜底可能会返回当前用户权限以外的文档     可以稍微的放开权限，提升用户体验感
        retriever2 = vs.as_retriever(search_kwargs={"k": 8})
        docs = retriever2.invoke(query)
        return {"docs": docs, "question": query, "debug": "fallback_unfiltered"}

    return {"docs": docs, "question": query, "debug": "filtered"}  # 框架会自动合并   必须返回像这样字典的格式

    #你的 retrieve 函数通常会作为 工作流节点（比如 LangGraph 的 Node）或 流程函数 被调用；   隐式添加
    # 调用后，框架（或你自己的流程控制代码）会把函数返回的字典（{"docs": ..., "question": ..., "debug": ...}）中的所有字段，自动合并到原始的 QAState 中；
    # 合并后，原始 state 就新增了 docs、debug 字段（question 字段会被覆盖为当前查询文本，若之前已有）。



def grade_evidence(state: QAState) -> str:
    """检索后判断是否有证据。"""
    return "good" if state.get("docs") else "bad"                    #从检索到的List[Document]  状态字典中获取"docs" 如果不为空那就证明是有证据，反之亦然。


def generate_answer(state: QAState) -> dict:
    """带引用生成答案。"""
    llm = get_llm()                                                 #获取模型实例
    docs = state.get("docs", [])                                    #从状态字典里面获取docs

    context = "\n\n".join(                                          #每条docs的证据  元数据来源和  页码
        f"[{i+1}] {d.page_content}\n(source={d.metadata.get('source')}, page={d.metadata.get('page')})"
        for i, d in enumerate(docs[:6])
    )

    prompt = QA_USER.format(question=state["question"], context=context)      #拼接提示词工程，引导LLM按照标准输出
    messages = [AIMessage(content=QA_SYSTEM), HumanMessage(content=prompt)]   #AIMessage 告诉LLM的身份和规则 HumanMessage用户的具体需求
    ans = llm.invoke(messages).content                                        #调用LLM实例，传入messages,生成回答
    return {"answer": ans}


def refuse_or_clarify(state: QAState) -> dict:
    """无证据兜底。"""
    return {
        "answer": "我没有在当前可见知识库中找到足够证据回答。请提供更具体的关键词/文档来源。"
    }


def build_qa_graph():
    g = StateGraph(QAState)                                #创建工作流图，指定流程中数据传递的容器是"QAState"

    # 注意：节点注册用 runnable（返回 dict） 每个节点是一个函数，返回的是dict LangGraph框架会把每个字典 添加到状态字典里面
    g.add_node("decide_retrieve", decide_retrieve_node)
    g.add_node("retrieve", retrieve)
    g.add_node("generate", generate_answer)
    g.add_node("refuse", refuse_or_clarify)

    g.add_edge(START, "decide_retrieve")

    g.add_conditional_edges(                               #添加一个条件边
        "decide_retrieve",                          #条件路由只能挂在一个“已经存在的节点”上,表明了当前条件边是挂在了decide_retrieve节点上面，必须保证条件边挂的这个节点被注册也就是add_node
        decide_retrieve,                                  #条件判断函数，期望他返回一个键，用于后面的映射中选择下一跳，也可以说是返回一个路由key
        {
            "retrieve": "retrieve",
            "direct": "generate",
        },
    )

    g.add_conditional_edges(
        "retrieve",                               #条件边挂在了"retrieve"
        grade_evidence,
        {
            "good": "generate",
            "bad": "refuse",
        },
    )

    g.add_edge("generate", END)                         #定义了固定边
    g.add_edge("refuse", END)

    return g.compile()