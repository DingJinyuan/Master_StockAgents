[README.md](https://github.com/user-attachments/files/28913064/README.md)
# 股票多智能体金融分析系统 功能 & 使用文档

## 一、项目概述

### 1.1 项目简介

本项目基于 **HelloAgents Optimized 智能体框架** 开发，是一套面向 A 股市场的专业多智能体投研分析系统。

系统采用 `ReAct`（工具调用型）、`Reflection`（反思迭代型）两类主流智能体范式，拆分**数据采集、舆情研判、多流派投资分析、交叉评审、智能对话调度**等核心能力。

整体采用 **单例 + 懒加载** 设计模式管理智能体与大模型实例，降低内存占用；统一封装**流式、非流式**两类调用接口，可无缝对接本地调试、后端服务、前端实时流式展示等场景。

业务规则、分析话术全部抽离为独立提示，做到**代码与业务解耦**，便于快速迭代分析逻辑。

### 1.2 核心能力

1. **多流派投资分析**：巴菲特价值投资、段永平投资理念、硬核科技供应链三大独立分析体系；
2. **基本面量化分析**：自动调用金融接口，抓取行情、财务、估值、公司概况并生成标准化报告；
3. **市场舆情研判**：检索个股新闻、公告、券商研报，分析情绪倾向与潜在风险；
4. **双角色对抗评审**：价值派、科技派交叉互审、查漏纠错、优化分析结论；
5. **智能对话调度**：自动解析用户提问，路由匹配对应分析角色，支持单 / 多角色联合分析；
6. **标准化流式输出**：统一事件结构，适配 Web 前端实时展示；
7. **智能文本处理**：自然分句截断，避免长文本生硬切割，保障展示体验。

### 1.3 技术栈

- 编程语言：Python 3.9 ~ 3.12
- 核心框架：HelloAgents Optimized（`ReActAgent` / `ReflectionAgent`）
- 配置管理：`pydantic` + `python-dotenv`（环境变量隔离密钥）
- 异步能力：`asyncio`（金融接口异步调用）
- 核心工具：自定义文本截断、MX 金融 / 资讯工具
- 数据源：东方 MX 系列金融接口
- 运行方式：本地调试、后端服务部署

------

## 二、整体架构

### 2.1 架构分层

整体分为**调度层、智能体层、提示词层、工具层、配置层**五层，分层解耦、职责单一：



```
┌─────────────────────────────────────────────────────┐
│ 调度入口层 agent_system.py 全局单例调度中心          │
│ 统一管理所有Agent、提供对外调用接口                  │
├─────────────┬─────────────┬─────────────────────────┤
│ 价值投资类  │ 科技产业类  │ 综合能力类                │
│ 巴菲特Agent │ 科技Agent  │ 数据分析Agent             │
│ 段永平Agent │ 融合评审Agent│ 舆情Agent 协调器Agent    │
├─────────────┼─────────────┼─────────────────────────┤
│ 提示词层 prompts/ 所有角色Prompt模板                 │
├─────────────┼─────────────┼─────────────────────────┤
│ 工具层 tools/ 文本截断 / 金融数据 / 资讯工具         │
├─────────────┼─────────────┼─────────────────────────┤
│ 基础配置层 config / llm_service 环境&模型全局配置    │
└─────────────────────────────────────────────────────┘
```

### 2.2 核心运行流程

1. **初始化**：加载 `.env` 环境变量、全局配置、LLM 大模型单例；
2. **懒加载**：智能体、工具仅在首次调用时实例化，减少启动资源消耗；
3. **任务执行**：接收股票代码 / 名称 / 用户提问 → 调用金融工具拉取数据 → 智能体推理分析；
4. **结果处理**：超长文本智能截断，统一格式后以**流式 / 普通文本**输出；
5. **拓展逻辑**：`Reflection` 类型智能体支持多轮反思、跨角色对抗评审；
6. **对话调度**（交互场景）：协调器解析问题 → 路由角色 → 串行执行分析 → 整合结果流式返回。

------

## 三、模块详细说明

### 3.1 全局调度中心 `agent_system.py`

**路径**：`agents/agent_system.py`

**核心类**：`StockAnalysisSystem`（线程安全全局单例）

项目统一入口，托管所有智能体生命周期、聚合全部对外接口，内置文本长度控制工具。

#### 3.1.1 托管智能体（懒加载）

| 属性                   | 对应智能体           | 核心功能                   |
| ---------------------- | -------------------- | -------------------------- |
| `_advisor`             | 巴菲特 Agent         | 巴菲特价值投资多轮反思分析 |
| `_serenity_agent`      | 科技供应链 Agent     | AI / 半导体等硬核赛道投研  |
| `_fusion_role_agent`   | 双角色融合评审 Agent | 价值 + 科技交叉对抗评审    |
| `_data_analysis_agent` | 数据分析 Agent       | 行情、财务、估值基本面分析 |
| `_sentiment_agent`     | 舆情分析 Agent       | 新闻 / 公告 / 研报舆情研判 |
| `_duanyongping_agent`  | 段永平 Agent         | 段永平投资理念分析         |

#### 3.1.2 内置通用工具函数

1. `_coord_answer_cap_hint`：拼接字数限制提示语，注入任务指令；
2. `_apply_answer_cap`：调用文本截断工具，裁剪超长返回内容。

#### 3.1.3 对外接口分类

##### （1）流式接口（前端实时展示）

统一返回结构化字典，用于前端流式渲染：

- `evaluate_buffett_stream()`：巴菲特价值分析
- `evaluate_serenity_stream()`：科技供应链分析
- `evaluate_fusion_stream()`：价值 + 科技 + 评审 全流程串联
- `analyze_data_stream()`：基本面数据分析
- `analyze_sentiment_stream()`：舆情分析
- `chat_stream()`：对话协调器（人机交互总入口）

##### （2）非流式接口（后端内部调用）

返回完整字符串，供模块内部逻辑使用：

- `run_sentiment()`：非流式舆情分析
- `run_data_analysis()`：非流式基本面分析
- `run_duanyongping()`：非流式段永平分析

##### （3）辅助方法

- `_ensure_llm()`：获取全局 LLM 单例；
- `is_ready()`：检测系统是否初始化完成。

------

### 3.2 子智能体 `sub_agents/`

所有业务智能体分为两类：

- `ReActAgent`：工具调用 + 单次推理（数据分析、舆情、段永平）
- `ReflectionAgent`：多轮反思迭代（巴菲特、科技、融合评审）

#### 3.2.1 数据分析 Agent `data_analysis_agent.py`

- 框架范式：`ReActAgent`
- 依赖工具：`MXDataTool` 金融数据接口
- 绑定提示词：`data_analysis_prompt.py`
- 规则：工具仅允许调用 1 次，禁止重复请求；输出必须使用真实数值，禁用占位符。

#### 3.2.2 段永平 Agent `duanyongping_agent.py`

- 框架范式：`ReActAgent`
- 绑定提示词：`duanyongping_prompt.py`
- 分析维度：商业模式、管理层、财务、估值，风格务实直白。

#### 3.2.3 舆情分析 Agent `sentiment_agent.py`

- 框架范式：`ReActAgent`
- 依赖工具：`MXSearchTool` 资讯接口
- 绑定提示词：`sentiment_prompt.py`
- 能力：检索新闻 / 公告 / 研报，判断舆情倾向与潜在风险。

#### 3.2.4 巴菲特 Agent `advisor_agent.py`

- 框架范式：`ReflectionAgent`（初始分析→反思评审→优化重写）
- 绑定提示词：`advisor_prompt.py`
- 分析维度：能力圈、护城河、管理层、财务、估值、长期前景。

#### 3.2.5 科技供应链 Agent `serenity_agent.py`

- 框架范式：`ReflectionAgent`
- 绑定提示词：`serenity_prompt.py`
- 适用场景：AI、半导体、光通信等硬核科技赛道。

#### 3.2.6 双角色融合评审 Agent `fusion_role_agent.py`

- 框架范式：`ReflectionAgent`
- 绑定提示词：`fusion_role_prompt.py`
- 流程：整合报告 → 交叉挑错 → 优化输出综合报告。

#### 3.2.7 对话协调 Agent `coordinator_agent.py`

**路径**：`agents/sub_agents/coordinator_agent.py`

**核心定位**：全系统人机交互路由中枢，串联所有分析角色，是前端对话的唯一入口。

##### 一、全局常量（文本长度控制）

```
# 单角色独立输出字符上限
COORD_DUAN_MAX_CHARS = 2200
COORD_BUFFETT_MAX_CHARS = 2200
COORD_SERENITY_MAX_CHARS = 2200
# 单角色内容分段截断上限
COORD_MERGE_SECTION_MAX_CHARS = 3000
# 合并后整体建议字符上限
COORD_MERGE_OUTPUT_CHARS_HINT = 3000
# 多角色整合LLM最大生成长度
COORD_MERGE_MAX_TOKENS = 1200
```

##### 二、核心入口函数

```
coordinator_chat_stream(llm, user_message, history, agent_system)
```

完整执行流程：

1. **状态提示**：向前端推送「正在分析问题」状态；

2. **信息提取**：调用 `_extract_stock_info` 正则提取文本中的**股票代码、股票名称**；

3. 角色路由：通过 

   ```
   _select_agents
   ```

    判定需要调用的分析角色；

   - 优先使用 LLM 解析路由指令；
   - LLM 异常时，启用**本地关键词兜底匹配**；

4. 分支判断：

   - 无匹配角色：进入通用对话 / 功能引导；
   - 识别不到股票信息：引导用户补充名称 / 代码；
   - 正常匹配角色：串行调用对应智能体；

5. **结果收集**：分别执行段永平 / 巴菲特 / 科技 Agent，收集分析内容；

6. 结果整合：

   - 单个角色：直接截断原文输出；
   - 多个角色：调用 LLM 统一汇总、精简内容；整合失败则兜底分段展示；

7. **收尾**：追加免责提示，标记任务完成。

##### 三、内部工具函数

1. `_select_agents`：路由决策，返回待调用角色标识（`duanyongping`/`buffett`/`serenity`）；
2. `_parse_route_line`：清洗 LLM 返回的路由文本，过滤符号、多余前缀，解析合法角色；
3. `_extract_stock_info`：正则匹配 A 股代码（6/0/3 开头）、预设股票名称；
4. `_agents_label`：将英文标识转为中文名称，用于前端状态展示；
5. `_hard_cap_text`：调用文本截断工具，对内容做长度限制；
6. `_stream_aggregated_response`：多角色结果整合、流式输出；
7. `_handle_general`：无个股 / 无匹配角色时的通用对话与引导逻辑。

##### 四、调用规则

- 段永平：使用**非流式接口**获取完整文本；
- 巴菲特 / 科技 Agent：使用流式接口采集 `delta` 正文并拼接；
- 全程控制台输出 `DEBUG` 日志，方便本地调试排查问题。

------

### 3.3 提示词模块 `prompts/`

所有智能体规则、角色话术、输出格式全部独立管理，**改业务无需改代码**：

1. `data_analysis_prompt.py`：数据分析规则、工具调用要求、输出模板；
2. `duanyongping_prompt.py`：段永平投资理念与分析框架；
3. `sentiment_prompt.py`：舆情分析规则、工具调用语法；
4. `advisor_prompt.py`：巴菲特三轮分析全套提示词；
5. `serenity_prompt.py`：科技赛道分析与评审规则；
6. `fusion_role_prompt.py`：双角色对抗评审三阶段提示词；
7. `coordinator_prompt.py`：协调器路由判断规则。

------

### 3.4 工具模块 `tools/`

#### 3.4.1 文本截断 `text_truncation.py`

核心函数：`truncate_at_natural_boundary`

- 截断优先级：双换行段落 > 单换行 > 句末标点 > 空格 > 硬截断；
- 特殊适配：自动区分数字小数点（如 `1688.38` 不会被误截断）；
- 配套单元测试：覆盖短文本、段落、句子、金融数字等场景。

#### 3.4.2 金融数据工具 `mx_data_tool.py`

- 继承框架标准 `Tool` 类，懒加载底层模块；
- 校验密钥、异常捕获；
- 读取接口返回的 Markdown 数据，格式化后交付 Agent 分析。

#### 3.4.3 资讯搜索工具 `mx_search_tool.py`

- 检索新闻 / 公告 / 研报，自动分类资讯类型；
- 限制展示条数与单条长度，格式化输出内容。

------

### 3.5 配置模块

#### 3.5.1 全局配置 `config.py`

基于 `pydantic + python-dotenv` 加载 `.env`，核心配置：

- 服务：端口、跨域、调试模式；
- 密钥：`mx_apikey` 金融接口密钥；
- LLM：密钥、地址、模型名、超时、温度；
- Agent 参数：各反思型智能体迭代轮数；
- 路径：外部 Skill 模块地址；
- 工具函数：配置校验、配置打印、跨域地址解析。

#### 3.5.2 LLM 服务 `llm_service.py`

- 全局单例管理 LLM 实例，全局仅初始化一次；
- 统一参数配置，所有 Agent 共用，节省资源；
- 提供 `reset_llm()` 重置接口。

### 3.6 服务模块 `services/`

存放后端接口、请求处理、公共服务类代码，支撑前后端交互。

### 3.7 测试模块 `test/`

全量功能测试脚本，覆盖初始化、所有 Agent、所有工具，用于本地联调、回归测试：

|            脚本名             |        测试内容         |
| :---------------------------: | :---------------------: |
|        `test_init.py`         | 系统 + 所有智能体初始化 |
| `test_data_analysis_agent.py` |     基本面数据分析      |
|   `test_sentiment_agent.py`   |        舆情分析         |
|    `test_buffett_agent.py`    |     巴菲特价值分析      |
|   `test_serenity_agent.py`    |     科技供应链分析      |
|       `test_fusion.py`        |     双角色融合评审      |
|  `test_coordinator_agent.py`  |    对话协调器全流程     |
|    `test_mx_data_tool.py`     |      金融数据工具       |
|   `test_mx_search_tool.py`    |      资讯搜索工具       |
|   `test_text_truncation.py`   |    文本截断单元测试     |

### 3.8 外部依赖模块

- `HelloAgents Optimized`：核心智能体框架；
- `miaoxiang/`：产生的本地文件；
- `skills/`：底层金融技能包（`mx-finance-data`、`mx-finance-search`）。

------

## 四、环境部署与运行

### 4.1 环境要求

- Python 版本：`3.9 ~ 3.12`
- 依赖安装：

```
# 激活虚拟环境后执行
pip install -r requirements.txt
```

- 前置目录：`HelloAgents Optimized`、`skills` 与项目根目录同级。

### 4.2 环境配置 `.env`

项目根目录创建 `.env` 文件（**禁止提交代码仓库**）：

```
# 金融接口密钥
MX_APIKEY=你的接口密钥

# 大模型配置
LLM_API_KEY=你的大模型密钥
LLM_BASE_URL=大模型接口地址
LLM_MODEL_ID=模型名称
LLM_TIMEOUT=180

# 调试开关
DEBUG=false
```

### 4.4 本地运行

```
python -m venv .venv
.venv\Scripts\Activate
```

#### 2. 执行测试

```
# 优先检测环境
python test_init.py

# 按需运行功能测试
python test_buffett_agent.py
python test_coordinator_agent.py
```

#### 3. 代码调用示例

```
from agents.agent_system import get_agent_system

# 获取全局单例
system = get_agent_system()

# 调用对话协调器（核心交互入口）
history = []
for msg in system.chat_stream("分析贵州茅台", history):
    print(msg)
```

### 4.5 流式输出事件规范

所有流式接口统一字段，前端可按 `type` 解析渲染：

|  事件类型  |          说明          |
| :--------: | :--------------------: |
|   `meta`   | 股票代码、名称等元数据 |
|  `status`  |      流程状态提示      |
| `thinking` |  思考 / 角色调用提示   |
|  `delta`   |      正文流式内容      |
| `thought`  |      智能推理过程      |
|  `split`   |      模块分段标记      |
| `summary`  |    总结 / 免责文案     |
|   `done`   |        任务结束        |
|  `error`   |        异常信息        |

------

## 五、核心参数配置

### 5.1 智能体反思轮数（`config.py`）

```
# 巴菲特反思迭代次数
buffett_max_reflections = 0
# 科技Agent反思迭代次数
serenity_max_reflections = 1
# 融合评审迭代次数
fusion_role_max_reflections = 1
```

数值越大分析越严谨，运行耗时越长。

### 5.2 文本长度限制（`coordinator_agent.py`）

```
COORD_DUAN_MAX_CHARS = 2200       # 段永平单篇上限
COORD_BUFFETT_MAX_CHARS = 2200    # 巴菲特单篇上限
COORD_SERENITY_MAX_CHARS = 2200  # 科技分析单篇上限
```

用于限制输出长度，适配前端展示。

------

## 六、常见问题与解决方案

1. 系统初始化失败

   检查 **.env** 密钥、目录结构、LLM 超时时间（建议调至 200~300s）。

2. 金融工具报错 MX_APIKEY 未配置

   核对  **.env** 内  **mx_apikey**，确认接口权限与调用频率。

3. 文本截断异常检查 **text_truncation.py** 逻辑，或上调字符限制。

4. 提示词不生效检查文件导入路径、占位符（**{stock_code}** 等）是否正常替换。

5. 协调器路由错误

   补充关键词、检查 LLM 路由提示词，或使用本地兜底关键词。

## 七、完整项目目录结构

```
StockAgents/
├── .venv/                     # Python 虚拟环境
├── agents/                    # 项目核心代码
│   ├── agent_system.py        # 全局调度中心
│   ├── config.py              # 全局配置
│   ├── llm_service.py          # LLM 单例服务
│   ├── sub_agents/            # 所有业务智能体
│   │   ├── advisor_agent.py
│   │   ├── data_analysis_agent.py
│   │   ├── duanyongping_agent.py
│   │   ├── fusion_role_agent.py
│   │   ├── sentiment_agent.py
│   │   ├── serenity_agent.py
│   │   └── coordinator_agent.py  # 对话协调器
│   ├── tools/                 # 通用&金融工具
│   │   ├── text_truncation.py
│   │   ├── mx_data_tool.py
│   │   └── mx_search_tool.py
│   ├── prompts/              # 全部提示词模板
│   └── services/              # 后端服务相关
├── tests/                     # 全量测试脚本
├── HelloAgents Optimized/     # 核心智能体框架
├── miaoxiang/                 # 妙想接口封装
├── skills/                    # 外部金融技能包
│   ├── mx-finance-data/
│   └── mx-finance-search/
├── .env                       # 环境密钥（禁止提交）
├── .env.example               # 环境配置模板
├── .gitignore                 # Git 忽略规则
├── pyproject.toml             # 项目配置
├── requirements.txt           # 依赖清单
└── README.md                  # 项目文档（本文）
```

------

## 九、使用小贴士

1. 开发调试优先运行 `test_init.py` 校验整体环境；
2. 所有密钥、路径、规则统一配置化，禁止硬编码；
3. 本地调试可将反思轮数设为 0 提速，正式环境建议 1~2；
4. 线上部署关闭 `DEBUG`，严格限制 `.env` 文件权限；
5. 系统所有分析内容仅作研究参考，不构成投资建议。

