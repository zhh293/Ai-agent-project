package com.yupi.yuaiagent.rag;

import org.springframework.ai.chat.prompt.PromptTemplate;
import org.springframework.ai.rag.generation.augmentation.ContextualQueryAugmenter;

/**
 * 创建上下文查询增强器的工厂
 * <p>
 * 该类的主要作用是配置 RAG（检索增强生成）流程中的上下文处理逻辑。
 * 具体实现了当无法从知识库中检索到相关内容（上下文为空）时的兜底策略：
 * 强制返回一段预设的提示语，告知用户仅支持回答恋爱相关问题，从而避免 AI 在缺乏知识库支持时“胡言乱语”或回答越界问题。
 */
public class LoveAppContextualQueryAugmenterFactory {

    public static ContextualQueryAugmenter createInstance() {
        PromptTemplate emptyContextPromptTemplate = new PromptTemplate("""
                你应该输出下面的内容：
                抱歉，我只能回答恋爱相关的问题，别的没办法帮到您哦，
                有问题可以联系编程导航客服 https://codefather.cn
                """);
        return ContextualQueryAugmenter.builder()
                .allowEmptyContext(false)
                .emptyContextPromptTemplate(emptyContextPromptTemplate)
                .build();
    }
}
