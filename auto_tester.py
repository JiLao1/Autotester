import tkinter as tk
from tkinter import filedialog, ttk, scrolledtext, messagebox, simpledialog
import subprocess
import os
import platform
import ctypes
import io
import hashlib
import webbrowser
try:
    from PIL import Image, ImageTk, ImageGrab
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

class AutoTesterGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("高程作业检查小工具——作者:DDC——个人博客:blog-cf.2553385.xyz")
        self.root.geometry("1050x1150")
        self.root.minsize(900, 1000)

        self.stu_exe_path = tk.StringVar()
        self.demo_exe_path = tk.StringVar()
        self.compare_exe_path = tk.StringVar(value="./txt_compare.exe")

        self.img_original = None
        self.img_preview_tk = None
        self.img_original_size = 0
        self.img_source_name = ""
        self.export_seq = 0

        self.setup_ui()

    def setup_ui(self):
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True)

        # =================== Tab 1: 高程作业检查 ===================
        self.tab1 = tk.Frame(self.notebook)
        self.notebook.add(self.tab1, text="高程作业检查")

        file_frame = tk.LabelFrame(self.tab1, text="第一步：选择可执行文件", padx=10, pady=10)
        file_frame.pack(fill="x", padx=10, pady=5)
        file_frame.columnconfigure(1, weight=1)

        self.create_file_selector(file_frame, "我的程序 (.exe):", self.stu_exe_path, 0)
        self.create_file_selector(file_frame, "标准程序 (.exe):", self.demo_exe_path, 1)
        self.create_file_selector(file_frame, "比对工具 (txt_compare.exe):", self.compare_exe_path, 2)

        input_frame = tk.LabelFrame(self.tab1, text="第二步：单次测试数据 (直接粘贴)", padx=10, pady=5)
        input_frame.pack(fill="both", expand=True, padx=10, pady=5)

        toolbar = tk.Frame(input_frame)
        toolbar.pack(fill="x", pady=(0, 5))
        tk.Button(toolbar, text="📂 从文件导入...", command=self.load_input_file).pack(side="left", padx=5)
        tk.Button(toolbar, text="🗑️ 清空输入", command=lambda: self.input_text.delete(1.0, tk.END)).pack(side="left", padx=5)

        self.input_text = scrolledtext.ScrolledText(input_frame, wrap=tk.WORD, font=("Consolas", 11), height=5)
        self.input_text.pack(fill="both", expand=True)

        param_frame = tk.LabelFrame(self.tab1, text="第三步：txt_compare 比对参数设置", padx=10, pady=10)
        param_frame.pack(fill="x", padx=10, pady=5)

        tk.Label(param_frame, text="忽略空格 (--trim):").grid(row=0, column=0, sticky="w")
        self.trim_combo = ttk.Combobox(param_frame, values=["none", "left", "right", "all"], state="readonly", width=10)
        self.trim_combo.current(0)
        self.trim_combo.grid(row=0, column=1, padx=5, pady=5)

        tk.Label(param_frame, text="显示详情 (--display):").grid(row=0, column=2, sticky="w", padx=(20, 0))
        self.display_combo = ttk.Combobox(param_frame, values=["none", "normal", "detailed"], state="readonly", width=10)
        self.display_combo.current(0)
        self.display_combo.grid(row=0, column=3, padx=5, pady=5)

        self.var_ignore_blank = tk.BooleanVar(value=False)
        tk.Checkbutton(param_frame, text="忽略空行 (--ignore_blank)", variable=self.var_ignore_blank).grid(row=1, column=0, columnspan=2, sticky="w")

        self.var_ignore_linefeed = tk.BooleanVar(value=False)
        tk.Checkbutton(param_frame, text="忽略换行符差异 (--ignore_linefeed)", variable=self.var_ignore_linefeed).grid(row=1, column=2, columnspan=2, sticky="w")

        run_frame = tk.LabelFrame(self.tab1, text="第四步：执行控制与批量工具箱", padx=10, pady=10)
        run_frame.pack(fill="x", padx=10, pady=5)

        tk.Button(run_frame, text="🚀 运行单次测试 (使用上面文本框数据)", bg="#2196F3", fg="white",
                  font=("Microsoft YaHei", 11, "bold"),
                  command=lambda: self.execute_test_logic(mode="single")).pack(fill="x", pady=(0, 5))

        batch_tools = tk.Frame(run_frame)
        batch_tools.pack(fill="x")

        tk.Button(batch_tools, text="🛠️ 一键生成空 TestCases 文件夹", bg="#607D8B", fg="white",
                  font=("Microsoft YaHei", 10),
                  command=self.generate_test_cases_folder).pack(side="left", fill="x", expand=True, padx=(0, 5))

        tk.Button(batch_tools, text="📁 选择文件夹进行批量测试", bg="#FF9800", fg="white",
                  font=("Microsoft YaHei", 10, "bold"),
                  command=lambda: self.execute_test_logic(mode="batch")).pack(side="right", fill="x", expand=True, padx=(5, 0))

        result_frame = tk.LabelFrame(self.tab1, text="比对结果输出", padx=10, pady=5)
        result_frame.pack(fill="both", expand=True, padx=10, pady=5)

        self.result_text = scrolledtext.ScrolledText(result_frame, wrap=tk.NONE, font=("NSimSun", 11), height=10)
        self.result_text.pack(fill="both", expand=True)
        self.result_text.tag_configure("error", foreground="#E53935")
        self.result_text.tag_configure("success", foreground="#2E7D32")
        self.result_text.tag_configure("info", foreground="#1565C0")
        self.result_text.tag_configure("warn", foreground="#E65100")
        self.result_text.tag_configure("file1", foreground="#E65100")
        self.result_text.tag_configure("file2", foreground="#00838F")

        export_toolbar = tk.Frame(result_frame)
        export_toolbar.pack(fill="x", pady=(5, 0))
        tk.Button(export_toolbar, text="💾 导出为 txt 文件", bg="#4CAF50", fg="white",
                  font=("Microsoft YaHei", 9),
                  command=self.export_result_txt).pack(side="left", padx=5)
        tk.Button(export_toolbar, text="📋 复制到剪贴板", bg="#2196F3", fg="white",
                  font=("Microsoft YaHei", 9),
                  command=self.copy_result_to_clipboard).pack(side="left", padx=5)

        # =================== Tab 2: 图片压缩 ===================
        self.tab2 = tk.Frame(self.notebook)
        self.notebook.add(self.tab2, text="图片压缩")

        if not PIL_AVAILABLE:
            tk.Label(self.tab2, text="需要安装 Pillow 库才能使用图片压缩功能。\n请在终端执行: pip install Pillow",
                     font=("Microsoft YaHei", 14), fg="red").pack(expand=True)
        else:
            # 第一步：选择图片来源
            img_src_frame = tk.LabelFrame(self.tab2, text="第一步：选择图片来源", padx=10, pady=10)
            img_src_frame.pack(fill="x", padx=10, pady=5)

            toolbar2 = tk.Frame(img_src_frame)
            toolbar2.pack(fill="x", pady=(0, 5))
            tk.Button(toolbar2, text="📁 选择文件...", command=self.browse_image,
                      font=("Microsoft YaHei", 10), bg="#4CAF50", fg="white").pack(side="left", padx=5)
            tk.Button(toolbar2, text="📋 从剪贴板粘贴", command=self.paste_from_clipboard,
                      font=("Microsoft YaHei", 10), bg="#9C27B0", fg="white").pack(side="left", padx=5)

            self.img_path_var = tk.StringVar()
            tk.Entry(img_src_frame, textvariable=self.img_path_var, state="readonly",
                     font=("Microsoft YaHei", 10)).pack(fill="x")

            # 第二步：图片预览
            preview_frame2 = tk.LabelFrame(self.tab2, text="第二步：图片预览与信息", padx=10, pady=10)
            preview_frame2.pack(fill="both", expand=True, padx=10, pady=5)

            self.img_preview_label = tk.Label(preview_frame2,
                                              text="尚未选择图片\n点击上方按钮选择文件或粘贴",
                                              font=("Microsoft YaHei", 11), fg="gray")
            self.img_preview_label.pack(expand=True)

            self.img_size_label = tk.Label(preview_frame2, text="", font=("Consolas", 10), fg="#666")
            self.img_size_label.pack(pady=(5, 0))

            # 第三步：压缩设置
            settings_frame2 = tk.LabelFrame(self.tab2, text="第三步：压缩设置", padx=10, pady=10)
            settings_frame2.pack(fill="x", padx=10, pady=5)
            settings_frame2.columnconfigure(1, weight=1)

            tk.Label(settings_frame2, text="压缩方式:", font=("Microsoft YaHei", 10)).grid(
                row=0, column=0, sticky="w", pady=5)
            self.compress_mode = ttk.Combobox(settings_frame2,
                                              values=["按质量压缩 (JPEG)", "按分辨率缩放"],
                                              state="readonly", font=("Microsoft YaHei", 10))
            self.compress_mode.current(0)
            self.compress_mode.grid(row=0, column=1, padx=10, pady=5, sticky="ew")
            self.compress_mode.bind("<<ComboboxSelected>>", lambda e: self._update_scale_label())

            tk.Label(settings_frame2, text="压缩比例:", font=("Microsoft YaHei", 10)).grid(
                row=1, column=0, sticky="w", pady=5)
            scale_row2 = tk.Frame(settings_frame2)
            scale_row2.grid(row=1, column=1, padx=10, pady=5, sticky="ew")
            self.scale_var = tk.IntVar(value=70)
            self.compress_scale = tk.Scale(scale_row2, from_=1, to=100, orient="horizontal",
                                           variable=self.scale_var, length=300,
                                           command=lambda v: self._update_scale_label())
            self.compress_scale.pack(side="left", fill="x", expand=True)
            self.scale_label = tk.Label(scale_row2, text="70%", font=("Consolas", 12, "bold"),
                                        fg="#2196F3", width=6)
            self.scale_label.pack(side="left", padx=(10, 0))

            # 第四步：执行压缩
            action_frame2 = tk.LabelFrame(self.tab2, text="第四步：执行压缩", padx=10, pady=10)
            action_frame2.pack(fill="x", padx=10, pady=5)

            tk.Button(action_frame2, text="🗜️ 开始压缩", bg="#FF5722", fg="white",
                      font=("Microsoft YaHei", 11, "bold"),
                      command=self.compress_image, height=2).pack(fill="x")

            # 第五步：压缩结果
            result_frame3 = tk.LabelFrame(self.tab2, text="第五步：压缩结果", padx=10, pady=5)
            result_frame3.pack(fill="x", padx=10, pady=5)

            self.compress_result_text = tk.Label(result_frame3, text="等待压缩...",
                                                 font=("Microsoft YaHei", 10), fg="gray",
                                                 justify="left")
            self.compress_result_text.pack(anchor="w", pady=5)

            self.open_dir_btn = tk.Button(result_frame3, text="📂 打开输出目录", bg="#1976D2",
                                           fg="white", font=("Microsoft YaHei", 10),
                                           command=self.open_output_dir, padx=16, pady=3)
            self.open_dir_btn.pack(pady=(0, 5))

        # =================== Tab 3: 哈希校验 ===================
        self.tab3 = tk.Frame(self.notebook)
        self.notebook.add(self.tab3, text="哈希校验")

        # 第一步：选择文件
        hash_file_frame = tk.LabelFrame(self.tab3, text="第一步：选择待校验文件", padx=10, pady=10)
        hash_file_frame.pack(fill="x", padx=10, pady=5)

        hash_toolbar = tk.Frame(hash_file_frame)
        hash_toolbar.pack(fill="x", pady=(0, 5))
        tk.Button(hash_toolbar, text="📁 选择文件...", command=self.browse_hash_file,
                  font=("Microsoft YaHei", 10), bg="#4CAF50", fg="white").pack(side="left", padx=5)

        self.hash_file_path = tk.StringVar()
        tk.Entry(hash_file_frame, textvariable=self.hash_file_path, state="readonly",
                 font=("Microsoft YaHei", 10)).pack(fill="x")

        self.hash_file_info = tk.Label(hash_file_frame, text="",
                                        font=("Microsoft YaHei", 9), fg="#666")
        self.hash_file_info.pack(anchor="w", pady=(5, 0))

        # 第二步：哈希值
        hash_calc_frame = tk.LabelFrame(self.tab3, text="第二步：哈希值计算", padx=10, pady=10)
        hash_calc_frame.pack(fill="x", padx=10, pady=5)

        self.hash_md5_var = tk.StringVar()
        self.hash_sha1_var = tk.StringVar()
        self.hash_sha256_var = tk.StringVar()

        for name, var in [("MD5", self.hash_md5_var), ("SHA1", self.hash_sha1_var), ("SHA256", self.hash_sha256_var)]:
            row = tk.Frame(hash_calc_frame)
            row.pack(fill="x", pady=2)
            tk.Label(row, text=f"{name}:", font=("Consolas", 10, "bold"),
                     width=7, anchor="e").pack(side="left", padx=(0, 5))
            entry = tk.Entry(row, textvariable=var, state="readonly",
                            font=("Consolas", 10))
            entry.pack(side="left", fill="x", expand=True, padx=(0, 5))
            tk.Button(row, text="📋", font=("Microsoft YaHei", 8), width=3,
                      command=lambda v=name.lower(): self.copy_hash_value(v)).pack(side="left")

        # 第三步：比对
        hash_verify_frame = tk.LabelFrame(self.tab3, text="第三步：哈希值比对", padx=10, pady=10)
        hash_verify_frame.pack(fill="x", padx=10, pady=5)

        verify_row = tk.Frame(hash_verify_frame)
        verify_row.pack(fill="x")
        tk.Label(verify_row, text="期望哈希值:", font=("Microsoft YaHei", 10)).pack(
            side="left", padx=(0, 5))
        self.hash_expected_var = tk.StringVar()
        tk.Entry(verify_row, textvariable=self.hash_expected_var,
                 font=("Consolas", 10)).pack(side="left", fill="x", expand=True, padx=(0, 5))
        tk.Button(verify_row, text="✅ 比对", bg="#2196F3", fg="white",
                  font=("Microsoft YaHei", 10),
                  command=self.verify_hash).pack(side="left")

        self.hash_verify_result = tk.Label(hash_verify_frame, text="",
                                            font=("Microsoft YaHei", 11),
                                            justify="left")
        self.hash_verify_result.pack(anchor="w", pady=(8, 0))

        # 快捷链接
        link_frame = tk.LabelFrame(self.tab3, text="快捷链接", padx=10, pady=10)
        link_frame.pack(fill="x", padx=10, pady=5)

        link_row = tk.Frame(link_frame)
        link_row.pack(fill="x")
        tk.Button(link_row, text="📄 文档作业网站", bg="#607D8B", fg="white",
                  font=("Microsoft YaHei", 10),
                  command=lambda: webbrowser.open("http://192.168.174.220:2080/")).pack(
                      side="left", fill="x", expand=True, padx=(0, 5))
        tk.Button(link_row, text="💻 编程作业提交网站", bg="#FF9800", fg="white",
                  font=("Microsoft YaHei", 10),
                  command=lambda: webbrowser.open("http://192.168.174.220/")).pack(
                      side="right", fill="x", expand=True, padx=(5, 0))

    def create_file_selector(self, parent, label_text, string_var, row):
        tk.Label(parent, text=label_text).grid(row=row, column=0, sticky="e", pady=5)
        entry = tk.Entry(parent, textvariable=string_var)
        entry.grid(row=row, column=1, padx=5, sticky="ew")
        tk.Button(parent, text="浏览...", command=lambda: self.browse_file(string_var)).grid(row=row, column=2)

    def browse_file(self, string_var):
        filename = filedialog.askopenfilename()
        if filename:
            string_var.set(filename)

    def load_input_file(self):
        filename = filedialog.askopenfilename(filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")])
        if filename:
            try:
                with open(filename, 'r', encoding='utf-8', errors='ignore') as f:
                    self.input_text.delete(1.0, tk.END)
                    self.input_text.insert(tk.END, f.read())
            except Exception as e:
                messagebox.showerror("读取错误", f"无法读取文件:\n{str(e)}")

    def generate_test_cases_folder(self):
        num_cases = simpledialog.askinteger("生成测试用例", "请输入需要生成的测试用例数量\n(例如: 10):", minvalue=1, maxvalue=200, parent=self.root)
        if not num_cases: return 

        base_dir = filedialog.askdirectory(title="选择在哪里创建 TestCases 文件夹")
        if not base_dir: return

        folder_path = os.path.join(base_dir, "TestCases")
        try:
            os.makedirs(folder_path, exist_ok=True)
            for i in range(1, num_cases + 1):
                file_path = os.path.join(folder_path, f"{i}.txt")
                if not os.path.exists(file_path): 
                    with open(file_path, "w") as f:
                        pass 
            messagebox.showinfo("成功", f"已生成 {num_cases} 个空文件！\n请记得填入测试数据，空文件在批量测试时将被安全拦截。")
            
            if platform.system() == "Windows": os.startfile(folder_path)
            elif platform.system() == "Darwin": subprocess.Popen(["open", folder_path])
            else: subprocess.Popen(["xdg-open", folder_path])
        except Exception as e:
            messagebox.showerror("错误", f"创建文件时发生错误:\n{str(e)}")

    def log_and_update(self, text, tag=None):
        if tag:
            self.result_text.insert(tk.END, text, tag)
        else:
            for line in text.splitlines(True):
                auto_tag = self._classify_line(line)
                self.result_text.insert(tk.END, line, auto_tag)
        self.result_text.see(tk.END)
        self.root.update()

    @staticmethod
    def _classify_line(line):
        lower = line.lower()
        # 汇总消息不着色
        if any(kw in lower for kw in ["测试完成", "导出成功", "已保存至", "已复制",
                                       "批量测试", "全部 ", "temp_stu_out", "temp_demo_out"]):
            return None
        if line.strip() in ("-" * len(line.strip()), "=" * len(line.strip())) and len(line.strip()) > 5:
            return None
        # file1 / file2 颜色区分
        if any(kw in lower for kw in ["file1", "文件1", "我的程序", "stu_out"]):
            return "file1"
        if any(kw in lower for kw in ["file2", "文件2", "标准程序", "demo_out"]):
            return "file2"
        if any(kw in lower for kw in ["error", "错误", "严重", "失败", "死循环", "超时", "timeout", "中断", "crash"]):
            return "error"
        if any(kw in lower for kw in ["成功", "通过", "正确", "pass", "一致", "相同", "completed", "excellent"]):
            return "success"
        if any(kw in lower for kw in ["警告", "warning", "拦截", "跳过", "忽略", "skip"]):
            return "warn"
        if any(kw in lower for kw in ["正在测试", "开始执行", "找到 "]):
            return "info"
        return None

    def build_compare_cmd(self, stu_out, demo_out):
        cmp_exe = self.compare_exe_path.get()
        cmd = [
            cmp_exe, "--file1", stu_out, "--file2", demo_out,
            "--trim", self.trim_combo.get(), "--display", self.display_combo.get()
        ]
        if self.var_ignore_blank.get(): cmd.append("--ignore_blank")
        if self.var_ignore_linefeed.get(): cmd.append("--ignore_linefeed")
        return cmd

    def run_single_case(self, input_file, case_name=""):
        try:
            with open(input_file, 'r', encoding='utf-8', errors='ignore') as f:
                if not f.read().strip():
                    self.log_and_update(f"\n[安全拦截] {case_name if case_name else '测试用例'} 是空文件，已自动跳过。\n")
                    return
        except Exception:
            pass

        stu_exe = self.stu_exe_path.get()
        demo_exe = self.demo_exe_path.get()
        stu_out_file = "temp_stu_out.txt"
        demo_out_file = "temp_demo_out.txt"

        if case_name:
            self.log_and_update(f"\n{'='*20} 正在测试: {case_name} {'='*20}\n")

        STRICT_TIMEOUT = 1.5 

        try:
            with open(input_file, 'r') as fin, open(stu_out_file, 'w') as fout:
                subprocess.run([stu_exe], stdin=fin, stdout=fout, stderr=subprocess.STDOUT, timeout=STRICT_TIMEOUT)
        except subprocess.TimeoutExpired:
            self.log_and_update(f"\n⚠️ [严重错误] 你的程序运行超过 {STRICT_TIMEOUT} 秒被强制截断！\n", "error")
            self.log_and_update("诊断：程序陷入了死循环。请检查 C++ 代码中 while(cin) 的读取逻辑，或者数据格式不匹配。\n")
            with open(stu_out_file, 'w') as f: f.write("【死循环中断，输出已清空】")
            return 

        try:
            with open(input_file, 'r') as fin, open(demo_out_file, 'w') as fout:
                subprocess.run([demo_exe], stdin=fin, stdout=fout, stderr=subprocess.STDOUT, timeout=STRICT_TIMEOUT)
        except subprocess.TimeoutExpired:
            self.log_and_update(f"\n⚠️ [错误] 标准程序 (demo.exe) 运行超时陷入死循环！\n", "error")
            with open(demo_out_file, 'w') as f: f.write("【死循环中断，输出已清空】")
            return 

        try:
            cmd = self.build_compare_cmd(stu_out_file, demo_out_file)
            result = subprocess.run(cmd, capture_output=True, text=True, encoding='gbk', errors='ignore')
            
            self.log_and_update(result.stdout)
            if result.stderr:
                self.log_and_update(f"\n[比对工具报错]:\n{result.stderr}")
        except Exception as e:
            self.log_and_update(f"\n[比对时发生异常] {str(e)}\n")

    def execute_test_logic(self, mode="single"):
        if not all([self.stu_exe_path.get(), self.demo_exe_path.get(), self.compare_exe_path.get()]):
            messagebox.showerror("错误", "请先在第一步选择所有必需的 .exe 文件！")
            return

        self.result_text.delete(1.0, tk.END)

        if mode == "single":
            input_data = self.input_text.get(1.0, tk.END).strip()
            if not input_data and not messagebox.askyesno("警告", "测试数据为空，容易引发死循环。是否继续？"):
                return
            
            self.log_and_update(">>> 开始执行单次测试...\n")
            temp_input = "temp_input.txt"
            with open(temp_input, "w") as f:
                f.write(input_data + "\n")
            self.run_single_case(temp_input)
            self.log_and_update("-" * 50 + "\n单次测试完成！\n")

        elif mode == "batch":
            folder_path = filedialog.askdirectory(title="选择包含测试用例(.txt)的文件夹")
            if not folder_path: return 

            txt_files = sorted([f for f in os.listdir(folder_path) if f.endswith('.txt')])
            
            if not txt_files:
                messagebox.showwarning("提示", "该文件夹下没有找到任何 .txt 文件！")
                return

            self.log_and_update(f">>> 找到 {len(txt_files)} 个测试文件，开始批量执行...\n")
            
            for file_name in txt_files:
                full_path = os.path.join(folder_path, file_name)
                self.run_single_case(full_path, case_name=file_name)
            
            self.log_and_update("\n" + "="*50 + f"\n全部 {len(txt_files)} 个批量测试完成！\n")

    def export_result_txt(self):
        content = self.result_text.get(1.0, tk.END).strip()
        if not content:
            messagebox.showwarning("提示", "没有可导出的结果！")
            return
        stu_path = os.path.basename(self.stu_exe_path.get())
        base = os.path.splitext(stu_path)[0] if stu_path else "result"
        self.export_seq += 1
        out_name = f"{base}_{self.export_seq}.txt"
        try:
            with open(out_name, 'w', encoding='utf-8') as f:
                f.write(content)
            self.log_and_update(f"\n[导出成功] 已保存至: {os.path.abspath(out_name)}\n")
        except Exception as e:
            messagebox.showerror("导出失败", str(e))

    def copy_result_to_clipboard(self):
        content = self.result_text.get(1.0, tk.END).strip()
        if not content:
            messagebox.showwarning("提示", "没有可复制的结果！")
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(content)
        self.log_and_update("\n[已复制] 结果已复制到剪贴板\n")

    # =================== 图片压缩相关方法 ===================

    def browse_image(self):
        filename = filedialog.askopenfilename(
            filetypes=[("Image Files", "*.png *.jpg *.jpeg *.webp *.bmp *.gif"), ("All Files", "*.*")]
        )
        if not filename:
            return
        self._load_image_from_file(filename)

    def paste_from_clipboard(self):
        try:
            img = ImageGrab.grabclipboard()
            if img is None:
                messagebox.showwarning("提示", "剪贴板中没有图片，请先截图或复制图片！")
                return
            if not isinstance(img, Image.Image):
                messagebox.showwarning("提示", "剪贴板内容不是图片格式。")
                return
            temp_path = "_clipboard_temp.png"
            img.save(temp_path)
            self._load_image_from_file(temp_path, source_name="clipboard")
        except Exception as e:
            messagebox.showerror("错误", f"从剪贴板读取失败:\n{str(e)}")

    def _load_image_from_file(self, filepath, source_name=None):
        self.img_path_var.set(filepath)
        self.img_original_size = os.path.getsize(filepath)
        if source_name:
            self.img_source_name = source_name
        else:
            base = os.path.splitext(os.path.basename(filepath))[0]
            self.img_source_name = base
        try:
            self.img_original = Image.open(filepath)
            self.img_size_label.config(text=f"原图大小: {self.format_size(self.img_original_size)}  |  尺寸: {self.img_original.width} × {self.img_original.height}")

            preview = self.img_original.copy()
            preview.thumbnail((350, 350), Image.LANCZOS)
            self.img_preview_tk = ImageTk.PhotoImage(preview)
            self.img_preview_label.config(image=self.img_preview_tk, text="")
        except Exception as e:
            messagebox.showerror("错误", f"无法读取图片:\n{str(e)}")

    def _update_scale_label(self):
        self.scale_label.config(text=f"{self.scale_var.get()}%")

    @staticmethod
    def format_size(size_bytes):
        if size_bytes < 1024:
            return f"{size_bytes} B"
        elif size_bytes < 1024 * 1024:
            return f"{size_bytes / 1024:.2f} KB"
        else:
            return f"{size_bytes / (1024 * 1024):.2f} MB"

    def open_output_dir(self):
        out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "compressed")
        os.makedirs(out_dir, exist_ok=True)
        if platform.system() == "Windows":
            os.startfile(out_dir)
        elif platform.system() == "Darwin":
            subprocess.Popen(["open", out_dir])
        else:
            subprocess.Popen(["xdg-open", out_dir])

    def compress_image(self):
        if self.img_original is None:
            messagebox.showwarning("提示", "请先选择一张图片！")
            return

        percentage = self.scale_var.get()
        mode = self.compress_mode.get()
        tag = "quality" if "质量" in mode else "scale"
        ext = ".jpg" if "质量" in mode else ".png"
        out_name = f"{self.img_source_name}_cmp_{tag}{percentage}{ext}"

        out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "compressed")
        os.makedirs(out_dir, exist_ok=True)
        out_path = os.path.join(out_dir, out_name)

        fmt = "jpeg" if ext == ".jpg" else "png"

        try:
            img = self.img_original.copy()
            if mode == "按分辨率缩放":
                new_w = max(1, int(img.width * percentage / 100))
                new_h = max(1, int(img.height * percentage / 100))
                img = img.resize((new_w, new_h), Image.LANCZOS)

            save_kwargs = {"optimize": True}
            if fmt in ("jpeg", "webp"):
                save_kwargs["quality"] = percentage

            if fmt == "jpeg" and img.mode in ("RGBA", "P"):
                img = img.convert("RGB")
            img.save(out_path, format=fmt, **save_kwargs)

            compressed_size = os.path.getsize(out_path)
            ratio = (1 - compressed_size / self.img_original_size) * 100 if self.img_original_size > 0 else 0
            result_lines = [
                f"原大小: {self.format_size(self.img_original_size)}",
                f"压缩后: {self.format_size(compressed_size)}",
                f"压缩率: {ratio:.1f}%",
                f"保存至: {out_path}",
            ]
            self.compress_result_text.config(text="\n".join(result_lines), fg="#2E7D32")
        except Exception as e:
            self.compress_result_text.config(text=f"压缩失败: {str(e)}", fg="red")

    # =================== 哈希校验相关方法 ===================

    def browse_hash_file(self):
        filename = filedialog.askopenfilename()
        if not filename:
            return
        self.hash_file_path.set(filename)
        try:
            size = os.path.getsize(filename)
            self.hash_file_info.config(
                text=f"文件大小: {self.format_size(size)}"
            )
            self._compute_hashes(filename)
        except Exception as e:
            messagebox.showerror("错误", f"无法读取文件:\n{str(e)}")

    def _compute_hashes(self, filepath):
        md5 = hashlib.md5()
        sha1 = hashlib.sha1()
        sha256 = hashlib.sha256()
        try:
            with open(filepath, 'rb') as f:
                while True:
                    chunk = f.read(8192)
                    if not chunk:
                        break
                    md5.update(chunk)
                    sha1.update(chunk)
                    sha256.update(chunk)
        except Exception as e:
            messagebox.showerror("错误", f"计算哈希时出错:\n{str(e)}")
            return
        self.hash_md5_var.set(md5.hexdigest())
        self.hash_sha1_var.set(sha1.hexdigest())
        self.hash_sha256_var.set(sha256.hexdigest())

    def copy_hash_value(self, hash_type):
        var_map = {"md5": self.hash_md5_var, "sha1": self.hash_sha1_var, "sha256": self.hash_sha256_var}
        value = var_map[hash_type].get()
        if value:
            self.root.clipboard_clear()
            self.root.clipboard_append(value)
            self.hash_verify_result.config(
                text=f"已复制 {hash_type.upper()} 值到剪贴板", fg="#2E7D32")

    def verify_hash(self):
        expected = self.hash_expected_var.get().strip().lower()
        if not expected:
            messagebox.showwarning("提示", "请先输入期望的哈希值！")
            return
        hash_map = {
            32: ("MD5", self.hash_md5_var),
            40: ("SHA1", self.hash_sha1_var),
            64: ("SHA256", self.hash_sha256_var),
        }
        detected = hash_map.get(len(expected))
        if detected is None:
            messagebox.showwarning("提示",
                f"无法识别的哈希格式。\nMD5=32位, SHA1=40位, SHA256=64位\n输入值为 {len(expected)} 位")
            return
        name, var = detected
        actual = var.get().lower()
        if not actual:
            messagebox.showwarning("提示", "请先选择文件计算哈希值！")
            return
        if expected == actual:
            self.hash_verify_result.config(
                text=f"匹配成功！文件 {name} 值与期望值一致，文件完整无误。",
                fg="#2E7D32")
        else:
            self.hash_verify_result.config(
                text=f"不匹配！\n期望 {name}: {expected}\n实际 {name}: {actual}",
                fg="#E53935")

if __name__ == "__main__":
    root = tk.Tk()
    app = AutoTesterGUI(root)
    root.mainloop()
