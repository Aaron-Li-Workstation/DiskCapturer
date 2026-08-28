# -*- coding: gbk -*-
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sys
import threading
import mainlib as mnlb

class MainApplication(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("媒体处理工具 v1.1")
        self.geometry("800x500")
        self.minsize(700, 400)
        self.resizable(False, False)          # 固定窗口大小

        self._create_menu()
        self._create_status_bar()
        self._create_main_panes()

        # 进度与线程状态
        self.progress_value = 0.0
        self.is_running = False

        # 自定义事件：线程安全更新进度
        self.bind("<<UpdateProgress>>", self._on_update_progress)
        self.protocol("WM_DELETE_WINDOW", self._on_closing)

    # ---------- 菜单 ----------
    def _create_menu(self):
        menubar = tk.Menu(self)
        self.config(menu=menubar)
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="退出", command=self._on_closing)
        menubar.add_cascade(label="文件", menu=file_menu)
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="关于", command=self._show_about)
        menubar.add_cascade(label="帮助", menu=help_menu)

    # ---------- 状态栏（带绿色进度条） ----------
    def _create_status_bar(self):
        status_frame = ttk.Frame(self, relief=tk.SUNKEN)
        status_frame.pack(side=tk.BOTTOM, fill=tk.X)

        # 绿色进度条样式
        style = ttk.Style()
        style.configure("green.Horizontal.TProgressbar",
                        background="green",
                        troughcolor="white",
                        bordercolor="gray",
                        lightcolor="green",
                        darkcolor="darkgreen")

        self.progress_bar = ttk.Progressbar(
            status_frame,
            style="green.Horizontal.TProgressbar",
            orient=tk.HORIZONTAL,
            length=200,
            mode='determinate',
            maximum=100
        )
        self.progress_bar.pack(side=tk.RIGHT, padx=5, pady=2)

        # 状态文本
        self.status_var = tk.StringVar()
        self.status_var.set("就绪")
        status_label = ttk.Label(status_frame, textvariable=self.status_var, anchor=tk.W)
        status_label.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5, pady=2)

    # ---------- 主界面：左栏（参数 + 操作），右栏日志 ----------
    def _create_main_panes(self):
        main_pane = ttk.Frame(self)
        main_pane.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        left_frame = ttk.Frame(main_pane)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=False, padx=(0, 5))

        # ----- 参数设置区域 -----
        param_frame = ttk.LabelFrame(left_frame, text="参数设置", padding="10")
        param_frame.pack(side=tk.TOP, fill=tk.X, pady=(0, 10))

        # 第一行：源文件夹
        ttk.Label(param_frame, text="源文件夹:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.source_var = tk.StringVar()
        source_entry = ttk.Entry(param_frame, textvariable=self.source_var, width=30)
        source_entry.grid(row=0, column=1, padx=5, pady=5)
        btn_source = ttk.Button(param_frame, text="浏览...", command=self._browse_source)
        btn_source.grid(row=0, column=2, padx=5, pady=5)

        # 第二行：目标文件
        ttk.Label(param_frame, text="目标文件:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.target_var = tk.StringVar()
        target_entry = ttk.Entry(param_frame, textvariable=self.target_var, width=30)
        target_entry.grid(row=1, column=1, padx=5, pady=5)
        btn_target = ttk.Button(param_frame, text="另存为...", command=self._browse_target)
        btn_target.grid(row=1, column=2, padx=5, pady=5)

        # 第三行：映像名称
        ttk.Label(param_frame, text="映像名称:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.name_var = tk.StringVar(value="Image")
        name_entry = ttk.Entry(param_frame, textvariable=self.name_var, width=30)
        name_entry.grid(row=2, column=1, padx=5, pady=5)
        # 占位标签，保持对齐
        ttk.Label(param_frame, text="").grid(row=2, column=2)

        param_frame.columnconfigure(1, weight=1)

        # ----- 操作区域 -----
        action_frame = ttk.LabelFrame(left_frame, text="操作", padding="10")
        action_frame.pack(side=tk.TOP, fill=tk.X)

        self.btn_execute = ttk.Button(action_frame, text="执行转换", command=self._execute)
        self.btn_execute.pack(side=tk.LEFT, padx=5, pady=5)

        self.btn_cancel = ttk.Button(action_frame, text="取消", command=self._cancel_task, state=tk.DISABLED)
        self.btn_cancel.pack(side=tk.LEFT, padx=5, pady=5)

        # ----- 右栏：日志 -----
        right_frame = ttk.LabelFrame(main_pane, text="运行日志", padding="10")
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))

        self.log_text = tk.Text(right_frame, height=15, wrap=tk.WORD, state=tk.DISABLED)
        self.log_text.pack(fill=tk.BOTH, expand=True, side=tk.LEFT)

        scrollbar = ttk.Scrollbar(right_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.config(yscrollcommand=scrollbar.set)

    # ---------- 浏览回调 ----------
    def _browse_source(self):
        path = filedialog.askdirectory(title="选择源文件夹")
        if path:
            self.source_var.set(path)

    def _browse_target(self):
        file_path = filedialog.asksaveasfilename(
            title="保存目标文件",
            defaultextension=".wim",
            filetypes=[("WIM 映像文件", "*.wim"), ("所有文件", "*.*")]
        )
        if file_path:
            self.target_var.set(file_path)

    # ---------- 取消操作 ----------
    def _cancel_task(self):
        if self.is_running:
            mnlb.stop_current_process()
            self.status_var.set("正在取消...")
            self._log("用户请求取消操作")
            self.btn_cancel.config(state=tk.DISABLED)   # 防止重复点击
            self.is_running = False

    # ---------- 执行按钮 ----------
    def _execute(self):
        source = self.source_var.get().strip()
        target = self.target_var.get().strip()
        image_name = self.name_var.get().strip()
        if not source or not target:
            messagebox.showwarning("参数缺失", "请填写完整的源文件夹和目标文件路径！")
            return
        if not image_name:
            messagebox.showwarning("参数缺失", "映像名称不能为空！")
            return

        # 重置界面状态
        self.progress_bar['value'] = 0
        self.is_running = True
        self.btn_execute.config(state=tk.DISABLED)
        self.btn_cancel.config(state=tk.NORMAL)       # 启用取消按钮
        self.status_var.set("开始处理...")
        self.update_idletasks()
        self._log("开始执行 DISM 捕获...")

        # 线程安全进度回调
        def thread_safe_update_progress(progress):
            self.progress_value = progress
            self.event_generate("<<UpdateProgress>>")

        def worker():
            try:
                success, msg = mnlb.create_media(
                    from_path=source,
                    to_path=target,
                    image_name=image_name,
                    progress_callback=thread_safe_update_progress
                )
                self.after(0, lambda: self._on_worker_finished(success, msg, target))
            except Exception as e:
                self.after(0, lambda: self._on_worker_error(e))

        threading.Thread(target=worker, daemon=True).start()

    def _on_update_progress(self, event):
        pct = self.progress_value * 100
        self.progress_bar['value'] = pct
        self.status_var.set(f"进度: {pct:.1f}%")

    def _on_worker_finished(self, success, msg, target):
        self.is_running = False
        self.btn_execute.config(state=tk.NORMAL)
        self.btn_cancel.config(state=tk.DISABLED)

        if msg == "cancelled":
            self.status_var.set("已取消")
            self._log("操作已被用户取消")
            self.progress_bar['value'] = 0
            messagebox.showinfo("取消", "操作已取消")
        elif success:
            self.status_var.set("完成")
            self._log("处理成功完成")
            self.progress_bar['value'] = 100
            messagebox.showinfo("完成", f"映像已成功保存至：{target}")
        else:
            self.status_var.set("错误")
            self._log("处理失败（DISM 返回非零值）")
            self.progress_bar['value'] = 0
            messagebox.showerror("错误", "DISM 捕获失败，请查看日志窗口和命令行输出。")

    def _on_worker_error(self, e):
        self.is_running = False
        self.btn_execute.config(state=tk.NORMAL)
        self.btn_cancel.config(state=tk.DISABLED)
        self.status_var.set("异常")
        self._log(f"发生异常: {str(e)}")
        self.progress_bar['value'] = 0
        messagebox.showerror("异常", f"处理过程中发生错误：\n{str(e)}")

    # ---------- 日志辅助 ----------
    def _log(self, msg):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, msg + "\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)

    # ---------- 其他辅助 ----------
    def _show_about(self):
        messagebox.showinfo("关于", "媒体处理工具 Pre CN_1.1\n基于 Tkinter 构建")

    def _on_closing(self):
        if self.is_running:
            if not messagebox.askokcancel("退出", "任务正在运行，确定要退出吗？\n（将终止当前任务）"):
                return
            mnlb.stop_current_process()
        self.destroy()

# ---------- 程序入口 ----------
if __name__ == "__main__":
    if not mnlb.run_as_admin():
        sys.exit(1)
    app = MainApplication()
    app.mainloop()