import os
import json
import base64
from typing import List, Dict, Any, Optional
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parser import JsonOutputParser
from langchain_core.runnables import RunnablePassthrough
from langchain_core.messages import HumanMessage
from qwen_vl_model import QwenVLChatModel


SYSTEM_PROMPT = """你是一个表格数据提取专家。请仔细分析这张卫生分表格图片，提取所有学生信息。

表格结构说明：
- 第1行通常是表头
- A列：学号
- B列：姓名
- C~N列：各周卫生成绩（按周次分组，如第3周、第5周等，每周2次成绩）
- O~S列：住宿信息（宿舍楼号、房间号、床位号等）

请以JSON数组格式输出所有学生数据，每条记录包含以下字段：
- 学号
- 姓名
- 各周成绩（如：第3周成绩1, 第3周成绩2, 第5周成绩1, 第5周成绩2等，用0表示无成绩）
- 宿舍楼号（如有）
- 房间号（如有）
- 床位号（如有）

请只输出JSON数组，不要包含其他文字说明。确保输出是有效的JSON格式。"""


class TableRecognitionChain:
    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.environ.get('DASHSCOPE_API_KEY')
        if not self.api_key:
            raise ValueError("请设置 DASHSCOPE_API_KEY 环境变量，或在初始化时传入api_key")

        self.llm = QwenVLChatModel(api_key=self.api_key)
        self.system_prompt = SYSTEM_PROMPT

    def _create_image_message(self, image_path: str) -> Dict[str, Any]:
        with open(image_path, 'rb') as f:
            image_base64 = base64.b64encode(f.read()).decode('utf-8')

        return {
            "role": "user",
            "content": [
                {"type": "text", "text": SYSTEM_PROMPT},
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_base64}"}}
            ]
        }

    def recognize(self, image_path: str) -> List[Dict[str, Any]]:
        from langchain_core.messages import HumanMessage, SystemMessage

        if not os.path.exists(image_path):
            raise FileNotFoundError(f"图片文件不存在: {image_path}")

        with open(image_path, 'rb') as f:
            image_base64 = base64.b64encode(f.read()).decode('utf-8')

        image_url = f"data:image/jpeg;base64,{image_base64}"

        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=[
                {"type": "text", "text": "请提取这张卫生分表格中所有学生的数据，只输出JSON数组："},
                {"type": "image_url", "image_url": {"url": image_url}}
            ])
        ]

        response = self.llm.invoke(messages)

        return self._parse_json_response(response.content)

    def _parse_json_response(self, content: str) -> List[Dict[str, Any]]:
        content = content.strip()

        if content.startswith("```json"):
            content = content[7:]
        elif content.startswith("```"):
            content = content[3:]

        if content.endswith("```"):
            content = content[:-3]

        content = content.strip()

        try:
            data = json.loads(content)
            if isinstance(data, list):
                return data
            elif isinstance(data, dict):
                return [data]
            else:
                raise Exception(f"Unexpected JSON structure: {type(data)}")
        except json.JSONDecodeError as e:
            raise Exception(f"JSON解析失败: {str(e)}\n原始内容: {content[:500]}")

    def extract_table_data(self, image_path: str) -> List[Dict[str, Any]]:
        return self.recognize(image_path)
