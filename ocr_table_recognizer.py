import os
import base64
import json
import requests
from PIL import Image
import io


class QwenVLRecognizer:
    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.environ.get('DASHSCOPE_API_KEY')
        if not self.api_key:
            raise ValueError("请设置 DASHSCOPE_API_KEY 环境变量，或在初始化时传入api_key")

        self.api_url = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
        self.model = "qwen-vl-plus"

    def _encode_image_to_base64(self, image_path: str) -> str:
        with open(image_path, 'rb') as image_file:
            return base64.b64encode(image_file.read()).decode('utf-8')

    def _create_prompt(self) -> str:
        return """你是一个表格数据提取专家。请仔细分析这张卫生分表格图片，提取所有学生信息。

表格结构说明：
- 第1行通常是表头
- A列：学号
- B列：姓名
- C~N列：各周卫生成绩（按周次分组，如第3周、第5周等）
- O~S列：住宿信息（宿舍楼号、房间号、床位号等）

请以JSON数组格式输出所有学生数据，每条记录包含以下字段：
- 学号
- 姓名
- 各周成绩（如：第3周成绩1, 第3周成绩2, 第5周成绩1, 第5周成绩2等）
- 宿舍楼号（如有）
- 房间号（如有）
- 床位号（如有）

请只输出JSON数组，不要包含其他文字说明。确保输出是有效的JSON格式。"""

    def recognize(self, image_path: str) -> list:
        base64_image = self._encode_image_to_base64(image_path)

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": self._create_prompt()
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}"
                            }
                        }
                    ]
                }
            ]
        }

        response = requests.post(self.api_url, headers=headers, json=payload, timeout=120)

        if response.status_code != 200:
            raise Exception(f"API调用失败: {response.status_code} - {response.text}")

        result = response.json()

        if 'choices' not in result or len(result['choices']) == 0:
            raise Exception("API返回结果为空")

        content = result['choices'][0]['message']['content']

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

    def extract_table_data(self, image_path: str) -> list:
        return self.recognize(image_path)
