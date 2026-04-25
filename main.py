import os
import sys
from table_recognition_chain import TableRecognitionChain
from data_processor import DataProcessor
from excel_writer import ExcelWriter


class HealthScoreAgent:
    def __init__(self, api_key: str = None):
        self.chain = TableRecognitionChain(api_key)
        self.processor = DataProcessor()
        self.writer = ExcelWriter()

    def process_image(self, image_path: str, output_path: str = None):
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"图片文件不存在: {image_path}")

        print(f"正在识别图片: {image_path}")
        table_data = self.chain.extract_table_data(image_path)

        if not table_data:
            print("未能识别到表格数据")
            return None

        print(f"识别到 {len(table_data)} 条学生记录")
        print("正在处理数据...")
        students = self.processor.process_table_data(table_data)

        if not students:
            print("未能提取到学生数据")
            return None

        print(f"成功提取 {len(students)} 名学生信息")

        statistics = self.processor.calculate_statistics(students)

        if output_path is None:
            base_name = os.path.splitext(os.path.basename(image_path))[0]
            output_path = f"{base_name}_卫生分统计.xlsx"

        print(f"正在生成Excel文件: {output_path}")
        self.writer.write_to_excel(students, output_path, statistics)
        print(f"处理完成！输出文件: {output_path}")

        return output_path


def main():
    if len(sys.argv) < 2:
        print("使用方法:")
        print("  python main.py <图片路径> [输出Excel路径] [API_KEY]")
        print("\n示例:")
        print("  python main.py 卫生分图片.jpg")
        print("  python main.py 卫生分图片.jpg 输出结果.xlsx")
        print("  python main.py 卫生分图片.jpg 输出结果.xlsx sk-xxxxxxxx")
        print("\n或者设置环境变量:")
        print("  set DASHSCOPE_API_KEY=sk-xxxxxxxx")
        return

    image_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else None
    api_key = sys.argv[3] if len(sys.argv) > 3 else None

    if not api_key:
        api_key = os.environ.get('DASHSCOPE_API_KEY')

    if not api_key:
        print("错误: 请提供 DASHSCOPE_API_KEY")
        print("设置方式: set DASHSCOPE_API_KEY=sk-xxxxxxxx")
        return

    try:
        agent = HealthScoreAgent(api_key)
        result = agent.process_image(image_path, output_path)
        if result:
            print("\n" + "="*50)
            print("智能体处理成功！")
            print("="*50)
    except Exception as e:
        print(f"\n处理失败: {str(e)}")


if __name__ == "__main__":
    main()
