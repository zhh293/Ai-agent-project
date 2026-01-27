# 项目功能与亮点总结 (Project Summary)

## 1. 项目概览
本项目 (`yu-ai-agent`) 是一个基于 **Spring Boot 3.4.4** 和 **Spring AI Alibaba** 构建的现代化 AI 智能体开发框架。它集成了多种先进的 AI 模式，包括自主智能体 (Autonomous Agents)、检索增强生成 (RAG) 和工具调用 (Tool Calling)，旨在提供灵活且强大的 AI 应用开发能力。

## 2. 核心功能模块

### 2.1 智能体 (Agents)
*   **YuManus (超级智能体)**:
    *   **定位**: 一个全能型的 AI 助手，模仿 "Manus" 的概念。
    *   **能力**: 具备自主规划能力 (ReAct 模式)，能够根据用户需求自动拆解任务，并主动调用工具来解决复杂问题。
    *   **交互**: 支持多步执行 (Max Steps: 20)，每一步都会记录执行结果并规划下一步，直到任务完成或终止。
*   **LoveApp (恋爱大师应用)**:
    *   **定位**: 专注于恋爱心理领域的垂直应用。
    *   **场景**: 覆盖单身（脱单）、恋爱（磨合）、已婚（家庭）三大场景。
    *   **特色**: 能够生成结构化的“恋爱报告”，并结合 RAG 技术提供基于专业知识库的建议。

### 2.2 检索增强生成 (RAG)
项目实现了多种 RAG 策略，以增强 AI 回答的准确性和专业性：
*   **云端 RAG**: 集成阿里云百炼 (DashScope) 的知识库服务，连接名为“恋爱大师”的云端知识库。
*   **本地 RAG**: 集成 PGVector (PostgreSQL) 作为向量数据库，支持本地文档的向量化存储与检索。
*   **查询重写 (Query Rewriting)**: 在检索前对用户问题进行改写，提高检索命中率。

### 2.3 丰富的工具箱 (Tools)
智能体配备了多种实用工具，赋予其操作现实世界的能力：
*   **文件操作**: 支持读取和写入本地文件 (`FileOperationTool`)。
*   **网络搜索**: 集成 SearchAPI，支持使用百度搜索引擎获取实时信息 (`WebSearchTool`)。
*   **网页抓取**: 使用 Jsoup 解析 HTML，提取网页内容 (`WebScrapingTool`)。
*   **终端控制**: 允许执行系统终端命令 (cmd.exe)，具备极高的扩展性 (`TerminalOperationTool`)。
*   **PDF 生成**: 集成 iText 库，支持生成包含中文内容的 PDF 文档 (`PDFGenerationTool`)。
*   **资源下载**: 支持从网络下载文件 (`ResourceDownloadTool`)。

### 2.4 对话记忆 (Memory)
*   **内存记忆**: 基于滑动窗口 (`MessageWindowChatMemory`)，保留最近 N 轮对话。
*   **持久化记忆**: 支持基于文件的对话记忆存储 (`FileBasedChatMemory`)，确保重启后对话上下文不丢失。

## 3. 项目亮点

1.  **前沿技术栈**: 率先采用 Spring AI Alibaba 和 Spring Boot 3.4+，紧跟 Java AI 开发潮流。
2.  **自主决策能力**: `YuManus` 智能体不仅仅是问答机器人，它能像人类程序员一样思考、规划并使用工具（如搜索资料、写代码、运行命令）来完成闭环任务。
3.  **多模态交互**: 支持同步对话、流式对话 (SSE)、结构化对象输出 (JSON/Java Bean) 等多种交互模式。
4.  **灵活的 RAG 架构**: 同时支持云端托管知识库和本地向量数据库，可根据数据隐私和成本需求灵活切换。
5.  **实战导向**: 包含 `LoveApp` 这样一个完整的垂直领域应用案例，展示了从 Prompt 设计、记忆管理到 RAG 增强的完整链路。
6.  **可扩展性**: 提供了统一的工具注册机制 (`ToolRegistration`) 和 Agent 基类，方便开发者扩展新的工具和智能体。

## 4. 技术依赖
*   **核心框架**: Spring Boot, Spring AI, Spring AI Alibaba
*   **大模型服务**: 阿里云通义千问 (DashScope), Ollama (本地模型)
*   **向量存储**: PGVector
*   **工具库**: Hutool, Jsoup, iText (PDF), Knife4j (API 文档)
