import tkinter as tk
from tkinter import filedialog, ttk, scrolledtext, messagebox, simpledialog
import subprocess
import os
import platform
import ctypes
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass 

class AutoTesterGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("高程作业一键自动化测试与比对工具 作者：DDC 个人博客:blog-cf.2553385.xyz")
        self.root.geometry("1050x850")
        self.root.minsize(900, 700)
        
        self.stu_exe_path = tk.StringVar()
        self.demo_exe_path = tk.StringVar()
        self.compare_exe_path = tk.StringVar(value="./txt_compare.exe")
        
        self.setup_ui()

    def setup_ui(self):
        # ================= 1. 程序选择区 =================
        file_frame = tk.LabelFrame(self.root, text="第一步：选择可执行文件", padx=10, pady=10)
        file_frame.pack(fill="x", padx=10, pady=5)
        file_frame.columnconfigure(1, weight=1)

        self.create_file_selector(file_frame, "我的程序 (.exe):", self.stu_exe_path, 0)
        self.create_file_selector(file_frame, "标准程序 (.exe):", self.demo_exe_path, 1)
        self.create_file_selector(file_frame, "比对工具 (txt_compare.exe):", self.compare_exe_path, 2)

        # ================= 2. 测试数据输入区 =================
        input_frame = tk.LabelFrame(self.root, text="第二步：单次测试数据 (直接粘贴)", padx=10, pady=5)
        input_frame.pack(fill="both", expand=True, padx=10, pady=5)

        toolbar = tk.Frame(input_frame)
        toolbar.pack(fill="x", pady=(0, 5))
        tk.Button(toolbar, text="📂 从文件导入...", command=self.load_input_file).pack(side="left", padx=5)
        tk.Button(toolbar, text="🗑️ 清空输入", command=lambda: self.input_text.delete(1.0, tk.END)).pack(side="left", padx=5)

        self.input_text = scrolledtext.ScrolledText(input_frame, wrap=tk.WORD, font=("Consolas", 11), height=5)
        self.input_text.pack(fill="both", expand=True)

        # ================= 3. 比对参数区 =================
        param_frame = tk.LabelFrame(self.root, text="第三步：txt_compare 比对参数设置", padx=10, pady=10)
        param_frame.pack(fill="x", padx=10, pady=5)

        tk.Label(param_frame, text="忽略空格 (--trim):").grid(row=0, column=0, sticky="w")
        self.trim_combo = ttk.Combobox(param_frame, values=["none", "left", "right", "all"], state="readonly", width=10)
        self.trim_combo.current(0) 
        self.trim_combo.grid(row=0, column=1, padx=5, pady=5)

        tk.Label(param_frame, text="显示详情 (--display):").grid(row=0, column=2, sticky="w", padx=(20,0))
        self.display_combo = ttk.Combobox(param_frame, values=["none", "normal", "detailed"], state="readonly", width=10)
        self.display_combo.current(0) 
        self.display_combo.grid(row=0, column=3, padx=5, pady=5)

        self.var_ignore_blank = tk.BooleanVar(value=False)
        tk.Checkbutton(param_frame, text="忽略空行 (--ignore_blank)", variable=self.var_ignore_blank).grid(row=1, column=0, columnspan=2, sticky="w")

        self.var_ignore_linefeed = tk.BooleanVar(value=False)
        tk.Checkbutton(param_frame, text="忽略换行符差异 (--ignore_linefeed)", variable=self.var_ignore_linefeed).grid(row=1, column=2, columnspan=2, sticky="w")

        # ================= 4. 执行控制与辅助工具区 =================
        run_frame = tk.LabelFrame(self.root, text="第四步：执行控制与批量工具箱", padx=10, pady=10)
        run_frame.pack(fill="x", padx=10, pady=5)

        tk.Button(run_frame, text="🚀 运行单次测试 (使用上面文本框数据)", bg="#2196F3", fg="white", font=("Microsoft YaHei", 11, "bold"), 
                  command=lambda: self.execute_test_logic(mode="single")).pack(fill="x", pady=(0, 5))
        
        batch_tools = tk.Frame(run_frame)
        batch_tools.pack(fill="x")
        
        tk.Button(batch_tools, text="🛠️ 一键生成空 TestCases 文件夹", bg="#607D8B", fg="white", font=("Microsoft YaHei", 10),
                  command=self.generate_test_cases_folder).pack(side="left", fill="x", expand=True, padx=(0, 5))
        
        tk.Button(batch_tools, text="📁 选择文件夹进行批量测试", bg="#FF9800", fg="white", font=("Microsoft YaHei", 10, "bold"), 
                  command=lambda: self.execute_test_logic(mode="batch")).pack(side="right", fill="x", expand=True, padx=(5, 0))

        # ================= 5. 输出区 =================
        result_frame = tk.LabelFrame(self.root, text="比对结果输出", padx=10, pady=5)
        result_frame.pack(fill="both", expand=True, padx=10, pady=5)

        self.result_text = scrolledtext.ScrolledText(result_frame, wrap=tk.NONE, font=("NSimSun", 11), height=10)
        self.result_text.pack(fill="both", expand=True)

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
            self.result_text.insert(tk.END, text)
        self.result_text.see(tk.END)
        self.root.update()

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

if __name__ == "__main__":
    root = tk.Tk()
    app = AutoTesterGUI(root)
    root.mainloop()