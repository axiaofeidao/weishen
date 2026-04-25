import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
import threading
import os


class HealthScoreGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("卫生分表格识别智能体 - LangChain版")
        self.root.geometry("700x550")
        self.root.resizable(True, True)

        self._create_widgets()

    def _create_widgets(self):
        title_label = tk.Label(
            self.root,
            text="📊 卫生分表格识别智能体",
            font=("Microsoft YaHei", 16, "bold")
        )
        title_label.pack(pady=15)

        api_frame = tk.LabelFrame(self.root, text="API配置", font=("Microsoft YaHei", 10))
        api_frame.pack(pady=5, padx=20, fill=tk.X)

        api_key_frame = tk.Frame(api_frame)
        api_key_frame.pack(fill=tk.X, padx=10, pady=5)

        tk.Label(api_key_frame, text="DASHSCOPE_API_KEY:", font=("Microsoft YaHei", 9)).pack(side=tk.LEFT)

        self.api_key_var = tk.StringVar(value=os.environ.get('DASHSCOPE_API_KEY', ''))
        self.api_key_entry = tk.Entry(api_key_frame, textvariable=self.api_key_var, font=("Microsoft YaHei", 9), width=40)
        self.api_key_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)

        tk.Label(api_key_frame, text="(从阿里云百炼平台获取)", font=("Microsoft YaHei", 8), fg="gray").pack(side=tk.LEFT)

        input_frame = tk.LabelFrame(self.root, text="文件选择", font=("Microsoft YaHei", 10))
        input_frame.pack(pady=5, padx=20, fill=tk.X)

        self.image_path_var = tk.StringVar()
        tk.Label(input_frame, text="图片路径:", font=("Microsoft YaHei", 10)).pack(anchor=tk.W, padx=10, pady=(5, 0))

        entry_frame = tk.Frame(input_frame)
        entry_frame.pack(fill=tk.X, padx=10, pady=5)

        self.image_entry = tk.Entry(entry_frame, textvariable=self.image_path_var, font=("Microsoft YaHei", 9))
        self.image_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))

        browse_btn = tk.Button(
            entry_frame,
            text="选择图片",
            command=self._browse_image,
            font=("Microsoft YaHei", 9),
            bg="#4CAF50",
            fg="white",
            padx=10
        )
        browse_btn.pack(side=tk.RIGHT)

        output_frame = tk.Frame(input_frame)
        output_frame.pack(fill=tk.X, padx=10, pady=(0, 5))

        self.output_path_var = tk.StringVar()
        tk.Label(output_frame, text="输出路径(可选):", font=("Microsoft YaHei", 10)).pack(anchor=tk.W)

        output_entry_frame = tk.Frame(output_frame)
        output_entry_frame.pack(fill=tk.X, pady=5)

        self.output_entry = tk.Entry(output_entry_frame, textvariable=self.output_path_var, font=("Microsoft YaHei", 9))
        self.output_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))

        output_browse_btn = tk.Button(
            output_entry_frame,
            text="选择位置",
            command=self._browse_output,
            font=("Microsoft YaHei", 9),
            bg="#2196F3",
            fg="white",
            padx=10
        )
        output_browse_btn.pack(side=tk.RIGHT)

        self.process_btn = tk.Button(
            self.root,
            text="开始处理",
            command=self._start_processing,
            font=("Microsoft YaHei", 12, "bold"),
            bg="#FF9800",
            fg="white",
            padx=30,
            pady=8
        )
        self.process_btn.pack(pady=15)

        tk.Label(self.root, text="处理日志:", font=("Microsoft YaHei", 10)).pack(anchor=tk.W, padx=20, pady=(10, 0))

        self.log_text = scrolledtext.ScrolledText(
            self.root,
            height=10,
            font=("Consolas", 9)
        )
        self.log_text.pack(padx=20, pady=5, fill=tk.BOTH, expand=True)

    def _log(self, message):
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.root.update()

    def _browse_image(self):
        file_path = filedialog.askopenfilename(
            title="选择卫生分表格图片",
            filetypes=[
                ("图片文件", "*.jpg *.jpeg *.png *.bmp"),
                ("所有文件", "*.*")
            ]
        )
        if file_path:
            self.image_path_var.set(file_path)

            default_output = os.path.splitext(file_path)[0] + "_卫生分统计.xlsx"
            self.output_path_var.set(default_output)

    def _browse_output(self):
        file_path = filedialog.asksaveasfilename(
            title="保存Excel文件",
            defaultextension=".xlsx",
            filetypes=[
                ("Excel文件", "*.xlsx"),
                ("所有文件", "*.*")
            ]
        )
        if file_path:
            self.output_path_var.set(file_path)

    def _start_processing(self):
        api_key = self.api_key_var.get().strip()
        if not api_key:
            messagebox.showwarning("警告", "请输入 DASHSCOPE_API_KEY！\n可从阿里云百炼平台获取。")
            return

        image_path = self.image_path_var.get().strip()
        if not image_path:
            messagebox.showwarning("警告", "请先选择要处理的图片！")
            return

        if not os.path.exists(image_path):
            messagebox.showerror("错误", "图片文件不存在！")
            return

        self.process_btn.config(state=tk.DISABLED, text="处理中...")
        self.log_text.delete(1.0, tk.END)

        output_path = self.output_path_var.get().strip() or None

        thread = threading.Thread(target=self._process, args=(api_key, image_path, output_path))
        thread.daemon = True
        thread.start()

    def _process(self, api_key, image_path, output_path):
        try:
            os.environ['DASHSCOPE_API_KEY'] = api_key

            from main import HealthScoreAgent

            self._log(f"开始处理: {os.path.basename(image_path)}")
            self._log("使用 LangChain + Qwen-VL-Plus")
            self._log("-" * 50)

            agent = HealthScoreAgent(api_key)
            result = agent.process_image(image_path, output_path)

            if result:
                self._log("-" * 50)
                self._log("处理完成！")
                self.root.after(0, lambda: messagebox.showinfo("成功", f"处理完成！\n输出文件: {result}"))
            else:
                self.root.after(0, lambda: messagebox.showwarning("提示", "未能提取到数据"))

        except Exception as e:
            self._log(f"错误: {str(e)}")
            self.root.after(0, lambda: messagebox.showerror("错误", f"处理失败: {str(e)}"))
        finally:
            self.root.after(0, lambda: self.process_btn.config(state=tk.NORMAL, text="开始处理"))


def main():
    root = tk.Tk()
    app = HealthScoreGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
