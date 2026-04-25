import os
import base64
import json
from typing import Any, List, Optional, Dict, Union
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_core.chat_models import BaseChatModel
from langchain_core.outputs import ChatResult, ChatGeneration
from pydantic import Field


class QwenVLChatModel(BaseChatModel):
    api_key: Optional[str] = None
    model_name: str = Field(default="qwen-vl-plus")
    api_url: str = Field(
        default="https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
    )
    timeout: int = Field(default=120)

    def __init__(self, api_key: Optional[str] = None, **kwargs):
        super().__init__(**kwargs)
        self.api_key = api_key or os.environ.get('DASHSCOPE_API_KEY')

    @property
    def _llm_type(self) -> str:
        return "qwen-vl-plus"

    def _convert_messages_to_dict(self, messages: List[BaseMessage]) -> List[Dict]:
        result = []
        for msg in messages:
            if isinstance(msg, HumanMessage):
                content = []
                if hasattr(msg, 'content') and isinstance(msg.content, list):
                    for item in msg.content:
                        if isinstance(item, dict):
                            content.append(item)
                        elif isinstance(item, str):
                            content.append({"type": "text", "text": item})
                elif isinstance(msg.content, str):
                    content = [{"type": "text", "text": msg.content}]
                else:
                    content = [{"type": "text", "text": str(msg.content)}]

                result.append({
                    "role": "user",
                    "content": content
                })
            elif isinstance(msg, SystemMessage):
                result.append({
                    "role": "system",
                    "content": msg.content
                })
            else:
                result.append({
                    "role": "assistant",
                    "content": msg.content
                })
        return result

    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        **kwargs: Any
    ) -> ChatResult:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model_name,
            "messages": self._convert_messages_to_dict(messages)
        }

        import requests
        response = requests.post(
            self.api_url,
            headers=headers,
            json=payload,
            timeout=self.timeout
        )

        if response.status_code != 200:
            raise Exception(f"API调用失败: {response.status_code} - {response.text}")

        result = response.json()

        if 'choices' not in result or len(result['choices']) == 0:
            raise Exception("API返回结果为空")

        content = result['choices'][0]['message']['content']

        chat_generation = ChatGeneration(
            message=HumanMessage(content=content)
        )

        return ChatResult(generations=[chat_generation])

    def bind_images(self, image_paths: List[str]):
        return self


def get_qwen_vl_model(api_key: Optional[str] = None) -> QwenVLChatModel:
    return QwenVLChatModel(api_key=api_key)
