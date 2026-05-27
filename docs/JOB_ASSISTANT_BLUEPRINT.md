# 找工作助手 Vibe Coding 蓝图

## 项目定位

把当前 `rag-agent` 从通用 Research Assistant 改造成一个面向求职准备的个人工作台。核心体验不是“上传文档后问答”，而是围绕一个求职者的简历、目标岗位、面试题库和笔试知识库，持续沉淀可检索、可练习、可复盘的求职资料。

推荐产品名：

- Job Compass
- OfferPilot
- 求职导航台
- 找工作助手

## 当前项目可复用能力

- FastAPI 后端已经具备 `/api/upload`、`/api/chat`、`/api/export`。
- 上传解析已支持 `.txt`、`.pdf`、`.md`、`.docx`。
- RAG 基础链路已经有：文本切分、embedding、FAISS 存储、相似检索。
- Agent 流程已具备：Planner -> Retriever -> Analyst -> Writer。
- 前端已有完整聊天界面、上传区、文档列表、SSE 流式输出、导出文档能力。
- 根目录已有 `央国企科技岗笔试精讲(1).pdf`，适合作为第一批行测/笔试知识库种子资料。

## 目标用户

主要面向正在求职或转岗的人，尤其是：

- AI 产品经理 / 产品经理方向候选人。
- 准备大厂 AI 产品、产品岗面试的人。
- 准备国央企科技岗、数字化岗、信息化岗、产品/项目岗笔试的人。
- 希望把自己的简历、面经、题库都放进一个可对话知识库里的人。

## 三条核心业务线

### 1. 简历分析与改进

上传简历后，系统自动识别并生成：

- 候选人画像：年限、行业、项目类型、技术/产品关键词。
- 优势方向：AI 产品、B 端产品、数据产品、增长、ToB SaaS、项目管理等。
- 岗位匹配建议：适合投递的岗位类型、公司类型、关键词。
- 简历问题诊断：表达模糊、结果量化不足、项目结构不清、缺少业务指标等。
- 改写建议：按 STAR / AARRR / 产品项目复盘结构重写项目经历。
- 面试追问预测：基于简历项目生成高频追问和参考回答。

建议新增接口：

- `POST /api/resume/analyze`
- `POST /api/resume/rewrite`
- `POST /api/resume/interview-questions`

### 2. AI 产品 / 产品经理面经与模拟面试

沉淀大厂 AI 产品和产品经理内容：

- 面经题库整理：按公司、岗位、题型、能力项分类。
- 高频题总结：自我介绍、项目深挖、产品设计、数据分析、AI 产品理解、商业化、Agent/RAG/多模态等。
- 模拟面试：系统扮演面试官，逐题追问，记录回答。
- 回答评分：结构性、业务理解、产品判断、AI 技术理解、表达清晰度。
- 复盘报告：优势、短板、下一轮训练建议。

建议题库标签：

- `company`: 字节、阿里、腾讯、美团、百度、京东、小红书等
- `role`: AI 产品经理、产品经理、策略产品、数据产品、平台产品
- `topic`: 自我介绍、项目深挖、产品设计、AI Agent、RAG、多模态、数据指标、商业化
- `difficulty`: easy / medium / hard

建议新增接口：

- `GET /api/interview/questions`
- `POST /api/interview/start`
- `POST /api/interview/answer`
- `POST /api/interview/report`

### 3. 国央企行测 / 科技岗笔试学习

以 `央国企科技岗笔试精讲(1).pdf` 为起点，构建笔试知识库：

- PDF 入库：章节切分、知识点抽取、题型归类。
- 知识点学习：行测、资料分析、言语理解、判断推理、数量关系、科技岗常识。
- 题目练习：后续补充题库后支持刷题、解析、错题本。
- 模拟考试：按题型和时间限制生成练习。
- 错题复盘：记录错因、关联知识点、推荐补练题。

建议题库结构：

```json
{
  "id": "question_id",
  "source": "央国企科技岗笔试精讲",
  "category": "资料分析",
  "knowledge_point": "增长率与基期量",
  "question": "...",
  "options": ["A", "B", "C", "D"],
  "answer": "C",
  "explanation": "...",
  "difficulty": "medium",
  "tags": ["国央企", "科技岗", "行测"]
}
```

建议新增接口：

- `POST /api/exam/import`
- `GET /api/exam/knowledge-points`
- `GET /api/exam/questions`
- `POST /api/exam/submit`
- `GET /api/exam/mistakes`

## 推荐信息架构

前端从单一聊天页改成四个工作区：

1. 简历诊断
   - 上传简历
   - 优势方向
   - 简历改进
   - 简历追问

2. 面试训练
   - 题库浏览
   - 模拟面试
   - 回答评分
   - 复盘报告

3. 国央企笔试
   - 知识点学习
   - 刷题练习
   - 错题本
   - 模拟卷

4. 求职知识库
   - 上传资料
   - 文档检索
   - 资料问答
   - 导出总结

## 后端改造建议

### 目录结构

```text
backend/
  api/
    chat.py
    upload.py
    resume.py
    interview.py
    exam.py
    export.py
  agent/
    nodes.py
    prompts.py
    graph.py
  rag/
    retriever.py
    docstore.py
    collections.py
  services/
    resume_service.py
    interview_service.py
    exam_service.py
  schemas/
    resume.py
    interview.py
    exam.py
```

### RAG collection 拆分

当前 FAISS 是一个总库。建议改成多 collection：

- `resume`: 用户简历和个人经历
- `interview`: 面经、题库、回答模板
- `exam`: 国央企笔试知识点和题目
- `general`: 其他求职资料

每次上传文档时选择用途，写入对应 collection，检索时按功能限定范围。

## Prompt 方向

### 简历分析系统提示词

角色：资深 AI 产品经理求职教练 + 简历评审官。

输出必须包含：

- 候选人画像
- 3-5 个优势方向
- 适合投递岗位
- 简历主要问题
- 按优先级排序的修改建议
- 可直接替换的项目经历改写示例
- 面试官可能追问的问题

### 模拟面试系统提示词

角色：大厂 AI 产品经理面试官。

流程：

1. 先问 1 个问题。
2. 等用户回答后追问。
3. 每轮给简短反馈，不提前泄露完整答案。
4. 结束时输出评分和改进建议。

### 行测学习系统提示词

角色：国央企科技岗笔试教练。

要求：

- 先讲知识点，再给例题。
- 解题过程要分步骤。
- 记录常见坑点。
- 对错题给出同类补练建议。

## 数据来源规划

第一阶段：

- 用户上传简历。
- 根目录 `央国企科技岗笔试精讲(1).pdf`。
- 用户手动补充面经 Markdown / PDF。

第二阶段：

- 搜索并整理公开面经。
- 构建 AI 产品经理题库。
- 手动维护国央企题库 JSON。

第三阶段：

- 支持自动生成练习题。
- 支持错题本和学习进度。
- 支持岗位 JD 上传后做“简历-JD 匹配分析”。

## 迭代路线

### Milestone 1: 重新定位与最小闭环

- 替换前端品牌文案为“找工作助手”。
- 保留聊天和上传能力。
- 新增模式切换：简历诊断 / 面试训练 / 国央企笔试。
- 优化 prompts，使回答进入求职场景。
- 把 `央国企科技岗笔试精讲(1).pdf` 入库。

### Milestone 2: 简历助手

- 新增简历上传类型。
- 自动生成简历分析报告。
- 支持一键生成简历改写版本。
- 支持基于简历生成模拟面试问题。

### Milestone 3: 面试训练

- 建立面经题库数据格式。
- 增加模拟面试状态机。
- 增加回答评分和复盘报告。

### Milestone 4: 国央企笔试

- 抽取 PDF 知识点。
- 增加题库 JSON 导入。
- 增加刷题、判分、解析、错题本。

### Milestone 5: 求职工作台

- 增加用户目标岗位/JD。
- 做简历-JD 匹配分析。
- 输出投递建议和准备计划。

## 下一步建议

优先做 Milestone 1，不急着大拆后端：

1. 改前端品牌和引导问题。
2. 增加 `mode` 参数传给 `/api/chat`。
3. 在后端按 mode 选择不同系统提示词。
4. 加一个脚本把根目录 PDF 导入 `exam` collection。
5. 做一个“简历分析报告”的固定输出模板。

