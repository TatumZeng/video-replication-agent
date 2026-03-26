"""
文案重写模块
使用免费大模型修改文案，保持原意但改变表达方式
"""

import json
import re
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

from loguru import logger
import requests
from transformers import AutoTokenizer, AutoModelForCausalLM
import torch

from config import MODEL_CONFIG, API_CONFIG


class RewriteStyle(Enum):
    """重写风格"""
    HUMOROUS = "humorous"  # 幽默风趣
    FORMAL = "formal"      # 正式专业
    CASUAL = "casual"      # 轻松随意
    PERSUASIVE = "persuasive"  # 有说服力
    CONCISE = "concise"    # 简洁明了
    CREATIVE = "creative"  # 创意新颖


@dataclass
class RewriteConfig:
    """重写配置"""
    style: RewriteStyle = RewriteStyle.CASUAL
    max_length: int = 500
    temperature: float = 0.7
    top_p: float = 0.9
    repetition_penalty: float = 1.1
    preserve_keywords: bool = True
    add_hashtags: bool = True


class TextRewriter:
    """文案重写器"""
    
    def __init__(self, use_local_model: bool = True):
        self.use_local_model = use_local_model
        self.local_model = None
        self.local_tokenizer = None
        self.api_config = API_CONFIG
        
        if use_local_model:
            self._load_local_model()
    
    def _load_local_model(self):
        """加载本地模型"""
        try:
            model_name = MODEL_CONFIG["text_rewrite"]["model_name"]
            device = MODEL_CONFIG["text_rewrite"]["device"]
            
            logger.info(f"加载本地模型: {model_name}")
            logger.info(f"使用设备: {device}")
            
            # 加载tokenizer和模型
            self.local_tokenizer = AutoTokenizer.from_pretrained(
                model_name,
                trust_remote_code=True
            )
            
            self.local_model = AutoModelForCausalLM.from_pretrained(
                model_name,
                torch_dtype=torch.float16 if device == "cuda" else torch.float32,
                device_map="auto" if device == "cuda" else None,
                trust_remote_code=True
            )
            
            if device == "cpu":
                self.local_model = self.local_model.to(device)
            
            logger.success("本地模型加载完成")
            
        except Exception as e:
            logger.error(f"加载本地模型失败: {e}")
            logger.warning("将回退到API模式")
            self.use_local_model = False
    
    def rewrite(self, original_text: str, config: Optional[RewriteConfig] = None) -> Dict:
        """
        重写文案
        
        Args:
            original_text: 原始文案
            config: 重写配置
            
        Returns:
            Dict: 重写结果
        """
        if config is None:
            config = RewriteConfig()
        
        try:
            logger.info(f"开始重写文案，风格: {config.style.value}")
            logger.debug(f"原始文案: {original_text[:100]}...")
            
            # 预处理文本
            cleaned_text = self._preprocess_text(original_text)
            
            # 提取关键词
            keywords = self._extract_keywords(cleaned_text)
            
            # 生成提示词
            prompt = self._create_prompt(cleaned_text, config, keywords)
            
            # 使用模型重写
            if self.use_local_model and self.local_model is not None:
                rewritten_text = self._rewrite_with_local_model(prompt, config)
            else:
                rewritten_text = self._rewrite_with_api(prompt, config)
            
            # 后处理
            final_text = self._postprocess_text(rewritten_text, config, keywords)
            
            # 生成变体
            variants = self._generate_variants(final_text, config)
            
            result = {
                'original_text': original_text,
                'rewritten_text': final_text,
                'keywords': keywords,
                'variants': variants,
                'style': config.style.value,
                'length_original': len(original_text),
                'length_rewritten': len(final_text),
                'similarity_score': self._calculate_similarity(original_text, final_text)
            }
            
            logger.success(f"文案重写完成")
            logger.info(f"原文长度: {len(original_text)}字符")
            logger.info(f"重写后长度: {len(final_text)}字符")
            logger.info(f"相似度: {result['similarity_score']:.2f}")
            
            return result
            
        except Exception as e:
            logger.error(f"文案重写失败: {e}")
            raise
    
    def _preprocess_text(self, text: str) -> str:
        """预处理文本"""
        # 移除多余空格和换行
        text = re.sub(r'\s+', ' ', text.strip())
        
        # 移除特殊字符但保留中文标点
        text = re.sub(r'[^\w\s\u4e00-\u9fff，。！？；："\'、]', '', text)
        
        return text
    
    def _extract_keywords(self, text: str) -> List[str]:
        """提取关键词"""
        # 简单的关键词提取：按词频和长度
        words = re.findall(r'[\u4e00-\u9fff]+|\w+', text.lower())
        
        # 过滤停用词
        stopwords = {'的', '了', '在', '是', '我', '有', '和', '就', '不', '人', '都', '一', '一个', '上', '也', '很', '到', '说', '要', '去', '你', '会', '着', '没有', '看', '好', '自己', '这'}
        filtered_words = [w for w in words if w not in stopwords and len(w) > 1]
        
        # 计算词频
        from collections import Counter
        word_freq = Counter(filtered_words)
        
        # 取前10个关键词
        keywords = [word for word, _ in word_freq.most_common(10)]
        
        return keywords
    
    def _create_prompt(self, text: str, config: RewriteConfig, keywords: List[str]) -> str:
        """创建提示词"""
        style_descriptions = {
            RewriteStyle.HUMOROUS: "用幽默风趣的方式改写，加入一些笑点和网络流行语",
            RewriteStyle.FORMAL: "用正式专业的语言改写，适合商务场合",
            RewriteStyle.CASUAL: "用轻松随意的口语化方式改写，像朋友聊天一样",
            RewriteStyle.PERSUASIVE: "用有说服力的方式改写，突出优点和价值",
            RewriteStyle.CONCISE: "用简洁明了的方式改写，去掉冗余内容",
            RewriteStyle.CREATIVE: "用创意新颖的方式改写，加入一些独特的表达"
        }
        
        style_desc = style_descriptions.get(config.style, "用自然的方式改写")
        
        prompt = f"""请根据以下要求改写文案：

原始文案：{text}

改写要求：
1. {style_desc}
2. 保持原意不变
3. 长度控制在{config.max_length}字以内
4. 语言流畅自然
5. 适合短视频平台发布

{"5. 保留以下关键词：" + "、".join(keywords) if config.preserve_keywords and keywords else ""}
{"6. 添加3-5个相关话题标签" if config.add_hashtags else ""}

改写后的文案："""
        
        return prompt
    
    def _rewrite_with_local_model(self, prompt: str, config: RewriteConfig) -> str:
        """使用本地模型重写"""
        try:
            inputs = self.local_tokenizer(
                prompt,
                return_tensors="pt",
                max_length=512,
                truncation=True
            )
            
            if MODEL_CONFIG["text_rewrite"]["device"] == "cuda":
                inputs = {k: v.cuda() for k, v in inputs.items()}
            
            with torch.no_grad():
                outputs = self.local_model.generate(
                    **inputs,
                    max_new_tokens=config.max_length,
                    temperature=config.temperature,
                    top_p=config.top_p,
                    repetition_penalty=config.repetition_penalty,
                    do_sample=True,
                    pad_token_id=self.local_tokenizer.eos_token_id
                )
            
            response = self.local_tokenizer.decode(outputs[0], skip_special_tokens=True)
            
            # 提取生成的文本（去掉提示词部分）
            if response.startswith(prompt):
                response = response[len(prompt):].strip()
            
            return response
            
        except Exception as e:
            logger.error(f"本地模型重写失败: {e}")
            raise
    
    def _rewrite_with_api(self, prompt: str, config: RewriteConfig) -> str:
        """使用API重写"""
        # 尝试不同的API
        apis_to_try = ['qwen', 'openai', 'chatglm']
        
        for api_name in apis_to_try:
            try:
                api_config = self.api_config.get(api_name, {})
                api_key = api_config.get('api_key', '')
                
                if not api_key:
                    continue
                
                if api_name == 'openai':
                    return self._call_openai_api(prompt, config, api_config)
                elif api_name == 'qwen':
                    return self._call_qwen_api(prompt, config, api_config)
                elif api_name == 'chatglm':
                    return self._call_chatglm_api(prompt, config, api_config)
                    
            except Exception as e:
                logger.warning(f"{api_name} API调用失败: {e}")
                continue
        
        # 如果所有API都失败，使用简单的规则重写
        logger.warning("所有API调用失败，使用规则重写")
        return self._rule_based_rewrite(prompt, config)
    
    def _call_openai_api(self, prompt: str, config: RewriteConfig, api_config: Dict) -> str:
        """调用OpenAI API"""
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_config['api_key']}"
        }
        
        data = {
            "model": api_config.get("model", "gpt-3.5-turbo"),
            "messages": [{"role": "user", "content": prompt}],
            "temperature": config.temperature,
            "max_tokens": config.max_length
        }
        
        response = requests.post(
            f"{api_config['base_url']}/chat/completions",
            headers=headers,
            json=data,
            timeout=30
        )
        
        response.raise_for_status()
        result = response.json()
        
        return result["choices"][0]["message"]["content"].strip()
    
    def _call_qwen_api(self, prompt: str, config: RewriteConfig, api_config: Dict) -> str:
        """调用通义千问API"""
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_config['api_key']}"
        }
        
        data = {
            "model": api_config.get("model", "qwen-turbo"),
            "input": {"messages": [{"role": "user", "content": prompt}]},
            "parameters": {
                "temperature": config.temperature,
                "max_tokens": config.max_length
            }
        }
        
        response = requests.post(
            f"{api_config['base_url']}/chat/completions",
            headers=headers,
            json=data,
            timeout=30
        )
        
        response.raise_for_status()
        result = response.json()
        
        return result["output"]["choices"][0]["message"]["content"].strip()
    
    def _call_chatglm_api(self, prompt: str, config: RewriteConfig, api_config: Dict) -> str:
        """调用ChatGLM API（本地部署）"""
        headers = {
            "Content-Type": "application/json"
        }
        
        if api_config['api_key']:
            headers["Authorization"] = f"Bearer {api_config['api_key']}"
        
        data = {
            "model": api_config.get("model", "chatglm3-6b"),
            "messages": [{"role": "user", "content": prompt}],
            "temperature": config.temperature,
            "max_tokens": config.max_length
        }
        
        response = requests.post(
            f"{api_config['base_url']}/chat/completions",
            headers=headers,
            json=data,
            timeout=60
        )
        
        response.raise_for_status()
        result = response.json()
        
        return result["choices"][0]["message"]["content"].strip()
    
    def _rule_based_rewrite(self, text: str, config: RewriteConfig) -> str:
        """基于规则的重写（备用方案）"""
        # 简单的同义词替换
        synonym_map = {
            "很好": ["很棒", "不错", "优秀", "出色"],
            "喜欢": ["爱好", "钟爱", "青睐", "中意"],
            "漂亮": ["美丽", "好看", "靓丽", "迷人"],
            "开心": ["快乐", "高兴", "愉快", "喜悦"],
            "重要": ["关键", "要紧", "重大", "主要"]
        }
        
        rewritten = text
        for original, synonyms in synonym_map.items():
            if original in rewritten:
                import random
                replacement = random.choice(synonyms)
                rewritten = rewritten.replace(original, replacement)
        
        # 根据风格调整
        if config.style == RewriteStyle.HUMOROUS:
            humorous_suffixes = ["哈哈哈", "笑死", "太搞笑了", "绝了"]
            import random
            if random.random() > 0.5:
                rewritten += " " + random.choice(humorous_suffixes)
        
        return rewritten
    
    def _postprocess_text(self, text: str, config: RewriteConfig, keywords: List[str]) -> str:
        """后处理文本"""
        # 清理多余空格
        text = re.sub(r'\s+', ' ', text.strip())
        
        # 确保保留关键词
        if config.preserve_keywords:
            for keyword in keywords:
                if keyword not in text:
                    # 在合适位置添加关键词
                    sentences = re.split(r'[。！？]', text)
                    if sentences:
                        sentences[0] += f" {keyword}"
                        text = '。'.join(sentences)
        
        # 添加话题标签
        if config.add_hashtags:
            hashtags = self._generate_hashtags(text, keywords)
            if hashtags:
                text += "\n\n" + " ".join(hashtags)
        
        return text
    
    def _generate_hashtags(self, text: str, keywords: List[str]) -> List[str]:
        """生成话题标签"""
        hashtags = []
        
        # 使用关键词
        for keyword in keywords[:3]:
            hashtags.append(f"#{keyword}")
        
        # 添加通用标签
        generic_tags = ["短视频", "热门", "爆款", "推荐"]
        for tag in generic_tags[:2]:
            hashtags.append(f"#{tag}")
        
        return hashtags
    
    def _generate_variants(self, text: str, config: RewriteConfig, num_variants: int = 3) -> List[str]:
        """生成变体文案"""
        variants = []
        
        # 简单的变体生成：调整开头和结尾
        openings = ["大家好，", "今天分享，", "来看这个，", "不得不说，", "必须推荐，"]
        closings = ["你觉得呢？", "快来试试！", "值得一看！", "太棒了！", "分享给大家！"]
        
        import random
        
        for i in range(num_variants):
            # 随机选择开头和结尾
            opening = random.choice(openings) if random.random() > 0.5 else ""
            closing = random.choice(closings) if random.random() > 0.5 else ""
            
            variant = f"{opening}{text}{closing}"
            variants.append(variant)
        
        return variants
    
    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """计算文本相似度（简单版本）"""
        # 使用Jaccard相似度
        set1 = set(text1)
        set2 = set(text2)
        
        if not set1 or not set2:
            return 0.0
        
        intersection = len(set1.intersection(set2))
        union = len(set1.union(set2))
        
        return intersection / union if union > 0 else 0.0
    
    def batch_rewrite(self, texts: List[str], config: Optional[RewriteConfig] = None) -> List[Dict]:
        """批量重写文案"""
        results = []
        
        for i, text in enumerate(texts):
            try:
                logger.info(f"处理第{i+1}/{len(texts)}个文案")
                result = self.rewrite(text, config)
                results.append(result)
            except Exception as e:
                logger.error(f"第{i+1}个文案重写失败: {e}")
                results.append({
                    'original_text': text,
                    'error': str(e)
                })
        
        return results


# 单例模式
_rewriter_instance = None

def get_rewriter(use_local_model: bool = True) -> TextRewriter:
    """获取重写器实例"""
    global _rewriter_instance
    if _rewriter_instance is None:
        _rewriter_instance = TextRewriter(use_local_model)
    return _rewriter_instance


if __name__ == "__main__":
    # 测试代码
    rewriter = TextRewriter(use_local_model=False)
    
    test_text = "这个产品真的很好用，我非常喜欢它的设计，外观漂亮，使用起来也很开心，对我来说很重要。"
    
    try:
        result = rewriter.rewrite(test_text, RewriteConfig(style=RewriteStyle.HUMOROUS))
        print(f"原始文案: {result['original_text']}")
        print(f"重写文案: {result['